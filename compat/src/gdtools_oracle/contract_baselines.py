"""Deterministic contract baseline observations for config, CLI, and API.

Every observation is captured from the pinned ``gd-tools`` snapshot. CLI
vectors are executed in-process with Click's ``CliRunner`` so stdout and
stderr bytes remain separate and deterministic, then replayed as external
processes by ``compare-native``. Volatile temporary paths are normalized to
``<TEMP_DIR>`` and nothing else is rewritten.
"""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
from pathlib import Path
from typing import Any

from click.testing import CliRunner

from gd_tools.cli import cli as gdtools_cli
from gd_tools.config import (
    GdToolsConfig,
    format_config_json,
    format_config_toml,
    load_config,
    validate_paths,
)
from gd_tools.file_discovery import (
    discover_gd_files,
    discover_gd_files_many,
)
from gd_tools.project_root import find_project_root, set_explicit_project_root
from gd_tools.schema import generate_schema_text

from gdtools_oracle import paths
from gdtools_oracle.normalization import normalize_text

CONTRACT_SCHEMA_VERSION = 1
CONTRACT_BASELINE_FILE = "baseline.json"
CONTRACT_SCHEMA_FILE = "schema.json"
CONSOLE_COLUMNS = "10000"

_PROJECT_FIXTURE: dict[str, Any] = {
    "files": {"project/project.godot": "config_version=5\n"},
}
_CLEAN_DIRS: tuple[str, ...] = (
    "project/test",
    "project/tests",
    "project/addons",
    "project/.godot",
    "project/.gd-tools",
    "project/.git",
)
_CLEAN_PROJECT_FIXTURE: dict[str, Any] = {
    "files": {"project/project.godot": "config_version=5\n"},
    "dirs": list(_CLEAN_DIRS),
}

_VALID_CONFIG_TOML = """\
[godot]
binary = "godot"

[test]
test_dirs = ["tests"]
prefix = "spec_"
suffix = ".gd"
runtime = "native"
timeout_seconds = 2.5
retries = 1
tags = ["unit", "fast"]
parallel = 4
durations = 5
random_order = true
seed = 42
strict_orphans = true
snapshot_check = true

[lint]
exclude = ["addons", "vendor"]
jobs = 2
cache = false

[format]
exclude = ["addons", "generated"]
max_line_length = 88
jobs = 3
cache = false

[coverage]
enabled = true
min_percent = 85
format = "lcov"
output_dir = "build/coverage"
exclude = ["addons"]
test_dirs = ["tests"]
"""

_PARTIAL_VALID_TOML = """\
[godot]
binary = "godot"

[test]
test_dirs = ["tests", "missing_tests"]

[lint]
exclude = ["addons", "missing_lint"]

[format]
exclude = ["addons", "missing_format"]

[coverage]
output_dir = "missing_parent/coverage"
exclude = ["addons", "missing_cov"]
"""

_INVALID_TOML = "test = [\n"
_GUT_TOML = '[test]\nruntime = "gut"\n'
_UNKNOWN_KEY_TOML = "[lint]\nbogus = true\n"
_UNKNOWN_TOP_TOML = "unknown = true\n"
_COVERAGE_FORMAT_TOML = '[coverage]\nformat = "xml"\n'
_COVERAGE_MIN_TOML = "[coverage]\nmin_percent = 101\n"
_TYPE_ERROR_TOML = (
    '[test]\nretries = "fast"\n\n'
    '[format]\nmax_line_length = "wide"\n'
)
_COERCION_TOML = (
    "[test]\ntimeout_seconds = 3\nretries = 2.0\nparallel = 2\n\n"
    "[coverage]\nenabled = true\n"
)
_SCHEMA_KEY_TOML = (
    '"$schema" = "https://example.invalid/schema.json"\n\n'
    "[test]\ntimeout_seconds = 10\n"
)
_UNICODE_TOML = '[test]\ntest_dirs = ["tëst_✓"]\n'
_RUNTIME_PYTHON_TOML = '[test]\nruntime = "python"\n'
_RUNTIME_INT_TOML = "[test]\nruntime = 5\n"
_NON_TABLE_SECTIONS_TOML = (
    "coverage = true\nformat = [1]\ntest = \"x\"\n"
    "godot = \"x\"\nlint = 5\n"
)
_REPR_ERROR_TOML = (
    "bogus = \"a'b\\\"c\\\\d\\ne\\rf\\tg\\bh\\fi\\u0001j\"\n"
    "nested = { flag = true, items = [1, \"x'y\"] }\n"
)
_ESCAPE_TOML = (
    "[test]\n"
    'prefix = "a\\"b\\\\c\\nd\\re\\tf\\bg\\fh\\u0001i"\n'
)
_SYMLINK_PATHS_TOML = (
    '[godot]\nbinary = "link_bin"\n\n'
    '[test]\ntest_dirs = ["link_tests"]\n\n'
    '[lint]\nexclude = ["link_exclude"]\n\n'
    '[format]\nexclude = ["link_exclude"]\n\n'
    '[coverage]\noutput_dir = "outlink/coverage"\n'
    'exclude = ["link_exclude"]\ntest_dirs = ["link_tests"]\n'
)
_SYMLINK_CONFIG_FIXTURE: dict[str, Any] = {
    "files": {
        "project/project.godot": "config_version=5\n",
        "shared/gd-tools.toml": "[test]\nretries = 4\n",
    },
    "symlinks": {"project/gd-tools.toml": "../shared/gd-tools.toml"},
}
_SYMLINK_PROJECT_GODOT_FIXTURE: dict[str, Any] = {
    "files": {
        "project/real.godot": "config_version=5\n",
        "project/gd-tools.toml": "",
    },
    "dirs": ["project/sub/deep", *_CLEAN_DIRS],
    "symlinks": {"project/project.godot": "real.godot"},
}
_SYMLINK_PROJECT_DIR_FIXTURE: dict[str, Any] = {
    "files": {
        "realproject/project.godot": "config_version=5\n",
        "realproject/gd-tools.toml": "[test]\nretries = 1\n",
    },
    "dirs": ["outside"],
    "symlinks": {"outside/project": "../realproject"},
}
_SYMLINK_PATHS_FIXTURE: dict[str, Any] = {
    "files": {
        "project/project.godot": "config_version=5\n",
        "project/gd-tools.toml": _SYMLINK_PATHS_TOML,
        "project/real_bin": "#!/bin/sh\n",
    },
    "dirs": [
        "project/real_tests",
        "project/real_exclude",
        "project/outdir",
    ],
    "symlinks": {
        "project/link_bin": "real_bin",
        "project/link_tests": "real_tests",
        "project/link_exclude": "real_exclude",
        "project/outlink": "outdir",
    },
}
_SYMLINK_SCHEMA_BLOCKER_FIXTURE: dict[str, Any] = {
    "files": {"blocker": "not a directory\n"},
    "symlinks": {"link-blocker": "blocker"},
}


def _serialize_json(data: Any) -> bytes:
    """Serialize deterministic JSON with a trailing newline."""
    return (
        json.dumps(
            data,
            indent=2,
            sort_keys=True,
            ensure_ascii=False,
        )
        + "\n"
    ).encode("utf-8")


def _sha256_bytes(data: bytes) -> str:
    """Return the SHA-256 hex digest of bytes."""
    return hashlib.sha256(data).hexdigest()


def _compare(
    stdout: str = "exact",
    stderr: str = "ignore",
) -> dict[str, str]:
    """Build a per-surface comparison strictness description."""
    return {
        "exit_code": "exact",
        "stdout": stdout,
        "stderr": stderr,
    }


def _project_fixture_with_config(toml: str) -> dict[str, Any]:
    """Return a fixture with one project root and a gd-tools.toml."""
    return {
        "files": {
            "project/project.godot": "config_version=5\n",
            "project/gd-tools.toml": toml,
        }
    }


def _clean_project_fixture_with_config(toml: str) -> dict[str, Any]:
    """Return a clean default-path project fixture with a config file."""
    return {
        "files": {
            "project/project.godot": "config_version=5\n",
            "project/gd-tools.toml": toml,
        },
        "dirs": list(_CLEAN_DIRS),
    }


