"""Deterministic native test-runner baselines from the pinned snapshot.

Every vector is captured offline from the read-only ``gd-tools/`` snapshot.
Godot invocations use a stdlib-only fake Godot executable configured by a
sibling ``fake_godot.json`` file, so discovery, preflight, runner, JUnit,
addon deployment, and error contracts are all deterministic.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Any

from click.testing import CliRunner

from gdtools_oracle import paths
from gdtools_oracle.contract_baselines import (
    CONSOLE_COLUMNS,
    materialize_fixture,
)
from gdtools_oracle.normalization import normalize_text

TEST_RUNNER_SCHEMA_VERSION = 1
TEST_RUNNER_BASELINE_FILE = "baseline.json"
TEST_RUNNER_JUNIT_DIR = "junit"
_RUN_ID_RE = re.compile(r"(?<=\.gd-tools/artifacts/)[0-9a-f]{32}")
_FAKE_VERSION_OUTPUT = "4.8.stable.official.6b1d9928d"


def _serialize_json(data: Any) -> bytes:
    """Serialize deterministic pretty JSON with a trailing newline."""
    return (
        json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False)
        + "\n"
    ).encode("utf-8")


def _sha256_bytes(data: bytes) -> str:
    """Return the SHA-256 hex digest of bytes."""
    return hashlib.sha256(data).hexdigest()


def normalize_runner_output(data: bytes, temp_base: Path) -> str:
    """Normalize temp paths and generated run identifiers in output."""
    text = normalize_text(
        data.decode("utf-8", errors="surrogateescape"),
        temp_dirs=(temp_base,),
    )
    return _RUN_ID_RE.sub("<RUN_ID>", text)


def _fake_godot_script() -> str:
    """Return the stdlib-only fake Godot executable source."""
    template = """#!/usr/bin/env python3
import json
import os
import sys
import time
from pathlib import Path

here = Path(__file__).resolve().parent
config = json.loads((here / "fake_godot.json").read_text(encoding="utf-8"))
args = sys.argv[1:]
setting_version = config.get("version", {})
if args == ["--version"]:
    output = setting_version.get("stdout", __VERSION__)
    stderr = setting_version.get("stderr", "")
    if stderr:
        sys.stderr.write(stderr)
    code = int(setting_version.get("exit_code", 0))
    if code == 0 and output:
        sys.stdout.write(output + "\\n")
    sys.exit(code)
if "--import" in args:
    delay = config.get("import_sleep", 0)
    if delay:
        time.sleep(float(delay))
    output = config.get("import_stdout", "")
    stderr = config.get("import_stderr", "")
    if output:
        sys.stdout.write(output)
    if stderr:
        sys.stderr.write(stderr)
    sys.exit(int(config.get("import_exit", 0)))
script = ""
if "--script" in args:
    index = args.index("--script")
    if index + 1 < len(args):
        script = args[index + 1]
if script.endswith("gd_tools_test_preflight.gd"):
    manifest_path = Path(os.environ["GD_TOOLS_NATIVE_PREFLIGHT_MANIFEST"])
    result_path = Path(os.environ["GD_TOOLS_NATIVE_PREFLIGHT_RESULT"])
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    preflight = config.get("preflight", {})
    if preflight.get("status") == "error":
        payload = {
            "protocol_version": 4,
            "status": "error",
            "suites": [],
            "error": preflight.get("error", "integration preflight failed"),
        }
        result_path.write_text(json.dumps(payload), encoding="utf-8")
        sys.exit(2)
    payload = {
        "protocol_version": 4,
        "status": "ok",
        "suites": manifest.get("suites", []),
    }
    result_path.write_text(json.dumps(payload), encoding="utf-8")
    sys.exit(0)
if script.endswith("gd_tools_test_runner.gd"):
    manifest_path = Path(os.environ["GD_TOOLS_NATIVE_MANIFEST"])
    result_path = Path(os.environ["GD_TOOLS_NATIVE_RESULT"])
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    runner = config.get("runner", {})
    overrides = runner.get("tests", {})
    results = []
    for suite in manifest.get("suites", []):
        for test in suite.get("tests", []):
            spec = overrides.get(test["name"], {})
            results.append({
                "suite": suite["name"],
                "name": test["name"],
                "status": spec.get("status", "passed"),
                "duration_seconds": spec.get("duration_seconds", 0.01),
                "attempts": spec.get("attempts", 1),
                "message": spec.get("message", ""),
                "first_failure_message": spec.get(
                    "first_failure_message", ""
                ),
                "diagnostics": spec.get("diagnostics", {}),
            })
    status = runner.get("status", "passed")
    run_id = os.environ.get("GD_TOOLS_NATIVE_RUN_ID", "fake-run")
    payload = {
        "protocol_version": 4,
        "run_id": run_id,
        "status": status,
        "tests": results,
    }
    result_path.write_text(json.dumps(payload), encoding="utf-8")
    if runner.get("stdout"):
        sys.stdout.write(runner["stdout"])
    if runner.get("stderr"):
        sys.stderr.write(runner["stderr"])
    sys.exit({
        "passed": 0,
        "failed": 1,
        "error": 2,
        "cancelled": 1,
    }[status])
