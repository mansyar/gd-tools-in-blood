"""Additive coverage parity vectors for the pinned Python oracle.

Every vector in ``compat/fixtures/coverage/vectors.json`` is captured from the
pinned ``gd-tools`` snapshot and compared byte-for-byte against a committed
golden in ``compat/goldens/coverage_additive/``. Native Blood comparisons are
opt-in via ``GDTOOLS_NATIVE_COMPARE=1`` and additionally gated on a runtime
capability probe of ``blood/.blood/bin/gdtools``, so the baseline stays green
while capabilities are ported phase by phase.

Setting ``GDTOOLS_UPDATE_COVERAGE_GOLDENS=1`` refreshes additive goldens and
the pinned-coverage inventory from the pinned Python oracle.
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
import unittest.mock
from pathlib import Path
from typing import Any

from gd_tools.coverage.plan_generator import generate_plan, write_plan_json

from gdtools_oracle import paths

UPDATE_ENV = "GDTOOLS_UPDATE_COVERAGE_GOLDENS"
NATIVE_COMPARE_ENV = "GDTOOLS_NATIVE_COMPARE"

CONSOLE_COLUMNS = "10000"
_SAVED_AT_RE = re.compile(r'("saved_at"\s*:\s*")[^"]+(")')
_MTIME_NS_RE = re.compile(r'("mtime_ns"\s*:\s*)\d+')
_IGNORED_REL_PATHS = frozenset(
    {".gd-tools/coverage/plan.meta.json"}
)
_IGNORED_DIRS = frozenset({".cache", "__pycache__", ".pytest_cache"})

_CAPABILITIES: dict[str, dict[str, bool]] = {}


def repository_root() -> Path:
    """Return the repository checkout root."""
    return paths.installed_repo_root()


def load_catalog(root: Path) -> dict[str, Any]:
    """Load the additive vector catalog."""
    catalog_path = root / "compat" / "fixtures" / "coverage" / "vectors.json"
    return json.loads(catalog_path.read_text(encoding="utf-8"))


def load_inventory(root: Path) -> dict[str, Any]:
    """Load the pinned coverage inventory."""
    path = root / "compat" / "fixtures" / "coverage" / "inventory.json"
    return json.loads(path.read_text(encoding="utf-8"))


def golden_path(root: Path, catalog: dict[str, Any], vector_id: str) -> Path:
    """Return the committed golden path for a vector."""
    return root / catalog["goldens_root"] / f"{vector_id}.json"


def normalize_text(text: str, work: Path) -> str:
    """Normalize volatile work paths and advisory timestamps."""
    normalized = text.replace(str(work), "<WORK>")
    normalized = normalized.replace(str(work.resolve()), "<WORK>")
    normalized = _SAVED_AT_RE.sub(r"\1<TIMESTAMP>\2", normalized)
    return _MTIME_NS_RE.sub(r"\1<MTIME_NS>", normalized)


def file_sha256(text: str) -> str:
    """Return the SHA-256 of a normalized UTF-8 file text."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def oracle_environment(
    root: Path, work: Path, extra: dict[str, str] | None = None
) -> dict[str, str]:
    """Build a deterministic environment for oracle and native replay."""
    env = {
        "CI": "true",
        "COLUMNS": CONSOLE_COLUMNS,
        "GD_TOOLS_NO_UPDATE_CHECK": "1",
        "GODOT4_BIN": "",
        "GODOT_BIN": "",
        "GODOT_PATH": "",
        "HOME": str(work),
        "NO_COLOR": "1",
        "PATH": f"{root / 'compat' / '.venv' / 'bin'}:/usr/bin:/bin",
        "PYTHONDONTWRITEBYTECODE": "1",
        "TERM": "dumb",
    }
    if extra:
        env.update(extra)
    return env


_CANONICAL_WALK_BOOTSTRAP = (
    "import os, runpy, sys\n"
    "_walk = os.walk\n"
    "def _canonical_walk(top, *args, **kwargs):\n"
    "    for root, dirs, files in _walk(top, *args, **kwargs):\n"
    "        dirs.sort()\n"
    "        files.sort(reverse=True)\n"
    "        yield root, dirs, files\n"
    "os.walk = _canonical_walk\n"
    "sys.argv[0] = 'python -m gd_tools'\n"
    "runpy.run_module('gd_tools', run_name='__main__', alter_sys=False)\n"
)


