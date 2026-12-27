"""Deterministic lifecycle golden vectors captured from the pinned Python CLI.

The Python ``gd-tools`` snapshot is used only as a deterministic fixture
source. Every vector runs in a fresh temporary project with a stub Godot
binary, fixed environment, and no network access. Documented native
divergences are recorded in ``LIFECYCLE_EXPECTATIONS`` and applied by
``apply_lifecycle_expectations`` when the native profile is selected.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from rich.console import Console
from rich.table import Table

from gdtools_oracle import paths
from gdtools_oracle.contract_baselines import (
    CONSOLE_COLUMNS,
    materialize_fixture,
)
from gdtools_oracle.errors import OracleError
from gdtools_oracle.normalization import normalize_text

LIFECYCLE_BASELINE_FILE = "baseline.json"
LIFECYCLE_SCHEMA_VERSION = 1
LIFECYCLE_SUITES: tuple[str, ...] = (
    "version",
    "doctor",
    "init",
    "addons",
    "clean",
    "install-hooks",
    "completion",
)
LIFECYCLE_NATIVE_VERSION = "0.1.0"
LIFECYCLE_ORACLE_VERSION = "1.0.0"
LIFECYCLE_DROPPED_VERSION_KEYS: tuple[str, ...] = ("gdtoolkit", "python")
LIFECYCLE_DROPPED_DOCTOR_CHECKS: tuple[str, ...] = ("GD Toolkit",)
LIFECYCLE_GODOT_STUB_VERSION = "4.8.0"

LIFECYCLE_EXPECTATIONS: dict[str, dict[str, Any]] = {
    "version-json": {
        "description": (
            "Version envelope data.versions keeps only 'gd-tools' and "
            "'godot'; 'gd-tools' becomes 0.1.0; upstream 'gdtoolkit' and "
            "'python' keys are omitted."
        ),
        "surface": "stdout",
    },
    "version-human": {
        "description": (
            "Version component table lists only 'gd-tools' (0.1.0) and "
            "'godot'; upstream 'gdtoolkit' and 'python' rows are omitted."
        ),
        "surface": "stdout",
    },
    "version-flag": {
        "description": "Root --version reports the native embedded 0.1.0.",
        "surface": "stdout",
    },
    "doctor-json": {
        "description": (
            "Doctor envelope omits the upstream 'GD Toolkit' check; "
            "passed, total, all_passed, and remaining_checks are "
            "recomputed from the native check list."
        ),
        "surface": "stdout",
    },
    "doctor-human": {
        "description": (
            "Doctor table omits the upstream 'GD Toolkit' row; the "
            "caption pass count is recomputed."
        ),
        "surface": "stdout",
    },
    "doctor-fix-json": {
        "description": (
            "Doctor --fix envelope omits 'GD Toolkit' and reports native "
            "0.1.0 addon versions for files installed by the fix."
        ),
        "surface": "stdout",
    },
    "cli-version": {
        "description": (
            "Addons status/update envelopes report native CLI version "
            "0.1.0 instead of upstream 1.0.0."
        ),
        "surface": "stdout",
    },
    "init-output": {
        "description": (
            "Human summary reports the native 0.1.0 addon version."
        ),
        "surface": "stderr",
    },
    "addon-version-files": {
        "description": (
            "Managed addon _version.txt goldens are stamped 0.1.0 instead "
            "of the upstream 1.0.0."
        ),
        "surface": "expected_files",
    },
    "install-hooks-outside-git": {
        "description": (
            "Native-only guard: install-hooks outside a git repository exits "
            "2 with a structured GdToolsError envelope and writes no files."
        ),
        "surface": "exit_code,stdout,stderr,expected_files",
    },
    "install-hooks-malformed-config": {
        "description": (
            "Native-only guard: install-hooks parses the existing config "
            "before writing any hooks file, exits 2 with a structured "
            "GdToolsError envelope, and leaves the malformed config intact."
        ),
        "surface": "exit_code,stdout,stderr,expected_files",
    },
}

_PYTHON_JSON_VALUE_RE = re.compile(r'("python":\s*)"[^"\n]*"')
_PYTHON_TABLE_ROW_RE = re.compile(
    r"(?m)^(\u2502\s*python\s*\u2502\s*)[^\u2502\n]*(?=\s*\u2502)"
)

_VECTORS: tuple[dict[str, Any], ...] = (
    {
        "id": "version_human",
        "suite": "version",
        "fixture": "empty_project",
        "cwd": ".",
        "argv": ["version"],
        "env": {},
        "compare": {"stdout": "exact", "stderr": "exact"},
        "expectation": "version-human",
        "expected_files": [],
    },
    {
        "id": "version_json",
        "suite": "version",
        "fixture": "empty_project",
        "cwd": ".",
        "argv": ["--json", "version"],
        "env": {},
        "compare": {"stdout": "exact", "stderr": "ignore"},
        "expectation": "version-json",
        "expected_files": [],
    },
    {
        "id": "version_root_flag",
        "suite": "version",
        "fixture": "empty_project",
        "cwd": ".",
        "argv": ["--version"],
        "env": {},
        "compare": {"stdout": "exact", "stderr": "exact"},
        "expectation": "version-flag",
        "expected_files": [],
    },
    {
        "id": "doctor_json_healthy",
        "suite": "doctor",
        "fixture": "doctor_healthy",
        "cwd": ".",
        "argv": ["--json", "doctor"],
        "env": {},
        "compare": {"stdout": "exact", "stderr": "ignore"},
        "expectation": "doctor-json",
        "expected_files": [],
    },
    {
        "id": "doctor_human_healthy",
        "suite": "doctor",
        "fixture": "doctor_healthy",
        "cwd": ".",
        "argv": ["doctor"],
        "env": {},
        "compare": {"stdout": "exact", "stderr": "exact"},
        "expectation": "doctor-human",
        "expected_files": [],
    },
    {
        "id": "doctor_json_incomplete",
        "suite": "doctor",
        "fixture": "doctor_incomplete",
        "cwd": ".",
        "argv": ["--json", "doctor"],
        "env": {},
        "compare": {"stdout": "exact", "stderr": "ignore"},
        "expectation": "doctor-json",
        "expected_files": [],
    },
    {
        "id": "doctor_json_missing_godot",
        "suite": "doctor",
        "fixture": "missing_godot",
        "cwd": ".",
        "argv": ["--json", "doctor"],
        "env": {"GODOT_BIN": ""},
        "compare": {"stdout": "exact", "stderr": "ignore"},
        "expectation": "doctor-json",
        "expected_files": [],
    },
    {
        "id": "doctor_json_invalid_config",
        "suite": "doctor",
        "fixture": "doctor_invalid_config",
        "cwd": ".",
        "argv": ["--json", "doctor"],
        "env": {},
        "compare": {"stdout": "exact", "stderr": "ignore"},
        "expectation": "doctor-json",
        "expected_files": [],
    },
    {
        "id": "doctor_json_fix",
        "suite": "doctor",
        "fixture": "doctor_incomplete",
        "cwd": ".",
        "argv": ["--json", "doctor", "--fix"],
        "env": {},
        "compare": {"stdout": "exact", "stderr": "ignore"},
        "expectation": ["doctor-fix-json", "addon-version-files"],
        "expected_files": "__all__",
    },
    {
        "id": "doctor_json_fix_repeat",
        "suite": "doctor",
        "fixture": "doctor_fixed",
        "cwd": ".",
        "argv": ["--json", "doctor", "--fix"],
        "env": {},
        "compare": {"stdout": "exact", "stderr": "ignore"},
        "expectation": "doctor-json",
        "expected_files": "__all__",
    },
    {
        "id": "doctor_missing_project",
        "suite": "doctor",
        "fixture": "missing_project",
        "cwd": ".",
        "argv": ["--json", "doctor"],
        "env": {},
        "compare": {"stdout": "exact", "stderr": "ignore"},
        "expectation": "doctor-json",
        "expected_files": [],
    },
    {
        "id": "doctor_json_gut_legacy",
        "suite": "doctor",
        "fixture": "doctor_gut_suites",
        "cwd": ".",
        "argv": ["--json", "doctor"],
        "env": {},
        "compare": {"stdout": "exact", "stderr": "ignore"},
        "expectation": "doctor-json",
        "expected_files": [],
    },
    {
        "id": "init_non_interactive",
        "suite": "init",
        "fixture": "empty_project",
        "cwd": ".",
        "argv": ["--json", "init", "--non-interactive", "--no-agent-setup"],
        "env": {},
        "compare": {"stdout": "exact", "stderr": "exact"},
        "expectation": ["init-output", "addon-version-files"],
        "expected_files": "__all__",
    },
    {
        "id": "init_skill_dir",
        "suite": "init",
        "fixture": "empty_project",
        "cwd": ".",
        "argv": [
            "--json",
            "init",
            "--non-interactive",
            "--skill-dir",
            "custom-skills",
        ],
        "env": {},
        "compare": {"stdout": "exact", "stderr": "exact"},
        "expectation": ["init-output", "addon-version-files"],
        "expected_files": "__all__",
    },
    {
        "id": "init_missing_project",
        "suite": "init",
        "fixture": "missing_project",
        "cwd": ".",
        "argv": ["--json", "init", "--non-interactive"],
        "env": {},
        "compare": {"stdout": "exact", "stderr": "ignore"},
        "expectation": None,
        "expected_files": [],
    },
    {
        "id": "addons_status_unparseable",
        "suite": "addons",
        "fixture": "doctor_healthy",
        "cwd": ".",
        "argv": ["--json", "addons", "status"],
        "env": {},
        "compare": {"stdout": "exact", "stderr": "ignore"},
        "expectation": "cli-version",
        "expected_files": [],
    },
    {
        "id": "addons_status_check_outdated",
        "suite": "addons",
        "fixture": "addons_outdated",
        "cwd": ".",
        "argv": ["--json", "addons", "status", "--check"],
        "env": {},
        "compare": {"stdout": "exact", "stderr": "ignore"},
        "expectation": "cli-version",
        "expected_files": [],
    },
    {
        "id": "addons_update_dry_run",
        "suite": "addons",
        "fixture": "addons_outdated",
        "cwd": ".",
        "argv": ["--json", "addons", "update", "--dry-run"],
        "env": {},
        "compare": {"stdout": "exact", "stderr": "ignore"},
        "expectation": ["cli-version", "addon-version-files"],
        "expected_files": "__all__",
    },
    {
        "id": "addons_update",
        "suite": "addons",
        "fixture": "addons_outdated",
        "cwd": ".",
        "argv": ["--json", "addons", "update"],
        "env": {},
        "compare": {"stdout": "exact", "stderr": "ignore"},
        "expectation": ["cli-version", "addon-version-files"],
        "expected_files": "__all__",
    },
    {
        "id": "clean_inventory",
        "suite": "clean",
        "fixture": "clean_targets",
        "cwd": ".",
        "argv": ["--json", "clean"],
        "env": {},
        "compare": {"stdout": "exact", "stderr": "ignore"},
        "expectation": None,
        "expected_files": "__all__",
    },
    {
        "id": "clean_dry_run",
        "suite": "clean",
        "fixture": "clean_targets",
        "cwd": ".",
        "argv": ["--json", "clean", "--all", "--dry-run"],
        "env": {},
        "compare": {"stdout": "exact", "stderr": "ignore"},
        "expectation": None,
        "expected_files": "__all__",
    },
    {
        "id": "clean_artifacts",
        "suite": "clean",
        "fixture": "clean_targets",
        "cwd": ".",
        "argv": ["--json", "clean", "--artifacts"],
        "env": {},
        "compare": {"stdout": "exact", "stderr": "ignore"},
        "expectation": None,
        "expected_files": "__all__",
    },
    {
        "id": "clean_baselines",
        "suite": "clean",
        "fixture": "clean_targets",
        "cwd": ".",
        "argv": ["--json", "clean", "--baselines"],
        "env": {},
        "compare": {"stdout": "exact", "stderr": "ignore"},
        "expectation": None,
        "expected_files": "__all__",
    },
    {
        "id": "clean_all",
        "suite": "clean",
        "fixture": "clean_targets",
        "cwd": ".",
        "argv": ["--json", "clean", "--all"],
        "env": {},
        "compare": {"stdout": "exact", "stderr": "ignore"},
        "expectation": None,
        "expected_files": "__all__",
    },
    {
        "id": "hooks_all",
        "suite": "install-hooks",
        "fixture": "hooks_project",
        "cwd": ".",
        "argv": [
            "--json",
            "install-hooks",
            "--all",
            "--non-interactive",
        ],
        "env": {},
        "compare": {"stdout": "exact", "stderr": "ignore"},
        "expectation": None,
        "expected_files": "__all__",
    },
    {
        "id": "hooks_repeat",
        "suite": "install-hooks",
        "fixture": "hooks_installed",
        "cwd": ".",
        "argv": [
            "--json",
            "install-hooks",
            "--all",
            "--non-interactive",
        ],
        "env": {},
        "compare": {"stdout": "exact", "stderr": "ignore"},
        "expectation": None,
        "expected_files": "__all__",
    },
    {
        "id": "hooks_selected",
        "suite": "install-hooks",
        "fixture": "empty_project",
        "cwd": ".",
        "argv": [
            "--json",
            "install-hooks",
            "--hooks",
            "format,test",
            "--non-interactive",
        ],
        "env": {},
        "compare": {"stdout": "exact", "stderr": "ignore"},
        "expectation": None,
        "expected_files": "__all__",
    },
    {
        "id": "hooks_default",
        "suite": "install-hooks",
        "fixture": "empty_project",
        "cwd": ".",
        "argv": ["--json", "install-hooks", "--non-interactive"],
        "env": {},
        "compare": {"stdout": "exact", "stderr": "ignore"},
        "expectation": None,
        "expected_files": "__all__",
    },
    {
        "id": "hooks_empty_selection",
        "suite": "install-hooks",
        "fixture": "empty_project",
        "cwd": ".",
        "argv": [
            "--json",
            "install-hooks",
            "--hooks",
            "",
            "--non-interactive",
        ],
        "env": {},
        "compare": {"stdout": "exact", "stderr": "ignore"},
        "expectation": None,
        "expected_files": [],
    },
    {
        "id": "hooks_unknown_hook",
        "suite": "install-hooks",
        "fixture": "empty_project",
        "cwd": ".",
        "argv": [
            "--json",
            "install-hooks",
            "--hooks",
            "bogus",
            "--non-interactive",
        ],
        "env": {},
        "compare": {"stdout": "exact", "stderr": "ignore"},
        "expectation": None,
        "expected_files": [],
    },
    {
        "id": "hooks_outside_git",
        "suite": "install-hooks",
        "fixture": "hooks_no_git",
        "cwd": ".",
        "argv": ["--json", "install-hooks", "--all"],
        "env": {},
        "compare": {"stdout": "exact", "stderr": "exact"},
        "expectation": "install-hooks-outside-git",
        "expected_files": "__all__",
    },
    {
        "id": "hooks_malformed_config",
        "suite": "install-hooks",
        "fixture": "hooks_bad_config",
        "cwd": ".",
        "argv": ["--json", "install-hooks", "--all"],
        "env": {},
        "compare": {"stdout": "exact", "stderr": "exact"},
        "expectation": "install-hooks-malformed-config",
        "expected_files": "__all__",
    },
    {
        "id": "completion_bash",
        "suite": "completion",
        "fixture": "empty_project",
        "cwd": ".",
        "argv": ["completion", "bash"],
        "env": {},
        "compare": {"stdout": "exact", "stderr": "exact"},
        "expectation": None,
        "expected_files": [],
    },
    {
        "id": "completion_zsh",
        "suite": "completion",
        "fixture": "empty_project",
        "cwd": ".",
        "argv": ["completion", "zsh"],
        "env": {},
        "compare": {"stdout": "exact", "stderr": "exact"},
        "expectation": None,
        "expected_files": [],
    },
    {
        "id": "completion_fish",
        "suite": "completion",
        "fixture": "empty_project",
        "cwd": ".",
        "argv": ["completion", "fish"],
        "env": {},
        "compare": {"stdout": "exact", "stderr": "exact"},
        "expectation": None,
        "expected_files": [],
    },
    {
        "id": "completion_powershell",
        "suite": "completion",
        "fixture": "empty_project",
        "cwd": ".",
        "argv": ["completion", "powershell"],
        "env": {},
        "compare": {"stdout": "exact", "stderr": "exact"},
        "expectation": None,
        "expected_files": [],
    },
    {
        "id": "completion_invalid",
        "suite": "completion",
        "fixture": "empty_project",
        "cwd": ".",
        "argv": ["--json", "completion", "bogus"],
        "env": {},
        "compare": {"stdout": "exact", "stderr": "ignore"},
        "expectation": None,
        "expected_files": [],
    },
)


def lifecycle_vectors() -> list[dict[str, Any]]:
    """Return a deep copy of the immutable lifecycle vector definitions."""
    return [json.loads(json.dumps(vector)) for vector in _VECTORS]


def load_lifecycle_fixtures(root: Path) -> dict[str, dict[str, Any]]:
    """Load deterministic lifecycle fixtures from the checked-out tree.

    Args:
        root: Repository root.

    Returns:
        Mapping of fixture name to fixture mapping.

    Raises:
        OracleError: If a fixture is missing or malformed.
    """
    base = root / paths.LIFECYCLE_FIXTURE_DIR
    if not base.is_dir():
        raise OracleError(
            "lifecycle_fixtures_missing",
            f"lifecycle fixture directory missing: {base}",
        )
    fixtures: dict[str, dict[str, Any]] = {}
    for path in sorted(base.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise OracleError(
                "lifecycle_fixture_invalid",
                f"{path.name}: {type(exc).__name__}: {exc}",
            ) from exc
        if not isinstance(data, dict):
            raise OracleError(
                "lifecycle_fixture_invalid",
                f"{path.name}: fixture must be a JSON object",
            )
        fixtures[path.stem] = data
    return fixtures


def normalize_lifecycle_text(
    text: str,
    *,
    checkout_root: Path | str | None = None,
    temp_dirs: tuple[Path | str, ...] = (),
) -> str:
    """Normalize documented volatile lifecycle output fields.

    Applies the shared normalization rules, then rewrites the volatile
    Python runtime string in lifecycle version output to
    ``<PYTHON_VERSION>``.

    Args:
        text: Captured text output.
        checkout_root: Checkout root to replace.
        temp_dirs: Temporary directory prefixes to replace.

    Returns:
        Normalized text.
    """
    result = normalize_text(
        text, checkout_root=checkout_root, temp_dirs=temp_dirs
    )
    result = _PYTHON_JSON_VALUE_RE.sub(r'\1"<PYTHON_VERSION>"', result)
    result = _PYTHON_TABLE_ROW_RE.sub(r"\1<PYTHON_VERSION>", result)
    return result


def normalize_lifecycle_output(
    data: bytes | str, temp_base: Path
) -> str:
    """Decode and normalize lifecycle command output or file bytes.

    Args:
        data: Raw bytes or text.
        temp_base: Temporary directory prefix to replace.

    Returns:
        Normalized text.
    """
    text = data.decode("utf-8", errors="surrogateescape") if isinstance(
        data, bytes
    ) else data
    return normalize_lifecycle_text(text, temp_dirs=(temp_base,))


def _render_version_table(versions: dict[str, str | None]) -> str:
    """Render the component version table with a fixed-width console."""
    table = Table(title="gd-tools Component Versions")
    table.add_column("Component")
    table.add_column("Version")
    for component, ver in versions.items():
        if ver is None:
            display = (
                "not detected" if component == "godot" else "not installed"
            )
        else:
            display = ver
        table.add_row(component, display)
    console = Console(
        width=int(CONSOLE_COLUMNS),
        force_terminal=False,
        no_color=True,
    )
    with console.capture() as capture:
        console.print(table)
    return capture.get()


def _render_doctor_table(checks: list[dict[str, Any]]) -> str:
    """Render the doctor check table with a fixed-width console."""
    table = Table(title="gd-tools Doctor")
    table.add_column("Check", style="cyan")
    table.add_column("Status")
    table.add_column("Message")
    table.add_column("Fix Hint")
    passed_count = 0
    for check in checks:
        if check["passed"]:
            status = "[green]\u2713[/green]"
            passed_count += 1
        elif check["severity"] == "critical":
            status = "[red]\u2717[/red]"
        else:
            status = "[yellow]\u26a0[/yellow]"
        table.add_row(
            check["name"],
            status,
            check["message"],
            check["fix_hint"],
        )
    table.caption = f"{passed_count}/{len(checks)} checks passed"
    console = Console(
        width=int(CONSOLE_COLUMNS),
        force_terminal=False,
        no_color=True,
    )
    with console.capture() as capture:
        console.print(table)
    return capture.get()


def _native_checks(checks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return check records with upstream Python/gdtoolkit checks removed."""
    return [
        check for check in checks
        if check["name"] not in LIFECYCLE_DROPPED_DOCTOR_CHECKS
    ]