def _vector(
    vector_id: str,
    category: str,
    description: str,
    argv: list[str],
    compare: dict[str, str],
    *,
    fixture: dict[str, Any] | None = None,
    cwd: str = ".",
    expected_files: list[str] | None = None,
) -> dict[str, Any]:
    """Declare one CLI contract vector specification."""
    spec: dict[str, Any] = {
        "id": vector_id,
        "category": category,
        "description": description,
        "fixture": fixture or {},
        "cwd": cwd,
        "argv": argv,
        "compare": compare,
    }
    if expected_files:
        spec["expected_files"] = expected_files
    return spec


def _cli_vector_specs() -> tuple[dict[str, Any], ...]:
    """Return the full ordered CLI contract vector matrix."""
    exact = _compare()
    exact_stderr = _compare(stderr="exact")
    local_json_error = _compare(stdout="exact", stderr="exit_only")
    human = _compare(stdout="exit_only", stderr="exit_only")
    valid_project = _project_fixture_with_config(_VALID_CONFIG_TOML)
    return (
        _vector(
            "config_show_json_defaults",
            "config_show",
            "config show --json renders default configuration JSON.",
            ["config", "show", "--json"],
            exact,
            fixture=_PROJECT_FIXTURE,
            cwd="project",
        ),
        _vector(
            "config_show_toml_valid",
            "config_show",
            "config show --format toml writes normalized TOML.",
            ["config", "show", "--format", "toml"],
            exact,
            fixture=valid_project,
            cwd="project",
        ),
        _vector(
            "config_show_json_valid",
            "config_show",
            "config show --json renders every configured field.",
            ["config", "show", "--json"],
            exact,
            fixture=valid_project,
            cwd="project",
        ),
        _vector(
            "config_show_human_default",
            "config_show",
            "config show renders a human table in default mode.",
            ["config", "show"],
            human,
            fixture=_PROJECT_FIXTURE,
            cwd="project",
        ),
        _vector(
            "config_show_conflict_human",
            "config_show",
            "--format and --json are mutually exclusive with exit 2.",
            ["config", "show", "--format", "toml", "--json"],
            human,
            fixture=valid_project,
            cwd="project",
        ),
        _vector(
            "config_show_conflict_root_json",
            "config_show",
            "Root --json wraps option conflicts in an error envelope.",
            ["--json", "config", "show", "--format", "toml", "--json"],
            exact,
            fixture=valid_project,
            cwd="project",
        ),
        _vector(
            "config_show_invalid_toml_root_json",
            "config_show",
            "Invalid TOML load failure is an exit-2 error envelope.",
            ["--json", "config", "show"],
            exact,
            fixture=_project_fixture_with_config(_INVALID_TOML),
            cwd="project",
        ),
        _vector(
            "config_show_invalid_config_root_json",
            "config_show",
            "Schema load failure is an exit-2 error envelope.",
            ["--json", "config", "show"],
            exact,
            fixture=_project_fixture_with_config(_UNKNOWN_KEY_TOML),
            cwd="project",
        ),
        _vector(
            "config_show_invalid_toml_local_json",
            "config_show",
            "Command-local --json never emits a root envelope.",
            ["config", "show", "--json"],
            local_json_error,
            fixture=_project_fixture_with_config(_INVALID_TOML),
            cwd="project",
        ),
        _vector(
            "config_show_root_json_table",
            "config_show",
            "Root --json routes the human table to stderr.",
            ["--json", "config", "show"],
            exact,
            fixture=_PROJECT_FIXTURE,
            cwd="project",
        ),
        _vector(
            "config_show_coercion_json",
            "config_show",
            "Pydantic coercions are visible in config show JSON.",
            ["config", "show", "--json"],
            exact,
            fixture=_project_fixture_with_config(_COERCION_TOML),
            cwd="project",
        ),
        _vector(
            "config_show_explicit_project_json",
            "config_show",
            "Explicit valid --project resolves from outside the project.",
            ["--project", "../project", "config", "show", "--json"],
            exact,
            fixture={
                "files": {
                    "project/project.godot": "config_version=5\n",
                    "project/gd-tools.toml": _VALID_CONFIG_TOML,
                },
                "dirs": ["outside"],
            },
            cwd="outside",
        ),
        _vector(
            "config_show_explicit_invalid_root_json",
            "config_show",
            "Explicit --project without project.godot fails with exit 2.",
            ["--json", "--project", "project", "config", "show"],
            exact,
            fixture={"dirs": ["project"]},
        ),
        _vector(
            "config_show_cwd_outside_root_json",
            "config_show",
            "config show outside any project root fails with exit 2.",
            ["--json", "config", "show"],
            exact,
        ),
        _vector(
            "config_validate_missing_config_root_json",
            "config_validate",
            "Missing config validates defaults with path warnings.",
            ["--json", "config", "validate"],
            exact,
            fixture=_PROJECT_FIXTURE,
            cwd="project",
        ),
        _vector(
            "config_validate_missing_config_human",
            "config_validate",
            "Missing config human validation exits 0 with warnings.",
            ["config", "validate"],
            human,
            fixture=_PROJECT_FIXTURE,
            cwd="project",
        ),
        _vector(
            "config_validate_clean_valid_root_json",
            "config_validate",
            "Empty TOML with existing default paths has no warnings.",
            ["--json", "config", "validate"],
            exact,
            fixture=_clean_project_fixture_with_config(""),
            cwd="project",
        ),
        _vector(
            "config_validate_partial_valid_root_json",
            "config_validate",
            "Partial TOML validates and reports ordered path warnings.",
            ["--json", "config", "validate"],
            exact,
            fixture={
                "files": {
                    "project/project.godot": "config_version=5\n",
                    "project/gd-tools.toml": _PARTIAL_VALID_TOML,
                },
                "dirs": ["project/tests", "project/addons"],
            },
            cwd="project",
        ),
        _vector(
            "config_validate_invalid_toml_root_json",
            "config_validate",
            "Invalid TOML exits 1 with schema_errors in envelope.",
            ["--json", "config", "validate"],
            exact,
            fixture=_project_fixture_with_config(_INVALID_TOML),
            cwd="project",
        ),
        _vector(
            "config_validate_invalid_toml_human",
            "config_validate",
            "Invalid TOML human validation exits 1.",
            ["config", "validate"],
            human,
            fixture=_project_fixture_with_config(_INVALID_TOML),
            cwd="project",
        ),
        _vector(
            "config_validate_gut_root_json",
            "config_validate",
            "test.runtime=gut exits 2 with the migration message.",
            ["--json", "config", "validate"],
            exact,
            fixture=_project_fixture_with_config(_GUT_TOML),
            cwd="project",
        ),
        _vector(
            "config_validate_gut_human",
            "config_validate",
            "test.runtime=gut human validation exits 2.",
            ["config", "validate"],
            human,
            fixture=_project_fixture_with_config(_GUT_TOML),
            cwd="project",
        ),
        _vector(
            "config_validate_unknown_nested_key_root_json",
            "config_validate",
            "Unknown nested key exits 1 with valid-key guidance.",
            ["--json", "config", "validate"],
            exact,
            fixture=_project_fixture_with_config(_UNKNOWN_KEY_TOML),
            cwd="project",
        ),
        _vector(
            "config_validate_unknown_top_level_key_root_json",
            "config_validate",
            "Unknown top-level key exits 1 with valid-key guidance.",
            ["--json", "config", "validate"],
            exact,
            fixture=_project_fixture_with_config(_UNKNOWN_TOP_TOML),
            cwd="project",
        ),
        _vector(
            "config_validate_schema_key_root_json",
            "config_validate",
            "Top-level $schema is accepted and numeric coercion works.",
            ["--json", "config", "validate"],
            exact,
            fixture=_clean_project_fixture_with_config(_SCHEMA_KEY_TOML),
            cwd="project",
        ),
        _vector(
            "config_validate_coverage_format_root_json",
            "config_validate",
            "Invalid coverage format exits 1 with schema error.",
            ["--json", "config", "validate"],
            exact,
            fixture=_project_fixture_with_config(_COVERAGE_FORMAT_TOML),
            cwd="project",
        ),
        _vector(
            "config_validate_coverage_min_percent_root_json",
            "config_validate",
            "Out-of-range coverage min_percent exits 1.",
            ["--json", "config", "validate"],
            exact,
            fixture=_project_fixture_with_config(_COVERAGE_MIN_TOML),
            cwd="project",
        ),
        _vector(
            "config_validate_type_errors_root_json",
            "config_validate",
            "Type coercion failures exit 1 in schema order.",
            ["--json", "config", "validate"],
            exact,
            fixture=_project_fixture_with_config(_TYPE_ERROR_TOML),
            cwd="project",
        ),
        _vector(
            "config_validate_fractional_int_root_json",
            "config_validate",
            "Fractional int coercion failure exits 1.",
            ["--json", "config", "validate"],
            exact,
            fixture=_project_fixture_with_config(
                "[test]\nretries = 2.5\n"
            ),
            cwd="project",
        ),
        _vector(
            "config_validate_tags_string_root_json",
            "config_validate",
            "A string for a list field exits 1.",
            ["--json", "config", "validate"],
            exact,
            fixture=_project_fixture_with_config(
                '[test]\ntags = "unit"\n'
            ),
            cwd="project",
        ),
        _vector(
            "config_validate_unicode_warning_root_json",
            "config_validate",
            "UTF-8 envelope preserves unicode warning bytes.",
            ["--json", "config", "validate"],
            exact,
            fixture=_clean_project_fixture_with_config(_UNICODE_TOML),
            cwd="project",
        ),
        _vector(
            "config_validate_missing_root_root_json",
            "config_validate",
            "Missing project root exits 2 with ConfigError envelope.",
            ["--json", "config", "validate"],
            exact,
        ),
        _vector(
            "config_validate_missing_root_human",
            "config_validate",
            "Missing project root human validation exits 2.",
            ["config", "validate"],
            human,
        ),
        _vector(
            "config_validate_explicit_invalid_project_root_json",
            "config_validate",
            "Explicit --project without project.godot exits 2.",
            ["--json", "--project", "project", "config", "validate"],
            exact,
            fixture={"dirs": ["project"]},
        ),
        _vector(
            "config_validate_explicit_project_file_root_json",
            "config_validate",
            "A file passed to --project is a root parse error.",
            [
                "--json",
                "--project",
                "projectfile",
                "config",
                "validate",
            ],
            exact,
            fixture={"files": {"projectfile": "not a directory\n"}},
        ),
        _vector(
            "config_validate_explicit_valid_project_root_json",
            "config_validate",
            "Explicit valid --project and root --json resolve upward.",
            ["--project", "../project", "--json", "config", "validate"],
            exact,
            fixture={
                "files": {
                    "project/project.godot": "config_version=5\n",
                },
                "dirs": ["outside", *_CLEAN_DIRS],
            },
            cwd="outside",
        ),
        _vector(
            "config_validate_upward_root_json",
            "config_validate",
            "Project root is discovered upward from nested cwd.",
            ["--json", "config", "validate"],
            exact,
            fixture={
                "files": {
                    "project/project.godot": "config_version=5\n",
                },
                "dirs": ["project/sub/deep", *_CLEAN_DIRS],
            },
            cwd="project/sub/deep",
        ),
        _vector(
            "config_schema_stdout",
            "config_schema",
            "config schema writes deterministic schema JSON plus newline.",
            ["config", "schema"],
            exact,
        ),
        _vector(
            "config_schema_output_nested",
            "config_schema",
            "config schema --output creates missing parent directories.",
            [
                "config",
                "schema",
                "--output",
                "out/nested/schema.json",
            ],
            human,
            expected_files=["out/nested/schema.json"],
        ),
        _vector(
            "config_schema_output_failure",
            "config_schema",
            "Unwritable schema output path exits 2.",
            [
                "config",
                "schema",
                "--output",
                "blocker/schema.json",
            ],
            human,
            fixture={"files": {"blocker": "not a directory\n"}},
        ),
        _vector(
            "config_schema_output_root_json",
            "config_schema",
            "Root --json includes schema data and writes -o output.",
            [
                "--json",
                "config",
                "schema",
                "-o",
                "out/schema.json",
            ],
            exact,
            expected_files=["out/schema.json"],
        ),
        _vector(
            "root_help",
            "root_cli",
            "--help exits 0 with human help output.",
            ["--help"],
            human,
        ),
        _vector(
            "config_help",
            "root_cli",
            "config --help dispatches lazy command help.",
            ["config", "--help"],
            human,
        ),
        _vector(
            "root_unknown_command_human",
            "root_cli",
            "Unknown command in human mode exits 2.",
            ["bogus"],
            human,
        ),
        _vector(
            "root_unknown_command_json",
            "root_cli",
            "Unknown command with root --json emits envelope.",
            ["--json", "bogus"],
            exact,
        ),
        _vector(
            "root_unknown_option_json",
            "root_cli",
            "Unknown root option with --json emits envelope.",
            ["--json", "--bogus", "config"],
            exact,
        ),
        _vector(
            "root_missing_option_value_json",
            "root_cli",
            "Missing option value before command is a parse envelope.",
            ["--json", "--project"],
            exact,
        ),
        _vector(
            "root_project_missing_dir_json",
            "root_cli",
            "Missing --project directory is a root parse envelope.",
            ["--json", "--project", "missing", "config", "show"],
            exact,
        ),
        _vector(
            "root_verbose_quiet_conflict_human",
            "root_cli",
            "-v and -q are mutually exclusive with exit 2.",
            ["--verbose", "--quiet", "config", "show"],
            human,
            fixture=_PROJECT_FIXTURE,
            cwd="project",
        ),
        _vector(
            "root_verbose_quiet_conflict_json",
            "root_cli",
            "-v/-q conflict in root JSON mode emits envelope.",
            ["--json", "-v", "-q", "config", "show"],
            exact,
            fixture=_PROJECT_FIXTURE,
            cwd="project",
        ),
        _vector(
            "root_verbose_json",
            "root_cli",
            "Root -v leaves config show --json output strict.",
            ["-v", "config", "show", "--json"],
            exact,
            fixture=_PROJECT_FIXTURE,
            cwd="project",
        ),
        _vector(
            "root_quiet_json",
            "root_cli",
            "Root -q leaves config show --json output strict.",
            ["-q", "config", "show", "--json"],
            exact,
            fixture=_PROJECT_FIXTURE,
            cwd="project",
        ),
        _vector(
            "root_quiet_stderr_empty",
            "root_cli",
            "Root -q config show --json keeps stdout/stderr strict.",
            ["-q", "config", "show", "--json"],
            exact_stderr,
            fixture=_PROJECT_FIXTURE,
            cwd="project",
        ),
        _vector(
            "config_no_subcommand",
            "root_cli",
            "config without a subcommand prints help and exits.",
            ["config"],
            human,
        ),
        _vector(
            "config_unknown_subcommand_json",
            "root_cli",
            "Unknown config subcommand emits envelope exit 2.",
            ["--json", "config", "bogus"],
            exact,
        ),
        _vector(
            "command_local_json_unknown_option",
            "root_cli",
            "Command-local --json on validate is a usage error.",
            ["config", "validate", "--json"],
            local_json_error,
        ),
        _vector(
            "config_show_runtime_string_root_json",
            "config_show",
            "Non-native string runtime fails config show with envelope.",
            ["--json", "config", "show"],
            exact,
            fixture=_project_fixture_with_config(_RUNTIME_PYTHON_TOML),
            cwd="project",
        ),
        _vector(
            "config_show_runtime_int_root_json",
            "config_show",
            "Non-string runtime fails config show with envelope.",
            ["--json", "config", "show"],
            exact,
            fixture=_project_fixture_with_config(_RUNTIME_INT_TOML),
            cwd="project",
        ),
        _vector(
            "config_show_repr_error_root_json",
            "config_show",
            "Show summary preserves Python repr quotes and controls.",
            ["--json", "config", "show"],
            exact,
            fixture=_project_fixture_with_config(_REPR_ERROR_TOML),
            cwd="project",
        ),
        _vector(
            "config_show_symlinked_config_root_json",
            "config_show",
            "Symlinked gd-tools.toml is followed like Path.is_file.",
            ["--json", "config", "show"],
            exact,
            fixture=_SYMLINK_CONFIG_FIXTURE,
            cwd="project",
        ),
        _vector(
            "config_show_symlinked_project_dir_root_json",
            "config_show",
            "Symlinked --project directory is accepted.",
            ["--json", "--project", "project", "config", "show"],
            exact,
            fixture=_SYMLINK_PROJECT_DIR_FIXTURE,
            cwd="outside",
        ),
        _vector(
            "config_show_format_eq_root_json",
            "config_show",
            "--format=toml is parsed as a long option.",
            ["--json", "config", "show", "--format=toml"],
            exact,
            fixture=_PROJECT_FIXTURE,
            cwd="project",
        ),
        _vector(
            "config_show_format_eq_toml_human",
            "config_show",
            "--format=toml human output exits 0.",
            ["config", "show", "--format=toml"],
            human,
            fixture=_PROJECT_FIXTURE,
            cwd="project",
        ),
        _vector(
            "config_show_format_eq_invalid_root_json",
            "config_show",
            "Invalid --format= value reports BadParameter.",
            ["--json", "config", "show", "--format=json"],
            exact,
            fixture=_PROJECT_FIXTURE,
            cwd="project",
        ),
        _vector(
            "config_show_format_eq_empty_root_json",
            "config_show",
            "Empty --format= value reports BadParameter.",
            ["--json", "config", "show", "--format="],
            exact,
            fixture=_PROJECT_FIXTURE,
            cwd="project",
        ),
        _vector(
            "config_show_dashdash_extra_root_json",
            "config_show",
            "-- on show makes a following flag an extra argument.",
            ["--json", "config", "show", "--", "--json"],
            exact,
            fixture=_PROJECT_FIXTURE,
            cwd="project",
        ),
        _vector(
            "config_show_dashdash_only_human",
            "config_show",
            "Bare -- on show is accepted and exits 0.",
            ["config", "show", "--"],
            human,
            fixture=_PROJECT_FIXTURE,
            cwd="project",
        ),
        _vector(
            "config_show_missing_format_value_human",
            "config_show",
            "Missing --format value exits 2 with BadOptionUsage.",
            ["config", "show", "--format"],
            human,
            fixture=_PROJECT_FIXTURE,
            cwd="project",
        ),
        _vector(
            "config_show_h_unknown_root_json",
            "config_show",
            "-h is not a help alias on show.",
            ["--json", "config", "show", "-h"],
            exact,
        ),
        _vector(
            "config_validate_runtime_string_root_json",
            "config_validate",
            "Non-native string runtime exits 1 in validate data.",
            ["--json", "config", "validate"],
            exact,
            fixture=_project_fixture_with_config(_RUNTIME_PYTHON_TOML),
            cwd="project",
        ),
        _vector(
            "config_validate_runtime_int_root_json",
            "config_validate",
            "Non-string runtime exits 1 in validate data.",
            ["--json", "config", "validate"],
            exact,
            fixture=_project_fixture_with_config(_RUNTIME_INT_TOML),
            cwd="project",
        ),
        _vector(
            "config_validate_non_table_sections_root_json",
            "config_validate",
            "Non-table sections report ordered model_type errors.",
            ["--json", "config", "validate"],
            exact,
            fixture=_project_fixture_with_config(_NON_TABLE_SECTIONS_TOML),
            cwd="project",
        ),
        _vector(
            "config_validate_symlinked_project_godot_root_json",
            "config_validate",
            "Upward search accepts symlinked project.godot.",
            ["--json", "config", "validate"],
            exact,
            fixture=_SYMLINK_PROJECT_GODOT_FIXTURE,
            cwd="project/sub/deep",
        ),
        _vector(
            "config_validate_symlinked_paths_root_json",
            "config_validate",
            "Configured binary, dirs, and output parent follow symlinks.",
            ["--json", "config", "validate"],
            exact,
            fixture=_SYMLINK_PATHS_FIXTURE,
            cwd="project",
        ),
        _vector(
            "config_validate_dashdash_root_json",
            "config_validate",
            "Bare -- on validate is accepted.",
            ["--json", "config", "validate", "--"],
            exact,
            fixture=_clean_project_fixture_with_config(""),
            cwd="project",
        ),
        _vector(
            "config_validate_h_unknown_root_json",
            "config_validate",
            "-h is not a help alias on validate.",
            ["--json", "config", "validate", "-h"],
            exact,
        ),
        _vector(
            "config_schema_output_eq_human",
            "config_schema",
            "--output=PATH writes schema output.",
            ["config", "schema", "--output=out/schema.json"],
            human,
            expected_files=["out/schema.json"],
        ),
        _vector(
            "config_schema_o_attached_human",
            "config_schema",
            "Attached -oPATH writes schema output.",
            ["config", "schema", "-oout/schema.json"],
            human,
            expected_files=["out/schema.json"],
        ),
        _vector(
            "config_schema_symlink_blocker_human",
            "config_schema",
            "Symlinked parent file still blocks schema output.",
            ["config", "schema", "--output", "link-blocker/schema.json"],
            human,
            fixture=_SYMLINK_SCHEMA_BLOCKER_FIXTURE,
        ),
        _vector(
            "config_schema_dashdash_extra_root_json",
            "config_schema",
            "-- makes following schema options extra arguments.",
            ["--json", "config", "schema", "--", "-o", "x.json"],
            exact,
        ),
        _vector(
            "config_schema_h_unknown_root_json",
            "config_schema",
            "-h is not a help alias on schema.",
            ["--json", "config", "schema", "-h"],
            exact,
        ),
        _vector(
            "config_schema_missing_output_value_human",
            "config_schema",
            "Missing --output value exits 2.",
            ["config", "schema", "--output"],
            human,
        ),
        _vector(
            "root_project_eq_root_json",
            "root_cli",
            "Root --project=DIR resolves explicit projects.",
            ["--json", "--project=../project", "config", "show"],
            exact,
            fixture={
                **_project_fixture_with_config("[test]\nretries = 1\n"),
                "dirs": ["outside"],
            },
            cwd="outside",
        ),
        _vector(
            "root_attached_project_short_command_json",
            "root_cli",
            "Attached -pDIR with command-local --json emits config JSON.",
            ["-p../project", "config", "show", "--json"],
            exact,
            fixture={
                **_project_fixture_with_config("[test]\nretries = 1\n"),
                "dirs": ["outside"],
            },
            cwd="outside",
        ),
        _vector(
            "root_combined_short_project_root_json",
            "root_cli",
            "Combined -vpDIR consumes the attached project path.",
            ["--json", "-vp../project", "config", "show"],
            exact,
            fixture={
                **_project_fixture_with_config("[test]\nretries = 1\n"),
                "dirs": ["outside"],
            },
            cwd="outside",
        ),
        _vector(
            "root_project_eq_empty_root_json",
            "root_cli",
            "Empty --project= value fails BadParameter.",
            ["--json", "--project=", "config", "show"],
            exact,
        ),
        _vector(
            "root_project_eq_missing_root_json",
            "root_cli",
            "Missing --project= directory fails BadParameter.",
            ["--json", "--project=missing", "config", "show"],
            exact,
        ),
        _vector(
            "root_missing_short_p_value_root_json",
            "root_cli",
            "Missing -p value reports option name -p.",
            ["--json", "-p"],
            exact,
        ),
        _vector(
            "root_h_unknown_root_json",
            "root_cli",
            "Root -h is an unknown option in JSON mode.",
            ["--json", "-h"],
            exact,
        ),
        _vector(
            "root_h_unknown_human",
            "root_cli",
            "Root -h is an unknown option in human mode.",
            ["-h"],
            human,
        ),
        _vector(
            "root_json_eq_human",
            "root_cli",
            "Flag with an attached value reports BadOptionUsage.",
            ["--json=x", "config", "show"],
            human,
        ),
        _vector(
            "root_dashdash_config_show_json",
            "root_cli",
            "Root -- ends options and runs config show --json.",
            ["--", "config", "show", "--json"],
            exact,
            fixture=_PROJECT_FIXTURE,
            cwd="project",
        ),
        _vector(
            "root_dashdash_help_human",
            "root_cli",
            "Click reparses -- followed by --help as help.",
            ["--", "--help"],
            human,
        ),
        _vector(
            "root_dashdash_only_human",
            "root_cli",
            "Bare root -- exits 2 with Missing command.",
            ["--"],
            human,
        ),
        _vector(
            "root_dashdash_before_json_root_json",
            "root_cli",
            "-- then --json makes --json an unknown command.",
            ["--", "--json", "config", "show"],
            exact,
        ),
        _vector(
            "config_dashdash_show_json",
            "root_cli",
            "Config group -- ends options and runs show --json.",
            ["config", "--", "show", "--json"],
            exact,
            fixture=_PROJECT_FIXTURE,
            cwd="project",
        ),
        _vector(
            "config_h_unknown_root_json",
            "root_cli",
            "-h is not a help alias on config.",
            ["--json", "config", "-h"],
            exact,
        ),
        _vector(
            "config_dashdash_only_human",
            "root_cli",
            "Bare -- on config group exits 2.",
            ["config", "--"],
            human,
        ),
    )


