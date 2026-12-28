"""Additive RM-9a/RM-9b CLI oracle vectors and native comparator tests.

Additive vectors live in ``compat/fixtures/test_runner/`` as two JSON artifacts:

* ``additive_specs.json``: declarative vector specs (fixture, cwd, argv).
* ``additive_vectors.json``: captured oracle expectations derived through the
  same ``_capture_cli_vector`` path that produces the pinned baseline.

``test_specs_and_goldens_match_pinned_oracle`` re-derives both files from the
pinned Python oracle and requires byte-exact agreement, so the additive goldens
cannot drift. The native comparator test is opt-in via
``GDTOOLS_NATIVE_COMPARE=1``; when enabled it runs all 20 baseline vectors plus
the additive vectors through the same ``_run_vector`` comparison used by
``compare-native-test-runner``, defaulting to ``GDTOOLS_NATIVE_BINARY`` or the
built ``blood/.blood/bin/gdtools``. Phase 1 records the expected red result.

The legacy artifact-index divergence was retired from the 20 pinned baseline
vectors and from all additive vectors so every expectation asserts exact
upstream artifact-index parity. The two contradictory pre-RM-9a baseline
expectations (``cli_test_flag_parallel_unknown`` and
``cli_test_flag_compact_unknown``) were retired in the prior track; all 20
pinned baseline vector inputs remain frozen.
"""

from __future__ import annotations

import json
import os
import sys
import unittest
from pathlib import Path
from typing import Any

from gdtools_oracle import paths
from gdtools_oracle.test_runner_baselines import (
    TEST_RUNNER_SCHEMA_VERSION,
    _capture_cli_vector,
    _fake_godot_script,
    _native_unknown_option,
    _project_fixture,
    _suite_source,
)
from gdtools_oracle.test_runner_compare import (
    _run_vector,
    addon_expectations,
    compare_native_runner,
    load_test_runner_baseline,
)

ADDITIVE_FIXTURE_DIR = Path("compat/fixtures/test_runner")
SPECS_FILE = "additive_specs.json"
VECTORS_FILE = "additive_vectors.json"
PROOF_REPORT = Path(".conductor/evidence/phase-1-rm9b-red-comparator.json")

PASS_EXACT = {"stdout": "exact", "stderr": "exact"}
NATIVE_BINARY = Path("blood") / ".blood" / "bin" / "gdtools"
NATIVE_BINARY_ENV = "GDTOOLS_NATIVE_BINARY"
NATIVE_COMPARE_ENV = "GDTOOLS_NATIVE_COMPARE"


def _pass_fixture() -> dict[str, Any]:
    """Return the standard one-suite passing fake-Godot fixture."""
    return _project_fixture(
        files={
            "project/test/pass_suite.gd": _suite_source(
                "PassSuite", ["test_one", "test_two"], tags=["unit"]
            )
        }
    )


