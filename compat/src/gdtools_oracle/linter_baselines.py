"""Deterministic linter and gd-tools lint runner baseline observations."""

from __future__ import annotations

import hashlib
import io
import json
import tempfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from typing import Any

from gdtoolkit.linter import DEFAULT_CONFIG, lint_code
from lark.exceptions import LarkError

from gdtools_oracle import paths
from gdtools_oracle.diagnostics import describe_error
from gdtools_oracle.formatter_baselines import iter_corpus_entries
from gdtools_oracle.normalization import normalize_text

LINTER_CONFIG_OVERRIDES: tuple[tuple[str, dict[str, Any]], ...] = (
    ("default", {}),
    (
        "configured",
        {
            "disable": [
                "function-name",
                "unused-variable",
                "trailing-whitespace",
            ],
            "function-arguments-number": 5,
            "max-file-lines": 200,
            "max-line-length": 80,
            "max-returns": 3,
        },
    ),
)

LINTER_EDGE_INPUTS: tuple[tuple[str, str], ...] = (
    ("clean", "extends Node\n"),
    ("function_name_issue", "func BadName():\n\tpass\n"),
    (
        "unused_variable_issue",
        "func f():\n\tvar unused = 1\n",
    ),
    (
        "long_line_issue",
        "func f():\n\tvar long_value = \"" + ("a" * 70) + "\"\n",
    ),
    (
        "configured_thresholds",
        (
            "func many_args(_a, _b, _c, _d, _e, _f):\n"
            "\tif true:\n"
            "\t\treturn 1\n"
            "\tif true:\n"
            "\t\treturn 2\n"
            "\tif true:\n"
            "\t\treturn 3\n"
            "\treturn 4\n"
        ),
    ),
    (
        "syntax_error_dedent",
        "func f():\n\tpass\n  pass\n",
    ),
)

RUNNER_FIXTURES: tuple[tuple[str, str], ...] = (
    (
        "clean.gd",
        "extends Node\n\nfunc _ready():\n\tpass\n",
    ),
    (
        "lint_issues.gd",
        "func BadName(unused_arg):\n"
        "\tvar unused_local = 1\n"
        "\treturn 2\n",
    ),
    (
        "invalid_indent.gd",
        "func broken():\n\tpass\n  pass\n",
    ),
)

_RUNNER_FORMAT_METADATA: dict[str, tuple[str, str, str]] = {
    "text": (
        "gd_tools.lint_runner.format_lint_text",
        "None",
        (
            "Prints to the shared gd_tools.output.console; captured from "
            "a pinned non-TTY Rich Console with width=10000 to avoid "
            "terminal-width wrapping."
        ),
    ),
    "json": (
        "gd_tools.lint_runner.format_lint_json",
        "str",
        "Returned JSON string with documented path normalization only.",
    ),
    "sarif": (
        "gd_tools.lint_runner.format_lint_sarif",
        "str",
        "Returned SARIF 2.1.0 string with documented path normalization only.",
    ),
    "github_actions": (
        "gd_tools.lint_runner.format_lint_github_actions",
        "str",
        (
            "Returned workflow-command string with documented path "
            "normalization only."
        ),
    ),
}


def _sha256_bytes(data: bytes) -> str:
    """Return the SHA-256 hex digest of bytes."""
    return hashlib.sha256(data).hexdigest()


def _serialize_json(data: Any) -> bytes:
    """Serialize a golden document deterministically as UTF-8 bytes."""
    text = json.dumps(
        data,
        indent=2,
        sort_keys=True,
        ensure_ascii=False,
    ) + "\n"
    return text.encode("utf-8")


def resolve_linter_config(overrides: dict[str, Any]) -> Any:
    """Return the pinned default config or a copy with supported overrides.

    Only keys present in ``gdtoolkit.linter.DEFAULT_CONFIG`` are accepted.

    Args:
        overrides: Mapping of real gdtoolkit linter config keys to values.

    Returns:
        ``DEFAULT_CONFIG`` for an empty override mapping, otherwise a
        resolved mutable config mapping.

    Raises:
        ValueError: If an override key is not part of ``DEFAULT_CONFIG``.
    """
    unknown = sorted(set(overrides) - set(DEFAULT_CONFIG))
    if unknown:
        raise ValueError(
            "unsupported gdtoolkit linter config keys: "
            + ", ".join(unknown)
        )
    if not overrides:
        return DEFAULT_CONFIG
    resolved = dict(DEFAULT_CONFIG)
    resolved.update(overrides)
    return resolved


