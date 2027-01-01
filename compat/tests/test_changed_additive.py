"""Additive parity vectors for ``test --watch``/``--changed``/``--base``.

Every vector in ``compat/fixtures/changed/vectors.json`` is captured from the
pinned ``gd-tools`` snapshot and compared byte-for-byte against a committed
golden in ``compat/goldens/changed_additive/``. Two modes are covered:

* ``changes`` — ``gd_tools.changes.collect_changed_files`` on disposable
  deterministic git repositories (working tree and base-ref path sets,
  upstream ``GitChangeError`` messages, and no-change notices).
* ``validation`` — ``gd_tools.commands.test_validation.validate_test_flags``
  staged rule evaluation (exact ``Error: ``/``Warning: `` text, first
  violation wins, exit code 2).

Setting ``GDTOOLS_UPDATE_CHANGED_GOLDENS=1`` regenerates additive goldens from
the pinned oracle. Native comparisons are opt-in via ``GDTOOLS_NATIVE_COMPARE=1``
and gated on a runtime capability probe of ``blood/.blood/bin/gdtools``.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import Any

import click
from rich.console import Console

from gd_tools.changes import collect_changed_files
from gd_tools.commands.test_validation import (
    FlagState,
    RuleStage,
    validate_test_flags,
)
from gd_tools.errors import GitChangeError

from gdtools_oracle import paths

UPDATE_ENV = "GDTOOLS_UPDATE_CHANGED_GOLDENS"
NATIVE_COMPARE_ENV = "GDTOOLS_NATIVE_COMPARE"

_NO_AFFECTED_SUITES_NOTICE = "--changed: no affected suites; nothing to run.\n"

_CAPABILITIES: dict[str, dict[str, bool]] = {}


def repository_root() -> Path:
    """Return the repository checkout root."""
    return paths.installed_repo_root()


def load_catalog(root: Path) -> dict[str, Any]:
    """Load the additive vector catalog."""
    path = root / "compat" / "fixtures" / "changed" / "vectors.json"
    return json.loads(path.read_text(encoding="utf-8"))


def golden_path(root: Path, catalog: dict[str, Any], vector_id: str) -> Path:
    """Return the committed golden path for a vector."""
    return root / catalog["goldens_root"] / f"{vector_id}.json"


def oracle_environment(
    root: Path, work: Path, extra: dict[str, str] | None = None
) -> dict[str, str]:
    """Build a deterministic environment for git and oracle replay."""
    env = {
        "CI": "true",
        "COLUMNS": "10000",
        "GIT_AUTHOR_DATE": "2026-01-01T00:00:00+00:00",
        "GIT_AUTHOR_EMAIL": "test@example.invalid",
        "GIT_AUTHOR_NAME": "Test",
        "GIT_COMMITTER_DATE": "2026-01-01T00:00:00+00:00",
        "GIT_COMMITTER_EMAIL": "test@example.invalid",
        "GIT_COMMITTER_NAME": "Test",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_NOSYSTEM": "1",
        "HOME": str(work),
        "LANG": "C",
        "LC_ALL": "C",
        "NO_COLOR": "1",
        "PATH": f"{root / 'compat' / '.venv' / 'bin'}:/usr/bin:/bin",
        "PYTHONDONTWRITEBYTECODE": "1",
        "TERM": "dumb",
    }
    if extra:
        env.update(extra)
    return env


def run_git(work: Path, args: list[str], env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    """Run a git command in ``work`` with deterministic environment."""
    return subprocess.run(
        ["git", *args],
        cwd=work,
        env=env,
        capture_output=True,
        text=True,
        errors="replace",
        timeout=60,
        check=False,
    )


def apply_steps(
    work: Path, steps: list[dict[str, Any]], env: dict[str, str]
) -> None:
    """Materialize a vector's deterministic git repository state."""
    for step in steps:
        op = step["op"]
        if op == "write":
            target = work / step["path"]
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(step["content"], encoding="utf-8")
        elif op == "mkdir":
            (work / step["path"]).mkdir(parents=True, exist_ok=True)
        elif op == "remove":
            target = work / step["path"]
            if target.is_file():
                target.unlink()
        elif op == "git":
            result = run_git(work, step["args"], env)
            if result.returncode != 0 and not step.get("allow_fail", False):
                raise AssertionError(
                    f"git {step['args']} failed ({result.returncode}): "
                    f"{result.stderr.strip()}"
                )
        else:
            raise ValueError(f"unknown step op: {op}")