sys.stderr.write("fake godot: unsupported invocation: " + " ".join(args) + "\\n")
sys.exit(2)
"""
    return template.replace("__VERSION__", repr(_FAKE_VERSION_OUTPUT))


_PROJECT_GODOT = (
    "[application]\n"
    'config/name="Compat Native Test Fixture"\n'
    "config/features=PackedStringArray(\"4.8\")\n"
)


def _suite_source(
    class_name: str,
    tests: list[str],
    *,
    tags: list[str] | None = None,
    extra: str = "",
) -> str:
    """Build a minimal deterministic GdToolsTest suite source."""
    lines = ["extends GdToolsTest", f"class_name {class_name}"]
    if tags is not None:
        lines.append(f"const TAGS = {json.dumps(tags)}")
    if extra:
        lines.append(extra)
    for name in tests:
        lines.extend(["", f"func {name}() -> void:", "\tassert_true(true)"])
    return "\n".join(lines) + "\n"


def _project_fixture(
    *,
    toml: str | None = None,
    fake: dict[str, Any] | None = None,
    files: dict[str, str] | None = None,
    dirs: list[str] | None = None,
) -> dict[str, Any]:
    """Build a project fixture with a fake Godot binary."""
    if toml is None:
        toml = (
            "[godot]\n"
            'binary = "./fake_godot.py"\n'
            "\n[test]\n"
            'test_dirs = ["test"]\n'
        )
    fixture_files: dict[str, str] = {
        "project/project.godot": _PROJECT_GODOT,
        "project/gd-tools.toml": toml,
        "project/fake_godot.py": _fake_godot_script(),
        "project/fake_godot.json": json.dumps(
            fake or {}, indent=2, sort_keys=True
        )
        + "\n",
    }
    fixture_files.update(files or {})
    return {
        "files": fixture_files,
        "executables": ["project/fake_godot.py"],
        "dirs": dirs or [],
    }


def _cli_vector_specs() -> tuple[dict[str, Any], ...]:
    """Return declared CLI vectors in stable order."""
    pass_suite = _suite_source(
        "PassSuite", ["test_one", "test_two"], tags=["unit"]
    )
    pass_fixture = _project_fixture(
        files={"project/test/pass_suite.gd": pass_suite}
    )
    fail_suite = _suite_source("FailSuite", ["test_pass", "test_fail"])
    fail_fake = {
        "runner": {
            "status": "failed",
            "tests": {
                "test_fail": {
                    "status": "failed",
                    "duration_seconds": 0.02,
                    "message": "expected 2, got 1",
                    "diagnostics": {
                        "expected": "2",
                        "actual": "1",
                    },
                }
            },
        }
    }
    fail_fixture = _project_fixture(
        fake=fail_fake,
        files={"project/test/fail_suite.gd": fail_suite},
    )
    skip_suite = _suite_source(
        "SkipFlakySuite", ["test_skipped", "test_flaky"]
    )
    skip_fake = {
        "runner": {
            "status": "passed",
            "tests": {
                "test_skipped": {
                    "status": "skipped",
                    "message": "no network in sandbox",
                },
                "test_flaky": {
                    "status": "passed",
                    "attempts": 2,
                    "first_failure_message": "first attempt fails",
                },
            },
        }
    }
    skip_fixture = _project_fixture(
        fake=skip_fake,
        files={"project/test/skip_suite.gd": skip_suite},
    )
    pass_exact = {"stdout": "exact", "stderr": "exact"}
    artifact_divergence = (
        "the artifact index is never published: `artifact_index_path` stays "
        "null, no `Run artifacts:` line is printed, and the JUnit report "
        "omits the `artifact_index` property (RM-9)"
    )
    return (
        {
            "id": "cli_test_json_pass_junit",
            "category": "runner",
            "description": (
                "Passing native run emits a JSON envelope and JUnit XML."
            ),
            "fixture": pass_fixture,
            "cwd": "project",
            "argv": [
                "--json",
                "test",
                "--junit-xml",
                "results.xml",
            ],
            "compare": pass_exact,
            "expected_files": ["project/results.xml"],
            "divergence": artifact_divergence,
        },
        {
            "id": "cli_test_json_fail",
            "category": "runner",
            "description": (
                "Failing native run reports a compact failure shape."
            ),
            "fixture": fail_fixture,
            "cwd": "project",
            "argv": ["--json", "test"],
            "compare": pass_exact,
            "divergence": artifact_divergence,
        },
        {
            "id": "cli_test_json_skip_flaky_junit",
            "category": "runner",
            "description": (
                "Skipped and flaky tests map to JSON and JUnit properties."
            ),
            "fixture": skip_fixture,
            "cwd": "project",
            "argv": [
                "--json",
                "test",
                "--junit-xml",
                "results.xml",
            ],
            "compare": pass_exact,
            "expected_files": ["project/results.xml"],
            "divergence": artifact_divergence,
        },
        {
            "id": "cli_test_no_exit_code_failure",
            "category": "runner",
            "description": (
                "--no-exit-code keeps exit 0 while reporting failed tests."
            ),
            "fixture": fail_fixture,
            "cwd": "project",
            "argv": ["--json", "test", "--no-exit-code"],
            "compare": pass_exact,
            "divergence": artifact_divergence,
        },
        {
            "id": "cli_test_suite_filter",
            "category": "discovery",
            "description": "Exact --suite filter selects one suite.",
            "fixture": pass_fixture,
            "cwd": "project",
            "argv": ["--json", "test", "--suite", "PassSuite"],
            "compare": pass_exact,
            "divergence": artifact_divergence,
        },
        {
            "id": "cli_test_tag_filter_no_match",
            "category": "discovery",
            "description": "Unmatched --tag filter reports no suites.",
            "fixture": pass_fixture,
            "cwd": "project",
            "argv": ["--json", "test", "--tag", "slow"],
            "compare": pass_exact,
        },
        {
            "id": "cli_test_error_no_suites",
            "category": "discovery",
            "description": "Empty test directory reports no suites.",
            "fixture": _project_fixture(dirs=["project/test"]),
            "cwd": "project",
            "argv": ["--json", "test"],
            "compare": pass_exact,
        },
        {
            "id": "cli_test_error_gut_runtime_flag",
            "category": "gut_migration",
            "description": "--runtime gut is rejected with migration text.",
            "fixture": _project_fixture(),
            "cwd": "project",
            "argv": ["--json", "test", "--runtime", "gut"],
            "compare": pass_exact,
        },
        {
            "id": "cli_test_error_gut_runtime_config",
            "category": "gut_migration",
            "description": "test.runtime = gut is rejected from config.",
            "fixture": _project_fixture(
                toml=(
                    "[godot]\n"
                    'binary = "./fake_godot.py"\n'
                    "\n[test]\n"
                    'test_dirs = ["test"]\n'
                    'runtime = "gut"\n'
                )
            ),
            "cwd": "project",
            "argv": ["--json", "test"],
            "compare": pass_exact,
        },
        {
            "id": "cli_test_error_unsupported_godot",
            "category": "godot_version",
            "description": "Godot versions below 4.5 are rejected.",
            "fixture": _project_fixture(
                fake={"version": {"stdout": "4.4.9.stable"}},
                dirs=["project/test"],
            ),
            "cwd": "project",
            "argv": ["--json", "test"],
            "compare": pass_exact,
        },
        {
            "id": "cli_test_error_godot_exit",
            "category": "godot_version",
            "description": "A failing --version probe is reported.",
            "fixture": _project_fixture(
                fake={
                    "version": {
                        "exit_code": 7,
                        "stderr": "cannot start engine",
                    }
                },
                dirs=["project/test"],
            ),
            "cwd": "project",
            "argv": ["--json", "test"],
            "compare": pass_exact,
        },
        {
            "id": "cli_test_error_import_failure",
            "category": "import",
            "description": "A timed-out Godot import aborts the run.",
            "fixture": _project_fixture(
                fake={"import_sleep": 2},
                files={
                    "project/test/pass_suite.gd": _suite_source(
                        "PassSuite", ["test_one"]
                    )
                },
            ),
            "cwd": "project",
            "argv": ["--json", "test", "--timeout", "1"],
            "compare": pass_exact,
        },
        {
            "id": "cli_test_error_preflight",
            "category": "preflight",
            "description": "Preflight error aborts before runner dispatch.",
            "fixture": _project_fixture(
                fake={
                    "preflight": {
                        "status": "error",
                        "error": "integration scene missing",
                    }
                },
                files={
                    "project/test/pass_suite.gd": _suite_source(
                        "PassSuite", ["test_one"]
                    )
                },
            ),
            "cwd": "project",
            "argv": ["--json", "test"],
            "compare": pass_exact,
        },
        {
            "id": "cli_test_error_suite_status",
            "category": "runner",
            "description": (
                "A suite-level engine error exits 2 with a zeroed payload."
            ),
            "fixture": _project_fixture(
                fake={
                    "runner": {
                        "status": "error",
                        "tests": {
                            "test_one": {
                                "status": "error",
                                "message": "runner exploded",
                            }
                        },
                    }
                },
                files={
                    "project/test/error_suite.gd": _suite_source(
                        "ErrorSuite", ["test_one"]
                    )
                },
            ),
            "cwd": "project",
            "argv": ["--json", "test"],
            "compare": pass_exact,
            "divergence": artifact_divergence,
        },
        {
            "id": "cli_test_flag_base_unknown",
            "category": "flag_validation",
            "description": "--base is deferred and rejected as an unknown option.",
            "fixture": _project_fixture(),
            "cwd": "project",
            "argv": ["--json", "test", "--base", "main"],
            "compare": pass_exact,
            "native_expected": _native_unknown_option("--base"),
        },
        {
            "id": "cli_test_flag_watch_unknown",
            "category": "flag_validation",
            "description": "--watch is deferred and rejected as an unknown option.",
            "fixture": _project_fixture(),
            "cwd": "project",
            "argv": ["--json", "test", "--watch", "--changed"],
            "compare": pass_exact,
            "native_expected": _native_unknown_option("--watch"),
        },
        {
            "id": "cli_test_flag_shard_unknown",
            "category": "flag_validation",
            "description": "--shard is deferred and rejected as an unknown option.",
            "fixture": _project_fixture(),
            "cwd": "project",
            "argv": ["--json", "test", "--shard", "0/2"],
            "compare": pass_exact,
            "native_expected": _native_unknown_option("--shard"),
        },
        {
            "id": "cli_test_flag_parallel_unknown",
            "category": "flag_validation",
            "description": (
                "--parallel is deferred and rejected as an unknown option."
            ),
            "fixture": _project_fixture(),
            "cwd": "project",
            "argv": ["--json", "test", "--parallel", "33"],
            "compare": pass_exact,
            "native_expected": _native_unknown_option("--parallel"),
        },
        {
            "id": "cli_test_flag_compact_unknown",
            "category": "flag_validation",
            "description": (
                "--compact is deferred and rejected as an unknown option."
            ),
            "fixture": _project_fixture(),
            "cwd": "project",
            "argv": ["--json", "test", "--compact"],
            "compare": pass_exact,
            "native_expected": _native_unknown_option("--compact"),
        },
        {
            "id": "cli_test_deploys_native_addon",
            "category": "addon_files",
            "description": (
                "test syncs the native addon and writes the default JUnit "
                "report."
            ),
            "fixture": pass_fixture,
            "cwd": "project",
            "argv": ["--json", "test"],
            "compare": pass_exact,
            "expected_files": ["project/.gd-tools/results.xml"],
            "divergence": artifact_divergence,
            "verify_addon": True,
        },
    )


def _invoke_snapshot_cli(
    argv: list[str],
    cwd: Path,
    temp_base: Path,
) -> dict[str, Any]:
    """Invoke the pinned snapshot CLI in-process."""
    from gd_tools.cli import cli as gdtools_cli
    from gd_tools.json_envelope import reset_json_mode
    from gd_tools.output import reset_compact_mode
    from gd_tools.project_root import set_explicit_project_root

    runner = CliRunner()
    previous_cwd = Path.cwd()
    set_explicit_project_root(None)
    os.chdir(cwd)
    try:
        result = runner.invoke(
            gdtools_cli,
            args=list(argv),
            env={
                "GD_TOOLS_NO_UPDATE_CHECK": "1",
                "COLUMNS": CONSOLE_COLUMNS,
                "NO_COLOR": "1",
            },
            color=False,
            catch_exceptions=False,
        )
    finally:
        os.chdir(previous_cwd)
        set_explicit_project_root(None)
        reset_compact_mode()
        reset_json_mode()
    return {
        "exit_code": result.exit_code,
        "stdout": normalize_runner_output(result.stdout_bytes, temp_base),
        "stderr": normalize_runner_output(result.stderr_bytes, temp_base),
    }


def _native_unknown_option(name: str) -> dict[str, Any]:
    """Author the native contract for a rejected deferred flag."""
    message = f"No such option '{name}'."
    envelope = {
        "schema_version": TEST_RUNNER_SCHEMA_VERSION,
        "command": "test",
        "ok": False,
        "exit_code": 2,
        "data": {},
        "warnings": [],
        "errors": [
            {"code": "NoSuchOption", "message": message, "hint": None}
        ],
    }
    return {
        "exit_code": 2,
        "stdout": json.dumps(envelope) + "\n",
        "stderr": f"Error: {message}\n",
    }


_ARTIFACT_INDEX_VALUE_RE = re.compile(r'"artifact_index_path": "[^"]*"')
_RUN_ARTIFACTS_LINE_RE = re.compile(r"^Run artifacts: .*\n", re.MULTILINE)
_ARTIFACT_INDEX_PROPERTY_RE = re.compile(
    r"<properties><property name=\"artifact_index\" value=\"[^\"]*\" />"
    r"</properties>"
)


def _project_native_expectation(
    divergence: bool, expected: dict[str, Any]
) -> dict[str, Any]:
    """Project a pinned upstream capture onto the native contract."""
    if not divergence:
        return expected
    stdout = _ARTIFACT_INDEX_VALUE_RE.sub(
        '"artifact_index_path": null', expected["stdout"]
    )
    stderr = _RUN_ARTIFACTS_LINE_RE.sub("", expected["stderr"])
    return {
        "exit_code": expected["exit_code"],
        "stdout": stdout,
        "stderr": stderr,
    }


def _project_expected_file(divergence: bool, text: str) -> str:
    """Project a pinned upstream artifact file onto the native contract."""
    if not divergence:
        return text
    return _ARTIFACT_INDEX_PROPERTY_RE.sub("", text)


def _capture_cli_vector(spec: dict[str, Any]) -> dict[str, Any]:
    """Capture one CLI vector from the pinned snapshot."""
    with tempfile.TemporaryDirectory() as tmp:
        temp_base = Path(tmp).resolve()
        work = temp_base / "work"
        work.mkdir()
        fixture = spec.get("fixture", {})
        materialize_fixture(work, fixture)
        for rel in fixture.get("executables", []):
            os.chmod(work / rel, 0o755)
        cwd_rel = spec.get("cwd", ".")
        cwd = work if cwd_rel == "." else work / cwd_rel
        divergence = bool(spec.get("divergence"))
        native_expected = spec.get("native_expected")
        if native_expected is None:
            expected = _project_native_expectation(
                divergence,
                _invoke_snapshot_cli(spec["argv"], cwd, temp_base),
            )
        else:
            expected = {
                "exit_code": native_expected["exit_code"],
                "stdout": native_expected["stdout"],
                "stderr": native_expected["stderr"],
            }
        expected_files: dict[str, str] = {}
        for rel in spec.get("expected_files", []):
            path = work / rel
            if not path.is_file():
                raise RuntimeError(
                    f"vector {spec['id']} missing {rel}; "
                    f"expected={expected!r}"
                )
            data = path.read_bytes()
            expected_files[rel] = _project_expected_file(
                divergence, normalize_runner_output(data, temp_base)
            )
        record: dict[str, Any] = {
            "id": spec["id"],
            "category": spec["category"],
            "description": spec["description"],
            "fixture": fixture,
            "cwd": cwd_rel,
            "argv": list(spec["argv"]),
            "compare": dict(spec["compare"]),
            "expected": expected,
        }
        if expected_files:
            record["expected_files"] = expected_files
        if divergence:
            record["divergence"] = spec["divergence"]
        if spec.get("verify_addon"):
            record["verify_addon"] = True
        return record


def _capture_addon_files() -> dict[str, dict[str, Any]]:
    """Install the native test addon into a temp project and hash files."""
    from gd_tools.init import install_native_test_addon

    with tempfile.TemporaryDirectory() as tmp:
        project = Path(tmp) / "project"
        project.mkdir()
        install_native_test_addon(project)
        addon_dir = project / "addons" / "gd-tools-test"
        records: dict[str, dict[str, Any]] = {}
        for path in sorted(addon_dir.rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(project).as_posix()
            data = path.read_bytes()
            records[rel] = {
                "sha256": _sha256_bytes(data),
                "size": len(data),
            }
        return records


def _capture_discovery_cases() -> list[dict[str, Any]]:
    """Capture discovery, GUT migration, selector, and filter behavior."""
    from gd_tools.native_test.discovery import discover_native_suites

    specs: tuple[dict[str, Any], ...] = (
        {
            "id": "discover_tags_and_order",
            "description": (
                "Suites are sorted by POSIX path and filtered by tags."
            ),
            "files": {
                "test/z_suite.gd": _suite_source(
                    "ZSuite", ["test_z"], tags=["slow"]
                ),
                "test/a_suite.gd": _suite_source(
                    "ASuite", ["test_a"], tags=["unit"]
                ),
            },
            "kwargs": {"tags": ["unit"]},
        },
        {
            "id": "discover_parameterized_selector",
            "description": (
                "A name[case] selector is preserved for preflight expansion."
            ),
            "files": {
                "test/param_suite.gd": _suite_source(
                    "ParamSuite", ["test_ranked"]
                )
            },
            "kwargs": {"test": "test_ranked[1-admin]"},
        },
        {
            "id": "discover_gut_rejected",
            "description": "GUT suites are rejected with migration guidance.",
            "files": {
                "test/gut_suite.gd": (
                    "extends GutTest\nfunc test_old():\n\tpass\n"
                )
            },
            "kwargs": {},
            "expect_error": True,
        },
        {
            "id": "discover_non_native_rejected",
            "description": (
                "Test methods on non-native bases are rejected."
            ),
            "files": {
                "test/legacy_suite.gd": (
                    "extends Node\nfunc test_old():\n\tpass\n"
                )
            },
            "kwargs": {},
            "expect_error": True,
        },
        {
            "id": "discover_timeout_and_retries",
            "description": (
                "Configured timeout and retries flow into NativeTest."
            ),
            "files": {
                "test/timeout_suite.gd": _suite_source(
                    "TimeoutSuite", ["test_one"]
                )
            },
            "kwargs": {"timeout_seconds": 0.25, "retries": 2},
        },
        {
            "id": "discover_isolated_flag",
            "description": (
                "const ISOLATED = false stays batched; true is isolated."
            ),
            "files": {
                "test/plain_suite.gd": _suite_source(
                    "PlainSuite",
                    ["test_one"],
                    extra="const ISOLATED = false",
                ),
                "test/isolated_suite.gd": _suite_source(
                    "IsolatedSuite",
                    ["test_one"],
                    extra="const ISOLATED = true",
                ),
            },
            "kwargs": {},
        },
    )
    records: list[dict[str, Any]] = []
    for spec in specs:
        with tempfile.TemporaryDirectory() as tmp:
            temp_base = Path(tmp).resolve()
            project = temp_base / "project"
            project.mkdir()
            (project / "project.godot").write_text(
                _PROJECT_GODOT, encoding="utf-8"
            )
            for rel, content in spec["files"].items():
                path = project / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding="utf-8")
            record: dict[str, Any] = {
                "id": spec["id"],
                "description": spec["description"],
                "files": spec["files"],
                "kwargs": spec["kwargs"],
            }
            try:
                suites = discover_native_suites(
                    project, ["test"], **spec["kwargs"]
                )
            except Exception as exc:  # noqa: BLE001 - captured contract
                record["status"] = "error"
                record["suites"] = []
                record["error"] = {
                    "type": type(exc).__name__,
                    "message": normalize_text(
                        str(exc), temp_dirs=(temp_base,)
                    ),
                }
            else:
                record["status"] = "ok"
                record["suites"] = [
                    suite.model_dump(mode="json") for suite in suites
                ]
                record["error"] = None
            records.append(record)
    return records


def _capture_godot_cases() -> dict[str, list[dict[str, Any]]]:
    """Capture Godot version parsing, compatibility, and resolution."""
    from gd_tools import godot
    from gd_tools.config import GodotConfig

    parse_specs: tuple[dict[str, Any], ...] = (
        {
            "id": "version_release",
            "stdout": _FAKE_VERSION_OUTPUT + "\n",
            "exit_code": 0,
        },
        {
            "id": "version_three_parts",
            "stdout": "4.5.1.stable\n",
            "exit_code": 0,
        },
        {
            "id": "version_two_parts",
            "stdout": "4.4\n",
            "exit_code": 0,
        },
        {
            "id": "version_nonzero_exit",
            "stdout": "",
            "stderr": "boom\n",
            "exit_code": 3,
        },
        {
            "id": "version_unparseable",
            "stdout": "not-a-version\n",
            "exit_code": 0,
        },
    )
    parse_cases: list[dict[str, Any]] = []
    for spec in parse_specs:
        with tempfile.TemporaryDirectory() as tmp:
            temp_base = Path(tmp).resolve()
            binary = temp_base / "godot"
            stderr = spec.get("stderr", "")
            stdout = spec.get("stdout", "")
            binary.write_text(
                f"#!{sys.executable}\n"
                "import sys\n"
                f"sys.stdout.write({stdout!r})\n"
                f"sys.stderr.write({stderr!r})\n"
                f"sys.exit({spec['exit_code']})\n",
                encoding="utf-8",
            )
            os.chmod(binary, 0o755)
            record: dict[str, Any] = {
                "id": spec["id"],
                "stdout": stdout,
                "stderr": stderr,
                "process_exit_code": spec["exit_code"],
            }
            try:
                version = godot.get_godot_version(str(binary))
            except Exception as exc:  # noqa: BLE001 - captured contract
                record["status"] = "error"
                record["version"] = None
                record["error"] = {
                    "type": type(exc).__name__,
                    "message": normalize_text(
                        str(exc), temp_dirs=(temp_base,)
                    ),
                }
            else:
                record["status"] = "ok"
                record["version"] = version
                record["error"] = None
            parse_cases.append(record)

    compat_cases = [
        {
            "version": version,
            "compatible": godot.check_version_compatible(version),
        }
        for version in (
            "4.4.9",
            "4.5.0",
            "4.8.0",
            "5.0.1",
            "4.5",
            "unknown",
        )
    ]

    resolution_cases: list[dict[str, Any]] = []
    with tempfile.TemporaryDirectory() as tmp:
        temp_base = Path(tmp).resolve()
        config_bin = temp_base / "config_godot"
        config_bin.write_text(
            f"#!{sys.executable}\nprint('4.8.0.stable')\n",
            encoding="utf-8",
        )
        os.chmod(config_bin, 0o755)
        info = godot.find_godot(GodotConfig(binary=str(config_bin)))
        resolution_cases.append(
            {
                "id": "find_config_binary",
                "priority": "config",
                "path": normalize_text(
                    info.path, temp_dirs=(temp_base,)
                ),
                "version": info.version,
                "is_valid": info.is_valid,
            }
        )
        old_bin = temp_base / "old_godot"
        old_bin.write_text(
            f"#!{sys.executable}\nprint('4.4.9.stable')\n",
            encoding="utf-8",
        )
        os.chmod(old_bin, 0o755)
        old_info = godot.find_godot(GodotConfig(binary=str(old_bin)))
        resolution_cases.append(
            {
                "id": "find_unsupported_version",
                "priority": "config",
                "path": normalize_text(
                    old_info.path, temp_dirs=(temp_base,)
                ),
                "version": old_info.version,
                "is_valid": old_info.is_valid,
            }
        )
        env_bin = temp_base / "env_godot"
        env_bin.write_text(
            f"#!{sys.executable}\nprint('4.7.2.stable')\n",
            encoding="utf-8",
        )
        os.chmod(env_bin, 0o755)
        previous_env = {
            name: os.environ.get(name)
            for name in ("GODOT_BIN", "GODOT4_BIN", "GODOT_PATH")
        }
        try:
            os.environ["GODOT_BIN"] = str(env_bin)
            os.environ["GODOT4_BIN"] = str(config_bin)
            os.environ["GODOT_PATH"] = str(config_bin)
            env_info = godot.find_godot(GodotConfig(binary=None))
        finally:
            for name, value in previous_env.items():
                if value is None:
                    os.environ.pop(name, None)
                else:
                    os.environ[name] = value
        resolution_cases.append(
            {
                "id": "find_env_priority",
                "priority": "environment",
                "path": normalize_text(
                    env_info.path, temp_dirs=(temp_base,)
                ),
                "version": env_info.version,
                "is_valid": env_info.is_valid,
            }
        )
    return {
        "version_parse": parse_cases,
        "version_compatible": compat_cases,
        "resolution": resolution_cases,
    }


def _capture_config_validation() -> list[dict[str, Any]]:
    """Capture TestConfig validation boundaries and GUT migration errors."""
    from gd_tools.config import TestConfig

    specs: tuple[tuple[str, dict[str, Any]], ...] = (
        ("defaults", {}),
        ("timeout_zero", {"timeout_seconds": 0}),
        ("retries_negative", {"retries": -1}),
        ("parallel_too_high", {"parallel": 33}),
        ("durations_negative", {"durations": -1}),
        ("runtime_gut", {"runtime": "gut"}),
        (
            "tags_and_filters",
            {
                "test_dirs": ["test", "spec"],
                "tags": ["unit", "fast"],
                "timeout_seconds": 0.5,
                "retries": 2,
            },
        ),
    )
    records: list[dict[str, Any]] = []
    for case_id, kwargs in specs:
        record: dict[str, Any] = {"id": case_id, "input": kwargs}
        try:
            config = TestConfig(**kwargs)
        except Exception as exc:  # noqa: BLE001 - captured contract
            record["status"] = "error"
            record["config"] = None
            record["error"] = {
                "type": type(exc).__name__,
                "message": str(exc),
            }
        else:
            record["status"] = "ok"
            record["config"] = config.model_dump(mode="json")
            record["error"] = None
        records.append(record)
    return records


def _capture_result_payloads() -> dict[str, Any]:
    """Capture JSON result payload and compact failure shaping."""
    from gd_tools.commands.test import _error_payload, _result_payload
    from gd_tools.test_results import (
        TestDetail,
        TestResult,
        build_compact_failures,
        format_compact_failure,
    )

    details = [
        TestDetail(
            name="test_pass",
            suite="MixedSuite",
            status="pass",
            message="",
            duration=0.01,
            attempts=1,
        ),
        TestDetail(
            name="test_fail",
            suite="MixedSuite",
            status="fail",
            message="expected 2, got 1\nstack line one\nstack line two\n"
            "stack line three\nstack line four",
            duration=0.02,
            attempts=2,
            first_failure_message="first attempt fails",
            diagnostics={"expected": "2", "actual": "1"},
        ),
        TestDetail(
            name="test_skip",
            suite="MixedSuite",
            status="skip",
            message="not today",
            duration=0.0,
            attempts=1,
        ),
    ]
    result = TestResult(
        total=len(details),
        passed=1,
        failed=1,
        skipped=1,
        duration=0.03,
        junit_xml_path=Path("/project/.gd-tools/results.xml"),
        coverage_data_path=None,
        stdout="",
        stderr="",
        test_details=details,
        artifact_index_path=Path("/project/artifacts.json"),
    )
    compact = build_compact_failures(details)
    lines = [format_compact_failure(item) for item in compact]
    return {
        "result_payload": _result_payload(result),
        "error_payload": _error_payload("error"),
        "compact_failures": compact,
        "compact_lines": lines,
    }


def _junit_bytes(
    details: list[Any],
    duration: float,
    artifact_index_path: str | None = None,
) -> bytes:
    """Run the snapshot JUnit writer and return exact XML bytes."""
    from gd_tools.native_test.command import _write_junit_xml

    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "results.xml"
        _write_junit_xml(
            path,
            details,
            duration,
            artifact_index_path=(
                Path(artifact_index_path)
                if artifact_index_path is not None
                else None
            ),
        )
        return path.read_bytes()


def _capture_junit() -> dict[str, bytes]:
    """Capture deterministic JUnit XML golden files."""
    from gd_tools.test_results import TestDetail

    details = [
        TestDetail(
            name="test_pass",
            suite="MixedSuite",
            status="pass",
            message="",
            duration=0.010000,
            attempts=1,
        ),
        TestDetail(
            name="test_fail",
            suite="MixedSuite",
            status="fail",
            message="expected 2, got 1",
            duration=0.020000,
            attempts=1,
            diagnostics={"actual": "1", "expected": "2"},
        ),
        TestDetail(
            name="test_skip",
            suite="MixedSuite",
            status="skip",
            message="not today",
            duration=0.0,
            attempts=1,
        ),
        TestDetail(
            name="test_flaky",
            suite="MixedSuite",
            status="pass",
            message="",
            duration=0.005000,
            attempts=2,
            first_failure_message="first attempt fails",
        ),
    ]
    flaky_details = [
        TestDetail(
            name="test_fail",
            suite="FailingSuite",
            status="fail",
            message="",
            duration=0.5,
            attempts=1,
        )
    ]
    return {
        "pass_fail_skip_flaky.xml": _junit_bytes(details, 0.035),
        "with_artifact_index.xml": _junit_bytes(
            flaky_details,
            0.5,
            "/project/.gd-tools/artifacts/run-123/artifacts.json",
        ),
    }


def build_test_runner_golden_files(
    root: Path,
    manifest: dict[str, Any] | None = None,
) -> dict[str, bytes]:
    """Build native test-runner golden files keyed by repo-relative path."""
    del root, manifest
    files: dict[str, bytes] = {}
    cli_vectors = [
        _capture_cli_vector(spec) for spec in _cli_vector_specs()
    ]
    discovery_cases = _capture_discovery_cases()
    godot_cases = _capture_godot_cases()
    config_cases = _capture_config_validation()
    payloads = _capture_result_payloads()
    junit_files = _capture_junit()
    addon_files = _capture_addon_files()

    junit_records: dict[str, dict[str, Any]] = {}
    for name, data in sorted(junit_files.items()):
        rel = (
            paths.TEST_RUNNER_GOLDEN_DIR
            / TEST_RUNNER_JUNIT_DIR
            / name
        ).as_posix()
        files[rel] = data
        junit_records[name] = {
            "path": rel,
            "bytes": len(data),
            "sha256": _sha256_bytes(data),
        }

    baseline = {
        "schema_version": TEST_RUNNER_SCHEMA_VERSION,
        "oracle": {
            "gd_tools_commit": paths.GDTOOLS_SNAPSHOT["commit"],
            "protocol_version": 4,
            "cli_entry": "gd_tools.cli:cli",
            "capture": (
                "click.testing.CliRunner 8.5.1, color=False, "
                "GD_TOOLS_NO_UPDATE_CHECK=1, COLUMNS=10000, NO_COLOR=1; "
                "fake Godot stdlib executable with deterministic fixtures"
            ),
        },
        "normalization": {
            "applied_to": [
                "cli_vectors[].expected.stdout",
                "cli_vectors[].expected.stderr",
                "cli_vectors[].expected_files[]",
                "discovery[].error.message",
                "godot.version_parse[].error.message",
                "godot.resolution[].path",
            ],
            "rules": ["temp-paths", "run-id"],
            "placeholders": {
                "temp_dir": "<TEMP_DIR>",
                "run_id": "<RUN_ID>",
            },
            "run_id_description": (
                "32-hex run ids directly under .gd-tools/artifacts/ "
                "become <RUN_ID>."
            ),
        },
        "vector_strictness": {
            "exit_code": "Always compared exactly.",
            "stdout": "exact: normalized bytes byte-exact.",
            "stderr": "exact: normalized bytes byte-exact.",
            "expected_files": (
                "Byte-exact after temp-path and run-id normalization."
            ),
            "addon_files": (
                "Installed addons/gd-tools-test files are compared by "
                "SHA-256 and byte size against addon_files."
            ),
        },
        "summary": {
            "cli_vectors": len(cli_vectors),
            "discovery_cases": len(discovery_cases),
            "godot_version_parse_cases": len(
                godot_cases["version_parse"]
            ),
            "godot_compatibility_cases": len(
                godot_cases["version_compatible"]
            ),
            "godot_resolution_cases": len(godot_cases["resolution"]),
            "config_validation_cases": len(config_cases),
            "addon_files": len(addon_files),
            "junit_files": len(junit_records),
        },
        "cli_vectors": cli_vectors,
        "discovery": discovery_cases,
        "godot": godot_cases,
        "config_validation": config_cases,
        "result_payloads": payloads,
        "junit": junit_records,
        "addon_files": addon_files,
    }
    baseline_rel = (
        paths.TEST_RUNNER_GOLDEN_DIR / TEST_RUNNER_BASELINE_FILE
    ).as_posix()
    files[baseline_rel] = _serialize_json(baseline)
    return files