def materialize_fixture(work: Path, fixture: dict[str, Any]) -> None:
    """Materialize a declarative fixture below ``work``."""
    for rel in fixture.get("dirs", []):
        (work / rel).mkdir(parents=True, exist_ok=True)
    for rel, content in fixture.get("files", {}).items():
        path = work / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    for rel, target in fixture.get("symlinks", {}).items():
        path = work / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        os.symlink(target, path)
    for rel in fixture.get("executables", []):
        path = work / rel
        if path.is_file():
            os.chmod(path, 0o755)


def normalize_output(data: bytes, temp_base: Path) -> str:
    """Decode and normalize captured stdout/stderr bytes."""
    return normalize_text(
        data.decode("utf-8", errors="surrogateescape"),
        temp_dirs=(temp_base,),
    )


def _invoke_snapshot_cli(
    argv: list[str],
    cwd: Path,
    temp_base: Path,
) -> dict[str, Any]:
    """Invoke the pinned snapshot CLI with isolated streams."""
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
    return {
        "exit_code": result.exit_code,
        "stdout": normalize_output(result.stdout_bytes, temp_base),
        "stderr": normalize_output(result.stderr_bytes, temp_base),
    }


def _capture_cli_vector(spec: dict[str, Any]) -> dict[str, Any]:
    """Capture one CLI vector from the pinned snapshot."""
    with tempfile.TemporaryDirectory() as tmp:
        temp_base = Path(tmp).resolve()
        work = temp_base / "work"
        work.mkdir()
        fixture = spec.get("fixture", {})
        materialize_fixture(work, fixture)
        cwd_rel = spec.get("cwd", ".")
        cwd = work if cwd_rel == "." else work / cwd_rel
        expected = _invoke_snapshot_cli(spec["argv"], cwd, temp_base)
        expected_files: dict[str, str] = {}
        for rel in spec.get("expected_files", []):
            data = (work / rel).read_bytes()
            expected_files[rel] = normalize_output(data, temp_base)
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
        return record


