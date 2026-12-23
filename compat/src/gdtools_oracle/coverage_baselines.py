"""Deterministic coverage-plan baseline observations from gd-tools."""

from __future__ import annotations

import hashlib
import io
import json
import os
import tempfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from typing import Any

from gd_tools.coverage.plan_generator import (
    PLAN_VERSION,
    generate_plan,
    read_plan_json,
    write_plan_json,
)

from gdtools_oracle import paths
from gdtools_oracle.normalization import normalize_text

COVERAGE_FIXTURE_NAMES: tuple[str, ...] = (
    "simple",
    "branches",
    "loops",
    "match_stmt",
    "nested",
    "edge_cases",
    "edge_cases_advanced",
    "ternary_anchors",
)

SNAPSHOT_FIXTURES_DIR = "gd-tools/tests/fixtures/gdscript"
SNAPSHOT_PLANS_DIR = "gd-tools/tests/fixtures/plans"

MALFORMED_SOURCE = "func broken(:\n"
NO_POINTS_SOURCE = "extends Node\n"
CONSOLE_COLUMNS = "10000"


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


def _normalize_output(
    text: str,
    root: Path,
    temp_base: Path,
) -> str:
    """Normalize documented volatile paths in captured planner output."""
    return normalize_text(
        text,
        checkout_root=root,
        temp_dirs=(temp_base,),
    )


def _describe_exception(
    exc: BaseException,
    root: Path,
    temp_base: Path,
) -> dict[str, Any]:
    """Return a deterministic structured record for one planner failure."""
    record: dict[str, Any] = {
        "error_kind": type(exc).__name__,
        "message": _normalize_output(str(exc), root, temp_base),
    }
    exit_code = getattr(exc, "exit_code", None)
    if isinstance(exit_code, int):
        record["exit_code"] = exit_code
    return record


def _plan_bytes(plan: Any, temp_base: Path) -> bytes:
    """Capture exact ``write_plan_json`` bytes for a generated plan."""
    output_path = temp_base / "plan.out.json"
    write_plan_json(plan, str(output_path))
    data = output_path.read_bytes()
    output_path.unlink()
    return data


def _observe_generate_plan(
    project_root: Path,
    root: Path,
    temp_base: Path,
    *,
    jobs: int = 1,
) -> dict[str, Any]:
    """Run ``generate_plan`` and capture normalized output or error."""
    stdout = io.StringIO()
    stderr = io.StringIO()
    previous_columns = os.environ.get("COLUMNS")
    os.environ["COLUMNS"] = CONSOLE_COLUMNS
    try:
        with redirect_stdout(stdout), redirect_stderr(stderr):
            plan = generate_plan(str(project_root), jobs=jobs)
    except Exception as exc:
        return {
            "status": "error",
            "error": _describe_exception(exc, root, temp_base),
            "stdout": _normalize_output(
                stdout.getvalue(), root, temp_base
            ),
            "stderr": _normalize_output(
                stderr.getvalue(), root, temp_base
            ),
        }
    finally:
        if previous_columns is None:
            os.environ.pop("COLUMNS", None)
        else:
            os.environ["COLUMNS"] = previous_columns
    plan_bytes = _plan_bytes(plan, temp_base)
    payload = json.loads(plan_bytes.decode("utf-8"))
    return {
        "status": "ok",
        "plan_bytes": plan_bytes,
        "plan_version": payload["version"],
        "generated_by": payload["generated_by"],
        "files": len(payload["files"]),
        "stdout": _normalize_output(
            stdout.getvalue(), root, temp_base
        ),
        "stderr": _normalize_output(
            stderr.getvalue(), root, temp_base
        ),
    }


def _attach_plan_observation(
    record: dict[str, Any],
    observation: dict[str, Any],
    plan_rel: str,
    files: dict[str, bytes],
) -> None:
    """Attach one generate_plan observation and plan bytes to a record."""
    plan_bytes = observation.pop("plan_bytes", None)
    record.update(observation)
    if plan_bytes is not None:
        golden_rel = (
            paths.COVERAGE_GOLDEN_DIR / plan_rel
        ).as_posix()
        files[golden_rel] = plan_bytes
        record["plan_file"] = plan_rel
        record["plan_sha256"] = _sha256_bytes(plan_bytes)
        record["plan_size"] = len(plan_bytes)