@contextlib.contextmanager
def _canonical_walk():
    """Make upstream os.walk discovery order independent of the filesystem.

    The pinned coverage goldens recorded the author's raw readdir order:
    reverse-sorted file names and sorted directory names. That order depends
    on filesystem hash seeds and creation history, so a CI checkout can
    return a different order from the same fixture. Canonicalizing discovery
    order for oracle captures keeps the byte-exact golden assertions while
    making them reproducible on every host; the native Blood planner uses
    the same explicit name ordering.
    """
    real_walk = os.walk

    def canonical(top, *args, **kwargs):
        for root, dirs, files in real_walk(top, *args, **kwargs):
            dirs.sort()
            files.sort(reverse=True)
            yield root, dirs, files

    with unittest.mock.patch("os.walk", canonical):
        yield


def materialize_vector(
    root: Path,
    catalog: dict[str, Any],
    vector: dict[str, Any],
    work: Path,
) -> None:
    """Copy a vector fixture into an isolated work directory."""
    fixture = root / catalog["fixtures_root"] / vector["fixture"]
    shutil.copytree(fixture, work, dirs_exist_ok=True)
    for rel_path, content in vector.get("files", {}).items():
        target = work / rel_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    for rel_path in vector.get("chmod", []):
        (work / rel_path).chmod(0o755)


def collect_files(work: Path) -> dict[str, str]:
    """Return normalized text contents of all files under ``work``."""
    collected: dict[str, str] = {}
    for path in sorted(work.rglob("*")):
        if not path.is_file():
            continue
        rel_path = path.relative_to(work).as_posix()
        if rel_path in _IGNORED_REL_PATHS:
            continue
        if any(part in _IGNORED_DIRS for part in path.relative_to(work).parts):
            continue
        if path.suffix == ".pyc":
            continue
        text = path.read_bytes().decode("utf-8", errors="replace")
        collected[rel_path] = normalize_text(text, work)
    return collected


def _build_capture(
    vector: dict[str, Any],
    exit_code: int,
    stdout: str,
    stderr: str,
    files: dict[str, str],
    work: Path,
    error: str | None = None,
) -> dict[str, Any]:
    """Assemble a normalized, hashed capture payload."""
    return {
        "exit_code": exit_code,
        "error": normalize_text(error, work) if error else None,
        "file_sha256": {k: file_sha256(v) for k, v in files.items()},
        "files": files,
        "stderr": normalize_text(stderr, work),
        "stdout": normalize_text(stdout, work),
    }


def capture_planner_vector(
    root: Path, vector: dict[str, Any], temp_base: Path
) -> dict[str, Any]:
    """Capture a planner API vector against the pinned Python oracle."""
    work = temp_base / "work"
    work.mkdir(parents=True, exist_ok=True)
    materialize_vector(root, CATALOG, vector, work)
    cwd = work / vector.get("cwd", ".")
    env = oracle_environment(root, work, vector.get("env"))
    plan_kwargs = dict(vector["planner"])
    stdout_buf = io.StringIO()
    stderr_buf = io.StringIO()
    error: str | None = None
    exit_code = 0
    saved_env = {key: os.environ.get(key) for key in env}
    os.environ.update(env)
    try:
        with contextlib.redirect_stdout(stdout_buf), contextlib.redirect_stderr(
            stderr_buf
        ), _canonical_walk():
            try:
                plan = generate_plan(
                    str(cwd),
                    exclude_dirs=plan_kwargs.get("exclude_dirs"),
                    test_dirs=plan_kwargs.get("test_dirs"),
                    jobs=plan_kwargs.get("jobs"),
                )
                plan_path = cwd / ".gd-tools" / "coverage" / "plan.json"
                plan_path.parent.mkdir(parents=True, exist_ok=True)
                write_plan_json(plan, str(plan_path))
            except Exception as exc:  # noqa: BLE001 - pinned error contract
                error = f"{type(exc).__name__}: {exc}"
                exit_code = 1
    finally:
        for key, value in saved_env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
    stderr_text = (
        stderr_buf.getvalue() + (error + "\n" if error else "")
    )
    return _build_capture(
        vector,
        exit_code,
        stdout_buf.getvalue(),
        stderr_text,
        collect_files(work),
        work,
        error=error,
    )