def _describe_exception(
    exc: BaseException,
    temp_base: Path,
) -> dict[str, Any]:
    """Describe a captured exception deterministically."""
    hint = getattr(exc, "hint", None)
    return {
        "type": type(exc).__name__,
        "exit_code": getattr(exc, "exit_code", None),
        "message": normalize_text(
            str(exc), temp_dirs=(temp_base,)
        ),
        "hint": (
            normalize_text(str(hint), temp_dirs=(temp_base,))
            if hint is not None
            else None
        ),
    }


def _capture_defaults_model() -> dict[str, Any]:
    """Capture the default GdToolsConfig model dump."""
    return {
        "id": "defaults_model",
        "description": (
            "GdToolsConfig() defaults and every section field value."
        ),
        "source": "gd_tools.config.GdToolsConfig()",
        "status": "ok",
        "config": GdToolsConfig().model_dump(mode="json"),
        "error": None,
    }


def _capture_config_load_case(spec: dict[str, Any]) -> dict[str, Any]:
    """Capture one load_config observation."""
    toml = spec.get("toml")
    with tempfile.TemporaryDirectory() as tmp:
        temp_base = Path(tmp).resolve()
        work = temp_base / "work"
        project = work / "project"
        project.mkdir(parents=True)
        (project / "project.godot").write_text(
            "config_version=5\n", encoding="utf-8"
        )
        if toml is not None:
            (project / "gd-tools.toml").write_text(
                toml, encoding="utf-8"
            )
        record: dict[str, Any] = {
            "id": spec["id"],
            "description": spec["description"],
            "input_toml": toml,
        }
        try:
            config = load_config(project_root=project)
        except Exception as exc:  # noqa: BLE001 - captured contract
            record["status"] = "error"
            record["config"] = None
            record["error"] = _describe_exception(exc, temp_base)
        else:
            record["status"] = "ok"
            record["config"] = config.model_dump(mode="json")
            record["error"] = None
        return record