def _fail_fixture() -> dict[str, Any]:
    """Return the standard one-suite failing fake-Godot fixture."""
    fake = {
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
    return _project_fixture(
        fake=fake,
        files={
            "project/test/fail_suite.gd": _suite_source(
                "FailSuite", ["test_pass", "test_fail"]
            )
        },
    )


def _spec(
    vector_id: str,
    argv: list[str],
    description: str,
    *,
    category: str = "runner",
    fixture: dict[str, Any] | None = None,
    expected_files: list[str] | None = None,
    verify_addon: bool = False,
    native_expected: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build one declarative additive vector spec."""
    record: dict[str, Any] = {
        "id": vector_id,
        "category": category,
        "description": description,
        "fixture": fixture if fixture is not None else _pass_fixture(),
        "cwd": "project",
        "argv": list(argv),
        "compare": dict(PASS_EXACT),
    }
    if expected_files:
        record["expected_files"] = list(expected_files)
    if verify_addon:
        record["verify_addon"] = True
    if native_expected is not None:
        record["native_expected"] = native_expected
    return record


def _deferred_spec(
    vector_id: str,
    argv: list[str],
    description: str,
    option: str,
) -> dict[str, Any]:
    """Build a deferred unknown-option vector with the native contract."""
    return _spec(
        vector_id,
        argv,
        description,
        category="flag_validation",
        native_expected=_native_unknown_option(option),
    )


def _snapshot_env_godot_script() -> str:
    """Emit worker snapshot/strict env values as an obsolete-snapshot probe.

    Worker stdout/stderr is captured into the run log and is not printed on a
    passing run. Writing a snapshot-named file under ``.gd-tools/snapshots``
    makes the exact worker env values observable in the obsolete-snapshot
    section of both JSON and human output, identically for upstream and
    native binaries.
    """
    marker = 'if script.endswith("gd_tools_test_runner.gd"):\n'
    probe = (
        "    def _env_token(name):\n"
        "        return (\n"
        '            os.environ.get(name, "unset")\n'
        '            .replace("<", "")\n'
        '            .replace(">", "")\n'
        "        )\n"
        "    _probe_dir = (\n"
        '        here / ".gd-tools" / "snapshots"\n'
        '        / "AlphaSuite" / "env_probe"\n'
        "    )\n"
        "    _probe_dir.mkdir(parents=True, exist_ok=True)\n"
        '    (_probe_dir / (\n'
        '        "check_" + _env_token("GD_TOOLS_SNAPSHOT_CHECK")\n'
        '        + "_update_" + _env_token("GD_TOOLS_SNAPSHOT_UPDATE")\n'
        '        + "_strict_" + _env_token("GD_TOOLS_STRICT_ORPHANS")\n'
        '        + ".snap"\n'
        '    )).write_text("env\\n", encoding="utf-8")\n'
    )
    return _fake_godot_script().replace(marker, marker + probe, 1)


def _multi_fixture(
    *,
    toml: str | None = None,
    fake: dict[str, Any] | None = None,
    extra_files: dict[str, str] | None = None,
    worker_env: bool = False,
) -> dict[str, Any]:
    """Return a five-suite project fixture for shard/ordering coverage."""
    files = {
        f"project/test/{name.lower()}_suite.gd": _suite_source(
            f"{name}Suite",
            [f"test_{name.lower()}_one", f"test_{name.lower()}_two"],
        )
        for name in ("Alpha", "Bravo", "Charlie", "Delta", "Echo")
    }
    if extra_files:
        files.update(extra_files)
    fixture = _project_fixture(toml=toml, fake=fake, files=files)
    if worker_env:
        fixture["files"]["project/fake_godot.py"] = (
            _snapshot_env_godot_script()
        )
    return fixture


def _config_toml(extra_lines: str) -> str:
    """Return a project config with selected [test] fallback values."""
    return (
        "[godot]\n"
        'binary = "./fake_godot.py"\n'
        "\n[test]\n"
        'test_dirs = ["test"]\n'
        + extra_lines
    )


def _flaky_fixture() -> dict[str, Any]:
    """Return a fixture producing flaky, skipped, and failing test results."""
    fake = {
        "runner": {
            "status": "failed",
            "tests": {
                "test_one": {"status": "passed"},
                "test_two": {
                    "status": "passed",
                    "attempts": 2,
                    "first_failure_message": "transient timeout",
                },
                "test_three": {"status": "skipped"},
                "test_four": {
                    "status": "failed",
                    "message": "assertion failed",
                },
            },
        }
    }
    return _project_fixture(
        fake=fake,
        files={
            "project/test/flaky_suite.gd": _suite_source(
                "FlakySuite",
                ["test_one", "test_two", "test_three", "test_four"],
            )
        },
    )


def _snapshot_fixture(**kwargs: Any) -> dict[str, Any]:
    """Return a fixture with snapshot diagnostics and an obsolete snapshot."""
    defaults: dict[str, Any] = {
        "fake": {
            "runner": {
                "status": "passed",
                "tests": {
                    "test_alpha_one": {
                        "status": "passed",
                        "diagnostics": {
                            "snapshots_written": [
                                "AlphaSuite/test_alpha_one/first"
                            ],
                            "snapshots_matched": 2,
                        },
                    },
                    "test_alpha_two": {
                        "status": "passed",
                        "diagnostics": {
                            "snapshots_updated": [
                                "AlphaSuite/test_alpha_two/second"
                            ]
                        },
                    },
                },
            }
        },
        "extra_files": {
            "project/.gd-tools/snapshots/AlphaSuite/test_old/obsolete.snap": (
                "stored snapshot\n"
            )
        },
        "worker_env": True,
    }
    defaults.update(kwargs)
    return _multi_fixture(**defaults)


def _additive_specs() -> tuple[dict[str, Any], ...]:
    """Return the declared RM-9a additive CLI vectors in stable order."""
    pass_fixture = _pass_fixture()
    fail_fixture = _fail_fixture()
    multi = _multi_fixture()
    config_seed = _multi_fixture(toml=_config_toml("seed = 7\n"))
    config_random = _multi_fixture(
        toml=_config_toml("random_order = true\nseed = 0\n")
    )
    config_snapshot = _snapshot_fixture(
        toml=_config_toml("snapshot_check = true\n")
    )
    config_all = _snapshot_fixture(
        toml=_config_toml(
            "parallel = 2\n"
            "durations = 0\n"
            "strict_orphans = true\n"
            "random_order = true\n"
            "seed = 0\n"
            "snapshot_check = true\n"
        )
    )
    flaky = _flaky_fixture()
    snapshot = _snapshot_fixture()
    specs = [
        # Accepted flag forms and defaults.
        _spec(
            "cli_rm9a_parallel_bare",
            ["--json", "test", "--parallel"],
            "--parallel bare form selects the flag value of 4.",
        ),
        _spec(
            "cli_rm9a_parallel_eq",
            ["--json", "test", "--parallel=4"],
            "--parallel=4 long equals form.",
        ),
        _spec(
            "cli_rm9a_parallel_value",
            ["--json", "test", "--parallel", "2"],
            "--parallel with an explicit integer value.",
        ),
        _spec(
            "cli_rm9a_parallel_max",
            ["--json", "test", "--parallel=32"],
            "--parallel accepts the upper bound 32.",
        ),
        _spec(
            "cli_rm9a_durations_bare",
            ["--json", "test", "--durations"],
            "--durations bare form selects the flag value of 10.",
        ),
        _spec(
            "cli_rm9a_durations_eq",
            ["--json", "test", "--durations=10"],
            "--durations=10 long equals form.",
        ),
        _spec(
            "cli_rm9a_durations_zero",
            ["--json", "test", "--durations=0"],
            "--durations=0 shows all test durations.",
        ),
        _spec(
            "cli_rm9a_durations_value",
            ["--json", "test", "--durations", "3"],
            "--durations with an explicit integer value.",
        ),
        _spec(
            "cli_rm9a_compact_json",
            ["--json", "test", "--compact"],
            "--compact leaves the --json payload unchanged.",
        ),
        _spec(
            "cli_rm9a_compact_human",
            ["test", "--compact"],
            "--compact renders short failure lines in human output.",
            fixture=fail_fixture,
        ),
        _spec(
            "cli_rm9a_durations_human",
            ["test", "--durations"],
            "--durations renders the slowest-test report in human output.",
        ),
        _spec(
            "cli_rm9a_exitfirst_long",
            ["--json", "test", "--exitfirst"],
            "--exitfirst long flag form.",
        ),
        _spec(
            "cli_rm9a_exitfirst_short",
            ["--json", "test", "-x"],
            "-x short flag form.",
        ),
        _spec(
            "cli_rm9a_isolate_eq",
            ["--json", "test", "--isolate=suite"],
            "--isolate=suite long equals form.",
        ),
        _spec(
            "cli_rm9a_isolate_value",
            ["--json", "test", "--isolate", "suite"],
            "--isolate suite value form.",
        ),
        _spec(
            "cli_rm9a_strict_orphans",
            ["--json", "test", "--strict-orphans"],
            "--strict-orphans enables strict orphan detection.",
        ),
        _spec(
            "cli_rm9a_no_strict_orphans",
            ["--json", "test", "--no-strict-orphans"],
            "--no-strict-orphans disables strict orphan detection.",
        ),
        _spec(
            "cli_rm9a_no_cache",
            ["--json", "test", "--no-cache"],
            "--no-cache bypasses preflight and import caches.",
        ),
        _spec(
            "cli_rm9a_combined",
            [
                "--json",
                "test",
                "--parallel=2",
                "--durations=0",
                "--exitfirst",
                "--isolate=suite",
                "--strict-orphans",
                "--no-cache",
                "--compact",
            ],
            "All RM-9a execution flags together on the JSON surface.",
            expected_files=["project/.gd-tools/results.xml"],
        ),
        # Range, type, choice, and missing-value errors.
        _spec(
            "cli_rm9a_parallel_zero",
            ["--json", "test", "--parallel", "0"],
            "--parallel 0 is below the allowed range.",
            category="flag_validation",
            fixture=pass_fixture,
        ),
        _spec(
            "cli_rm9a_parallel_too_high",
            ["--json", "test", "--parallel", "33"],
            "--parallel 33 is above the allowed range.",
            category="flag_validation",
            fixture=pass_fixture,
        ),
        _spec(
            "cli_rm9a_parallel_not_int",
            ["--json", "test", "--parallel", "abc"],
            "--parallel abc is not an integer.",
            category="flag_validation",
            fixture=pass_fixture,
        ),
        _spec(
            "cli_rm9a_parallel_missing_value",
            ["--json", "test", "--parallel"],
            "--parallel without a value or --opt= form is rejected.",
            category="flag_validation",
            fixture=pass_fixture,
        ),
        _spec(
            "cli_rm9a_durations_negative",
            ["--json", "test", "--durations", "-1"],
            "--durations -1 is an unknown option token in Click.",
            category="flag_validation",
            fixture=pass_fixture,
        ),
        _spec(
            "cli_rm9a_durations_eq_negative",
            ["--json", "test", "--durations=-1"],
            "--durations=-1 is below zero.",
            category="flag_validation",
            fixture=pass_fixture,
        ),
        _spec(
            "cli_rm9a_durations_not_int",
            ["--json", "test", "--durations", "abc"],
            "--durations abc is not an integer.",
            category="flag_validation",
            fixture=pass_fixture,
        ),
        _spec(
            "cli_rm9a_durations_missing_value",
            ["--json", "test", "--durations"],
            "--durations without a value or --opt= form is rejected.",
            category="flag_validation",
            fixture=pass_fixture,
        ),
        _spec(
            "cli_rm9a_isolate_invalid",
            ["--json", "test", "--isolate=other"],
            "--isolate rejects choices other than suite.",
            category="flag_validation",
            fixture=pass_fixture,
        ),
        _spec(
            "cli_rm9a_compact_value_rejected",
            ["--json", "test", "--compact=yes"],
            "--compact does not accept a value.",
            category="flag_validation",
            fixture=pass_fixture,
        ),
        _spec(
            "cli_rm9a_exitfirst_eq_rejected",
            ["--json", "test", "--exitfirst=true"],
            "--exitfirst does not accept a value.",
            category="flag_validation",
            fixture=pass_fixture,
        ),
        _spec(
            "cli_rm9a_no_cache_value_rejected",
            ["--json", "test", "--no-cache=1"],
            "--no-cache does not accept a value.",
            category="flag_validation",
            fixture=pass_fixture,
        ),
        # Deferred flags remain unknown options with the exact Click wording.
        _deferred_spec(
            "cli_rm9a_deferred_coverage",
            ["--json", "test", "--coverage"],
            "--coverage is deferred to RM-10 and rejected as unknown.",
            "--coverage",
        ),
        _deferred_spec(
            "cli_rm9a_deferred_watch",
            ["--json", "test", "--watch"],
            "--watch is deferred to RM-11 and rejected as unknown.",
            "--watch",
        ),
        _deferred_spec(
            "cli_rm9a_deferred_shard",
            ["--json", "test", "--shard=1/2"],
            "--shard is deferred to RM-9b and rejected as unknown.",
            "--shard",
        ),
        _deferred_spec(
            "cli_rm9a_deferred_random_order",
            ["--json", "test", "--random-order"],
            "--random-order is deferred to RM-9b and rejected as unknown.",
            "--random-order",
        ),
        _deferred_spec(
            "cli_rm9a_deferred_seed",
            ["--json", "test", "--seed=7"],
            "--seed is deferred to RM-9b and rejected as unknown.",
            "--seed",
        ),
        _deferred_spec(
            "cli_rm9a_deferred_snapshot_check",
            ["--json", "test", "--snapshot-check"],
            "--snapshot-check is deferred to RM-9b and rejected as unknown.",
            "--snapshot-check",
        ),
        _deferred_spec(
            "cli_rm9a_deferred_changed",
            ["--json", "test", "--changed"],
            "--changed is deferred to RM-11 and rejected as unknown.",
            "--changed",
        ),
        # RM-9b: shard selection (valid, empty, and invalid forms).
        _spec(
            "cli_rm9b_shard_1_of_1",
            ["--json", "test", "--shard", "1/1"],
            "--shard 1/1 runs every discovered suite.",
            fixture=multi,
        ),
        _spec(
            "cli_rm9b_shard_1_of_2",
            ["--json", "test", "--shard=1/2"],
            "--shard=1/2 selects the even plan indices.",
            fixture=multi,
        ),
        _spec(
            "cli_rm9b_shard_2_of_2",
            ["--json", "test", "--shard", "2/2"],
            "--shard 2/2 selects the odd plan indices.",
            fixture=multi,
        ),
        _spec(
            "cli_rm9b_shard_2_of_4",
            ["--json", "test", "--shard=2/4"],
            "--shard=2/4 selects plan indices 1, 5, 9, ...",
            fixture=multi,
        ),
        _spec(
            "cli_rm9b_shard_4_of_4",
            ["--json", "test", "--shard=4/4"],
            "--shard=4/4 selects index 3 of the five suites.",
            fixture=multi,
        ),
        _spec(
            "cli_rm9b_shard_empty",
            ["--json", "test", "--shard=6/6"],
            "--shard with no assigned suites succeeds with a notice.",
            fixture=multi,
        ),
        _spec(
            "cli_rm9b_shard_missing_slash",
            ["--json", "test", "--shard=2"],
            "--shard requires the K/N form.",
            category="flag_validation",
            fixture=multi,
        ),
        _spec(
            "cli_rm9b_shard_empty_parts",
            ["--json", "test", "--shard=/2"],
            "--shard rejects empty K or N parts.",
            category="flag_validation",
            fixture=multi,
        ),
        _spec(
            "cli_rm9b_shard_three_parts",
            ["--json", "test", "--shard=1/2/3"],
            "--shard rejects more than one slash.",
            category="flag_validation",
            fixture=multi,
        ),
        _spec(
            "cli_rm9b_shard_non_integer",
            ["--json", "test", "--shard=a/2"],
            "--shard rejects non-integer parts.",
            category="flag_validation",
            fixture=multi,
        ),
        _spec(
            "cli_rm9b_shard_zero_k",
            ["--json", "test", "--shard=0/2"],
            "--shard requires K >= 1.",
            category="flag_validation",
            fixture=multi,
        ),
        _spec(
            "cli_rm9b_shard_zero_n",
            ["--json", "test", "--shard=1/0"],
            "--shard requires N >= 1.",
            category="flag_validation",
            fixture=multi,
        ),
        _spec(
            "cli_rm9b_shard_k_gt_n",
            ["--json", "test", "--shard=3/2"],
            "--shard requires K <= N.",
            category="flag_validation",
            fixture=multi,
        ),
        _spec(
            "cli_rm9b_shard_missing_value",
            ["--json", "test", "--shard"],
            "--shard without a value is rejected.",
            category="flag_validation",
            fixture=multi,
        ),
        _spec(
            "cli_rm9b_shard_and_watch",
            ["--json", "test", "--shard=1/2", "--watch"],
            "--shard and --watch are mutually exclusive before config.",
            category="flag_validation",
            fixture=multi,
        ),
        # RM-9b: random ordering, seeding, and replay.
        _spec(
            "cli_rm9b_random_order_seeded",
            ["--json", "test", "--random-order", "--seed", "42"],
            "--random-order with --seed 42 shuffles deterministically.",
            fixture=multi,
        ),
        _spec(
            "cli_rm9b_seed_only",
            ["--json", "test", "--seed=42"],
            "--seed implies random ordering.",
            fixture=multi,
        ),
        _spec(
            "cli_rm9b_seed_zero",
            ["--json", "test", "--seed", "0"],
            "--seed 0 is a legal explicit seed.",
            fixture=multi,
        ),
        _spec(
            "cli_rm9b_random_order_config_seed",
            ["--json", "test", "--random-order"],
            "--random-order resolves the configured seed when omitted.",
            fixture=config_seed,
        ),
        _spec(
            "cli_rm9b_no_random_order",
            ["--json", "test", "--no-random-order"],
            "--no-random-order overrides configured random_order and seed.",
            fixture=config_random,
        ),
        _spec(
            "cli_rm9b_no_random_order_with_seed",
            ["--json", "test", "--no-random-order", "--seed=42"],
            "--no-random-order wins over an explicit --seed.",
            fixture=multi,
        ),
        _spec(
            "cli_rm9b_random_order_human",
            ["test", "--random-order", "--seed=42"],
            "Human mode prints the replay seed and the artifact line.",
            fixture=multi,
        ),
        _spec(
            "cli_rm9b_random_order_with_shard",
            ["--json", "test", "--shard=2/4", "--random-order", "--seed=42"],
            "Shard membership is computed before seeded ordering.",
            fixture=multi,
        ),
        _spec(
            "cli_rm9b_seed_negative",
            ["--json", "test", "--seed=-1"],
            "--seed rejects negative integers.",
            category="flag_validation",
            fixture=multi,
        ),
        _spec(
            "cli_rm9b_seed_not_int",
            ["--json", "test", "--seed", "abc"],
            "--seed rejects non-integer values.",
            category="flag_validation",
            fixture=multi,
        ),
        _spec(
            "cli_rm9b_seed_missing_value",
            ["--json", "test", "--seed"],
            "--seed without a value is rejected.",
            category="flag_validation",
            fixture=multi,
        ),
        # RM-9b: snapshot check/update flags and worker env propagation.
        _spec(
            "cli_rm9b_snapshot_check",
            ["--json", "test", "--snapshot-check"],
            "--snapshot-check sets check env and reports snapshot activity.",
            fixture=snapshot,
        ),
        _spec(
            "cli_rm9b_snapshot_update",
            ["--json", "test", "--snapshot-update"],
            "--snapshot-update sets update env and clears check env.",
            fixture=snapshot,
        ),
        _spec(
            "cli_rm9b_snapshot_check_and_update",
            ["--json", "test", "--snapshot-check", "--snapshot-update"],
            "--snapshot-check and --snapshot-update are mutually exclusive.",
            category="flag_validation",
            fixture=snapshot,
        ),
        _spec(
            "cli_rm9b_snapshot_check_human",
            ["test", "--snapshot-check"],
            "Human mode reports snapshots and the published artifact line.",
            fixture=snapshot,
        ),
        _spec(
            "cli_rm9b_snapshot_update_over_config_check",
            ["--json", "test", "--snapshot-update"],
            "--snapshot-update overrides configured snapshot_check.",
            fixture=config_snapshot,
        ),
        # RM-9b: artifact index, JUnit property, flaky detection, config.
        _spec(
            "cli_rm9b_flaky_junit_artifact_index",
            ["--json", "test"],
            "Flaky tests, skipped tests, JUnit artifact_index, and index path.",
            fixture=flaky,
            expected_files=["project/.gd-tools/results.xml"],
        ),
        _spec(
            "cli_rm9b_flaky_human",
            ["test"],
            "Human mode reports flaky tests and the published artifact line.",
            fixture=flaky,
        ),
        _spec(
            "cli_rm9b_config_fallback_all",
            ["--json", "test"],
            "All six [test] fallback values drive execution and worker env.",
            fixture=config_all,
            expected_files=["project/.gd-tools/results.xml"],
        ),
        _spec(
            "cli_rm9b_config_fallback_all_human",
            ["test"],
            "Human mode renders the configured durations table and worker env.",
            fixture=config_all,
        ),
        _spec(
            "cli_rm9b_config_cli_overrides",
            [
                "--json",
                "test",
                "--no-random-order",
                "--seed=42",
                "--snapshot-update",
                "--no-strict-orphans",
            ],
            "Explicit CLI flags override every configured fallback.",
            fixture=config_all,
        ),
        _spec(
            "cli_rm9b_config_seed_zero",
            ["--json", "test"],
            "Configured seed = 0 is honored as an explicit seed.",
            fixture=config_random,
        ),
        _spec(
            "cli_rm9b_config_snapshot_check",
            ["--json", "test"],
            "Configured snapshot_check sets the worker check env.",
            fixture=config_snapshot,
        ),
    ]
    return tuple(specs)


def _serialize_json(data: Any) -> bytes:
    """Serialize deterministic UTF-8 JSON with sorted keys and trailing LF."""
    return (json.dumps(data, indent=2, sort_keys=True) + "\n").encode("utf-8")


def capture_additive_vectors(root: Path) -> list[dict[str, Any]]:
    """Capture additive vector expectations from the pinned Python oracle.

    Args:
        root: Repository root containing the additive fixture directory.

    Returns:
        Captured vector records in declared order.
    """
    del root
    return [_capture_cli_vector(spec) for spec in _additive_specs()]


def regenerate(root: Path) -> tuple[int, int]:
    """Write additive specs and captured goldens under the fixture directory.

    Args:
        root: Repository root containing the additive fixture directory.

    Returns:
        Number of spec and vector records written.
    """
    specs = list(_additive_specs())
    vectors = capture_additive_vectors(root)
    target = root / ADDITIVE_FIXTURE_DIR
    target.mkdir(parents=True, exist_ok=True)
    (target / SPECS_FILE).write_bytes(_serialize_json(specs))
    (target / VECTORS_FILE).write_bytes(_serialize_json(vectors))
    return len(specs), len(vectors)


def load_additive_vectors(root: Path) -> list[dict[str, Any]]:
    """Load the committed additive vector goldens.

    Args:
        root: Repository root containing the additive fixture directory.

    Returns:
        Parsed list of additive vector records.
    """
    path = root / ADDITIVE_FIXTURE_DIR / VECTORS_FILE
    return json.loads(path.read_text(encoding="utf-8"))


def _native_binary(root: Path) -> Path | None:
    """Return the native binary when comparison is explicitly enabled."""
    if os.environ.get(NATIVE_COMPARE_ENV) != "1":
        return None
    configured = os.environ.get(NATIVE_BINARY_ENV)
    candidate = Path(configured) if configured else root / NATIVE_BINARY
    if candidate.is_file() and os.access(candidate, os.X_OK):
        return candidate.resolve()
    return None


class AdditiveOracleVectorTests(unittest.TestCase):
    """Pinned Python-oracle additive vectors and red/green comparator proof."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.root = paths.installed_repo_root()
        cls.baseline = load_test_runner_baseline(cls.root)
        cls.vectors = load_additive_vectors(cls.root)

    def test_specs_and_goldens_match_pinned_oracle(self) -> None:
        """Specs and captured goldens match the pinned Python oracle."""
        specs_path = self.root / ADDITIVE_FIXTURE_DIR / SPECS_FILE
        vectors_path = self.root / ADDITIVE_FIXTURE_DIR / VECTORS_FILE
        self.assertEqual(
            specs_path.read_bytes(),
            _serialize_json(list(_additive_specs())),
        )
        self.assertEqual(
            vectors_path.read_bytes(),
            _serialize_json(capture_additive_vectors(self.root)),
        )
        self.assertEqual(
            len(self.vectors), len(_additive_specs())
        )

    def test_existing_baseline_vectors_are_byte_stable(self) -> None:
        """The pinned 20 baseline vectors stay intact and schema-compatible."""
        self.assertEqual(self.baseline["schema_version"],
                         TEST_RUNNER_SCHEMA_VERSION)
        self.assertEqual(len(self.baseline["cli_vectors"]), 20)
        self.assertEqual(
            self.baseline["summary"]["cli_vectors"],
            len(self.baseline["cli_vectors"]),
        )
        additive_ids = {vector["id"] for vector in self.vectors}
        baseline_ids = {
            vector["id"] for vector in self.baseline["cli_vectors"]
        }
        self.assertTrue(additive_ids.isdisjoint(baseline_ids))
        self.assertGreaterEqual(len(additive_ids), 30)

    def test_ac1_required_flag_forms_and_error_vectors(self) -> None:
        """AC-1 flag forms, defaults, and range/type errors are covered."""
        by_id = {vector["id"]: vector for vector in self.vectors}
        required_forms = {
            "cli_rm9a_parallel_bare": ["--parallel"],
            "cli_rm9a_parallel_eq": ["--parallel=4"],
            "cli_rm9a_parallel_value": ["--parallel", "2"],
            "cli_rm9a_durations_bare": ["--durations"],
            "cli_rm9a_durations_eq": ["--durations=10"],
            "cli_rm9a_exitfirst_short": ["-x"],
            "cli_rm9a_isolate_eq": ["--isolate=suite"],
            "cli_rm9a_parallel_zero": ["--parallel", "0"],
            "cli_rm9a_parallel_too_high": ["--parallel", "33"],
            "cli_rm9a_parallel_not_int": ["--parallel", "abc"],
            "cli_rm9a_durations_negative": ["--durations", "-1"],
            "cli_rm9a_durations_eq_negative": ["--durations=-1"],
            "cli_rm9a_durations_not_int": ["--durations", "abc"],
        }
        for vector_id, token_list in required_forms.items():
            self.assertIn(vector_id, by_id)
            for token in token_list:
                self.assertIn(token, by_id[vector_id]["argv"])
        for vector_id in (
            "cli_rm9a_parallel_zero",
            "cli_rm9a_durations_negative",
            "cli_rm9a_durations_eq_negative",
        ):
            self.assertEqual(
                by_id[vector_id]["expected"]["exit_code"], 2
            )
        self.assertIn(
            "must be an integer between 1 and 32.",
            by_id["cli_rm9a_parallel_zero"]["expected"]["stderr"],
        )
        # Click's flag_value option treats a negative literal as an unknown
        # option token before _validate_durations runs, in Python and native.
        for vector_id in (
            "cli_rm9a_durations_negative",
            "cli_rm9a_durations_eq_negative",
        ):
            self.assertEqual(
                by_id[vector_id]["expected"]["stderr"],
                "Error: No such option '-1'.\n",
            )

    def test_deferred_unknown_option_contract(self) -> None:
        """Deferred flags reject with exact Click error wording and exit 2."""
        specs = {spec["id"]: spec for spec in _additive_specs()}
        deferred = [
            vector for vector in self.vectors
            if specs[vector["id"]]["category"] == "flag_validation"
            and "native_expected" in specs[vector["id"]]
        ]
        self.assertGreaterEqual(len(deferred), 5)
        for vector in deferred:
            expected = specs[vector["id"]]["native_expected"]
            self.assertEqual(vector["expected"], expected)
            self.assertEqual(vector["expected"]["exit_code"], 2)
            payload = json.loads(vector["expected"]["stdout"])
            self.assertEqual(payload["command"], "test")
            self.assertEqual(payload["data"], {})
            self.assertEqual(payload["ok"], False)
            self.assertEqual(payload["errors"][0]["code"], "NoSuchOption")
            self.assertEqual(
                payload["errors"][0]["message"],
                expected["stderr"].removeprefix("Error: ").rstrip("\n"),
            )
        # The authored rejection format matches the pinned baseline's
        # remaining deferred unknown-option vectors (--base, --watch, --shard);
        # the two legacy --parallel/--compact divergences were retired when
        # those flags landed in RM-9a.
        baseline_deferred = [
            vector for vector in self.baseline["cli_vectors"]
            if vector["expected"]["stderr"].startswith(
                "Error: No such option '"
            )
        ]
        self.assertEqual(len(baseline_deferred), 3)
        for vector in baseline_deferred:
            self.assertEqual(vector["expected"]["exit_code"], 2)
            self.assertTrue(
                vector["expected"]["stderr"].startswith(
                    "Error: No such option '"
                )
            )
            payload = json.loads(vector["expected"]["stdout"])
            self.assertEqual(payload["errors"][0]["code"], "NoSuchOption")

    def test_rm9b_additive_coverage_and_exact_parity(self) -> None:
        """RM-9b vectors cover flags, ordering, artifacts, and config."""
        by_id = {vector["id"]: vector for vector in self.vectors}
        rm9b = {
            vector_id: vector for vector_id, vector in by_id.items()
            if vector_id.startswith("cli_rm9b_")
        }
        self.assertGreaterEqual(len(rm9b), 35)
        for vector in self.vectors:
            self.assertNotIn("divergence", vector)

        required_flags = {
            "cli_rm9b_shard_2_of_4": ["--shard=2/4"],
            "cli_rm9b_shard_empty": ["--shard=6/6"],
            "cli_rm9b_random_order_seeded": [
                "--random-order", "--seed", "42"
            ],
            "cli_rm9b_no_random_order": ["--no-random-order"],
            "cli_rm9b_seed_zero": ["--seed", "0"],
            "cli_rm9b_snapshot_check": ["--snapshot-check"],
            "cli_rm9b_snapshot_update": ["--snapshot-update"],
            "cli_rm9b_shard_and_watch": ["--shard=1/2", "--watch"],
        }
        for vector_id, tokens in required_flags.items():
            self.assertIn(vector_id, rm9b)
            for token in tokens:
                self.assertIn(token, rm9b[vector_id]["argv"])

        self.assertEqual(
            rm9b["cli_rm9b_shard_2_of_4"]["expected"]["stderr"],
            "Running shard 2/4 (1 of 5 suites).\n"
            "Run artifacts: <TEMP_DIR>/work/project/.gd-tools/artifacts/"
            "<RUN_ID>/artifacts.json\n[OK] All 2 test(s) passed.\n",
        )
        self.assertIn(
            "--shard 6/6: no suites assigned to this shard; nothing to run.",
            rm9b["cli_rm9b_shard_empty"]["expected"]["stderr"],
        )
        for vector_id, message in (
            ("cli_rm9b_shard_missing_slash", "must be of the form K/N"),
            (
                "cli_rm9b_shard_non_integer",
                "must be of the form K/N with integer parts",
            ),
            ("cli_rm9b_shard_k_gt_n", "requires 1 <= K <= N"),
            ("cli_rm9b_shard_and_watch", "--shard and --watch cannot be"),
            ("cli_rm9b_snapshot_check_and_update",
             "--snapshot-check and --snapshot-update cannot be"),
            ("cli_rm9b_seed_negative", "-1 is not in the range x>=0."),
        ):
            self.assertEqual(
                rm9b[vector_id]["expected"]["exit_code"], 2
            )
            self.assertIn(message, rm9b[vector_id]["expected"]["stderr"])

        for vector_id, seed in (
            ("cli_rm9b_seed_zero", 0),
            ("cli_rm9b_random_order_config_seed", 7),
        ):
            self.assertIn(
                f"Random order: seed {seed} (replay with --seed {seed})",
                rm9b[vector_id]["expected"]["stderr"],
            )
        self.assertNotIn(
            "Random order: seed",
            rm9b["cli_rm9b_no_random_order"]["expected"]["stderr"],
        )

        payload = json.loads(
            rm9b["cli_rm9b_flaky_junit_artifact_index"]["expected"]["stdout"]
        )
        self.assertIn(
            "<RUN_ID>/artifacts.json",
            payload["data"]["artifact_index_path"],
        )
        junit = rm9b["cli_rm9b_flaky_junit_artifact_index"][
            "expected_files"
        ]["project/.gd-tools/results.xml"]
        self.assertIn(
            '<property name="artifact_index" value="', junit
        )
        self.assertIn('<property name="flaky" value="true" />', junit)
        self.assertIn("Flaky tests (1):", rm9b["cli_rm9b_flaky_human"][
            "expected"
        ]["stdout"])

        self.assertIn(
            "Snapshots: 1 written, 1 updated, 2 matched, 0 failed",
            rm9b["cli_rm9b_snapshot_check"]["expected"]["stderr"],
        )
        self.assertIn(
            "AlphaSuite/env_probe/check_1_update_unset_strict_unset.snap",
            rm9b["cli_rm9b_snapshot_check"]["expected"]["stderr"],
        )
        self.assertIn(
            "AlphaSuite/env_probe/check_unset_update_1_strict_unset.snap",
            rm9b["cli_rm9b_snapshot_update"]["expected"]["stderr"],
        )
        self.assertIn(
            "AlphaSuite/env_probe/check_1_update_unset_strict_1.snap",
            rm9b["cli_rm9b_config_fallback_all"]["expected"]["stderr"],
        )
        self.assertIn(
            "Slowest Tests",
            rm9b["cli_rm9b_config_fallback_all_human"]["expected"]["stdout"],
        )


def _compare_and_record_proof(
    root: Path,
    binary: Path,
    baseline: dict[str, Any],
    vectors: list[dict[str, Any]],
) -> tuple[dict[str, Any], list[dict[str, Any]], dict[str, Any]]:
    """Run compare-native-test-runner over all vectors and record the proof."""
    baseline_report = compare_native_runner(binary, root)
    expected_addons = addon_expectations(baseline["addon_files"], root)
    additive_mismatches: list[dict[str, Any]] = []
    for vector in vectors:
        additive_mismatches.extend(
            _run_vector(binary, vector, expected_addons, 60)
        )
    additive_red = {item["id"] for item in additive_mismatches}
    rm9b_ids = {
        vector["id"] for vector in vectors
        if vector["id"].startswith("cli_rm9b_")
    }
    proof = {
        "command": "compare-native-test-runner",
        "binary": str(binary.relative_to(root)),
        "baseline": {
            "status": baseline_report["status"],
            "checked": baseline_report["checked"],
        },
        "baseline_mismatch_ids": [
            item["id"] for item in baseline_report["mismatches"]
        ],
        "additive_checked": len(vectors),
        "additive_mismatch_count": len(additive_mismatches),
        "additive_red_ids": sorted(additive_red),
        "rm9b_total": len(rm9b_ids),
        "rm9b_red_ids": sorted(additive_red & rm9b_ids),
        "rm9b_green_ids": sorted(rm9b_ids - additive_red),
        "first_additive_mismatch": (
            additive_mismatches[0] if additive_mismatches else None
        ),
    }
    path = root / PROOF_REPORT
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(proof, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return baseline_report, additive_mismatches, proof


@unittest.skipUnless(
    _native_binary(paths.installed_repo_root()),
    f"{NATIVE_BINARY_ENV} or built {NATIVE_BINARY} is required",
)
class AdditiveNativeComparatorTests(unittest.TestCase):
    """Compare the native binary against baseline and additive vectors."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.root = paths.installed_repo_root()
        cls.binary = _native_binary(cls.root)
        assert cls.binary is not None
        cls.baseline = load_test_runner_baseline(cls.root)
        cls.vectors = load_additive_vectors(cls.root)

    def test_compare_native_runner_all_vectors(self) -> None:
        """Baseline and additive vectors match the oracle (red in Phase 1)."""
        baseline_report, additive_mismatches, _ = _compare_and_record_proof(
            self.root, self.binary, self.baseline, self.vectors
        )
        self.assertEqual(
            baseline_report["status"], "ok",
            json.dumps(baseline_report["mismatches"], indent=2),
        )
        self.assertEqual(
            len(additive_mismatches), 0,
            f"{len(additive_mismatches)} additive mismatches; first: "
            + json.dumps(additive_mismatches[:2], sort_keys=True),
        )


@unittest.skipIf(
    os.environ.get(NATIVE_COMPARE_ENV) == "1",
    "opt-in comparator test already records the proof",
)
@unittest.skipUnless(
    (paths.installed_repo_root() / NATIVE_BINARY).is_file(),
    f"built {NATIVE_BINARY} is required for the red comparator proof",
)
class NativeRedProofRecorderTests(unittest.TestCase):
    """Record the opt-in native comparator proof for Phase 1."""

    def test_record_phase_1_red_comparator_proof(self) -> None:
        """Write the red comparison report without asserting red forever."""
        root = paths.installed_repo_root()
        binary = (root / NATIVE_BINARY).resolve()
        baseline = load_test_runner_baseline(root)
        vectors = load_additive_vectors(root)
        _, _, proof = _compare_and_record_proof(
            root, binary, baseline, vectors
        )
        known_ids = (
            {vector["id"] for vector in baseline["cli_vectors"]}
            | {vector["id"] for vector in vectors}
        )
        self.assertTrue(
            set(proof["baseline_mismatch_ids"])
            | set(proof["additive_red_ids"]) <= known_ids
        )
        self.assertEqual(
            proof["rm9b_total"],
            len(proof["rm9b_red_ids"]) + len(proof["rm9b_green_ids"]),
        )
        self.assertEqual(proof["baseline"]["checked"], 20)
        self.assertTrue((root / PROOF_REPORT).is_file())


def main() -> int:
    """Regenerate additive specs and goldens from the pinned Python oracle."""
    root = paths.installed_repo_root()
    specs, vectors = regenerate(root)
    print(f"wrote {specs} additive specs and {vectors} additive vectors")
    return 0


if __name__ == "__main__":
    sys.exit(main())