def capture_cli_vector(
    root: Path,
    vector: dict[str, Any],
    temp_base: Path,
    *,
    native: bool = False,
) -> dict[str, Any]:
    """Capture a CLI vector against the oracle or the native binary."""
    work = temp_base / ("native" if native else "work")
    work.mkdir(parents=True, exist_ok=True)
    materialize_vector(root, CATALOG, vector, work)
    cwd = work / vector.get("cwd", ".")
    env = oracle_environment(root, work, vector.get("env"))
    if native:
        argv = [str(root / CATALOG["native_binary"])]
    else:
        argv = [
            str(root / "compat" / ".venv" / "bin" / "python"),
            "-c",
            _CANONICAL_WALK_BOOTSTRAP,
        ]
    for setup in vector.get("setup_argv", []):
        subprocess.run(
            [*argv, *setup],
            cwd=cwd,
            env=env,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=60,
            check=False,
        )
    result = subprocess.run(
        [*argv, *vector["argv"]],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    return _build_capture(
        vector,
        result.returncode,
        result.stdout,
        result.stderr,
        collect_files(work),
        work,
    )


def capture_vector(
    root: Path,
    catalog: dict[str, Any],
    vector: dict[str, Any],
    temp_base: Path,
    *,
    native: bool = False,
) -> dict[str, Any]:
    """Capture one vector from the pinned oracle or native binary."""
    if vector["mode"] == "planner":
        if native:
            raise ValueError("planner API vectors have no native CLI replay")
        return capture_planner_vector(root, vector, temp_base)
    return capture_cli_vector(root, vector, temp_base, native=native)


def golden_document(
    root: Path, catalog: dict[str, Any], vector: dict[str, Any]
) -> dict[str, Any]:
    """Build the committed golden document for a vector."""
    with tempfile.TemporaryDirectory(prefix="gdtools-cov-golden-") as tmp:
        capture = capture_vector(
            root, catalog, vector, Path(tmp), native=False
        )
    return {
        "schema_version": 1,
        "vector_id": vector["id"],
        "phase": vector["phase"],
        "group": vector["group"],
        "description": vector["description"],
        "mode": vector["mode"],
        "fixture": vector["fixture"],
        "argv": vector.get("argv", []),
        "capture": capture,
    }


def assert_expectations(
    capture: dict[str, Any], expect: dict[str, Any]
) -> None:
    """Verify that a capture actually exercised the pinned contract."""
    if "exit_code" in expect:
        assert capture["exit_code"] == expect["exit_code"], (
            f"expected exit {expect['exit_code']}, got {capture['exit_code']}: "
            f"{capture['stderr']}"
        )
    if "stdout_contains" in expect:
        assert expect["stdout_contains"].lower() in capture["stdout"].lower()
    if "stderr_contains" in expect:
        assert expect["stderr_contains"].lower() in capture["stderr"].lower()
    if "files_contain" in expect:
        assert expect["files_contain"] in capture["files"]
    if "error" in expect:
        assert expect["error"] in (capture.get("error") or "")
    plan_text = capture["files"].get(".gd-tools/coverage/plan.json")
    if "plan_files" in expect or "version" in expect:
        assert plan_text is not None, "plan.json is missing from capture"
        plan = json.loads(plan_text)
        if "plan_files" in expect:
            assert len(plan["files"]) == expect["plan_files"]
        if "version" in expect:
            assert plan["version"] == expect["version"]


def assert_capture_equal(
    actual: dict[str, Any], expected: dict[str, Any]
) -> None:
    """Assert normalized stdout, stderr, status and file bytes match."""
    for key in ("exit_code", "stdout", "stderr", "files", "file_sha256"):
        assert actual[key] == expected[key], (
            f"capture mismatch on {key}: actual={actual[key]!r} "
            f"expected={expected[key]!r}"
        )


def probe_capabilities(root: Path, catalog: dict[str, Any]) -> dict[str, bool]:
    """Probe which coverage subcommands the native binary exposes."""
    binary = root / catalog["native_binary"]
    if not binary.is_file():
        return {key: False for key in catalog["capability_probes"]}
    probes = catalog["capability_probes"]
    result: dict[str, bool] = {}
    for capability, argv in probes.items():
        if argv is None:
            result[capability] = False
            continue
        try:
            completed = subprocess.run(
                [str(binary), *argv],
                env=oracle_environment(root, binary.parent),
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


def write_fixture_plan(root: Path, catalog: dict[str, Any]) -> None:
    """Refresh the pinned plan.json in the shared basic fixture."""
    with tempfile.TemporaryDirectory(prefix="gdtools-cov-plan-") as tmp:
        work = Path(tmp) / "work"
        work.mkdir()
        shutil.copytree(
            root / catalog["fixtures_root"] / "basic", work, dirs_exist_ok=True
        )
        plan = generate_plan(
            str(work),
            exclude_dirs=["vendor"],
            test_dirs=["tests"],
            jobs=1,
        )
        target = root / catalog["fixture_plan_target"]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            json.dumps(
                {
                    "version": plan.version,
                    "generated_by": plan.generated_by,
                    "files": [
                        {
                            "file_id": fp.file_id,
                            "path": fp.path,
                            "source_hash": fp.source_hash,
                            "excluded_lines": fp.excluded_lines,
                            "lines": [
                                {
                                    "line": lp.line,
                                    "id": lp.id,
                                    "type": lp.type,
                                    "branch_type": lp.branch_type,
                                    "operand_span": (
                                        list(lp.operand_span)
                                        if lp.operand_span
                                        else None
                                    ),
                                }
                                for lp in fp.lines
                            ],
                        }
                        for fp in plan.files
                    ],
                },
                separators=(",", ":"),
            ),
            encoding="utf-8",
        )


def refresh_pinned_inventory(
    root: Path, catalog: dict[str, Any], inventory: dict[str, Any]
) -> None:
    """Refresh SHA-256 and plan metadata for the 13 pinned goldens."""
    pinned = root / catalog["pinned_goldens_root"]
    files = sorted(
        (p for p in pinned.rglob("*") if p.is_file()),
        key=lambda p: p.relative_to(root).as_posix(),
    )
    entries: list[dict[str, Any]] = []
    plans: list[dict[str, Any]] = []
    for path in files:
        data = path.read_bytes()
        rel = path.relative_to(root).as_posix()
        entries.append(
            {
                "path": rel,
                "sha256": hashlib.sha256(data).hexdigest(),
                "size": len(data),
            }
        )
        if path.parent.name == "plans" and path.suffix == ".json":
            plan = json.loads(data)
            plans.append(
                {
                    "fixture_name": path.stem,
                    "generated_by": plan["generated_by"],
                    "file_count": len(plan["files"]),
                    "plan_sha256": hashlib.sha256(data).hexdigest(),
                    "plan_size": len(data),
                    "plan_version": plan["version"],
                    "point_count": sum(
                        len(item["lines"]) for item in plan["files"]
                    ),
                }
            )
    inventory["pinned_goldens"]["files"] = entries
    inventory["pinned_goldens"]["plans"] = plans
    inventory_path = (
        root / "compat" / "fixtures" / "coverage" / "inventory.json"
    )
    inventory_path.write_text(
        json.dumps(inventory, indent=2) + "\n", encoding="utf-8"
    )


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
    write_fixture_plan(ROOT, CATALOG)
    refresh_pinned_inventory(ROOT, CATALOG, load_inventory(ROOT))


class TestCoverageAdditiveVectors(unittest.TestCase):
    """Pinned oracle goldens and opt-in native parity checks."""

    def test_catalog_integrity(self) -> None:
        """Catalog pinned golden counts and vector IDs are unique."""
        self.assertEqual(CATALOG["pinned_goldens_count"], 13)
        self.assertEqual(len(VECTORS), len(VECTOR_BY_ID))
        for vector in VECTORS:
            self.assertIn(
                vector["native_capability"], CATALOG["capability_probes"]
            )
            self.assertIn(vector["mode"], ("cli", "planner"))

    def test_pinned_coverage_goldens_match_inventory(self) -> None:
        """The 13 pinned coverage goldens remain byte-stable."""
        inventory = load_inventory(ROOT)
        pinned = inventory["pinned_goldens"]
        self.assertEqual(pinned["expected_count"], 13)
        files = sorted(
            (p for p in (ROOT / pinned["directory"]).rglob("*") if p.is_file()),
            key=lambda p: p.relative_to(ROOT).as_posix(),
        )
        self.assertEqual(len(files), 13)
        self.assertEqual(len(pinned["files"]), 13)
        for entry, path in zip(pinned["files"], files):
            data = path.read_bytes()
            self.assertEqual(entry["path"], path.relative_to(ROOT).as_posix())
            self.assertEqual(entry["sha256"], hashlib.sha256(data).hexdigest())
            self.assertEqual(entry["size"], len(data))
        self.assertEqual(len(pinned["plans"]), 12)
        for plan_entry in pinned["plans"]:
            path = (
                ROOT
                / pinned["directory"]
                / "plans"
                / f"{plan_entry['fixture_name']}.json"
            )
            data = path.read_bytes()
            self.assertEqual(
                plan_entry["plan_sha256"], hashlib.sha256(data).hexdigest()
            )
            self.assertEqual(plan_entry["plan_version"], 10)

    def test_every_vector_has_a_pinned_golden(self) -> None:
        """All catalog vectors have committed oracle goldens."""
        for vector in VECTORS:
            path = golden_path(ROOT, CATALOG, vector["id"])
            self.assertTrue(path.is_file(), f"missing golden: {path}")
            doc = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(doc["vector_id"], vector["id"])
            self.assertEqual(doc["phase"], vector["phase"])
            self.assertEqual(doc["group"], vector["group"])
            self.assertEqual(doc["capture"]["file_sha256"], {
                key: file_sha256(value)
                for key, value in doc["capture"]["files"].items()
            })
        actual_ids = {
            p.stem
            for p in (ROOT / CATALOG["goldens_root"]).glob("*.json")
        }
        self.assertEqual(actual_ids, set(VECTOR_BY_ID))


def make_vector_test(vector: dict[str, Any]):
    """Build a per-vector unittest method."""

    def test_vector(self: TestCoverageAdditiveVectors) -> None:
        golden_file = golden_path(ROOT, CATALOG, vector["id"])
        with tempfile.TemporaryDirectory(
            prefix="gdtools-coverage-vector-"
        ) as tmp:
            capture = capture_vector(
                ROOT, CATALOG, vector, Path(tmp), native=False
            )
        if os.environ.get(UPDATE_ENV) == "1":
            document = {
                "schema_version": 1,
                "vector_id": vector["id"],
                "phase": vector["phase"],
                "group": vector["group"],
                "description": vector["description"],
                "mode": vector["mode"],
                "fixture": vector["fixture"],
                "argv": vector.get("argv", []),
                "capture": capture,
            }
            golden_file.parent.mkdir(parents=True, exist_ok=True)
            golden_file.write_text(
                json.dumps(document, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )
        assert_expectations(capture, vector.get("expect", {}))
        if os.environ.get(UPDATE_ENV) == "1":
            return
        golden = json.loads(golden_file.read_text(encoding="utf-8"))
        assert_capture_equal(capture, golden["capture"])
        if os.environ.get(NATIVE_COMPARE_ENV) != "1":
            return
        capability = vector["native_capability"]
        if not capabilities(ROOT, CATALOG).get(capability, False):
            self.skipTest(
                f"native capability '{capability}' is not implemented yet"
            )
        if vector["mode"] == "planner":
            self.skipTest(
                "planner API vectors are verified by Blood unit tests"
            )
        with tempfile.TemporaryDirectory(
            prefix="gdtools-coverage-native-"
        ) as tmp:
            native_capture = capture_vector(
                ROOT, CATALOG, vector, Path(tmp), native=True
            )
        assert_capture_equal(native_capture, golden["capture"])

    test_vector.__name__ = f"test_vector_{vector['id']}"
    return test_vector


for _vector in VECTORS:
    setattr(
        TestCoverageAdditiveVectors,
        f"test_vector_{_vector['id']}",
        make_vector_test(_vector),
    )


if __name__ == "__main__":
    unittest.main()
