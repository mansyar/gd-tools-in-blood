"""Tests for the dev-only compare-native-formatter CLI command."""

from __future__ import annotations

import json
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path

from gdtools_oracle import paths
from gdtools_oracle.formatter_baselines import build_formatter_golden_files
from gdtools_oracle.formatter_compare import (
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


_TINY_GOLDEN_CACHE: dict[str, bytes] | None = None


def _tiny_golden_files() -> dict[str, bytes]:
    """Build the tiny formatter golden files once and reuse their bytes."""
    global _TINY_GOLDEN_CACHE
    if _TINY_GOLDEN_CACHE is None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_corpus(root)
            manifest = build_manifest(root)
            _TINY_GOLDEN_CACHE = build_formatter_golden_files(root, manifest)
    return _TINY_GOLDEN_CACHE


def _write_tiny_formatter_root(root: Path) -> Path:
    """Write tiny corpus, manifest, and formatter goldens under root."""
    make_corpus(root)
    manifest = build_manifest(root)
    manifest_path = root / paths.MANIFEST_PATH
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(serialize_manifest(manifest), encoding="utf-8")
    golden_files = _tiny_golden_files()
    for relative, data in golden_files.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    baseline_path = root / paths.FORMATTER_GOLDEN_DIR / "baseline.json"
    return baseline_path


_PROBE_TEMPLATE = '''#!{python}
import json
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
with open(BASELINE, encoding="utf-8") as handle:
    baseline = json.load(handle)
by_path = {{}}
for record in baseline["corpus"]:
    if record["status"] == "ok":
        with open(BASELINE.replace("baseline.json", record["output_path"]), encoding="utf-8") as output:
            code = output.read()
        by_path[record["path"]] = {{"status": "ok", "code": code}}
    else:
        by_path[record["path"]] = {{"status": "error", "error": record["error"]}}
inputs = []
mutated = False
for path in args[1:]:
    normalized = path.replace("\\\\", "/")
    record = None
    for relative, observation in by_path.items():
        if normalized.endswith("/" + relative):
            record = observation
            break
    if record is None:
        sys.exit(4)
    observation = {{"path": path, **record}}
    if MODE == "status" and not mutated:
        observation["status"] = "error" if observation["status"] == "ok" else "ok"
        if observation["status"] == "error":
            observation["error"] = {{"error_kind": "IndexError", "message": "x", "line": None, "column": None, "offset": None}}
        else:
            observation.pop("error", None)
        mutated = True
    elif MODE == "output" and observation["status"] == "ok" and not mutated:
        observation["code"] = observation["code"] + "bogus\\n"
        mutated = True
    elif MODE == "error" and observation["status"] == "error" and not mutated:
        observation["error"] = {{**observation["error"], "message": "wrong"}}
        mutated = True
    elif MODE == "missing" and not mutated:
        mutated = True
        continue
    inputs.append(observation)
sys.stdout.write(json.dumps({{"schema_version": 1, "inputs": inputs}}))
'''


def _write_dummy_probe(root: Path, baseline: Path, mode: str) -> Path:
    """Write an executable Python dummy format probe."""
    script = _PROBE_TEMPLATE.format(
        python=sys.executable,
        mode=mode,
        baseline=str(baseline),
    )
    path = root / "dummy-formatprobe"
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
if root_json:
    argv.remove("--json")
if not argv or argv[0] != "format":
    sys.exit(2)
mode = "format"
paths = []
i = 1
while i < len(argv):
    arg = argv[i]
    if arg in ("--check", "--diff"):
        mode = arg[2:]
        i += 1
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
with open(BASELINE, encoding="utf-8") as handle:
    baseline = json.load(handle)
mode_record = baseline["runner"]["modes"][mode]
base = str(Path(paths[0]).parent)
stderr = mode_record["stderr"].replace("<TEMP_DIR>", base)
result = mode_record["result"]


def fix(value):
    if isinstance(value, str):
        return value.replace("<TEMP_DIR>", base)
    if isinstance(value, list):
        return [fix(item) for item in value]
    if isinstance(value, dict):
        return {{key: fix(item) for key, item in value.items()}}
    return value


data = {{key: fix(value) for key, value in result.items()}}
exit_code = (
    1
    if data.get("files_skipped", 0) > 0
    or (mode == "check" and data.get("files_needing_format", 0) > 0)
    else 0
)
if "files_after" in mode_record and mode == "format":
    for name, record in mode_record["files_after"].items():
        (Path(paths[0]) / name).write_text(record["content"], encoding="utf-8")
if MODE == "stderr":
    stderr = stderr + "noise\\n"
elif MODE == "exit":
    exit_code = 0
elif MODE == "envelope":
    data["files_checked"] = -1
elif MODE == "files_after" and mode == "format":
    (Path(paths[0]) / "already_formatted.gd").write_text("bogus\\n", encoding="utf-8")
elif MODE == "invalid":
    sys.stdout.write("not json\\n")
    sys.stderr.write(stderr)
    sys.exit(exit_code)
if root_json:
    sys.stdout.write(json.dumps({{"schema_version": 1, "command": "format", "ok": True, "exit_code": exit_code, "data": data, "warnings": [], "errors": []}}))
    sys.stderr.write(stderr)
else:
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


class CompareNativeFormatterTests(unittest.TestCase):
    """compare-native-formatter passes, reports drift, and rejects bad input."""

    def _run(self, root: Path, probe: Path, binary: Path):
        return run_cli(
            [
                "compare-native-formatter",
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
            baseline = _write_tiny_formatter_root(root)
            baseline_doc = json.loads(baseline.read_text(encoding="utf-8"))
            expected_checked = len(baseline_doc["corpus"]) + 3
            probe = _write_dummy_probe(root, baseline, "pass")
            binary = _write_dummy_cli(root, baseline, "pass")
            result = self._run(root, probe, binary)
            self.assertEqual(result.returncode, 0, result.stdout)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["command"], "compare-native-formatter")
            self.assertEqual(payload["status"], "ok")
            self.assertEqual(payload["checked"], expected_checked)
            self.assertEqual(payload["mismatches"], [])

    def test_direct_observation_mismatches_are_strict_and_deterministic(
        self,
    ) -> None:
        expectations = {
            "status": "status",
            "output": "output",
            "error": "error",
            "missing": "observation",
        }
        for mode, surface in expectations.items():
            with self.subTest(mode=mode):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    baseline = _write_tiny_formatter_root(root)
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

    def test_runner_mismatches_cover_modes_and_envelopes(self) -> None:
        expectations = {
            "stderr": "stderr",
            "exit": "exit_code",
            "envelope": "result.files_checked",
            "files_after": "files_after.already_formatted.gd",
        }
        for mode, surface in expectations.items():
            with self.subTest(mode=mode):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    baseline = _write_tiny_formatter_root(root)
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
            ("probe", "crash", "native_formatter_probe_failed"),
            ("probe", "invalid", "native_formatter_probe_invalid"),
            ("probe", "malformed", "native_formatter_probe_invalid"),
            ("cli", "cli_crash", "native_formatter_cli_failed"),
            ("cli", "invalid", "native_formatter_cli_invalid"),
        )
        for target, mode, code in cases:
            with self.subTest(target=target, mode=mode):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    baseline = _write_tiny_formatter_root(root)
                    probe = _write_dummy_probe(root, baseline, "pass")
                    binary = _write_dummy_cli(root, baseline, "pass")
                    if target == "probe":
                        probe = _write_dummy_probe(root, baseline, mode)
                    else:
                        binary = _write_dummy_cli(root, baseline, mode)
                    result = self._run(root, probe, binary)
                    self.assertEqual(result.returncode, 1)
                    payload = json.loads(result.stdout)
                    self.assertEqual(payload["status"], "error")
                    self.assertEqual(payload["errors"][0]["code"], code)

    def test_missing_and_non_executable_binaries_fail_nonzero(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            baseline = _write_tiny_formatter_root(root)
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
            non_exec.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            os.chmod(non_exec, 0o644)
            denied = self._run(root, probe, non_exec)
            self.assertEqual(denied.returncode, 1)
            denied_payload = json.loads(denied.stdout)
            self.assertEqual(
                denied_payload["errors"][0]["code"],
                "native_binary_not_executable",
            )
            self.assertEqual(
                stat.S_IMODE(non_exec.stat().st_mode) & stat.S_IXUSR, 0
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
                payload["errors"][0]["code"], "formatter_baseline_missing"
            )

    def test_help_advertises_compare_native_formatter(self) -> None:
        result = run_cli(["--help"])
        self.assertEqual(result.returncode, 0)
        self.assertIn("compare-native-formatter", result.stdout)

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
        self.assertEqual(canonical, {"expected": ["a", "b"], "message": "boom"})
        mismatches = _compare_direct_observation(
            "corpus:test.gd",
            {"status": "ok", "output": "extends Node\n", "sha256": "x"},
            {"status": "ok", "code": "extends Node\n"},
        )
        self.assertEqual(mismatches, [])


if __name__ == "__main__":
    unittest.main()