def _fixture_record(
    root: Path,
    name: str,
    files: dict[str, bytes],
) -> dict[str, Any]:
    """Observe one snapshot planner fixture in an isolated project."""
    source_rel = f"{SNAPSHOT_FIXTURES_DIR}/{name}.gd"
    expected_rel = f"{SNAPSHOT_PLANS_DIR}/{name}.expected.json"
    source_path = root / source_rel
    expected_path = root / expected_rel
    record: dict[str, Any] = {
        "id": name,
        "fixture_name": name,
        "source_path": source_rel,
        "expected_plan_path": expected_rel,
    }
    if not source_path.is_file():
        record["status"] = "missing_source"
        record["expected_status"] = (
            "present" if expected_path.is_file() else "missing"
        )
        if expected_path.is_file():
            expected_bytes = expected_path.read_bytes()
            record["expected_sha256"] = _sha256_bytes(expected_bytes)
            record["expected_size"] = len(expected_bytes)
        record["cross_check"] = {
            "method": "json_semantic_equality",
            "status": "not_run_missing_source",
            "semantic_equal": None,
            "bytes_equal": None,
        }
        return record

    source_bytes = source_path.read_bytes()
    record["source_sha256"] = _sha256_bytes(source_bytes)
    record["source_size"] = len(source_bytes)

    with tempfile.TemporaryDirectory() as tmp:
        temp_base = Path(tmp)
        project = temp_base / "project"
        project.mkdir()
        (project / f"{name}.gd").write_bytes(source_bytes)
        observation = _observe_generate_plan(
            project, root, temp_base, jobs=1
        )

    plan_rel = f"plans/{name}.json"
    _attach_plan_observation(record, observation, plan_rel, files)

    if record["status"] == "error":
        record["cross_check"] = {
            "method": "json_semantic_equality",
            "status": "not_run_planner_error",
            "semantic_equal": None,
            "bytes_equal": None,
        }
        return record

    if not expected_path.is_file():
        record["expected_status"] = "missing"
        record["cross_check"] = {
            "method": "json_semantic_equality",
            "status": "missing_expected_plan",
            "semantic_equal": None,
            "bytes_equal": None,
        }
        return record

    expected_bytes = expected_path.read_bytes()
    record["expected_status"] = "present"
    record["expected_sha256"] = _sha256_bytes(expected_bytes)
    record["expected_size"] = len(expected_bytes)
    plan_bytes = files[
        (paths.COVERAGE_GOLDEN_DIR / plan_rel).as_posix()
    ]
    try:
        expected_payload = json.loads(
            expected_bytes.decode("utf-8")
        )
    except json.JSONDecodeError as exc:
        record["cross_check"] = {
            "method": "json_semantic_equality",
            "status": "invalid_expected_plan_json",
            "semantic_equal": None,
            "bytes_equal": None,
            "error": {
                "error_kind": type(exc).__name__,
                "message": str(exc),
            },
        }
        return record
    generated_payload = json.loads(plan_bytes.decode("utf-8"))
    record["cross_check"] = {
        "method": "json_semantic_equality",
        "status": "compared",
        "semantic_equal": generated_payload == expected_payload,
        "bytes_equal": plan_bytes == expected_bytes,
        "generated_format": (
            "compact JSON from write_plan_json "
            "(separators=(',', ':'), no trailing newline)"
        ),
        "expected_format": "pretty-printed committed snapshot JSON",
    }
    return record


