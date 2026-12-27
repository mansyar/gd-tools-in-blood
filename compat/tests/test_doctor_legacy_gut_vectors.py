"""Additive oracle vectors and red comparator proof for doctor F11/F12.

The vectors live in
``compat/fixtures/lifecycle/additive/doctor_legacy_gut_vectors.json`` and the
materialized fixtures in ``compat/fixtures/lifecycle/additive/``. They
are additive: the committed 37-vector lifecycle baseline stays byte-stable and
``compare-native-lifecycle`` continues to guard it. During Phase 1 the native
binary is expected to mismatch the new vectors (red proof);
``expect_native_mismatches`` flips to ``false`` once the native doctor reaches
exact oracle parity.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

from gdtools_oracle import paths
from gdtools_oracle.contract_baselines import materialize_fixture
from gdtools_oracle.lifecycle_baselines import (
    apply_lifecycle_expectations,
    load_lifecycle_baseline,
    normalize_lifecycle_output,
    oracle_environment,
)
from gdtools_oracle.lifecycle_compare import _run_vector

VECTOR_DOCUMENT = Path(
    "compat/fixtures/lifecycle/additive/doctor_legacy_gut_vectors.json"
)
LIFECYCLE_BASELINE = Path("compat/goldens/lifecycle/baseline.json")
PROOF_REPORT = Path(".conductor/evidence/doctor-legacy-gut-proof.json")
NATIVE_BINARY = Path("blood/.blood/bin/gdtools")
DEFAULT_TIMEOUT_SECONDS = 60

VECTOR_SPECS: tuple[dict[str, Any], ...] = (
    {
        "id": "doctor_legacy_gut_whitespace",
        "finding": "F11",
        "fixture": "doctor_gut_whitespace",
        "description": (
            "Multiple spaces, leading whitespace, tab with comment, CRLF, "
            "and multiline extends with negative controls."
        ),
    },
    {
        "id": "doctor_legacy_gut_plain_file",
        "finding": "F12",
        "fixture": "doctor_gut_plain_file",
        "description": (
            "Regular file at addons/gut with .gutconfig.json and an F11 suite."
        ),
    },
    {
        "id": "doctor_legacy_gut_plain_file_no_config",
        "finding": "F12",
        "fixture": "doctor_gut_plain_file_no_config",
        "description": (
            "Regular file at addons/gut without .gutconfig.json."
        ),
    },
    {
        "id": "doctor_legacy_gut_missing_dir",
        "finding": "F12",
        "fixture": "doctor_gut_missing_dir",
        "description": "Missing addons/gut and missing test suites.",
    },
    {
        "id": "doctor_legacy_gut_config_no_suites",
        "finding": "F12",
        "fixture": "doctor_gut_config_no_suites",
        "description": "Missing addons/gut and suites, with .gutconfig.json.",
    },
    {
        "id": "doctor_legacy_gut_suites_many",
        "finding": "F11",
        "fixture": "doctor_gut_suites_many",
        "description": (
            "More than five F11 suites to exercise sorted listing and "
            "the (+N more) cap."
        ),
    },
)


def repository_root() -> Path:
    """Return the repository root for the installed oracle package."""
    return paths.installed_repo_root()


def load_vector_document(root: Path | None = None) -> dict[str, Any]:
    """Load the additive doctor legacy-GUT vector document."""
    base = root if root is not None else repository_root()
    return json.loads((base / VECTOR_DOCUMENT).read_text(encoding="utf-8"))


def load_fixture(root: Path, name: str) -> dict[str, Any]:
    """Load one additive lifecycle fixture by name.

    Args:
        root: Repository root containing ``compat/fixtures``.
        name: Additive fixture stem, without the ``.json`` suffix.

    Returns:
        The parsed fixture document as a dictionary.
    """
    path = (
        root / "compat" / "fixtures" / "lifecycle" / "additive"
        / f"{name}.json"
    )
    return json.loads(path.read_text(encoding="utf-8"))


def _sha256(data: bytes) -> str:
    """Return the SHA-256 hex digest of bytes."""
    return hashlib.sha256(data).hexdigest()


def capture_vector(
    root: Path,
    vector: dict[str, Any],
    fixture: dict[str, Any],
    temp_base: Path,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Capture one vector against the pinned Python oracle CLI.

    Args:
        root: Repository root containing the oracle venv and fixtures.
        vector: Vector specification with ``argv`` and optional ``env``.
        fixture: Materialized fixture document for the vector.
        temp_base: Temporary base directory for normalization.

    Returns:
        A tuple of the normalized oracle capture and the exact ``Legacy GUT``
        check record from the ``--json doctor`` envelope.
    """
    work = temp_base / "work"
    work.mkdir(parents=True, exist_ok=True)
    materialize_fixture(work, fixture)
    env = oracle_environment(root)
    env.update(vector.get("env", {}))
    oracle = root / "compat" / ".venv" / "bin" / "python"
    run = subprocess.run(
        [str(oracle), "-m", "gd_tools", *vector["argv"]],
        cwd=str(work),
        env=env,
        capture_output=True,
        timeout=DEFAULT_TIMEOUT_SECONDS,
        check=False,
    )
    stdout = normalize_lifecycle_output(run.stdout, temp_base)
    envelope = json.loads(stdout)
    checks = [
        check
        for check in envelope["data"]["checks"]
        if check["name"] == "Legacy GUT"
    ]
    if len(checks) != 1:
        raise AssertionError(
            f"expected one Legacy GUT check for {vector['id']!r}"
        )
    capture = {
        "exit_code": run.returncode,
        "stdout": stdout,
        "stderr": normalize_lifecycle_output(run.stderr, temp_base),
        "expected_files": {},
    }
    return capture, checks[0]


