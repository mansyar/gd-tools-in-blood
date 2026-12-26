"""Tests for the dev-only compare-native-linter CLI command."""

from __future__ import annotations

import json
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path

from gdtools_oracle import paths
from gdtools_oracle.linter_baselines import build_linter_golden_files
from gdtools_oracle.linter_compare import (
    _canonical_error,
    _compare_direct_observation,
)
from gdtools_oracle.manifest import build_manifest, serialize_manifest

try:
    from .support import make_corpus
    from .test_cli import run_cli
except ImportError:
    from support import make_corpus
    from test_cli import run_cli


_TINY_BASELINE_CACHE: bytes | None = None


def _tiny_baseline_bytes() -> bytes:
    """Build the tiny linter baseline once and reuse its deterministic bytes."""
    global _TINY_BASELINE_CACHE
    if _TINY_BASELINE_CACHE is None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_corpus(root)
            manifest = build_manifest(root)
            golden_files = build_linter_golden_files(root, manifest)
            rel = (
                paths.LINTER_GOLDEN_DIR / "baseline.json"
            ).as_posix()
            _TINY_BASELINE_CACHE = golden_files[rel]
    return _TINY_BASELINE_CACHE


def _write_tiny_linter_root(root: Path) -> Path:
    """Write tiny corpus, manifest, and linter baseline under root."""
    make_corpus(root)
    manifest = build_manifest(root)
    manifest_path = root / paths.MANIFEST_PATH
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(
        serialize_manifest(manifest), encoding="utf-8"
    )
    baseline_path = (
        root / paths.LINTER_GOLDEN_DIR / "baseline.json"
    )
    baseline_path.parent.mkdir(parents=True, exist_ok=True)
    baseline_path.write_bytes(_tiny_baseline_bytes())
    return baseline_path


_PROBE_TEMPLATE = '''#!{python}
import copy
import json
import os
import sys

MODE = {mode!r}
BASELINE = {baseline!r}

args = sys.argv[1:]
if not args or args[0] != "--batch":
    sys.exit(2)
if MODE == "crash":
    sys.stderr.write("probe failed\\n")
    sys.exit(3)
if MODE == "invalid":
    sys.stdout.write("not json\\n")
    sys.exit(0)
if MODE == "malformed":
    sys.stdout.write(json.dumps({{"inputs": "nope"}}))
    sys.exit(0)
if len(args) < 2:
    sys.exit(2)
config_name = os.path.basename(args[1])
if not (
    config_name.startswith("config-")
    and config_name.endswith(".yaml")
):
    sys.exit(5)
config_id = config_name[len("config-"):-len(".yaml")]
with open(BASELINE, encoding="utf-8") as handle:
    baseline = json.load(handle)
by_path = {{}}
for record in baseline["corpus"]:
    for observation in record["observations"]:
        if observation["config"] == config_id:
            by_path[record["path"]] = observation
edges = {{}}
for record in baseline["edge_inputs"]:
    for observation in record["observations"]:
        if observation["config"] == config_id:
            edges[record["id"]] = observation
inputs = []
mutated = False
for path in args[2:]:
    base = os.path.basename(path)
    record = None
    if (
        base.endswith(".gd")
        and base[:-3] in edges
        and "/edges/" in path.replace("\\\\", "/")
    ):
        record = edges[base[:-3]]
    else:
        normalized = path.replace("\\\\", "/")
        for relative, observation in by_path.items():
            if normalized.endswith("/" + relative):
                record = observation
                break
    if record is None:
        sys.exit(4)
    observation = {{
        "path": path,
        "status": record["status"],
        "issues": copy.deepcopy(record["issues"]),
    }}
    if record["status"] == "syntax_error":
        observation["error"] = copy.deepcopy(record["error"])
    if MODE == "status" and not mutated:
        observation["status"] = (
            "syntax_error" if observation["status"] == "ok" else "ok"
        )
        mutated = True
    elif MODE == "issues" and not mutated:
        observation["issues"] = [
            {{
                "line": 0,
                "column": 0,
                "rule": "bogus",
                "message": "wrong",
                "severity": "error",
            }}
        ]
        mutated = True
    elif (
        MODE == "error"
        and record["status"] == "syntax_error"
        and not mutated
    ):
        observation["error"]["message"] = "wrong"
        mutated = True
    elif MODE == "missing" and not mutated:
        mutated = True
        continue
    inputs.append(observation)
sys.stdout.write(
    json.dumps({{"schema_version": 1, "inputs": inputs}})
)
'''