def _capture_config_format_case(
    case_id: str,
    description: str,
    *,
    toml: str | None,
    formatter: str,
) -> dict[str, Any]:
    """Capture format_config_json/toml output bytes as text."""
    with tempfile.TemporaryDirectory() as tmp:
        temp_base = Path(tmp).resolve()
        work = temp_base / "work"
        project = work / "project"
        project.mkdir(parents=True)
        (project / "project.godot").write_text(
            "config_version=5\n", encoding="utf-8"
        )
        if toml is None:
            config = GdToolsConfig()
        else:
            (project / "gd-tools.toml").write_text(
                toml, encoding="utf-8"
            )
            config = load_config(project_root=project)
        if formatter == "json":
            output = format_config_json(config)
        else:
            output = format_config_toml(config)
        return {
            "id": case_id,
            "description": description,
            "input_toml": toml,
            "format": formatter,
            "status": "ok",
            "output": normalize_text(
                output, temp_dirs=(temp_base,)
            ),
        }


def _capture_validate_paths_case(
    spec: dict[str, Any],
) -> dict[str, Any]:
    """Capture validate_paths warnings in declaration order."""
    toml = spec.get("toml")
    with tempfile.TemporaryDirectory() as tmp:
        temp_base = Path(tmp).resolve()
        work = temp_base / "work"
        work.mkdir()
        fixture = spec.get("fixture", {})
        materialize_fixture(work, fixture)
        project = work / "project"
        project.mkdir(parents=True, exist_ok=True)
        (project / "project.godot").write_text(
            "config_version=5\n", encoding="utf-8"
        )
        if toml is None:
            config = GdToolsConfig()
        else:
            (project / "gd-tools.toml").write_text(
                toml, encoding="utf-8"
            )
            config = load_config(project_root=project)
        warnings = [
            normalize_text(warning, temp_dirs=(temp_base,))
            for warning in validate_paths(config, project)
        ]
        return {
            "id": spec["id"],
            "description": spec["description"],
            "fixture": fixture,
            "input_toml": toml,
            "status": "ok",
            "warnings": warnings,
        }


def _capture_project_root_case(
    spec: dict[str, Any],
) -> dict[str, Any]:
    """Capture one find_project_root observation."""
    with tempfile.TemporaryDirectory() as tmp:
        temp_base = Path(tmp).resolve()
        work = temp_base / "work"
        work.mkdir()
        fixture = spec.get("fixture", {})
        materialize_fixture(work, fixture)
        cwd_rel = spec.get("cwd", ".")
        cwd = work if cwd_rel == "." else work / cwd_rel
        explicit = spec.get("explicit")
        previous_cwd = Path.cwd()
        set_explicit_project_root(None)
        try:
            os.chdir(cwd)
            if explicit is not None:
                set_explicit_project_root(Path(explicit))
            record: dict[str, Any] = {
                "id": spec["id"],
                "description": spec["description"],
                "fixture": fixture,
                "cwd": cwd_rel,
                "explicit": explicit,
            }
            try:
                root = find_project_root()
            except Exception as exc:  # noqa: BLE001 - captured contract
                record["status"] = "error"
                record["root"] = None
                record["error"] = _describe_exception(exc, temp_base)
            else:
                record["status"] = "ok"
                record["root"] = normalize_text(
                    str(root), temp_dirs=(temp_base,)
                )
                record["error"] = None
            return record
        finally:
            os.chdir(previous_cwd)
            set_explicit_project_root(None)


