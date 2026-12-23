"""Tests for the dev-only compare-native CLI command."""

from __future__ import annotations

import json
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path

from gdtools_oracle import paths
from gdtools_oracle.contract_baselines import (
    CONTRACT_BASELINE_FILE,
    CONTRACT_SCHEMA_VERSION,
)

try:
    from .test_cli import run_cli
except ImportError:
    from test_cli import run_cli


def _tiny_baseline() -> dict:
    """Return a small contract baseline for dummy-executable tests."""
    return {
        "schema_version": CONTRACT_SCHEMA_VERSION,
        "cli_vectors": [
            {
                "id": "strict_json",
                "category": "test",
                "description": "Exact JSON stdout and stderr.",
                "fixture": {},
                "cwd": ".",
                "argv": ["echo", "json"],
                "compare": {
                    "exit_code": "exact",
                    "stdout": "exact",
                    "stderr": "exact",
                },
                "expected": {
                    "exit_code": 0,
                    "stdout": '{"ok": true}\n',
                    "stderr": "",
                },
            },
            {
                "id": "human_exit_only",
                "category": "test",
                "description": "Human output is exit-code only.",
                "fixture": {},
                "cwd": ".",
                "argv": ["human"],
                "compare": {
                    "exit_code": "exact",
                    "stdout": "exit_only",
                    "stderr": "ignore",
                },
                "expected": {
                    "exit_code": 2,
                    "stdout": "recorded human stdout\n",
                    "stderr": "recorded human stderr\n",
                },
            },
            {
                "id": "file_effect",
                "category": "test",
                "description": "Expected output files are compared.",
                "fixture": {},
                "cwd": ".",
                "argv": ["write", "out.txt"],
                "compare": {
                    "exit_code": "exact",
                    "stdout": "exact",
                    "stderr": "ignore",
                },
                "expected": {
                    "exit_code": 0,
                    "stdout": "",
                    "stderr": "",
                },
                "expected_files": {"out.txt": "data\n"},
            },
            {
                "id": "temp_normalized",
                "category": "test",
                "description": "Temp paths are normalized before compare.",
                "fixture": {"files": {"gd-tools.toml": ""}},
                "cwd": ".",
                "argv": ["path"],
                "compare": {
                    "exit_code": "exact",
                    "stdout": "exact",
                    "stderr": "ignore",
                },
                "expected": {
                    "exit_code": 0,
                    "stdout": "<TEMP_DIR>/work/gd-tools.toml\n",
                    "stderr": "",
                },
            },
        ],
    }


def _write_tiny_root(root: Path) -> None:
    """Write a tiny contract baseline under a temporary repo root."""
    path = (
        root / paths.CONTRACT_GOLDEN_DIR / CONTRACT_BASELINE_FILE
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(_tiny_baseline(), indent=2) + "\n",
        encoding="utf-8",
    )


def _write_dummy_binary(root: Path, mode: str) -> Path:
    """Write an executable Python dummy native binary."""
    script = f"""#!{sys.executable}
import os
import sys

args = sys.argv[1:]
mode = {mode!r}
if args == ["echo", "json"]:
    if mode == "mismatch":
        sys.stdout.write('{{"ok": false}}\\n')
    else:
        sys.stdout.write('{{"ok": true}}\\n')
    sys.exit(0)
if args == ["human"]:
    sys.stdout.write("native human table\\n")
    sys.stderr.write("native human stderr\\n")
    sys.exit(1 if mode == "mismatch" else 2)
if args == ["write", "out.txt"]:
    data = "wrong\\n" if mode == "mismatch" else "data\\n"
    with open("out.txt", "w", encoding="utf-8") as handle:
        handle.write(data)
    sys.exit(0)
if args == ["path"]:
    sys.stdout.write(os.getcwd() + "/gd-tools.toml\\n")
    sys.exit(0)
sys.exit(3)
"""
    path = root / "dummy-native"
    path.write_text(script, encoding="utf-8")
    os.chmod(path, 0o755)
    return path


class CompareNativeTests(unittest.TestCase):
    """compare-native passes, fails on drift, and rejects bad binaries."""

    def test_dummy_binary_pass_reports_checked_and_zero_mismatches(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_tiny_root(root)
            binary = _write_dummy_binary(root, "pass")
            result = run_cli(
                [
                    "compare-native",
                    "--binary",
                    str(binary),
                    "--json",
                ],
                env_root=root,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["command"], "compare-native")
            self.assertEqual(payload["status"], "ok")
            self.assertEqual(payload["checked"], 4)
            self.assertEqual(payload["mismatches"], [])

    def test_dummy_binary_mismatch_fails_with_surface_records(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_tiny_root(root)
            binary = _write_dummy_binary(root, "mismatch")
            result = run_cli(
                ["compare-native", "--binary", str(binary)],
                env_root=root,
            )
            self.assertEqual(result.returncode, 1)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["status"], "mismatch")
            self.assertEqual(payload["checked"], 4)
            surfaces = {
                (item["id"], item["surface"])
                for item in payload["mismatches"]
            }
            self.assertIn(("strict_json", "stdout"), surfaces)
            self.assertIn(("human_exit_only", "exit_code"), surfaces)
            self.assertIn(("file_effect", "file:out.txt"), surfaces)
            self.assertNotIn(
                ("temp_normalized", "stdout"), surfaces
            )

    def test_missing_and_non_executable_binary_fail_nonzero(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_tiny_root(root)
            missing = root / "missing-native"
            result = run_cli(
                ["compare-native", "--binary", str(missing)],
                env_root=root,
            )
            self.assertEqual(result.returncode, 1)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["status"], "error")
            self.assertEqual(
                payload["errors"][0]["code"],
                "native_binary_missing",
            )

            non_exec = root / "non-exec-native"
            non_exec.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            os.chmod(non_exec, 0o644)
            denied = run_cli(
                ["compare-native", "--binary", str(non_exec)],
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