def _write_dummy_probe(root: Path, baseline: Path, mode: str) -> Path:
    """Write an executable Python dummy lint probe."""
    script = _PROBE_TEMPLATE.format(
        python=sys.executable,
        mode=mode,
        baseline=str(baseline),
    )
    path = root / "dummy-lintprobe"
    path.write_text(script, encoding="utf-8")
    os.chmod(path, 0o755)
    return path


_CLI_TEMPLATE = '''#!{python}
import json
import sys
from pathlib import Path

MODE = {mode!r}
BASELINE = {baseline!r}

argv = sys.argv[1:]
root_json = "--json" in argv
if argv and argv[0] == "--json":
    argv = argv[1:]
if not argv or argv[0] != "lint":
    sys.exit(2)
report_format = "text"
paths = []
i = 1
while i < len(argv):
    arg = argv[i]
    if arg == "--report-format":
        report_format = argv[i + 1]
        i += 2
        continue
    if arg == "--no-cache":
        i += 1
        continue
    if arg == "-j":
        i += 2
        continue
    if arg.startswith("-"):
        sys.exit(2)
    paths.append(arg)
    i += 1
if MODE == "cli_crash":
    sys.stderr.write("cli failed\\n")
    sys.exit(7)
format_name = report_format.replace("-", "_")
with open(BASELINE, encoding="utf-8") as handle:
    baseline = json.load(handle)
runner = baseline["runner"]
formats = runner["formats"]
if format_name not in formats:
    sys.exit(2)
base = str(Path(paths[0]).parent.parent)
expected = formats[format_name]["output"].replace("<TEMP_DIR>", base)
suffix = "\\n" if format_name in ("json", "sarif") else ""
output = expected + suffix


def fix(value):
    if isinstance(value, str):
        return value.replace("<TEMP_DIR>", base)
    if isinstance(value, list):
        return [fix(item) for item in value]
    if isinstance(value, dict):
        if "file" in value and "severity" in value:
            return {{
                "file": fix(value["file"]),
                "line": value["line"],
                "column": value["column"],
                "rule": value["rule"],
                "message": value["message"],
                "severity": value["severity"],
            }}
        return {{key: fix(item) for key, item in value.items()}}
    return value


errors = fix(runner["result"]["errors"])
warnings = fix(runner["result"]["warnings"])
envelope = {{
    "schema_version": 1,
    "command": "lint",
    "ok": not errors,
    "exit_code": 1 if errors else 0,
    "data": {{
        "files_checked": runner["result"]["files_checked"],
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
    }},
    "warnings": [],
    "errors": (
        []
        if not errors
        else [
            {{
                "code": "CommandError",
                "message": "Command 'lint' exited with status 1.",
                "hint": None,
            }}
        ]
    ),
}}
exit_code = 1 if errors else 0
stderr = ""
if MODE == "fixture_stdout":
    if format_name == "json":
        output = output + " \\n"
    else:
        output = output + "extra\\n"
elif MODE == "fixture_stderr":
    stderr = "noise\\n"
elif MODE == "fixture_exit":
    exit_code = 0
elif MODE == "fixture_envelope":
    envelope["ok"] = not envelope["ok"]
elif MODE == "fixture_envelope_order":
    envelope = {{
        "command": envelope["command"],
        "schema_version": envelope["schema_version"],
        "ok": envelope["ok"],
        "exit_code": envelope["exit_code"],
        "data": envelope["data"],
        "warnings": envelope["warnings"],
        "errors": envelope["errors"],
    }}
elif MODE == "fixture_invalid" and format_name == "json":
    output = "not json\\n"
if MODE == "fixture_invalid" and root_json:
    sys.stdout.write("not json\\n")
    sys.stderr.write(output)
    sys.exit(exit_code)
if root_json:
    sys.stdout.write(json.dumps(envelope))
    sys.stderr.write(output)
else:
    sys.stdout.write(output)
    sys.stderr.write(stderr)
sys.exit(exit_code)
'''