def _capture_discovery_case(spec: dict[str, Any]) -> dict[str, Any]:
    """Capture one file_discovery observation."""
    with tempfile.TemporaryDirectory() as tmp:
        temp_base = Path(tmp).resolve()
        work = temp_base / "work"
        work.mkdir()
        fixture = spec.get("fixture", {})
        materialize_fixture(work, fixture)
        cwd_rel = spec.get("cwd", ".")
        cwd = work if cwd_rel == "." else work / cwd_rel
        absolute = bool(spec.get("absolute", False))
        excludes = spec.get("excludes")
        previous_cwd = Path.cwd()
        original_walk = os.walk

        def sorted_walk(top: Any, *args: Any, **kwargs: Any):
            for root, dirs, files in original_walk(top, *args, **kwargs):
                dirs.sort()
                files.sort()
                yield root, dirs, files

        os.walk = sorted_walk
        try:
            os.chdir(cwd)

            def argument(rel: str) -> str:
                candidate = work / rel
                if absolute:
                    return str(candidate)
                return os.path.relpath(candidate, cwd)

            if spec["mode"] == "many":
                raw_paths = [argument(rel) for rel in spec["paths"]]
                found = discover_gd_files_many(
                    raw_paths, excludes=excludes
                )
                recorded_paths = [
                    normalize_text(path, temp_dirs=(temp_base,))
                    for path in raw_paths
                ]
            else:
                raw_path = argument(spec["path"])
                found = discover_gd_files(
                    raw_path, excludes=excludes
                )
                recorded_paths = normalize_text(
                    raw_path, temp_dirs=(temp_base,)
                )
        finally:
            os.walk = original_walk
            os.chdir(previous_cwd)
        return {
            "id": spec["id"],
            "description": spec["description"],
            "fixture": fixture,
            "cwd": cwd_rel,
            "mode": spec["mode"],
            "path_arguments": recorded_paths,
            "excludes": excludes,
            "status": "ok",
            "files": [
                normalize_text(path, temp_dirs=(temp_base,))
                for path in found
            ],
        }


_CONFIG_LOAD_SPECS: tuple[dict[str, Any], ...] = (
    {
        "id": "load_missing_config",
        "description": (
            "A missing gd-tools.toml yields default configuration."
        ),
        "toml": None,
    },
    {
        "id": "load_empty_toml",
        "description": "An empty TOML file yields default values.",
        "toml": "",
    },
    {
        "id": "load_partial_valid",
        "description": (
            "A partial TOML file overrides only declared fields."
        ),
        "toml": "[test]\nretries = 3\n",
    },
    {
        "id": "load_full_valid",
        "description": "Every configuration field round-trips.",
        "toml": _VALID_CONFIG_TOML,
    },
    {
        "id": "load_unknown_top_level_key",
        "description": "Unknown top-level keys are rejected.",
        "toml": _UNKNOWN_TOP_TOML,
    },
    {
        "id": "load_schema_key_allowed",
        "description": "Top-level $schema is accepted and removed.",
        "toml": _SCHEMA_KEY_TOML,
    },
    {
        "id": "load_invalid_toml",
        "description": "Malformed TOML produces ConfigError.",
        "toml": _INVALID_TOML,
    },
    {
        "id": "load_runtime_gut",
        "description": "test.runtime=gut is rejected with guidance.",
        "toml": _GUT_TOML,
    },
    {
        "id": "load_coverage_invalid_format",
        "description": "Invalid coverage format is rejected.",
        "toml": _COVERAGE_FORMAT_TOML,
    },
    {
        "id": "load_coverage_min_percent_low",
        "description": "Negative coverage min_percent is rejected.",
        "toml": "[coverage]\nmin_percent = -1\n",
    },
    {
        "id": "load_coverage_min_percent_high",
        "description": "min_percent above 100 is rejected.",
        "toml": _COVERAGE_MIN_TOML,
    },
    {
        "id": "load_type_coercions_valid",
        "description": (
            "Valid integer-to-float and float-to-int coercions."
        ),
        "toml": _COERCION_TOML,
    },
    {
        "id": "load_fractional_int_rejected",
        "description": "Fractional values are rejected for int fields.",
        "toml": "[test]\nretries = 2.5\n",
    },
    {
        "id": "load_bool_for_int_coerced",
        "description": (
            "Booleans coerce to ints under Pydantic non-strict validation."
        ),
        "toml": "[test]\nretries = true\n",
    },
    {
        "id": "load_tags_string_rejected",
        "description": "A string is rejected for a list field.",
        "toml": '[test]\ntags = "unit"\n',
    },
    {
        "id": "load_unknown_nested_key",
        "description": "Unknown keys in sections are rejected.",
        "toml": _UNKNOWN_KEY_TOML,
    },
    {
        "id": "load_runtime_python_rejected",
        "description": "Non-native runtime strings are literal errors.",
        "toml": _RUNTIME_PYTHON_TOML,
    },
    {
        "id": "load_runtime_int_rejected",
        "description": "Non-string runtime values are literal errors.",
        "toml": _RUNTIME_INT_TOML,
    },
    {
        "id": "load_non_table_sections",
        "description": "Every section rejects non-table values in field order.",
        "toml": _NON_TABLE_SECTIONS_TOML,
    },
    {
        "id": "load_repr_quotes_controls",
        "description": "Error input_value preserves Python repr rules.",
        "toml": _REPR_ERROR_TOML,
    },
)

_PROJECT_ROOT_SPECS: tuple[dict[str, Any], ...] = (
    {
        "id": "upward_from_nested_cwd",
        "description": "Project root is found upward from nested cwd.",
        "fixture": {
            "files": {"project/project.godot": "config_version=5\n"},
            "dirs": ["project/a/b"],
        },
        "cwd": "project/a/b",
    },
    {
        "id": "cwd_outside_project",
        "description": "cwd outside any project raises ConfigError.",
        "fixture": {
            "files": {"project/project.godot": "config_version=5\n"},
            "dirs": ["outside"],
        },
        "cwd": "outside",
    },
    {
        "id": "explicit_valid_overrides_cwd",
        "description": (
            "Explicit relative --project resolves and overrides cwd."
        ),
        "fixture": {
            "files": {"project/project.godot": "config_version=5\n"},
            "dirs": ["outside"],
        },
        "cwd": "outside",
        "explicit": "../project",
    },
    {
        "id": "explicit_missing_project_godot",
        "description": (
            "Explicit directory without project.godot raises."
        ),
        "fixture": {"dirs": ["empty"]},
        "cwd": ".",
        "explicit": "empty",
    },
    {
        "id": "upward_symlinked_project_godot",
        "description": (
            "Upward search follows a symlinked project.godot."
        ),
        "fixture": {
            "files": {
                "project/real.godot": "config_version=5\n"
            },
            "dirs": ["project/a/b"],
            "symlinks": {"project/project.godot": "real.godot"},
        },
        "cwd": "project/a/b",
    },
    {
        "id": "explicit_symlinked_project_godot",
        "description": (
            "Explicit --project accepts a symlinked project.godot."
        ),
        "fixture": {
            "files": {
                "project/real.godot": "config_version=5\n"
            },
            "dirs": ["outside"],
            "symlinks": {"project/project.godot": "real.godot"},
        },
        "cwd": "outside",
        "explicit": "../project",
    },
)