def capture_failure_observations(
    root: Path,
    files: dict[str, bytes],
) -> list[dict[str, Any]]:
    """Capture deterministic planner failure-mode observations."""
    observations: list[dict[str, Any]] = []
    with tempfile.TemporaryDirectory() as tmp:
        temp_base = Path(tmp)
        work = temp_base / "work"
        work.mkdir()

        malformed_project = work / "malformed_project"
        malformed_project.mkdir()
        (malformed_project / "broken.gd").write_bytes(
            MALFORMED_SOURCE.encode("utf-8")
        )
        malformed = {
            "id": "malformed_gdscript",
            "description": (
                "Malformed GDScript syntax is skipped by the planner "
                "with a warning and produces an empty plan."
            ),
            "project_kind": "isolated_temp_project",
            "input_files": ["broken.gd"],
            "input_sha256": _sha256_bytes(
                MALFORMED_SOURCE.encode("utf-8")
            ),
        }
        _attach_plan_observation(
            malformed,
            _observe_generate_plan(
                malformed_project, root, temp_base, jobs=1
            ),
            "plans/malformed_gdscript.json",
            files,
        )
        observations.append(malformed)

        no_points_project = work / "no_points_project"
        no_points_project.mkdir()
        (no_points_project / "declarations.gd").write_bytes(
            NO_POINTS_SOURCE.encode("utf-8")
        )
        no_points = {
            "id": "no_trackable_points",
            "description": (
                "A valid file with no trackable points is skipped by "
                "the planner with a warning and produces an empty plan."
            ),
            "project_kind": "isolated_temp_project",
            "input_files": ["declarations.gd"],
            "input_sha256": _sha256_bytes(
                NO_POINTS_SOURCE.encode("utf-8")
            ),
        }
        _attach_plan_observation(
            no_points,
            _observe_generate_plan(
                no_points_project, root, temp_base, jobs=1
            ),
            "plans/no_trackable_points.json",
            files,
        )
        observations.append(no_points)

        empty_project = work / "empty_project"
        empty_project.mkdir()
        empty = {
            "id": "empty_project",
            "description": (
                "An empty project directory yields an empty plan with "
                "no warnings or errors."
            ),
            "project_kind": "isolated_empty_temp_directory",
            "input_files": [],
        }
        _attach_plan_observation(
            empty,
            _observe_generate_plan(
                empty_project, root, temp_base, jobs=1
            ),
            "plans/empty_project.json",
            files,
        )
        observations.append(empty)

        missing_project = work / "missing_project"
        missing = {
            "id": "missing_project",
            "description": (
                "A non-existent project directory yields an empty plan "
                "with no warnings or errors because discovery returns "
                "no files."
            ),
            "project_kind": "nonexistent_temp_path",
            "input_files": [],
        }
        _attach_plan_observation(
            missing,
            _observe_generate_plan(
                missing_project, root, temp_base, jobs=1
            ),
            "plans/missing_project.json",
            files,
        )
        observations.append(missing)

        valid_project = work / "valid_project"
        valid_project.mkdir()
        (valid_project / "main.gd").write_bytes(
            NO_POINTS_SOURCE.encode("utf-8")
        )
        invalid_jobs: dict[str, Any] = {
            "id": "invalid_jobs",
            "description": (
                "generate_plan rejects jobs < 1 with ValueError before "
                "discovering or parsing files."
            ),
            "project_kind": "isolated_temp_project",
            "input_files": ["main.gd"],
        }
        _attach_plan_observation(
            invalid_jobs,
            _observe_generate_plan(
                valid_project, root, temp_base, jobs=0
            ),
            "plans/invalid_jobs.json",
            files,
        )
        observations.append(invalid_jobs)

        missing_plan_path = work / "missing_plan.json"
        try:
            read_plan_json(str(missing_plan_path))
        except Exception as exc:
            observations.append(
                {
                    "id": "read_plan_missing_file",
                    "description": (
                        "read_plan_json raises CoveragePlanError when "
                        "the plan file is missing."
                    ),
                    "status": "error",
                    "error": _describe_exception(
                        exc, root, temp_base
                    ),
                }
            )
        else:
            observations.append(
                {
                    "id": "read_plan_missing_file",
                    "description": (
                        "read_plan_json raises CoveragePlanError when "
                        "the plan file is missing."
                    ),
                    "status": "ok",
                }
            )

        invalid_json_path = work / "invalid_plan.json"
        invalid_json_path.write_text(
            "{not valid json", encoding="utf-8"
        )
        try:
            read_plan_json(str(invalid_json_path))
        except Exception as exc:
            observations.append(
                {
                    "id": "read_plan_invalid_json",
                    "description": (
                        "read_plan_json raises CoveragePlanError when "
                        "the plan file contains malformed JSON."
                    ),
                    "status": "error",
                    "input_files": ["invalid_plan.json"],
                    "error": _describe_exception(
                        exc, root, temp_base
                    ),
                }
            )
        else:
            observations.append(
                {
                    "id": "read_plan_invalid_json",
                    "description": (
                        "read_plan_json raises CoveragePlanError when "
                        "the plan file contains malformed JSON."
                    ),
                    "status": "ok",
                }
            )

        outdated_version_path = work / "outdated_plan.json"
        outdated_version_path.write_text(
            json.dumps(
                {
                    "version": 1,
                    "generated_by": "gd-tools",
                    "files": [],
                }
            ),
            encoding="utf-8",
        )
        try:
            read_plan_json(str(outdated_version_path))
        except Exception as exc:
            observations.append(
                {
                    "id": "read_plan_outdated_version",
                    "description": (
                        "read_plan_json raises CoveragePlanError with a "
                        "regeneration hint for an outdated plan version."
                    ),
                    "status": "error",
                    "input_files": ["outdated_plan.json"],
                    "error": _describe_exception(
                        exc, root, temp_base
                    ),
                }
            )
        else:
            observations.append(
                {
                    "id": "read_plan_outdated_version",
                    "description": (
                        "read_plan_json raises CoveragePlanError with a "
                        "regeneration hint for an outdated plan version."
                    ),
                    "status": "ok",
                }
            )
    return observations