def _apply_doctor_json_expectation(stdout: str) -> str:
    """Rewrite a doctor JSON envelope for native-only checks."""
    envelope = json.loads(stdout)
    data = envelope.get("data")
    if isinstance(data, dict) and isinstance(data.get("checks"), list):
        checks = _native_checks(data["checks"])
        data["checks"] = checks
        data["passed"] = sum(1 for check in checks if check["passed"])
        data["total"] = len(checks)
        data["all_passed"] = all(
            check["passed"] or check["severity"] != "critical"
            for check in checks
        )
        if isinstance(data.get("remaining_checks"), list):
            data["remaining_checks"] = _native_checks(
                data["remaining_checks"]
            )
        if isinstance(data.get("remaining"), list):
            dropped = set(LIFECYCLE_DROPPED_DOCTOR_CHECKS)
            data["remaining"] = [
                name for name in data["remaining"] if name not in dropped
            ]
    return json.dumps(envelope) + "\n"


def _apply_version_json_expectation(stdout: str) -> str:
    """Rewrite a version JSON envelope for native-only version keys."""
    envelope = json.loads(stdout)
    data = envelope.get("data")
    if isinstance(data, dict) and isinstance(data.get("versions"), dict):
        versions = data["versions"]
        if "gd-tools" in versions:
            versions["gd-tools"] = LIFECYCLE_NATIVE_VERSION
        for key in LIFECYCLE_DROPPED_VERSION_KEYS:
            versions.pop(key, None)
    return json.dumps(envelope) + "\n"