def build_vector_document(root: Path) -> dict[str, Any]:
    """Build the additive vector document from the pinned Python oracle."""
    baseline_bytes = (root / LIFECYCLE_BASELINE).read_bytes()
    vectors: list[dict[str, Any]] = []
    for spec in VECTOR_SPECS:
        vector = {
            "id": spec["id"],
            "finding": spec["finding"],
            "description": spec["description"],
            "fixture": spec["fixture"],
            "cwd": ".",
            "argv": ["--json", "doctor"],
            "env": {},
            "compare": {"stdout": "exact", "stderr": "ignore"},
            "expectation": "doctor-json",
            "expected_files": [],
        }
        with tempfile.TemporaryDirectory(prefix="gdtools-doctor-gut-") as tmp:
            capture, check = capture_vector(
                root,
                vector,
                load_fixture(root, spec["fixture"]),
                Path(tmp).resolve(),
            )
        vectors.append(
            {**vector, "expected_check": check, "capture": capture}
        )
    return {
        "schema_version": 1,
        "oracle_source": "compat/.venv/bin/python -m gd_tools --json doctor",
        "baseline_path": LIFECYCLE_BASELINE.as_posix(),
        "baseline_digest": _sha256(baseline_bytes),
        "baseline_vector_count": 37,
        "expect_native_mismatches": True,
        "vectors": vectors,
    }