def _problem_record(problem: Any) -> dict[str, Any]:
    """Return the ordered issue record for one gdtoolkit Problem."""
    return {
        "line": problem.line,
        "column": problem.column,
        "rule": problem.name,
        "message": problem.description,
        "severity": "error",
    }


def observe_linter_code(code: str, config: Any) -> dict[str, Any]:
    """Capture direct ``gdtoolkit.linter.lint_code`` behavior for one input.

    Args:
        code: GDScript source text.
        config: Mapping accepted by ``gdtoolkit.linter.lint_code``.

    Returns:
        Observation with ``status`` of ``ok`` or ``syntax_error``,
        ordered issue records, and structured Lark failure details for
        syntax errors.
    """
    try:
        problems = lint_code(code, config)
    except LarkError as exc:
        return {
            "status": "syntax_error",
            "issues": [],
            "error": describe_error(exc),
        }
    return {
        "status": "ok",
        "issues": [_problem_record(problem) for problem in problems],
    }


def _observe_configs(code: str) -> list[dict[str, Any]]:
    """Capture one input under every declared linter config in order."""
    observations: list[dict[str, Any]] = []
    for config_id, overrides in LINTER_CONFIG_OVERRIDES:
        observation: dict[str, Any] = {"config": config_id}
        observation.update(
            observe_linter_code(code, resolve_linter_config(overrides))
        )
        observations.append(observation)
    return observations


def _runner_issue_record(
    issue: Any,
    root: Path,
    base: Path,
) -> dict[str, Any]:
    """Return a normalized gd-tools runner issue record."""
    return {
        "file": normalize_text(
            issue.file,
            checkout_root=root,
            temp_dirs=(base,),
        ),
        "line": issue.line,
        "column": issue.column,
        "rule": issue.rule,
        "message": issue.message,
        "severity": issue.severity,
    }


