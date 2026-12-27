"""Additive RM-9a CLI oracle vectors and native comparator tests.

The pinned ``compat/goldens/test_runner/baseline.json`` is generated solely by
``compat/src/gdtools_oracle/test_runner_baselines.py``, which is read-only for
this track. Additive vectors therefore live in ``compat/fixtures/test_runner/``
as two JSON artifacts:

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

The pinned baseline still contains two pre-RM-9a expectations
(``cli_test_flag_parallel_unknown`` and ``cli_test_flag_compact_unknown``) that
declare ``--parallel`` and ``--compact`` unknown. Those must be reconciled by
the track owner when the native CLI starts accepting RM-9a flags; Phase 1
keeps all 20 baseline vectors byte-stable as required.
"""

from __future__ import annotations

import json
import os
import re
import sys
import unittest
from pathlib import Path
from typing import Any

from gdtools_oracle import paths
from gdtools_oracle.test_runner_baselines import (
    TEST_RUNNER_SCHEMA_VERSION,
    _capture_cli_vector,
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

ARTIFACT_DIVERGENCE = (
    "the artifact index is never published: `artifact_index_path` stays "
    "null, no `Run artifacts:` line is printed, and the JUnit report "
    "omits the `artifact_index` property (RM-9)"
)
RUN_ARTIFACTS_LINE_RE = re.compile(r"^Run artifacts: .*\n", re.MULTILINE)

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
    divergence: str | None = ARTIFACT_DIVERGENCE,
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
    if divergence:
        record["divergence"] = divergence
    if native_expected is not None:
        record["native_expected"] = native_expected
        record.pop("divergence", None)
    return record


def _human_native_expected(
    argv: list[str],
    fixture: dict[str, Any],
) -> dict[str, Any]:
    """Project a human-mode oracle capture onto the native stdout contract.

    The baseline projection strips ``Run artifacts:`` from stderr only;
    human-mode output carries that line on stdout instead.
    """
    captured = _capture_cli_vector(
        {
            "id": "_human_probe",
            "category": "runner",
            "description": "human projection probe",
            "fixture": fixture,
            "cwd": "project",
            "argv": list(argv),
            "compare": dict(PASS_EXACT),
            "divergence": None,
        }
    )
    expected = captured["expected"]
    return {
        "exit_code": expected["exit_code"],
        "stdout": RUN_ARTIFACTS_LINE_RE.sub("", expected["stdout"]),
        "stderr": RUN_ARTIFACTS_LINE_RE.sub("", expected["stderr"]),
    }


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
        divergence=None,
        native_expected=_native_unknown_option(option),
    )


def _additive_specs() -> tuple[dict[str, Any], ...]:
    """Return the declared RM-9a additive CLI vectors in stable order."""
    pass_fixture = _pass_fixture()
    fail_fixture = _fail_fixture()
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
            native_expected=_human_native_expected(
                ["test", "--compact"], fail_fixture
            ),
        ),
        _spec(
            "cli_rm9a_durations_human",
            ["test", "--durations"],
            "--durations renders the slowest-test report in human output.",
            native_expected=_human_native_expected(
                ["test", "--durations"], pass_fixture
            ),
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
        baseline_report = compare_native_runner(self.binary, self.root)
        self.assertEqual(
            baseline_report["status"], "ok",
            json.dumps(baseline_report["mismatches"], indent=2),
        )
        expected_addons = addon_expectations(
            self.baseline["addon_files"], self.root
        )
        additive_mismatches: list[dict[str, Any]] = []
        for vector in self.vectors:
            additive_mismatches.extend(
                _run_vector(
                    self.binary,
                    vector,
                    expected_addons,
                    60,
                )
            )
        self.assertEqual(
            len(additive_mismatches), 0,
            f"{len(additive_mismatches)} additive mismatches; first: "
            + json.dumps(additive_mismatches[:2], sort_keys=True),
        )


def main() -> int:
    """Regenerate additive specs and goldens from the pinned Python oracle."""
    root = paths.installed_repo_root()
    specs, vectors = regenerate(root)
    print(f"wrote {specs} additive specs and {vectors} additive vectors")
    return 0


if __name__ == "__main__":
    sys.exit(main())