def _apply_expectation(
    expectation: str | list[str] | None,
    surface: str,
    value: str,
) -> str:
    """Apply one or more documented native expectation transforms."""
    names = [expectation] if isinstance(expectation, str) else (
        list(expectation) if expectation else []
    )
    result = value
    for name in names:
        if name == "version-json" and surface == "stdout":
            result = _apply_version_json_expectation(result)
        elif name == "version-human" and surface == "stdout":
            envelope = json.loads(_apply_version_json_expectation(
                json.dumps({"data": {"versions": _versions_from_table(result)}})
            ))
            result = _render_version_table(envelope["data"]["versions"])
        elif name == "version-flag" and surface == "stdout":
            result = result.replace(
                f"gd-tools {LIFECYCLE_ORACLE_VERSION}",
                f"gd-tools {LIFECYCLE_NATIVE_VERSION}",
            )
        elif name == "doctor-json" and surface == "stdout":
            result = _apply_doctor_json_expectation(result)
        elif name == "doctor-fix-json" and surface == "stdout":
            result = _apply_doctor_json_expectation(result)
            result = result.replace(
                f"(v{LIFECYCLE_ORACLE_VERSION})",
                f"(v{LIFECYCLE_NATIVE_VERSION})",
            )
        elif name == "doctor-human" and surface == "stdout":
            checks = _checks_from_doctor_table(result)
            native = _native_checks(checks)
            result = _render_doctor_table(native)
        elif name == "cli-version" and surface == "stdout":
            envelope = json.loads(result)
            data = envelope.get("data")
            if isinstance(data, dict) and isinstance(
                data.get("cli_version"), str
            ):
                data["cli_version"] = LIFECYCLE_NATIVE_VERSION
                for addon in data.get("addons", []):
                    if isinstance(addon, dict) and isinstance(
                        addon.get("cli_version"), str
                    ):
                        addon["cli_version"] = LIFECYCLE_NATIVE_VERSION
            result = json.dumps(envelope) + "\n"
        elif name == "init-output" and surface == "stderr":
            result = result.replace(
                f"v{LIFECYCLE_ORACLE_VERSION}",
                f"v{LIFECYCLE_NATIVE_VERSION}",
            )
        elif name == "addon-version-files" and surface == "expected_files":
            result = result.replace(
                f"{LIFECYCLE_ORACLE_VERSION}\n",
                f"{LIFECYCLE_NATIVE_VERSION}\n",
            )
    return result