_DISCOVERY_SPECS: tuple[dict[str, Any], ...] = (
    {
        "id": "bare_name_any_depth",
        "description": (
            "Bare excludes prune matching directory names at any depth."
        ),
        "fixture": {
            "files": {
                "search/keep/root.gd": "extends Node\n",
                "search/addons/top.gd": "extends Node\n",
                "search/nested/addons/deep.gd": "extends Node\n",
                "search/nested/keep.gd": "extends Node\n",
            }
        },
        "mode": "one",
        "path": "search",
        "excludes": ["addons"],
    },
    {
        "id": "path_prefix_relative_search_root",
        "description": (
            "Path-prefix excludes are relative to the search root."
        ),
        "fixture": {
            "files": {
                "search/main.gd": "extends Node\n",
                "search/vendor/a.gd": "extends Node\n",
                "search/vendor/deep/b.gd": "extends Node\n",
                "search/vendorx/c.gd": "extends Node\n",
                "search/src/vendor/d.gd": "extends Node\n",
            }
        },
        "mode": "one",
        "path": "search",
        "excludes": ["vendor/deep"],
    },
    {
        "id": "path_prefix_mixed_separators",
        "description": (
            "Backslash path-prefix excludes work on POSIX."
        ),
        "fixture": {
            "files": {
                "search/main.gd": "extends Node\n",
                "search/vendor/a.gd": "extends Node\n",
                "search/vendor/deep/b.gd": "extends Node\n",
                "search/vendorx/c.gd": "extends Node\n",
            }
        },
        "mode": "one",
        "path": "search",
        "excludes": ["vendor\\deep"],
    },
    {
        "id": "case_insensitive_gd",
        "description": (
            "The .gd suffix match is case-insensitive."
        ),
        "fixture": {
            "files": {
                "search/A.GD": "extends Node\n",
                "search/b.Gd": "extends Node\n",
                "search/c.gd": "extends Node\n",
                "search/not.gd.txt": "x\n",
                "search/README.md": "x\n",
            }
        },
        "mode": "one",
        "path": "search",
    },
    {
        "id": "hidden_paths_included",
        "description": (
            "Hidden paths are included unless explicitly excluded."
        ),
        "fixture": {
            "files": {
                "search/.hidden/inside.gd": "extends Node\n",
                "search/.dotfile.gd": "extends Node\n",
                "search/visible.gd": "extends Node\n",
            }
        },
        "mode": "one",
        "path": "search",
    },
    {
        "id": "hidden_dir_excluded_when_listed",
        "description": "A hidden directory exclude prunes the tree.",
        "fixture": {
            "files": {
                "search/.hidden/inside.gd": "extends Node\n",
                "search/.dotfile.gd": "extends Node\n",
                "search/visible.gd": "extends Node\n",
            }
        },
        "mode": "one",
        "path": "search",
        "excludes": [".hidden"],
    },
    {
        "id": "gitignore_contents_ignored",
        "description": (
            "Discovery ignores .gitignore contents and rules."
        ),
        "fixture": {
            "files": {
                "search/.gitignore": (
                    "ignored.gd\nignored_dir/\n"
                ),
                "search/ignored.gd": "extends Node\n",
                "search/ignored_dir/x.gd": "extends Node\n",
                "search/kept.gd": "extends Node\n",
            }
        },
        "mode": "one",
        "path": "search",
    },
    {
        "id": "symlinked_directories_not_followed",
        "description": (
            "Symlinked directories are not traversed by os.walk."
        ),
        "fixture": {
            "files": {
                "search/main.gd": "extends Node\n",
                "search/real/target.gd": "extends Node\n",
            },
            "symlinks": {"search/link": "real"},
        },
        "mode": "one",
        "path": "search",
    },
    {
        "id": "missing_path_empty",
        "description": "A missing search path yields no files.",
        "fixture": {},
        "mode": "one",
        "path": "missing",
    },
    {
        "id": "non_gd_empty_dir",
        "description": (
            "A directory with no .gd files yields no files."
        ),
        "fixture": {
            "files": {"search/readme.txt": "x\n"},
            "dirs": ["search/empty"],
        },
        "mode": "one",
        "path": "search",
    },
    {
        "id": "single_file_bare_parent_excluded",
        "description": (
            "A single file matching a bare parent directory is excluded."
        ),
        "fixture": {
            "files": {"search/vendor/a.gd": "extends Node\n"}
        },
        "cwd": "search",
        "mode": "one",
        "path": "search/vendor/a.gd",
        "excludes": ["vendor"],
    },
    {
        "id": "single_file_bare_parent_allowed",
        "description": (
            "A single file with unrelated excludes is returned."
        ),
        "fixture": {
            "files": {"search/vendor/a.gd": "extends Node\n"}
        },
        "cwd": "search",
        "mode": "one",
        "path": "search/vendor/a.gd",
        "excludes": ["other"],
    },
    {
        "id": "single_file_path_prefix_excluded",
        "description": (
            "A path-prefix exclude is anchored to cwd for single files."
        ),
        "fixture": {
            "files": {
                "single/vendor/deep/a.gd": "extends Node\n"
            }
        },
        "mode": "one",
        "path": "single/vendor/deep/a.gd",
        "excludes": ["single/vendor"],
    },
    {
        "id": "single_file_path_prefix_mixed_separator",
        "description": (
            "Mixed separators in single-file excludes are normalized."
        ),
        "fixture": {
            "files": {
                "single/vendor/deep/a.gd": "extends Node\n"
            }
        },
        "mode": "one",
        "path": "single/vendor/deep/a.gd",
        "excludes": ["single\\vendor"],
    },
    {
        "id": "single_file_prefix_boundary_not_matching",
        "description": (
            "Path-prefix matching respects path boundaries."
        ),
        "fixture": {
            "files": {
                "single/vendorx/a.gd": "extends Node\n"
            }
        },
        "mode": "one",
        "path": "single/vendorx/a.gd",
        "excludes": ["single/vendor"],
    },
    {
        "id": "single_file_absolute_outside_cwd_prefix",
        "description": (
            "Absolute outside-cwd single file matches parent segments."
        ),
        "fixture": {
            "files": {
                "single/vendor/deep/a.gd": "extends Node\n"
            },
            "dirs": ["outside"],
        },
        "cwd": "outside",
        "mode": "one",
        "path": "single/vendor/deep/a.gd",
        "absolute": True,
        "excludes": ["single/vendor"],
    },
    {
        "id": "single_file_absolute_outside_cwd_not_excluded",
        "description": (
            "Absolute outside-cwd single file with other excludes is kept."
        ),
        "fixture": {
            "files": {
                "single/vendor/deep/a.gd": "extends Node\n"
            },
            "dirs": ["outside"],
        },
        "cwd": "outside",
        "mode": "one",
        "path": "single/vendor/deep/a.gd",
        "absolute": True,
        "excludes": ["other/vendor"],
    },
    {
        "id": "single_file_non_gd",
        "description": (
            "A non-.gd single file path yields no files."
        ),
        "fixture": {"files": {"notes.txt": "x\n"}},
        "mode": "one",
        "path": "notes.txt",
    },
    {
        "id": "single_file_uppercase_gd",
        "description": (
            "A single file with uppercase .GD is returned."
        ),
        "fixture": {
            "files": {"search/SCENE.GD": "extends Node\n"}
        },
        "cwd": "search",
        "mode": "one",
        "path": "search/SCENE.GD",
    },
    {
        "id": "many_first_seen_dedup",
        "description": (
            "discover_gd_files_many deduplicates preserving first seen."
        ),
        "fixture": {
            "files": {
                "search/a.gd": "extends Node\n",
                "search/sub/deep.gd": "extends Node\n",
                "other/b.gd": "extends Node\n",
            }
        },
        "mode": "many",
        "paths": ["search", "search/sub", "other", "search"],
    },
)


