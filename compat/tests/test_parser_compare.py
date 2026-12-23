"""Tests for the dev-only compare-native-parser CLI command."""

from __future__ import annotations

import json
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path

from gdtools_oracle import paths
from gdtools_oracle.manifest import build_manifest, serialize_manifest
from gdtools_oracle.parser_baselines import build_parser_golden_files

try:
    from .support import make_corpus
    from .test_cli import run_cli
except ImportError:
    from support import make_corpus
    from test_cli import run_cli


def _write_tiny_parser_root(root: Path) -> Path:
    """Write tiny corpus, manifest, parser baseline, and truth mapping."""
    make_corpus(root)
    manifest = build_manifest(root)
    manifest_path = root / paths.MANIFEST_PATH
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(
        serialize_manifest(manifest), encoding="utf-8"
    )
    golden_files = build_parser_golden_files(root, manifest)
    for relative, data in golden_files.items():
        golden_path = root / relative
        golden_path.parent.mkdir(parents=True, exist_ok=True)
        golden_path.write_bytes(data)
    baseline_rel = (
        paths.PARSER_GOLDEN_DIR / "baseline.json"
    ).as_posix()
    baseline = json.loads(golden_files[baseline_rel].decode("utf-8"))
    errors = {
        item["path"]: item["error"] for item in baseline["corpus_errors"]
    }
    by_path = {}
    for source in manifest["sources"].values():
        for record in source["files"]:
            error = errors.get(record["path"])
            by_path[record["path"]] = {
                "status": "error" if error is not None else "ok",
                "diagnostic_count": 1 if error is not None else 0,
                "roundtrip_ok": True,
                "lossless_ok": True,
                "error": error,
            }
    by_sha = {}
    for edge in baseline["edge_inputs"]:
        error = edge.get("error")
        by_sha[edge["content_sha256"]] = {
            "status": edge["status"],
            "diagnostic_count": 1 if edge["status"] == "error" else 0,
            "roundtrip_ok": True,
            "lossless_ok": True,
            "error": error,
        }
    truth = {"by_path": by_path, "by_sha": by_sha}
    truth_path = root / "truth.json"
    truth_path.write_text(json.dumps(truth), encoding="utf-8")
    return truth_path


def _write_dummy_probe(root: Path, mode: str) -> Path:
    """Write an executable Python dummy probe binary."""
    script = (
        f"""#!{sys.executable}
import hashlib
import json
import sys

args = sys.argv[1:]
if not args or args[0] != "--batch":
    sys.exit(2)
paths = args[1:]
mode = {mode!r}
if mode == "crash":
    sys.stderr.write("probe failed\\n")
    sys.exit(3)
if mode == "invalid":
    sys.stdout.write("not json\\n")
    sys.exit(0)
with open("truth.json", encoding="utf-8") as handle:
    truth = json.load(handle)
inputs = []
mutated = False
for path in paths:
    data = open(path, "rb").read()
    digest = hashlib.sha256(data).hexdigest()
    record = truth["by_sha"].get(digest)
    if record is None:
        for key, value in truth["by_path"].items():
            if path.endswith("/" + key):
                record = value
                break
    if record is None:
        sys.exit(4)
    obs = dict(record)
    obs["path"] = path
    if mode == "status" and not mutated:
        obs["status"] = "error" if obs["status"] == "ok" else "ok"
"""
        + '        obs["error"] = {"message": "wrong"} '
        'if obs["status"] == "error" else None\n'
        + f"""        mutated = True
    elif mode == "diagnostic" and obs.get("error") is not None and not mutated:
        error = dict(obs["error"])
        error["message"] = str(error.get("message", "")) + " wrong"
        obs["error"] = error
        mutated = True
    elif mode == "roundtrip" and obs["status"] == "ok" and not mutated:
        obs["roundtrip_ok"] = False
        mutated = True
    inputs.append(obs)
sys.stdout.write(json.dumps({{"inputs": inputs}}))
"""
    )
    path = root / "dummy-probe"
    path.write_text(script, encoding="utf-8")
    os.chmod(path, 0o755)
    return path


class CompareNativeParserTests(unittest.TestCase):
    """compare-native-parser passes, fails on drift, and rejects bad input."""

    def test_dummy_probe_pass_reports_checked_and_zero_mismatches(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_tiny_parser_root(root)
            binary = _write_dummy_probe(root, "pass")
            result = run_cli(
                [
                    "compare-native-parser",
                    "--binary",
                    str(binary),
                    "--json",
                ],
                env_root=root,
            )
            self.assertEqual(result.returncode, 0, result.stdout)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["command"], "compare-native-parser")
            self.assertEqual(payload["status"], "ok")
            self.assertEqual(payload["checked"], 16)
            self.assertEqual(payload["mismatches"], [])

    def test_mismatch_modes_fail_with_deterministic_records(self) -> None:
        expectations = {
            "status": "status",
            "diagnostic": "error",
            "roundtrip": "roundtrip_ok",
        }
        for mode, surface in expectations.items():
            with self.subTest(mode=mode):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    _write_tiny_parser_root(root)
                    binary = _write_dummy_probe(root, mode)
                    first = run_cli(
                        ["compare-native-parser", "--binary", str(binary)],
                        env_root=root,
                    )
                    second = run_cli(
                        ["compare-native-parser", "--binary", str(binary)],
                        env_root=root,
                    )
                    self.assertEqual(first.returncode, 1)
                    payload = json.loads(first.stdout)
                    self.assertEqual(payload["status"], "mismatch")
                    self.assertEqual(payload["checked"], 16)
                    self.assertIn(
                        surface,
                        {item["surface"] for item in payload["mismatches"]},
                    )
                    self.assertEqual(first.stdout, second.stdout)

    def test_probe_failure_and_invalid_output_report_errors(self) -> None:
        for mode, code in (
            ("crash", "native_parser_probe_failed"),
            ("invalid", "native_parser_probe_invalid"),
        ):
            with self.subTest(mode=mode):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    _write_tiny_parser_root(root)
                    binary = _write_dummy_probe(root, mode)
                    result = run_cli(
                        ["compare-native-parser", "--binary", str(binary)],
                        env_root=root,
                    )
                    self.assertEqual(result.returncode, 1)
                    payload = json.loads(result.stdout)
                    self.assertEqual(payload["status"], "error")
                    self.assertEqual(payload["errors"][0]["code"], code)

    def test_missing_and_non_executable_binary_fail_nonzero(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_tiny_parser_root(root)
            missing = root / "missing-probe"
            result = run_cli(
                ["compare-native-parser", "--binary", str(missing)],
                env_root=root,
            )
            self.assertEqual(result.returncode, 1)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["status"], "error")
            self.assertEqual(
                payload["errors"][0]["code"],
                "native_binary_missing",
            )

            non_exec = root / "non-exec-probe"
            non_exec.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            os.chmod(non_exec, 0o644)
            denied = run_cli(
                ["compare-native-parser", "--binary", str(non_exec)],
                env_root=root,
            )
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


if __name__ == "__main__":
    unittest.main()