def _versions_from_table(table: str) -> dict[str, str | None]:
    """Extract component versions from a rendered version table."""
    versions: dict[str, str | None] = {}
    for line in table.splitlines():
        match = re.match(
            r"^\u2502\s*([A-Za-z0-9_-]+)\s*\u2502\s*([^\u2502]*?)\s*\u2502$",
            line,
        )
        if match:
            versions[match.group(1)] = match.group(2)
    return versions


def _checks_from_doctor_table(table: str) -> list[dict[str, Any]]:
    """Extract check records from a rendered doctor table."""
    checks: list[dict[str, Any]] = []
    for line in table.splitlines():
        match = re.match(
            r"^\u2502\s*([^\u2502]+?)\s*\u2502\s*([^\u2502]*?)\s*"
            r"\u2502\s*([^\u2502]*?)\s*\u2502\s*([^\u2502]*?)\s*\u2502$",
            line,
        )
        if not match:
            continue
        name, status, message, fix_hint = match.groups()
        if name == "Check" or set(name) == {"\u2501"}:
            continue
        passed = "\u2713" in status
        severity = "critical" if "\u2717" in status else (
            "warning" if "\u26a0" in status else "critical"
        )
        checks.append(
            {
                "name": name,
                "passed": passed,
                "message": message,
                "fix_hint": fix_hint,
                "severity": severity,
            }
        )
    return checks