def build_contract_golden_files(
    root: Path,
    manifest: dict[str, Any] | None = None,
) -> dict[str, bytes]:
    """Build contract golden files keyed by repo-relative path.

    Args:
        root: Repository root (unused; fixtures are self-contained).
        manifest: Loaded corpus manifest (unused; kept for signature
            consistency with other baseline builders).

    Returns:
        Mapping of repo-relative golden path to exact UTF-8 bytes.
    """
    del root, manifest
    files: dict[str, bytes] = {}
    schema_text = generate_schema_text()
    schema_bytes = schema_text.encode("utf-8")
    schema_rel = (
        paths.CONTRACT_GOLDEN_DIR / CONTRACT_SCHEMA_FILE
    ).as_posix()
    files[schema_rel] = schema_bytes

    cli_vectors = [
        _capture_cli_vector(spec) for spec in _cli_vector_specs()
    ]
    config_cases = [_capture_defaults_model()]
    config_cases.extend(
        _capture_config_load_case(spec)
        for spec in _CONFIG_LOAD_SPECS
    )
    config_cases.extend(
        [
            _capture_config_format_case(
                "format_json_defaults",
                "format_config_json emits defaults without newline.",
                toml=None,
                formatter="json",
            ),
            _capture_config_format_case(
                "format_toml_defaults",
                "format_config_toml emits defaults with None removed.",
                toml=None,
                formatter="toml",
            ),
            _capture_config_format_case(
                "format_toml_full",
                "format_config_toml preserves full configured values.",
                toml=_VALID_CONFIG_TOML,
                formatter="toml",
            ),
            _capture_config_format_case(
                "format_json_escapes_control",
                "format_config_json escapes quotes, backslashes, and C0.",
                toml=_ESCAPE_TOML,
                formatter="json",
            ),
            _capture_config_format_case(
                "format_toml_escapes_control",
                "format_config_toml matches tomli_w string escaping.",
                toml=_ESCAPE_TOML,
                formatter="toml",
            ),
            _capture_config_format_case(
                "format_json_unicode",
                "format_config_json escapes non-ASCII with ASCII-safe JSON.",
                toml=_UNICODE_TOML,
                formatter="json",
            ),
            _capture_config_format_case(
                "format_toml_unicode",
                "format_config_toml preserves raw UTF-8 non-ASCII.",
                toml=_UNICODE_TOML,
                formatter="toml",
            ),
            _capture_validate_paths_case(
                {
                    "id": "validate_paths_defaults_missing",
                    "description": (
                        "Default paths missing from an empty project "
                        "report warnings in declaration order."
                    ),
                    "fixture": {
                        "files": {
                            "project/project.godot": (
                                "config_version=5\n"
                            )
                        }
                    },
                    "toml": None,
                }
            ),
            _capture_validate_paths_case(
                {
                    "id": "validate_paths_clean",
                    "description": (
                        "Existing default paths produce no warnings."
                    ),
                    "fixture": _CLEAN_PROJECT_FIXTURE,
                    "toml": None,
                }
            ),
            _capture_validate_paths_case(
                {
                    "id": "validate_paths_mixed_missing",
                    "description": (
                        "Missing test, binary, output parent, and "
                        "exclude paths produce ordered warnings."
                    ),
                    "fixture": {
                        "files": {
                            "project/project.godot": (
                                "config_version=5\n"
                            )
                        },
                        "dirs": [
                            "project/tests",
                            "project/addons",
                        ],
                    },
                    "toml": _PARTIAL_VALID_TOML,
                }
            ),
            _capture_validate_paths_case(
                {
                    "id": "validate_paths_symlinked_clean",
                    "description": (
                        "Symlinked binary, test, exclude, and output "
                        "parent paths satisfy path checks."
                    ),
                    "fixture": _SYMLINK_PATHS_FIXTURE,
                    "toml": _SYMLINK_PATHS_TOML,
                }
            ),
        ]
    )

    project_root_cases = [
        _capture_project_root_case(spec)
        for spec in _PROJECT_ROOT_SPECS
    ]
    discovery_cases = [
        _capture_discovery_case(spec)
        for spec in _DISCOVERY_SPECS
    ]

    cli_summary = {
        "total": len(cli_vectors),
        "by_category": {
            category: sum(
                1
                for vector in cli_vectors
                if vector["category"] == category
            )
            for category in sorted(
                {vector["category"] for vector in cli_vectors}
            )
        },
        "strict_stdout": sum(
            1
            for vector in cli_vectors
            if vector["compare"]["stdout"] == "exact"
        ),
        "exit_only_stdout": sum(
            1
            for vector in cli_vectors
            if vector["compare"]["stdout"] == "exit_only"
        ),
        "with_expected_files": sum(
            1
            for vector in cli_vectors
            if vector.get("expected_files")
        ),
    }
    baseline = {
        "schema_version": CONTRACT_SCHEMA_VERSION,
        "oracle": {
            "gd_tools_commit": paths.GDTOOLS_SNAPSHOT["commit"],
            "cli_entry": "gd_tools.cli:cli",
            "cli_capture": (
                "click.testing.CliRunner 8.5.1, color=False, "
                "GD_TOOLS_NO_UPDATE_CHECK=1, COLUMNS=10000, "
                "NO_COLOR=1"
            ),
            "config_api": (
                "gd_tools.config: GdToolsConfig, load_config, "
                "validate_paths, format_config_json, format_config_toml"
            ),
            "project_root_api": "gd_tools.project_root:find_project_root",
            "discovery_api": (
                "gd_tools.file_discovery: discover_gd_files, "
                "discover_gd_files_many"
            ),
            "schema_api": "gd_tools.schema:generate_schema_text",
        },
        "ordering": (
            "CLI vectors: declared order in cli_vector_specs(); "
            "config cases: defaults_model, declared config load specs, "
            "format cases, validate_paths specs; project-root and "
            "discovery cases: declared order; discovery files preserve "
            "first-seen dedup and deterministic per-directory sorted "
            "os.walk order (dirs and files sorted by name to avoid "
            "host filesystem enumeration variance)."
        ),
        "capture_settings": {
            "console_columns": CONSOLE_COLUMNS,
            "no_color": "1",
            "network_suppression": "GD_TOOLS_NO_UPDATE_CHECK=1",
            "stdout_stderr": (
                "Captured separately from Click CliRunner result "
                "stdout_bytes/stderr_bytes and decoded UTF-8 without "
                "newline translation; json envelopes remain one line."
            ),
        },
        "normalization": {
            "applied_to": [
                "cli_vectors[].expected.stdout",
                "cli_vectors[].expected.stderr",
                "cli_vectors[].expected_files[]",
                "config[].error.message",
                "project_root[].root",
                "project_root[].error.message",
                "discovery[].path_arguments",
                "discovery[].files",
            ],
            "rules": ["temp-paths"],
            "placeholders": {"temp_dir": "<TEMP_DIR>"},
            "other_fields": (
                "All bytes outside documented temporary path prefixes, "
                "including key order, spacing, newlines, escapes, and "
                "UTF-8 bytes, are preserved exactly."
            ),
            "volatile_fields": [
                (
                    "Absolute temporary fixture paths in CLI stdout, "
                    "stderr, expected files, and captured errors are "
                    "normalized to <TEMP_DIR>."
                )
            ],
        },
        "vector_strictness": {
            "exit_code": (
                "Always compared exactly for every CLI vector."
            ),
            "stdout_exact": (
                "Byte-exact normalized stdout for JSON envelopes, "
                "TOML, schema output, and empty-stdout error cases."
            ),
            "stdout_exit_only": (
                "Human table/help/usage output is compared by exit code "
                "only; stdout bytes are recorded for documentation."
            ),
            "stderr_exact": (
                "Byte-exact normalized stderr where listed; default is "
                "ignored because human diagnostics vary by renderer."
            ),
            "stderr_ignore": (
                "stderr bytes are recorded but not compared; root "
                "--json output is strict on stdout only."
            ),
            "expected_files": (
                "Files created by a vector are compared byte-exact "
                "after temp-path normalization."
            ),
            "allowed_values": ["exact", "exit_only", "ignore"],
        },
        "summary": {
            "cli_vectors": cli_summary,
            "config_cases": len(config_cases),
            "project_root_cases": len(project_root_cases),
            "discovery_cases": len(discovery_cases),
            "schema_bytes": len(schema_bytes),
            "schema_sha256": _sha256_bytes(schema_bytes),
        },
        "schema": {
            "path": schema_rel,
            "bytes": len(schema_bytes),
            "sha256": _sha256_bytes(schema_bytes),
        },
        "cli_vectors": cli_vectors,
        "config": config_cases,
        "project_root": project_root_cases,
        "discovery": discovery_cases,
    }
    baseline_rel = (
        paths.CONTRACT_GOLDEN_DIR / CONTRACT_BASELINE_FILE
    ).as_posix()
    files[baseline_rel] = _serialize_json(baseline)
    return files