def _write_dummy_cli(root: Path, baseline: Path, mode: str) -> Path:
    """Write an executable Python dummy gdtools CLI."""
    script = _CLI_TEMPLATE.format(
        python=sys.executable,
        mode=mode,
        baseline=str(baseline),
    )
    path = root / "dummy-gdtools"
    path.write_text(script, encoding="utf-8")
    os.chmod(path, 0o755)
    return path


class CompareNativeLinterTests(unittest.TestCase):
    """compare-native-linter passes, reports drift, and rejects bad input."""

    def _run(
        self,
        root: Path,
        probe: Path,
        binary: Path,
    ):
        return run_cli(
            [
                "compare-native-linter",
                "--probe",
                str(probe),
                "--binary",
                str(binary),
                "--json",
            ],
            env_root=root,
        )

    def test_passing_dummies_report_checked_and_zero_mismatches(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            baseline = _write_tiny_linter_root(root)
            baseline_doc = json.loads(
                baseline.read_text(encoding="utf-8")
            )
            expected_checked = (
                len(baseline_doc["corpus"]) * 2
                + len(baseline_doc["edge_inputs"]) * 2
                + 8
            )
            probe = _write_dummy_probe(root, baseline, "pass")
            binary = _write_dummy_cli(root, baseline, "pass")
            result = self._run(root, probe, binary)
            self.assertEqual(result.returncode, 0, result.stdout)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["command"], "compare-native-linter")
            self.assertEqual(payload["status"], "ok")
            self.assertEqual(payload["checked"], expected_checked)
            self.assertEqual(payload["mismatches"], [])

    def test_direct_observation_mismatches_are_strict_and_deterministic(
        self,
    ) -> None:
        expectations = {
            "status": "status",
            "issues": "issues",
            "error": "error",
            "missing": "observation",
        }
        for mode, surface in expectations.items():
            with self.subTest(mode=mode):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    baseline = _write_tiny_linter_root(root)
                    probe = _write_dummy_probe(root, baseline, mode)
                    binary = _write_dummy_cli(root, baseline, "pass")
                    first = self._run(root, probe, binary)
                    second = self._run(root, probe, binary)
                    self.assertEqual(first.returncode, 1)
                    payload = json.loads(first.stdout)
                    self.assertEqual(payload["status"], "mismatch")
                    self.assertIn(
                        surface,
                        {item["surface"] for item in payload["mismatches"]},
                    )
                    self.assertEqual(first.stdout, second.stdout)

    def test_fixture_mismatches_cover_formats_envelopes_and_exits(
        self,
    ) -> None:
        expectations = {
            "fixture_stdout": "stdout",
            "fixture_stderr": "stderr",
            "fixture_exit": "exit_code",
            "fixture_envelope": "envelope",
            "fixture_envelope_order": "envelope_key_order",
        }
        for mode, surface in expectations.items():
            with self.subTest(mode=mode):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    baseline = _write_tiny_linter_root(root)
                    probe = _write_dummy_probe(root, baseline, "pass")
                    binary = _write_dummy_cli(root, baseline, mode)
                    first = self._run(root, probe, binary)
                    second = self._run(root, probe, binary)
                    self.assertEqual(first.returncode, 1)
                    payload = json.loads(first.stdout)
                    self.assertEqual(payload["status"], "mismatch")
                    self.assertIn(
                        surface,
                        {item["surface"] for item in payload["mismatches"]},
                    )
                    self.assertEqual(first.stdout, second.stdout)

    def test_child_failures_and_invalid_output_are_structured_errors(
        self,
    ) -> None:
        cases = (
            ("probe", "crash", "native_linter_probe_failed"),
            ("probe", "invalid", "native_linter_probe_invalid"),
            ("probe", "malformed", "native_linter_probe_invalid"),
            ("cli", "cli_crash", "native_linter_cli_failed"),
            ("cli", "fixture_invalid", "native_linter_cli_invalid"),
        )
        for target, mode, code in cases:
            with self.subTest(target=target, mode=mode):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    baseline = _write_tiny_linter_root(root)
                    probe = _write_dummy_probe(root, baseline, "pass")
                    binary = _write_dummy_cli(root, baseline, "pass")
                    if target == "probe":
                        probe = _write_dummy_probe(
                            root, baseline, mode
                        )
                    else:
                        binary = _write_dummy_cli(
                            root, baseline, mode
                        )
                    result = self._run(root, probe, binary)
                    self.assertEqual(result.returncode, 1)
                    payload = json.loads(result.stdout)
                    self.assertEqual(payload["status"], "error")
                    self.assertEqual(
                        payload["errors"][0]["code"], code
                    )

    def test_missing_and_non_executable_binaries_fail_nonzero(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            baseline = _write_tiny_linter_root(root)
            probe = _write_dummy_probe(root, baseline, "pass")
            binary = _write_dummy_cli(root, baseline, "pass")
            missing = root / "missing-binary"
            result = self._run(root, missing, binary)
            self.assertEqual(result.returncode, 1)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["status"], "error")
            self.assertEqual(
                payload["errors"][0]["code"], "native_binary_missing"
            )

            non_exec = root / "non-exec-binary"
            non_exec.write_text(
                "#!/bin/sh\nexit 0\n", encoding="utf-8"
            )
            os.chmod(non_exec, 0o644)
            denied = self._run(root, probe, non_exec)
            self.assertEqual(denied.returncode, 1)
            denied_payload = json.loads(denied.stdout)
            self.assertEqual(
                denied_payload["errors"][0]["code"],
                "native_binary_not_executable",
            )
            self.assertEqual(
                stat.S_IMODE(non_exec.stat().st_mode) & stat.S_IXUSR,
                0,
            )

            missing_cli = self._run(root, probe, missing)
            self.assertEqual(missing_cli.returncode, 1)
            self.assertEqual(
                json.loads(missing_cli.stdout)["errors"][0]["code"],
                "native_binary_missing",
            )

    def test_missing_baseline_reports_structured_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            binary = root / "dummy"
            binary.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            os.chmod(binary, 0o755)
            result = self._run(root, binary, binary)
            self.assertEqual(result.returncode, 1)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["status"], "error")
            self.assertEqual(
                payload["errors"][0]["code"], "linter_baseline_missing"
            )

    def test_help_advertises_compare_native_linter(self) -> None:
        result = run_cli(["--help"])
        self.assertEqual(result.returncode, 0)
        self.assertIn("compare-native-linter", result.stdout)

    def test_normalization_sorts_error_sets_and_omits_empty_fields(
        self,
    ) -> None:
        canonical = _canonical_error(
            {
                "expected": ["b", "a"],
                "allowed": [],
                "previous_tokens": [],
                "token": None,
                "char": None,
                "message": "boom",
            }
        )
        self.assertEqual(
            canonical,
            {"expected": ["a", "b"], "message": "boom"},
        )
        mismatches = _compare_direct_observation(
            "edge:test:default",
            {"status": "ok", "issues": []},
            {
                "path": "ignored",
                "status": "ok",
                "issues": [],
            },
        )
        self.assertEqual(mismatches, [])


if __name__ == "__main__":
    unittest.main()