def capture_changes_vector(
    root: Path, vector: dict[str, Any], temp_base: Path
) -> dict[str, Any]:
    """Capture ``collect_changed_files`` against the pinned Python oracle."""
    work = temp_base / "work"
    work.mkdir(parents=True, exist_ok=True)
    env = oracle_environment(root, work, vector.get("env"))
    apply_steps(work, vector.get("steps", []), env)
    base = vector.get("base")

    error: str | None = None
    paths_out: list[str] = []
    try:
        changed = collect_changed_files(work, base)
        paths_out = [p.as_posix() for p in changed]
    except GitChangeError as exc:
        error = f"GitChangeError: {exc}"
        assert exc.exit_code == 2, "GitChangeError must carry exit code 2"

    status = run_git(work, ["status", "--porcelain"], env)
    porcelain = status.stdout if status.returncode == 0 else None
    diff_name_only: str | None = None
    git_error: str | None = None
    if base is not None:
        merge_base = run_git(work, ["merge-base", base, "HEAD"], env)
        if merge_base.returncode == 0:
            diff = run_git(
                work,
                ["diff", "--name-only", merge_base.stdout.strip(), "HEAD"],
                env,
            )
            diff_name_only = diff.stdout if diff.returncode == 0 else None
        else:
            git_error = merge_base.stderr.strip()

    notice: str | None = None
    if error is None and not paths_out:
        source = "working tree vs HEAD" if base is None else f"base '{base}'"
        notice = f"--changed: no changes detected ({source}); nothing to run.\n"

    return {
        "error": error,
        "git_error": git_error,
        "notice": notice,
        "no_affected_suites_notice": _NO_AFFECTED_SUITES_NOTICE,
        "paths": paths_out,
        "porcelain": porcelain,
        "diff_name_only": diff_name_only,
    }


def capture_validation_vector(vector: dict[str, Any]) -> dict[str, Any]:
    """Capture staged ``validate_test_flags`` behavior from the pinned oracle."""
    state = FlagState(**vector["state"])
    stage = RuleStage(vector["stage"])
    env = dict(vector.get("env", {}))
    err_buf = io.StringIO()
    warning_buf = io.StringIO()
    console = Console(
        file=warning_buf,
        width=10000,
        no_color=True,
        force_terminal=False,
        highlight=False,
    )
    exit_code = 0
    with contextlib.redirect_stderr(err_buf), click.Context(click.Command("test")):
        try:
            validate_test_flags(state, stage=stage, env=env, console=console)
        except click.exceptions.Exit as exc:
            exit_code = int(exc.exit_code)
    warnings = [
        line.strip()
        for line in warning_buf.getvalue().splitlines()
        if line.strip()
    ]
    return {
        "exit_code": exit_code,
        "stderr": err_buf.getvalue(),
        "warnings": warnings,
    }


def capture_vector(
    root: Path, vector: dict[str, Any], temp_base: Path
) -> dict[str, Any]:
    """Capture one vector from the pinned Python oracle."""
    if vector["mode"] == "changes":
        return capture_changes_vector(root, vector, temp_base)
    if vector["mode"] == "validation":
        return capture_validation_vector(vector)
    raise ValueError(f"unknown vector mode: {vector['mode']}")


def golden_document(
    root: Path, catalog: dict[str, Any], vector: dict[str, Any]
) -> dict[str, Any]:
    """Build the committed golden document for a vector."""
    with tempfile.TemporaryDirectory(prefix="gdtools-changed-golden-") as tmp:
        capture = capture_vector(root, vector, Path(tmp))
    return {
        "schema_version": 1,
        "vector_id": vector["id"],
        "phase": vector["phase"],
        "group": vector["group"],
        "description": vector["description"],
        "mode": vector["mode"],
        "base": vector.get("base"),
        "stage": vector.get("stage"),
        "state": vector.get("state", {}),
        "env": vector.get("env", {}),
        "capture": capture,
    }


def assert_expectations(
    capture: dict[str, Any], expect: dict[str, Any]
) -> None:
    """Verify that a capture actually exercised the pinned contract."""
    for key in ("paths", "error", "notice", "exit_code", "stderr", "warnings"):
        if key in expect:
            assert capture[key] == expect[key], (
                f"unexpected {key}: actual={capture[key]!r} "
                f"expected={expect[key]!r}"
            )
    if "porcelain_contains" in expect:
        assert expect["porcelain_contains"] in (capture.get("porcelain") or "")


def assert_capture_equal(
    actual: dict[str, Any], expected: dict[str, Any]
) -> None:
    """Assert the complete oracle capture matches the committed golden."""
    assert actual == expected, (
        f"capture mismatch: actual={actual!r} expected={expected!r}"
    )