def _install_hooks_error_stdout(message: str) -> str:
    """Render the native structured exit-2 install-hooks envelope."""
    envelope = {
        "schema_version": 1,
        "command": "install-hooks",
        "ok": False,
        "exit_code": 2,
        "data": {},
        "warnings": [],
        "errors": [
            {"code": "GdToolsError", "message": message, "hint": None},
        ],
    }
    return json.dumps(envelope) + "\n"


def apply_lifecycle_expectations(
    vector: dict[str, Any],
    record: dict[str, Any],
    *,
    profile: str = "native",
) -> dict[str, Any]:
    """Apply documented native divergence expectations to a baseline record.

    Args:
        vector: Lifecycle vector definition.
        record: Normalized captured record.
        profile: ``native`` applies expectations; ``python`` leaves the
            pinned Python oracle output unchanged for self-verification.

    Returns:
        Copy of the record with expectations applied.
    """
    result = json.loads(json.dumps(record))
    if profile != "native":
        return result
    expectation = vector.get("expectation")
    if not expectation:
        return result
    for surface in ("stdout", "stderr"):
        result[surface] = _apply_expectation(
            expectation, surface, result[surface]
        )
    if isinstance(result.get("expected_files"), dict):
        for rel_path, content in list(result["expected_files"].items()):
            result["expected_files"][rel_path] = _apply_expectation(
                expectation, "expected_files", content
            )
    vector_id = vector.get("id")
    if vector_id == "hooks_outside_git":
        message = "Not a git repository: <TEMP_DIR>/work"
        result["exit_code"] = 2
        result["stdout"] = _install_hooks_error_stdout(message)
        result["stderr"] = f"Error: {message}\n"
        result["expected_files"] = {
            "fake_godot": (
                "#!/bin/sh\nif [ \"$1\" = \"--version\" ]; then\n"
                "  printf '4.8.0\\n'\n  exit 0\nfi\nexit 0\n"
            ),
            "project.godot": (
                "config_version=5\n\n[application]\n\n"
                "config/name=\"LifecycleFixture\"\n"
            ),
        }
    elif vector_id == "hooks_malformed_config":
        message = "Malformed .pre-commit-config.yaml"
        result["exit_code"] = 2
        result["stdout"] = _install_hooks_error_stdout(message)
        result["stderr"] = f"Error: {message}\n"
        result["expected_files"].pop(".pre-commit-hooks.yaml", None)
        result["expected_files"][".pre-commit-config.yaml"] = "repos: [\n"
    return result