def capture_runner_observations(root: Path) -> dict[str, Any]:
    """Capture gd-tools lint runner result and renderer observations.

    Args:
        root: Repository root used for path normalization context.

    Returns:
        Deterministic runner observation dictionary.
    """
    from gd_tools import output as gd_output
    from gd_tools.config import GdToolsConfig
    from gd_tools.lint_runner import (
        format_lint_github_actions,
        format_lint_json,
        format_lint_sarif,
        format_lint_text,
        run_lint,
    )
    from rich.console import Console

    config = GdToolsConfig()
    fixtures = []
    for name, content in RUNNER_FIXTURES:
        data = content.encode("utf-8")
        fixtures.append(
            {
                "name": name,
                "content": content,
                "sha256": _sha256_bytes(data),
                "size": len(data),
            }
        )

    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        work = base / "work"
        work.mkdir()
        cache = base / "cache"
        fixture_paths: list[Path] = []
        for name, content in RUNNER_FIXTURES:
            fixture_path = work / name
            fixture_path.write_bytes(content.encode("utf-8"))
            fixture_paths.append(fixture_path)

        stdout = io.StringIO()
        stderr = io.StringIO()
        with redirect_stderr(stderr), redirect_stdout(stdout):
            result = run_lint(
                config,
                paths=[str(path) for path in fixture_paths],
                lint_config=DEFAULT_CONFIG,
                jobs=1,
                use_cache=False,
                cache_dir=cache,
            )

        text_buffer = io.StringIO()
        original_console = gd_output.console
        try:
            gd_output.console = Console(
                file=text_buffer,
                width=10000,
                force_terminal=False,
                color_system=None,
            )
            format_lint_text(result)
        finally:
            gd_output.console = original_console

        raw_formats = {
            "text": text_buffer.getvalue(),
            "json": format_lint_json(result),
            "sarif": format_lint_sarif(result),
            "github_actions": format_lint_github_actions(result),
        }
        formats: dict[str, Any] = {}
        for name, output_text in raw_formats.items():
            api, return_type, capture_note = _RUNNER_FORMAT_METADATA[name]
            formats[name] = {
                "api": api,
                "return_type": return_type,
                "capture": capture_note,
                "output": normalize_text(
                    output_text,
                    checkout_root=root,
                    temp_dirs=(base,),
                ),
            }

        errors = [
            _runner_issue_record(issue, root, base)
            for issue in result.errors
        ]
        warnings = [
            _runner_issue_record(issue, root, base)
            for issue in result.warnings
        ]
        runner: dict[str, Any] = {
            "entrypoint": "gd_tools.lint_runner.run_lint",
            "config": {
                "lint_config_source": (
                    "gdtoolkit.linter.DEFAULT_CONFIG (passed explicitly)"
                ),
                "exclude": list(config.lint.exclude),
                "paths": [
                    normalize_text(
                        str(path),
                        checkout_root=root,
                        temp_dirs=(base,),
                    )
                    for path in fixture_paths
                ],
                "cache_dir": normalize_text(
                    str(cache),
                    checkout_root=root,
                    temp_dirs=(base,),
                ),
                "jobs": 1,
                "use_cache": False,
            },
            "fixtures": fixtures,
            "stdout": normalize_text(
                stdout.getvalue(),
                checkout_root=root,
                temp_dirs=(base,),
            ),
            "stderr": normalize_text(
                stderr.getvalue(),
                checkout_root=root,
                temp_dirs=(base,),
            ),
            "result": {
                "files_checked": result.files_checked,
                "errors": errors,
                "warnings": warnings,
            },
            "formats": formats,
            "unavailable_surfaces": [
                {
                    "surface": "Godot-dependent project/test execution",
                    "reason": (
                        "Lint runner and all four renderers are pure "
                        "Python and require no Godot runtime; broader "
                        "Godot project integration is outside the "
                        "compatibility harness."
                    ),
                },
                {
                    "surface": "CLI exit codes and external terminal rendering",
                    "reason": (
                        "Only gd_tools.lint_runner result and renderer "
                        "outputs are captured; CLI dispatch and live "
                        "terminal styling are not part of this baseline."
                    ),
                },
            ],
            "limitations": [
                (
                    "gd_tools.lint_runner.format_lint_text prints directly "
                    "to the shared gd_tools.output.console and returns "
                    "None; capture pins a fixed 10000-column non-TTY "
                    "Rich Console so wrapping and ANSI styling do not "
                    "vary with the ambient terminal."
                ),
                (
                    "gd_tools.lint_runner maps LarkError to "
                    "LintIssue(rule='SYNTAX_ERROR', message=str(exc)); "
                    "some Lark errors emit expected tokens in "
                    "hash-seed-dependent set order, so the runner fixture "
                    "uses a deterministic DedentError. Direct lint_code "
                    "observations canonicalize structured Lark errors via "
                    "describe_error with sorted expected/allowed sets."
                ),
                (
                    "Runner observations pass explicit temp fixture file "
                    "paths in declared order (bypassing filesystem "
                    "directory-walk ordering), an explicit default lint "
                    "config, jobs=1, use_cache=False, and an isolated "
                    "cache_dir; project root/gdlintrc discovery, persistent "
                    "cache hits, and parallel worker scheduling are not "
                    "captured."
                ),
            ],
        }
        return runner