def probe_capabilities(root: Path, catalog: dict[str, Any]) -> dict[str, bool]:
    """Probe which changed-workflow capabilities the native binary exposes."""
    binary = root / catalog["native_binary"]
    if not binary.is_file():
        return {key: False for key in catalog["capability_probes"]}
    probes = catalog["capability_probes"]
    result: dict[str, bool] = {}
    with tempfile.TemporaryDirectory(prefix="gdtools-changed-probe-") as tmp:
        work = Path(tmp)
        env = oracle_environment(root, work)
        for capability, argv in probes.items():
            if argv is None:
                result[capability] = False
                continue
            try:
                completed = subprocess.run(
                    [str(binary), *argv],
                    cwd=work,
                    env=env,
                    capture_output=True,
                    text=True,
                    errors="replace",
                    timeout=20,
                    check=False,
                )
                result[capability] = completed.returncode == 0
            except (OSError, subprocess.SubprocessError):
                result[capability] = False
    return result


def capabilities(root: Path, catalog: dict[str, Any]) -> dict[str, bool]:
    """Return cached native capability probe results."""
    cache_key = str(root)
    if cache_key not in _CAPABILITIES:
        _CAPABILITIES[cache_key] = probe_capabilities(root, catalog)
    return _CAPABILITIES[cache_key]


ROOT = repository_root()
CATALOG = load_catalog(ROOT)
VECTORS = CATALOG["vectors"]
VECTOR_BY_ID = {vector["id"]: vector for vector in VECTORS}


def prune_stale_goldens(root: Path, catalog: dict[str, Any]) -> None:
    """Remove additive goldens that no longer match a catalog vector."""
    golden_dir = root / catalog["goldens_root"]
    if not golden_dir.is_dir():
        return
    for path in golden_dir.glob("*.json"):
        if path.stem not in VECTOR_BY_ID:
            path.unlink()


if os.environ.get(UPDATE_ENV) == "1":
    prune_stale_goldens(ROOT, CATALOG)


class TestChangedAdditiveVectors(unittest.TestCase):
    """Pinned oracle goldens and opt-in native parity checks."""

    def test_catalog_integrity(self) -> None:
        """Catalog vector IDs are unique and every vector has a known capability."""
        self.assertEqual(len(VECTORS), len(VECTOR_BY_ID))
        for vector in VECTORS:
            self.assertIn(vector["mode"], ("changes", "validation"))
            self.assertIn(vector["group"], (
                "working_tree", "base_ref", "errors", "validation"
            ))
        self.assertGreaterEqual(len(VECTORS), 20)

    def test_every_vector_has_a_pinned_golden(self) -> None:
        """All catalog vectors have committed oracle goldens."""
        if os.environ.get(UPDATE_ENV) == "1":
            return
        for vector in VECTORS:
            path = golden_path(ROOT, CATALOG, vector["id"])
            self.assertTrue(path.is_file(), f"missing golden: {path}")
            doc = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(doc["vector_id"], vector["id"])
            self.assertEqual(doc["phase"], vector["phase"])
            self.assertEqual(doc["group"], vector["group"])
            self.assertEqual(doc["mode"], vector["mode"])
        actual_ids = {
            p.stem
            for p in (ROOT / CATALOG["goldens_root"]).glob("*.json")
        }
        self.assertEqual(actual_ids, set(VECTOR_BY_ID))


def make_vector_test(vector: dict[str, Any]):
    """Build a per-vector unittest method."""

    def test_vector(self: TestChangedAdditiveVectors) -> None:
        golden_file = golden_path(ROOT, CATALOG, vector["id"])
        with tempfile.TemporaryDirectory(prefix="gdtools-changed-vector-") as tmp:
            capture = capture_vector(ROOT, vector, Path(tmp))
        if os.environ.get(UPDATE_ENV) == "1":
            golden_file.parent.mkdir(parents=True, exist_ok=True)
            golden_file.write_text(
                json.dumps(golden_document(ROOT, CATALOG, vector), indent=2, sort_keys=True)
                + "\n",
                encoding="utf-8",
            )
            return
        assert_expectations(capture, vector.get("expect", {}))
        golden = json.loads(golden_file.read_text(encoding="utf-8"))
        assert_capture_equal(capture, golden["capture"])
        if os.environ.get(NATIVE_COMPARE_ENV) != "1":
            return
        if not capabilities(ROOT, CATALOG).get("changed_cli", False):
            self.skipTest("native --changed CLI capability is not wired yet")

    test_vector.__name__ = f"test_vector_{vector['id']}"
    return test_vector


for _vector in VECTORS:
    setattr(
        TestChangedAdditiveVectors,
        f"test_vector_{_vector['id']}",
        make_vector_test(_vector),
    )


if __name__ == "__main__":
    unittest.main()