def oracle_environment(root: Path) -> dict[str, str]:
    """Return the deterministic environment used for lifecycle vectors."""
    venv_bin = root / "compat" / ".venv" / "bin"
    return {
        "GD_TOOLS_NO_UPDATE_CHECK": "1",
        "COLUMNS": CONSOLE_COLUMNS,
        "NO_COLOR": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
        "GODOT_BIN": "./fake_godot",
        "PATH": f"{venv_bin}:/usr/bin:/bin",
    }


def _oracle_argv(root: Path, argv: list[str]) -> list[str]:
    """Build the pinned Python oracle command for a vector argv."""
    return [
        str(root / "compat" / ".venv" / "bin" / "python"),
        "-m",
        "gd_tools",
        *argv,
    ]


def _collect_files(work: Path) -> dict[str, str]:
    """Return normalized text contents of all files under ``work``."""
    files: dict[str, str] = {}
    for path in sorted(work.rglob("*")):
        if path.is_file():
            rel = path.relative_to(work).as_posix()
            files[rel] = path.read_bytes().decode(
                "utf-8", errors="surrogateescape"
            )
    return files


def _run_oracle_vector(
    root: Path,
    vector: dict[str, Any],
    fixtures: dict[str, dict[str, Any]],
    temp_base: Path,
) -> dict[str, Any]:
    """Capture one vector against the pinned Python oracle."""
    fixture_name = vector["fixture"]
    if fixture_name not in fixtures:
        raise OracleError(
            "lifecycle_fixture_missing",
            f"unknown lifecycle fixture: {fixture_name}",
        )
    work = temp_base / "work"
    work.mkdir(parents=True, exist_ok=True)
    materialize_fixture(work, fixtures[fixture_name])
    cwd = work / vector["cwd"]
    env = oracle_environment(root)
    env.update(vector.get("env", {}))
    run = subprocess.run(
        _oracle_argv(root, vector["argv"]),
        cwd=cwd,
        env=env,
        capture_output=True,
        timeout=60,
        check=False,
    )
    files = _collect_files(work)
    selection = vector["expected_files"]
    if selection == "__all__":
        expected_files = files
    else:
        expected_files = {
            rel: files[rel] for rel in selection if rel in files
        }
    return {
        "exit_code": run.returncode,
        "stdout": normalize_lifecycle_output(run.stdout, temp_base),
        "stderr": normalize_lifecycle_output(run.stderr, temp_base),
        "expected_files": {
            rel: normalize_lifecycle_output(data, temp_base)
            for rel, data in sorted(expected_files.items())
        },
    }