def compare_vectors(
    binary: Path,
    vectors: list[dict[str, Any]],
    fixtures: dict[str, dict[str, Any]],
    *,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    """Run the lifecycle comparison harness over explicit additive vectors.

    Args:
        binary: Path to the native ``gdtools`` binary under test.
        vectors: Vector documents to run against the binary.
        fixtures: Fixture documents keyed by fixture name.
        timeout: Per-vector subprocess timeout in seconds.

    Returns:
        A report dictionary with status, binary, checked count, and mismatches.
    """
    mismatches: list[dict[str, Any]] = []
    for vector in vectors:
        expected = apply_lifecycle_expectations(
            vector, vector["capture"], profile="native"
        )
        mismatches.extend(
            _run_vector(
                binary, vector, fixtures[vector["fixture"]], expected, timeout
            )
        )
    return {
        "command": "compare-doctor-legacy-gut-vectors",
        "status": "ok" if not mismatches else "mismatch",
        "binary": str(binary),
        "checked": len(vectors),
        "mismatches": sorted(
            mismatches, key=lambda item: (item["id"], item["surface"])
        ),
    }


def compare_doctor_legacy_gut_vectors(
    binary: Path,
    root: Path | None = None,
    *,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    """Compare the native binary against the additive oracle vectors.

    Args:
        binary: Path to the native ``gdtools`` binary under test.
        root: Repository root, defaulting to the installed oracle root.
        timeout: Per-vector subprocess timeout in seconds.

    Returns:
        The comparison report from :func:`compare_vectors`.
    """
    base = root if root is not None else repository_root()
    document = load_vector_document(base)
    vectors = document["vectors"]
    fixtures = {
        name: load_fixture(base, name)
        for name in sorted({vector["fixture"] for vector in vectors})
    }
    return compare_vectors(binary, vectors, fixtures, timeout=timeout)


class DoctorLegacyGutVectorsTests(unittest.TestCase):
    """Additive F11/F12 vectors are exact, stable, and comparable."""

    def test_doctor_legacy_gut_baseline_is_byte_stable(self) -> None:
        """The committed 37-vector lifecycle baseline digest is unchanged."""
        root = repository_root()
        document = load_vector_document(root)
        baseline_bytes = (root / LIFECYCLE_BASELINE).read_bytes()
        self.assertEqual(_sha256(baseline_bytes), document["baseline_digest"])
        baseline = load_lifecycle_baseline(root)
        self.assertEqual(len(baseline["vectors"]), 37)
        self.assertEqual(
            document["baseline_vector_count"], len(baseline["vectors"])
        )

    def test_doctor_legacy_gut_vectors_match_pinned_oracle(self) -> None:
        """Every vector capture and Legacy GUT check matches the oracle CLI."""
        root = repository_root()
        document = load_vector_document(root)
        self.assertEqual(len(document["vectors"]), len(VECTOR_SPECS))
        ids = [vector["id"] for vector in document["vectors"]]
        self.assertEqual(len(set(ids)), len(ids))
        for vector in document["vectors"]:
            with self.subTest(vector=vector["id"]):
                fixture = load_fixture(root, vector["fixture"])
                with tempfile.TemporaryDirectory(
                    prefix="gdtools-doctor-gut-"
                ) as tmp:
                    capture, check = capture_vector(
                        root, vector, fixture, Path(tmp).resolve()
                    )
                self.assertEqual(capture, vector["capture"])
                self.assertEqual(check, vector["expected_check"])
                self.assertTrue(check["passed"])
                self.assertEqual(check["name"], "Legacy GUT")

    def test_doctor_legacy_gut_comparator_detects_mismatches(self) -> None:
        """A dummy binary proves the comparator detects drift while green."""
        stdout = json.dumps({"status": "ok"}) + "\n"
        vector = {
            "id": "doctor_legacy_gut_dummy",
            "fixture": "dummy",
            "argv": ["--json", "doctor"],
            "compare": {"stdout": "exact", "stderr": "ignore"},
            "capture": {"exit_code": 0, "stdout": stdout, "stderr": ""},
            "expected_files": {},
        }
        fixtures = {"dummy": {"dirs": [], "files": {}, "executables": []}}
        with tempfile.TemporaryDirectory(prefix="gdtools-dummy-") as tmp:
            probe = Path(tmp) / "dummy_gdtools.py"
            probe.write_text(
                f"#!{sys.executable}\n"
                "import sys\n"
                f"sys.stdout.write({stdout!r})\n",
                encoding="utf-8",
            )
            probe.chmod(0o755)
            green = compare_vectors(probe, [vector], fixtures)
            self.assertEqual(green["status"], "ok")
            self.assertEqual(green["checked"], 1)
            self.assertEqual(green["mismatches"], [])
            probe.write_text(
                f"#!{sys.executable}\n"
                "import sys\n"
                "sys.stdout.write('drift\\n')\n",
                encoding="utf-8",
            )
            drifted = compare_vectors(probe, [vector], fixtures)
            self.assertEqual(drifted["status"], "mismatch")
            self.assertEqual(
                [item["id"] for item in drifted["mismatches"]],
                ["doctor_legacy_gut_dummy"],
            )
            self.assertEqual(drifted["mismatches"][0]["surface"], "stdout")

    def test_doctor_legacy_gut_native_red_proof(self) -> None:
        """Native binary mismatches only additive vectors during red phase."""
        root = repository_root()
        document = load_vector_document(root)
        binary = root / NATIVE_BINARY
        report = compare_doctor_legacy_gut_vectors(binary, root)
        report["baseline_digest"] = document["baseline_digest"]
        report["expect_native_mismatches"] = document[
            "expect_native_mismatches"
        ]
        proof = root / PROOF_REPORT
        proof.parent.mkdir(parents=True, exist_ok=True)
        proof.write_text(
            json.dumps(report, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        additive_ids = {vector["id"] for vector in document["vectors"]}
        mismatch_ids = {item["id"] for item in report["mismatches"]}
        self.assertTrue(mismatch_ids.issubset(additive_ids))
        if document["expect_native_mismatches"]:
            self.assertGreater(len(report["mismatches"]), 0)
        else:
            self.assertEqual(report["mismatches"], [])


if __name__ == "__main__":
    unittest.main()