def build_linter_golden_files(
    root: Path,
    manifest: dict[str, Any],
) -> dict[str, bytes]:
    """Build linter golden files keyed by repo-relative path.

    Args:
        root: Repository root containing corpus inputs and goldens.
        manifest: Loaded corpus manifest.

    Returns:
        Mapping of repo-relative golden path to exact UTF-8 bytes.
    """
    corpus_records: list[dict[str, Any]] = []
    config_summaries: dict[str, dict[str, int]] = {
        config_id: {
            "ok": 0,
            "syntax_errors": 0,
            "issues": 0,
            "files_with_issues": 0,
        }
        for config_id, _overrides in LINTER_CONFIG_OVERRIDES
    }

    for source_id, entry in iter_corpus_entries(manifest):
        corpus_path = entry["path"]
        data = (root / corpus_path).read_bytes()
        code = data.decode("utf-8")
        observations = _observe_configs(code)
        for observation in observations:
            summary = config_summaries[observation["config"]]
            if observation["status"] == "syntax_error":
                summary["syntax_errors"] += 1
            else:
                summary["ok"] += 1
                issue_count = len(observation["issues"])
                summary["issues"] += issue_count
                if issue_count:
                    summary["files_with_issues"] += 1
        corpus_records.append(
            {
                "source": source_id,
                "path": corpus_path,
                "content_sha256": _sha256_bytes(data),
                "content_size": len(data),
                "observations": observations,
            }
        )

    edge_records: list[dict[str, Any]] = []
    for edge_id, content in LINTER_EDGE_INPUTS:
        data = content.encode("utf-8")
        edge_records.append(
            {
                "id": edge_id,
                "content": content,
                "content_sha256": _sha256_bytes(data),
                "content_size": len(data),
                "observations": _observe_configs(content),
            }
        )

    runner = capture_runner_observations(root)
    config_records = [
        {
            "id": config_id,
            "source": (
                "gdtoolkit.linter.DEFAULT_CONFIG"
                if not overrides
                else (
                    "gdtoolkit.linter.DEFAULT_CONFIG + declared overrides"
                )
            ),
            "overrides": overrides,
        }
        for config_id, overrides in LINTER_CONFIG_OVERRIDES
    ]
    baseline = {
        "schema_version": 1,
        "oracle": {
            "gdtoolkit": paths.GDTOOLKIT_PIN,
            "gdtoolkit_commit": paths.GDTOOLKIT_COMMIT,
            "gd_tools_commit": paths.GDTOOLS_SNAPSHOT["commit"],
            "linter_api": "gdtoolkit.linter.lint_code",
            "severity_mapping": (
                "all gdtoolkit lint problems are recorded with severity "
                "'error'; gdlint does not distinguish warning severity"
            ),
        },
        "ordering": (
            "corpus: manifest source order (gd-tools, "
            "upstream-gdtoolkit-4.8.0) then manifest file order; "
            "configs/observations: declared order in "
            "LINTER_CONFIG_OVERRIDES; issues: exact "
            "gdtoolkit.linter.lint_code return order; edge_inputs: "
            "declared order in LINTER_EDGE_INPUTS"
        ),
        "configs": config_records,
        "normalization": {
            "applied_to": [
                "runner.paths[]",
                "runner.cache_dir",
                "runner.stdout",
                "runner.stderr",
                "runner.result.errors[].file",
                "runner.result.warnings[].file",
                "runner.formats.*.output",
            ],
            "rules": ["checkout-root", "temp-paths"],
            "placeholders": {
                "checkout_root": "<CHECKOUT_ROOT>",
                "temp_dir": "<TEMP_DIR>",
            },
            "other_fields": (
                "Corpus records, issue order/messages, edge contents, "
                "and runner result messages are preserved exactly; "
                "structured Lark syntax errors are canonicalized via "
                "describe_error with sorted expected/allowed sets."
            ),
            "volatile_fields": [
                "runner temp fixture paths (normalized to <TEMP_DIR>)",
                "structured Lark expected/allowed set order (sorted)",
            ],
        },
        "summary": {
            "corpus_total": len(corpus_records),
            "configs": config_summaries,
            "edge_total": len(edge_records),
            "runner": {
                "fixtures": len(RUNNER_FIXTURES),
                "files_checked": runner["result"]["files_checked"],
                "errors": len(runner["result"]["errors"]),
                "warnings": len(runner["result"]["warnings"]),
                "formats": sorted(runner["formats"]),
            },
        },
        "corpus": corpus_records,
        "edge_inputs": edge_records,
        "runner": runner,
    }
    baseline_rel = (
        paths.LINTER_GOLDEN_DIR / "baseline.json"
    ).as_posix()
    return {baseline_rel: _serialize_json(baseline)}