def build_lifecycle_baseline(root: Path) -> dict[str, Any]:
    """Capture the complete deterministic lifecycle baseline.

    Args:
        root: Repository root.

    Returns:
        Baseline dictionary covering fixtures, normalization notes,
        expectations, and all vector captures.

    Raises:
        OracleError: If the pinned Python oracle or a fixture is missing.
    """
    python = root / "compat" / ".venv" / "bin" / "python"
    if not python.is_file() or not os.access(python, os.X_OK):
        raise OracleError(
            "oracle_python_missing",
            f"pinned Python oracle not executable: {python}",
        )
    fixtures = load_lifecycle_fixtures(root)
    vectors = lifecycle_vectors()
    captures: dict[str, dict[str, Any]] = {}
    for vector in vectors:
        with tempfile.TemporaryDirectory(prefix="gdtools-lifecycle-") as tmp:
            temp_base = Path(tmp).resolve()
            captures[vector["id"]] = _run_oracle_vector(
                root, vector, fixtures, temp_base
            )
    return {
        "schema_version": LIFECYCLE_SCHEMA_VERSION,
        "suites": list(LIFECYCLE_SUITES),
        "sources": {
            "python": "compat/.venv/bin/python",
            "oracle_module": "gd_tools",
            "oracle_version": LIFECYCLE_ORACLE_VERSION,
            "native_version": LIFECYCLE_NATIVE_VERSION,
            "godot_stub_version": LIFECYCLE_GODOT_STUB_VERSION,
        },
        "normalization": {
            "temp_dirs": "<TEMP_DIR>",
            "checkout_root": "<CHECKOUT_ROOT>",
            "timestamps": "<TIMESTAMP>",
            "python_version": "<PYTHON_VERSION>",
            "note": (
                "Only documented volatile fields are normalized; all "
                "other bytes, ordering, and exit codes are exact."
            ),
        },
        "expectations": LIFECYCLE_EXPECTATIONS,
        "fixtures": fixtures,
        "vectors": vectors,
        "captures": captures,
    }


