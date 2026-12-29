"""Opt-in additive oracle vectors for persistent lint/format caches and workers.

The scenario catalog lives in ``compat/fixtures/lint_format_cache/vectors.json``
and pinned oracle captures in ``compat/goldens/lint_format_cache/``. No frozen
baseline corpus input, golden, or manifest is modified by these vectors; the
oracle and native binary run in separate isolated copies of the fixture because
the upstream cache store (SQLite) and the native store (versioned JSON entries)
have intentionally different on-disk layouts.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import Any

from gdtools_oracle import paths
from gdtools_oracle.lifecycle_baselines import (
    normalize_lifecycle_output,
    oracle_environment,
)

VECTORS_PATH = Path("compat/fixtures/lint_format_cache/vectors.json")
GOLDENS_DIR = Path("compat/goldens/lint_format_cache")
NATIVE_BINARY = Path("blood/.blood/bin/gdtools")
BASELINE_GOLDEN = Path("compat/goldens/test_runner/baseline.json")
CONTRACT_GOLDEN = Path("compat/goldens/contract/baseline.json")
DEFAULT_TIMEOUT_SECONDS = 90
UPDATE_GOLDENS_ENV = "GDTOOLS_UPDATE_CACHE_GOLDENS"


def repository_root() -> Path:
    """Return the repository root of the installed oracle package."""
    return paths.installed_repo_root()


def load_vector_catalog(root: Path | None = None) -> dict[str, Any]:
    """Load the additive lint/format cache vector catalog."""
    base = root if root is not None else repository_root()
    return json.loads((base / VECTORS_PATH).read_text(encoding="utf-8"))


def load_golden(root: Path, vector_id: str) -> dict[str, Any]:
    """Load the pinned oracle golden capture for one scenario."""
    return json.loads(
        (root / GOLDENS_DIR / f"{vector_id}.json").read_text(encoding="utf-8")
    )


def _normalize_output(text: str, work: Path) -> str:
    """Replace the isolated working directory with a stable placeholder."""
    return text.replace(str(work), "<WORK>").replace(
        str(work.resolve()), "<WORK>"
    )


def _materialize(root: Path, scenario: dict[str, Any], work: Path) -> None:
    """Copy the fixture project into an isolated working directory."""
    catalog = load_vector_catalog(root)
    source = root / "compat" / "fixtures" / "lint_format_cache" / catalog["fixture_root"]
    shutil.copytree(source, work, dirs_exist_ok=True)


def _apply_action(
    root: Path, step: dict[str, Any], work: Path
) -> None:
    """Apply the state mutation declared by a vector step."""
    action = step.get("action")
    if action is None:
        return
    base = root / "compat" / "fixtures" / "lint_format_cache"
    if action == "copy":
        target = work / step["to"]
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(base / step["from"], target)
    elif action == "touch":
        target = work / step["path"]
        stat = target.stat()
        delta_ns = int(step["delta"]) * 1_000_000_000
        os.utime(target, ns=(stat.st_atime_ns, stat.st_mtime_ns + delta_ns))
    elif action == "write":
        target = work / step["path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(step["content"], encoding="utf-8")
    elif action == "corrupt":
        cache_dir = work / ".gd-tools" / "cache" / step["tool"]
        for entry in sorted(cache_dir.glob("*.json")):
            entry.write_text("{corrupt-cache-vector", encoding="utf-8")
    elif action == "readonly":
        cache_dir = work / ".gd-tools" / "cache" / step["tool"]
        for entry in cache_dir.iterdir():
            mode = 0o444 if entry.is_file() else 0o500
            entry.chmod(mode)
        cache_dir.chmod(0o500)
    else:
        raise AssertionError(f"unsupported vector action: {action!r}")


def _restore_permissions(work: Path) -> None:
    """Restore writable permissions so TemporaryDirectory cleanup succeeds."""
    cache_root = work / ".gd-tools" / "cache"
    if not cache_root.exists():
        return
    for directory in [cache_root, *[p for p in cache_root.rglob("*") if p.is_dir()]]:
        directory.chmod(0o700)
    for entry in [p for p in cache_root.rglob("*") if p.is_file()]:
        entry.chmod(0o600)


def _step_argv(step: dict[str, Any], *, native: bool) -> list[str]:
    """Return step argv, pinning the oracle to serial deterministic order.

    The upstream process pool emits completion-ordered lists when ``jobs > 1``;
    pinning oracle capture to ``-j 1`` yields a stable baseline while native
    steps still exercise ``-j 1`` and ``-j 4`` worker dispatch.
    """
    argv = list(step.get("argv", []))
    if native:
        return argv
    # Strip explicit job counts so every oracle capture is serial and
    # deterministic; native steps still exercise -j 1 and -j 4.
    pinned: list[str] = []
    index = 0
    while index < len(argv):
        token = argv[index]
        if token in ("-j", "--jobs"):
            index += 2
            continue
        pinned.append(token)
        index += 1
        if token in ("lint", "format"):
            pinned.extend(["-j", "1"])
    return pinned


def _normalize_clean_bytes(text: str, command: list[str]) -> str:
    """Normalize implementation-specific cache byte counts in clean output.

    The upstream cache store is a SQLite database while the native store uses
    versioned JSON entries, so ``freed_bytes`` legitimately differs between
    implementations even for identical inventory and removal behavior.
    """
    if "clean" not in command:
        return text
    text = re.sub(r'"freed_bytes": \d+', '"freed_bytes": "<bytes>"', text)
    return re.sub(r"\d+(?:\.\d+)? [KMG]?B freed", "<bytes> freed", text)


def _normalize_ordered_json(text: str, command: list[str]) -> str:
    """Sort completion-ordered JSON result lists for oracle/native parity.

    Upstream dispatches lint/format work through a process pool whose results
    arrive in completion order when ``jobs > 1``; native dispatch is
    deterministic and ordered. Sorting issue and path lists on both sides
    compares semantic results without depending on scheduler timing.
    """
    if not any(token in ("lint", "format") for token in command):
        return text
    stripped = text.strip()
    if not stripped.startswith("{"):
        return text
    try:
        payload = json.loads(stripped)
    except ValueError:
        return text
    containers = [payload]
    data = payload.get("data")
    if isinstance(data, dict):
        containers.append(data)
    for container in containers:
        for key in ("errors", "warnings"):
            items = container.get(key)
            if isinstance(items, list):
                container[key] = sorted(
                    items,
                    key=lambda item: (
                        str(item.get("file", "")),
                        int(item.get("line", 0)),
                        int(item.get("column", 0)),
                        str(item.get("rule", "")),
                        str(item.get("message", "")),
                    ),
                )
    if not isinstance(data, dict):
        return json.dumps(payload, sort_keys=True) + "\n"
    paths = data.get("files_needing_format_paths")
    if isinstance(paths, list):
        data["files_needing_format_paths"] = sorted(str(p) for p in paths)
    return json.dumps(payload, sort_keys=True) + "\n"


def _run_step(
    command: list[str], work: Path, root: Path
) -> dict[str, str | int]:
    """Run one CLI step and return its normalized capture."""
    run = subprocess.run(
        command,
        cwd=str(work),
        env=oracle_environment(root),
        capture_output=True,
        timeout=DEFAULT_TIMEOUT_SECONDS,
        check=False,
    )
    stdout = _normalize_output(
        run.stdout.decode("utf-8", errors="replace"), work
    )
    stdout = _normalize_ordered_json(stdout, command)
    return {
        "exit_code": run.returncode,
        "stdout": _normalize_clean_bytes(stdout, command),
        "stderr": _normalize_clean_bytes(
            _normalize_ordered_json(
                _normalize_output(
                    run.stderr.decode("utf-8", errors="replace"), work
                ),
                command,
            ),
            command,
        ),
    }


def _capture_scenario(
    root: Path, scenario: dict[str, Any], *, native: bool, work: Path
) -> dict[str, dict[str, Any]]:
    """Replay every step of one scenario against the oracle or native binary."""
    oracle_python = root / "compat" / ".venv" / "bin" / "python"
    command_prefix = (
        [str((root / NATIVE_BINARY).resolve())]
        if native
        else [str(oracle_python), "-m", "gd_tools"]
    )
    captures: dict[str, dict[str, Any]] = {}
    try:
        for step in scenario["steps"]:
            _apply_action(root, step, work)
            argv = _step_argv(step, native=native)
            if not argv:
                continue
            capture = _run_step([*command_prefix, *argv], work, root)
            captures[step["name"]] = capture
            if step.get("expect_cache_removed"):
                cache_root = work / ".gd-tools" / "cache"
                if cache_root.exists():
                    raise AssertionError(
                        f"{scenario['id']}/{step['name']}: "
                        ".gd-tools/cache still exists after clean"
                    )
            expected = step.get("expect")
            if expected is not None:
                for field, value in expected.items():
                    if capture[field] != value:
                        raise AssertionError(
                            f"{scenario['id']}/{step['name']}: "
                            f"{field} {capture[field]!r} != {value!r}"
                        )
    finally:
        _restore_permissions(work)
    return captures


def _cache_snapshot(work: Path, tool: str) -> list[tuple[str, int, int]]:
    """Return sorted (name, mtime_ns, size) snapshots of native cache entries."""
    cache_dir = work / ".gd-tools" / "cache" / tool
    if not cache_dir.exists():
        return []
    return sorted(
        (entry.name, entry.stat().st_mtime_ns, entry.stat().st_size)
        for entry in cache_dir.glob("*.json")
    )


def _cache_mtimes_by_path(work: Path, tool: str) -> dict[str, int]:
    """Map canonical file path to stored mtime_ns in native cache entries."""
    cache_dir = work / ".gd-tools" / "cache" / tool
    if not cache_dir.exists():
        return {}
    result: dict[str, int] = {}
    for entry in cache_dir.glob("*.json"):
        try:
            payload = json.loads(entry.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            continue
        path = payload.get("path")
        mtime = payload.get("mtime_ns")
        if isinstance(path, str) and isinstance(mtime, int):
            result[path] = mtime
    return result


def _assert_native_expectations(
    root: Path, scenario: dict[str, Any]
) -> None:
    """Assert native-only cache invariants for one scenario."""
    with tempfile.TemporaryDirectory(prefix="gdtools-cache-native-") as tmp:
        work = Path(tmp).resolve() / "work"
        _materialize(root, scenario, work)
        snapshots: dict[str, list[tuple[str, int, int]]] = {}
        mtimes: dict[str, dict[str, int]] = {}
        try:
            for step in scenario["steps"]:
                _apply_action(root, step, work)
                if step.get("argv"):
                    _run_step(
                        [str((root / NATIVE_BINARY).resolve()), *step["argv"]],
                        work,
                        root,
                    )
                for tool in ("lint", "format"):
                    snapshots[(step["name"], tool)] = _cache_snapshot(work, tool)
                    mtimes[(step["name"], tool)] = _cache_mtimes_by_path(
                        work, tool
                    )
            for expect in scenario.get("native_expect", []):
                name = expect["step"]
                if "entries" in expect:
                    for tool, count in expect["entries"].items():
                        actual = len(snapshots[(name, tool)])
                        if actual != count:
                            raise AssertionError(
                                f"{scenario['id']}/{name}: {tool} cache "
                                f"entries {actual} != {count}"
                            )
                if "snapshot" in expect:
                    tool = expect["tool"]
                    step_names = [s["name"] for s in scenario["steps"]]
                    previous = step_names[step_names.index(name) - 1]
                    before = snapshots[(previous, tool)]
                    after = snapshots[(name, tool)]
                    same = expect["snapshot"] == "same"
                    if (before == after) != same:
                        raise AssertionError(
                            f"{scenario['id']}/{name}: {tool} cache snapshot "
                            f"unchanged={before == after}, expected {same}"
                        )
                if "refreshed" in expect:
                    tool = expect["refreshed"]["tool"]
                    rel_path = expect["refreshed"]["path"]
                    step_names = [s["name"] for s in scenario["steps"]]
                    previous = step_names[step_names.index(name) - 1]
                    before = mtimes[(previous, tool)]
                    after = mtimes[(name, tool)]
                    target = (work / rel_path).resolve()
                    target_key = str(target)
                    current_mtime = target.stat().st_mtime_ns
                    if after.get(target_key) != current_mtime:
                        raise AssertionError(
                            f"{scenario['id']}/{name}: refreshed entry for "
                            f"{rel_path} has mtime_ns {after.get(target_key)} "
                            f"!= {current_mtime}"
                        )
                    for path, mtime in before.items():
                        if path != target_key and after.get(path) != mtime:
                            raise AssertionError(
                                f"{scenario['id']}/{name}: unrelated entry "
                                f"{path} was refreshed"
                            )
        finally:
            _restore_permissions(work)


class LintFormatCacheVectorsTest(unittest.TestCase):
    """Verify additive cache and worker scenarios against pinned oracle goldens."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.root = repository_root()
        cls.catalog = load_vector_catalog(cls.root)
        cls.baseline = json.loads(
            (cls.root / BASELINE_GOLDEN).read_text(encoding="utf-8")
        )
        cls.contract_baseline = json.loads(
            (cls.root / CONTRACT_GOLDEN).read_text(encoding="utf-8")
        )

    def test_baseline_corpus_is_unchanged(self) -> None:
        """The additive catalog must not alter the frozen baseline corpora."""
        self.assertEqual(
            len(self.baseline["cli_vectors"]),
            self.catalog["baseline_vector_count"],
        )
        self.assertEqual(self.catalog["baseline_vector_count"], 19)
        self.assertEqual(
            len(self.contract_baseline["cli_vectors"]),
            self.catalog["contract_vector_count"],
        )
        self.assertGreaterEqual(len(self.catalog["vectors"]), 15)

    def test_goldens_cover_every_scenario(self) -> None:
        """Every catalog scenario has a pinned oracle golden file."""
        names = {v["id"] for v in self.catalog["vectors"]}
        golden_names = {
            path.stem for path in (self.root / GOLDENS_DIR).glob("*.json")
        }
        self.assertEqual(names, golden_names)

    def test_scenarios_match_pinned_oracle_and_native_binary(self) -> None:
        """Oracle and native parity holds for cold, warm, invalidate, and clean."""
        native_binary = self.root / NATIVE_BINARY
        self.assertTrue(native_binary.is_file(), f"missing {native_binary}")

        for scenario in self.catalog["vectors"]:
            with self.subTest(scenario=scenario["id"]):
                with tempfile.TemporaryDirectory(
                    prefix="gdtools-cache-oracle-"
                ) as tmp_oracle, tempfile.TemporaryDirectory(
                    prefix="gdtools-cache-native-"
                ) as tmp_native:
                    oracle_work = Path(tmp_oracle).resolve() / "work"
                    native_work = Path(tmp_native).resolve() / "work"
                    _materialize(self.root, scenario, oracle_work)
                    _materialize(self.root, scenario, native_work)
                    oracle_captures = _capture_scenario(
                        self.root, scenario, native=False, work=oracle_work
                    )
                    native_captures = _capture_scenario(
                        self.root, scenario, native=True, work=native_work
                    )
                golden_path = self.root / GOLDENS_DIR / f"{scenario['id']}.json"
                if os.environ.get(UPDATE_GOLDENS_ENV) == "1":
                    golden_path.parent.mkdir(parents=True, exist_ok=True)
                    expected_paths = {
                        golden_path.parent / f"{v['id']}.json"
                        for v in self.catalog["vectors"]
                    }
                    for stale in golden_path.parent.glob("*.json"):
                        if stale not in expected_paths:
                            stale.unlink()
                    golden_path.write_text(
                        json.dumps(
                            {"scenario": scenario["id"], "steps": oracle_captures},
                            indent=2,
                            sort_keys=True,
                        )
                        + "\n",
                        encoding="utf-8",
                    )
                golden = load_golden(self.root, scenario["id"])
                self.assertEqual(
                    set(golden["steps"]), set(oracle_captures)
                )
                for name, step in golden["steps"].items():
                    for field in ("exit_code", "stdout", "stderr"):
                        self.assertEqual(
                            step[field],
                            oracle_captures[name][field],
                            f"oracle {scenario['id']}/{name}/{field}",
                        )
                        self.assertEqual(
                            step[field],
                            native_captures[name][field],
                            f"native {scenario['id']}/{name}/{field}",
                        )
                _assert_native_expectations(self.root, scenario)

    def test_total_fixture_bytes_exceed_parallel_worker_threshold(self) -> None:
        """The fixture corpus exercises the >= 32768 byte worker gate."""
        scripts = (
            self.root
            / "compat"
            / "fixtures"
            / "lint_format_cache"
            / "project"
            / "scripts"
        )
        files = sorted(scripts.glob("*.gd"))
        self.assertGreaterEqual(len(files), 4)
        total_bytes = sum(path.stat().st_size for path in files)
        self.assertGreaterEqual(total_bytes, 32768)


if __name__ == "__main__":
    unittest.main()
