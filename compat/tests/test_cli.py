"""Tests for CLI surfaces, deterministic JSON, and nonzero failures."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from gdtools_oracle import paths
from gdtools_oracle.manifest import write_manifest

try:
    from .support import make_corpus
except ImportError:
    from support import make_corpus


def run_cli(
    args: list[str],
    *,
    env_root: Path | None = None,
) -> subprocess.CompletedProcess[str]:
    """Run the oracle CLI with the current interpreter."""
    repo_root = paths.installed_repo_root()
    env = os.environ.copy()
    if env_root is not None:
        env[paths.ROOT_ENV_VAR] = str(env_root)
    else:
        env.pop(paths.ROOT_ENV_VAR, None)
    return subprocess.run(
        [sys.executable, "-m", "gdtools_oracle", *args],
        cwd=repo_root,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


_IMPORT_BLOCKER_SCRIPT = """
import sys

BLOCKED = {"gdtoolkit", "gd_tools", "lark"}


class ImportBlocker:
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split(".")[0] in BLOCKED:
            raise ModuleNotFoundError(
                f"No module named {fullname!r} (blocked)",
                name=fullname,
            )
        return None


sys.meta_path.insert(0, ImportBlocker())

from gdtools_oracle.cli import main

sys.exit(main(sys.argv[1:]))
"""


class CliTests(unittest.TestCase):
    """CLI commands emit deterministic JSON and correct exit codes."""

    def test_import_failure_reports_structured_import_failed(self) -> None:
        repo_root = paths.installed_repo_root()
        env = os.environ.copy()
        env.pop(paths.ROOT_ENV_VAR, None)
        for args in (
            ["env", "--check"],
            ["generate"],
            ["verify"],
        ):
            with self.subTest(args=args):
                result = subprocess.run(
                    [
                        sys.executable,
                        "-c",
                        _IMPORT_BLOCKER_SCRIPT,
                        *args,
                    ],
                    cwd=repo_root,
                    env=env,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertNotIn("Traceback", result.stderr)
                payload = json.loads(result.stdout)
                self.assertEqual(payload["status"], "error")
                codes = {
                    error["code"]
                    for error in payload["errors"]
                }
                self.assertIn("import_failed", codes)

    def test_env_check_ok_and_deterministic(self) -> None:
        first = run_cli(["env", "--check"])
        second = run_cli(["env", "--check"])
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(first.stdout, second.stdout)
        payload = json.loads(first.stdout)
        self.assertEqual(payload["command"], "env")
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["pins"]["gdtoolkit"], "4.8.0")

    def test_manifest_check_real_corpus_ok_and_deterministic(self) -> None:
        first = run_cli(["manifest", "--check"])
        second = run_cli(["manifest", "--check"])
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(first.stdout, second.stdout)
        payload = json.loads(first.stdout)
        self.assertEqual(payload["command"], "manifest")
        self.assertEqual(payload["mode"], "check")
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(
            payload["counts"],
            {
                "gd-tools": 107,
                "upstream-gdtoolkit-4.8.0": 380,
                "total": 487,
            },
        )

    def test_manifest_write_then_check_with_root_override(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_corpus(root)
            write_result = run_cli(["manifest"], env_root=root)
            self.assertEqual(
                write_result.returncode, 0, write_result.stderr
            )
            payload = json.loads(write_result.stdout)
            self.assertEqual(payload["mode"], "write")
            self.assertEqual(payload["counts"]["total"], 4)
            check_result = run_cli(
                ["manifest", "--check"], env_root=root
            )
            self.assertEqual(
                check_result.returncode, 0, check_result.stderr
            )
            self.assertTrue((root / paths.MANIFEST_PATH).is_file())

    def test_manifest_check_corruption_nonzero_and_structured(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_corpus(root)
            write_manifest(root)
            target = (
                root
                / "compat/corpus/upstream-gdtoolkit-4.8.0/tests/a.gd"
            )
            target.write_text("corrupted\n", encoding="utf-8")
            result = run_cli(["manifest", "--check"], env_root=root)
            self.assertNotEqual(result.returncode, 0)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["command"], "manifest")
            self.assertEqual(payload["status"], "error")
            codes = {error["code"] for error in payload["errors"]}
            self.assertIn("hash_mismatch", codes)

    def test_generate_and_verify_on_temp_corpus(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_corpus(root)
            write_manifest(root)
            generate = run_cli(["generate"], env_root=root)
            self.assertEqual(generate.returncode, 0, generate.stderr)
            generate_payload = json.loads(generate.stdout)
            self.assertEqual(generate_payload["command"], "generate")
            self.assertEqual(generate_payload["status"], "ok")
            self.assertEqual(
                generate_payload["generators"],
                [
                    "formatter",
                    "parser",
                    "linter",
                    "coverage",
                    "contract",
                    "test_runner",
                    "lifecycle",
                ],
            )
            self.assertGreater(generate_payload["written"], 0)
            self.assertEqual(
                generate_payload["total"],
                len(generate_payload["goldens"]),
            )
            verify = run_cli(["verify"], env_root=root)
            self.assertEqual(verify.returncode, 0, verify.stderr)
            verify_payload = json.loads(verify.stdout)
            self.assertEqual(verify_payload["command"], "verify")
            self.assertEqual(verify_payload["status"], "ok")
            self.assertEqual(
                verify_payload["checked"],
                generate_payload["total"],
            )
            self.assertEqual(verify_payload["mismatches"], [])

    def test_verify_nonzero_on_golden_drift(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_corpus(root)
            write_manifest(root)
            generate = run_cli(["generate"], env_root=root)
            self.assertEqual(generate.returncode, 0, generate.stderr)
            baseline = root / "compat/goldens/formatter/baseline.json"
            baseline.write_bytes(baseline.read_bytes() + b"\n")
            result = run_cli(["verify"], env_root=root)
            self.assertNotEqual(result.returncode, 0)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["command"], "verify")
            self.assertEqual(payload["status"], "error")
            codes = {
                item["code"] for item in payload["mismatches"]
            }
            self.assertIn("golden_altered", codes)

    def test_verify_nonzero_on_manifest_drift(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_corpus(root)
            write_manifest(root)
            (root / "gd-tools/tests/fixtures/bad.gd").unlink()
            result = run_cli(["verify"], env_root=root)
            self.assertNotEqual(result.returncode, 0)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["status"], "error")
            codes = {error["code"] for error in payload["errors"]}
            self.assertIn("missing_file", codes)