def build_coverage_golden_files(
    root: Path,
    manifest: dict[str, Any] | None = None,
) -> dict[str, bytes]:
    """Build coverage golden files keyed by repo-relative path.

    Args:
        root: Repository root containing snapshot fixtures and goldens.
        manifest: Loaded corpus manifest (unused by coverage fixtures,
            kept for a consistent builder signature).

    Returns:
        Mapping of repo-relative golden path to exact UTF-8 bytes.
    """
    del manifest
    files: dict[str, bytes] = {}
    fixtures = [
        _fixture_record(root, name, files)
        for name in COVERAGE_FIXTURE_NAMES
    ]
    observations = capture_failure_observations(root, files)

    fixture_summary = {
        "total": len(fixtures),
        "ok": sum(1 for item in fixtures if item["status"] == "ok"),
        "errors": sum(
            1 for item in fixtures if item["status"] == "error"
        ),
        "missing_source": sum(
            1
            for item in fixtures
            if item["status"] == "missing_source"
        ),
        "cross_check_compared": sum(
            1
            for item in fixtures
            if item["cross_check"]["status"] == "compared"
        ),
        "cross_check_semantic_matches": sum(
            1
            for item in fixtures
            if item["cross_check"]["semantic_equal"] is True
        ),
        "cross_check_semantic_mismatches": sum(
            1
            for item in fixtures
            if item["cross_check"]["semantic_equal"] is False
        ),
    }
    observation_summary = {
        "total": len(observations),
        "ok": sum(
            1 for item in observations if item["status"] == "ok"
        ),
        "errors": sum(
            1 for item in observations if item["status"] == "error"
        ),
    }
    baseline = {
        "schema_version": 1,
        "oracle": {
            "gdtoolkit": paths.GDTOOLKIT_PIN,
            "gdtoolkit_commit": paths.GDTOOLKIT_COMMIT,
            "gd_tools_commit": paths.GDTOOLS_SNAPSHOT["commit"],
            "planner_api": "gd_tools.coverage.plan_generator.generate_plan",
            "plan_version": PLAN_VERSION,
            "plan_writer": (
                "gd_tools.coverage.plan_generator.write_plan_json"
            ),
            "plan_reader": "gd_tools.coverage.plan_generator.read_plan_json",
            "plan_json_format": (
                "compact JSON from write_plan_json "
                "(separators=(',', ':'), no trailing newline)"
            ),
        },
        "ordering": (
            "fixtures: declared order in COVERAGE_FIXTURE_NAMES; "
            "observations: declared order in "
            "capture_failure_observations; plan files: planner output "
            "file and point order preserved exactly"
        ),
        "isolation": (
            "Each fixture and synthetic project observation runs the "
            "planner in an isolated temporary project directory containing "
            "only the declared input files, matching "
            "gd-tools/tools/generate_expected_plans.py; snapshot fixtures "
            "are read without writing into gd-tools/."
        ),
        "capture_settings": {
            "console_columns": CONSOLE_COLUMNS,
            "rationale": (
                "generate_plan creates Rich Console() instances internally; "
                "COLUMNS is pinned during capture to prevent terminal-width "
                "line wrapping from making warning text environment-dependent."
            ),
            "stdout_stderr": (
                "Captured with redirect_stdout/redirect_stderr and normalized "
                "for documented volatile temp paths only."
            ),
        },
        "normalization": {
            "applied_to": [
                "fixtures[].stdout",
                "fixtures[].stderr",
                "observations[].stdout",
                "observations[].stderr",
                "observations[].error.message",
            ],
            "rules": ["checkout-root", "temp-paths"],
            "placeholders": {
                "checkout_root": "<CHECKOUT_ROOT>",
                "temp_dir": "<TEMP_DIR>",
            },
            "other_fields": (
                "Plan JSON bytes, source/expected hashes, point and file "
                "order, warnings (other than temp paths), and error "
                "messages (other than temp paths) are preserved exactly."
            ),
            "volatile_fields": [
                (
                    "temporary project/output paths in planner warnings "
                    "and errors (normalized to <TEMP_DIR>)"
                )
            ],
        },
        "summary": {
            "fixtures": fixture_summary,
            "observations": observation_summary,
            "plan_files": sum(
                1
                for rel in files
                if rel.startswith(
                    (paths.COVERAGE_GOLDEN_DIR / "plans").as_posix() + "/"
                )
            ),
        },
        "fixtures": fixtures,
        "observations": observations,
    }
    baseline_rel = (
        paths.COVERAGE_GOLDEN_DIR / "baseline.json"
    ).as_posix()
    files[baseline_rel] = _serialize_json(baseline)
    return files