def build_lifecycle_golden_files(
    root: Path, _manifest: dict[str, Any] | None = None
) -> dict[str, bytes]:
    """Build lifecycle golden files in memory.

    Args:
        root: Repository root.
        _manifest: Unused corpus manifest, accepted for pipeline symmetry.

    Returns:
        Mapping containing ``compat/goldens/lifecycle/baseline.json``.
    """
    baseline = build_lifecycle_baseline(root)
    payload = (
        json.dumps(
            baseline,
            indent=2,
            sort_keys=True,
            ensure_ascii=False,
        )
        + "\n"
    ).encode("utf-8")
    return {
        (paths.LIFECYCLE_GOLDEN_DIR / LIFECYCLE_BASELINE_FILE).as_posix(): (
            payload
        )
    }


def load_lifecycle_baseline(root: Path) -> dict[str, Any]:
    """Load and minimally validate the committed lifecycle baseline.

    Args:
        root: Repository root.

    Returns:
        Parsed baseline dictionary.

    Raises:
        OracleError: If the baseline is missing or structurally invalid.
    """
    path = root / paths.LIFECYCLE_GOLDEN_DIR / LIFECYCLE_BASELINE_FILE
    if not path.is_file():
        raise OracleError(
            "lifecycle_baseline_missing",
            f"lifecycle baseline not found: {path}",
        )
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise OracleError(
            "lifecycle_baseline_invalid",
            f"{path}: {type(exc).__name__}: {exc}",
        ) from exc
    required = ("schema_version", "fixtures", "vectors", "captures")
    if not isinstance(data, dict) or any(
        key not in data for key in required
    ):
        raise OracleError(
            "lifecycle_baseline_invalid",
            f"{path}: missing required lifecycle baseline keys",
        )
    if data.get("schema_version") != LIFECYCLE_SCHEMA_VERSION:
        raise OracleError(
            "lifecycle_baseline_invalid",
            f"{path}: unsupported schema_version "
            f"{data.get('schema_version')}",
        )
    return data


def validate_lifecycle_baseline(baseline: dict[str, Any]) -> None:
    """Validate that every baseline vector has a usable capture.

    Args:
        baseline: Parsed lifecycle baseline.

    Raises:
        OracleError: On missing or malformed vector/capture entries.
    """
    try:
        vectors = baseline["vectors"]
        captures = baseline["captures"]
        fixtures = baseline["fixtures"]
        for vector in vectors:
            for key in (
                "id", "suite", "fixture", "cwd", "argv", "compare",
                "expected_files",
            ):
                if key not in vector:
                    raise OracleError(
                        "lifecycle_vector_invalid",
                        f"vector missing {key}: {vector.get('id')}",
                    )
            if vector["suite"] not in LIFECYCLE_SUITES:
                raise OracleError(
                    "lifecycle_vector_invalid",
                    f"unknown suite: {vector['suite']}",
                )
            if vector["fixture"] not in fixtures:
                raise OracleError(
                    "lifecycle_vector_invalid",
                    f"unknown fixture: {vector['fixture']}",
                )
            capture = captures[vector["id"]]
            for key in ("exit_code", "stdout", "stderr", "expected_files"):
                if key not in capture:
                    raise OracleError(
                        "lifecycle_vector_invalid",
                        f"capture missing {key}: {vector['id']}",
                    )
    except (KeyError, TypeError) as exc:
        raise OracleError(
            "lifecycle_baseline_invalid",
            f"malformed lifecycle baseline: {type(exc).__name__}: {exc}",
        ) from exc


def describe_expectations() -> dict[str, dict[str, Any]]:
    """Return a copy of the documented native divergence expectations."""
    return {key: dict(value) for key, value in LIFECYCLE_EXPECTATIONS.items()}
