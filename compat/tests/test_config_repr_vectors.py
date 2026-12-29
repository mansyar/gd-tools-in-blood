"""Additive RM-19 config-repr vectors, red proof, and exhaustive repr check.

The fixtures under ``compat/fixtures/config_repr/`` contain invalid TOML whose
string and key values exercise non-printable Unicode from every relevant
category. Expectations under ``compat/goldens/config_repr_additive/`` are
captured from the pinned CPython 3.11.18 oracle so ``input_value=repr(...)``
is asserted byte-for-byte in ``config show --json`` and root JSON error
envelopes, alongside ``config validate --json`` envelopes.

The ``GDTOOLS_NATIVE_COMPARE=1`` opt-in tests compare the built Blood binary
against these pinned goldens, prove the pre-Phase-1 unescaped repr candidate
fails the same vectors (red proof), and exhaustively check every Unicode
codepoint in ``[0, 0x110000)`` excluding surrogates.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path
from typing import Any

from gd_tools.json_envelope import reset_json_mode

from gdtools_oracle import paths
from gdtools_oracle.compare_native import (
    _run_vector,
    load_contract_baseline,
)
from gdtools_oracle.contract_baselines import (
    _capture_cli_vector,
    _serialize_json,
)

FIXTURE_DIR = Path("compat/fixtures/config_repr")
GOLDEN_DIR = Path("compat/goldens/config_repr_additive")
SPECS_FILE = "additive_specs.json"
VECTORS_FILE = "additive_vectors.json"
RED_PROOF_FILE = Path(".conductor/evidence/phase-2-red-proof.json")
EXHAUSTIVE_PROOF_FILE = Path(
    ".conductor/evidence/phase-2-exhaustive-codepoints.json"
)
NATIVE_BINARY = Path("blood") / ".blood" / "bin" / "gdtools"
NATIVE_COMPARE_ENV = "GDTOOLS_NATIVE_COMPARE"
NATIVE_BINARY_ENV = "GDTOOLS_NATIVE_BINARY"
PINNED_VECTOR_COUNT = 98
CODEPOINT_LIMIT = 0x110000
SURROGATE_START = 0xD800
SURROGATE_END = 0xE000
EXHAUSTIVE_CHUNK_SIZE = 4096
EXACT_COMPARE: dict[str, str] = {
    "exit_code": "exact",
    "stdout": "exact",
    "stderr": "exact",
}
SUMMARY_PREFIX = (
    "1 validation error for GdToolsConfig\n"
    "test.runtime\n"
    "  Input should be 'native' [type=literal_error, input_value="
)
SUMMARY_SUFFIX = (
    ", input_type=str]\n"
    "    For further information visit "
    "https://errors.pydantic.dev/2.14/v/literal_error"
)
_INPUT_TYPES = "str|int|bool|float|dict|list|NoneType"
_INPUT_VALUE_RE = re.compile(
    rf"input_value=([^\n]*?), input_type=({_INPUT_TYPES})\]"
)
_EXTRACT_REPR_RE = re.compile(r"input_value=([^\n]*?), input_type=str\]")

# TOML files are intentionally schema-invalid so validation emits the pinned
# Pydantic ``input_value=<repr(...)>, input_type=...`` summary. Escapes keep
# even C0/NUL and line-separator codepoints syntactically valid in TOML.
_FIXTURE_TOML: dict[str, str] = {
    "c0_controls_low": (
        '[test]\n'
        'runtime = "\\u0000\\u0001\\u0007\\b\\t\\n\\f"\n'
    ),
    "c0_controls_high": (
        '[test]\n'
        'runtime = "\\r\\u001b\\u001f\\u007f"\n'
    ),
    "c1_controls": (
        '[test]\n'
        'runtime = "a\\u0080b\\u0085c\\u009fd"\n'
    ),
    "format_cf_bmp": (
        '[test]\n'
        'runtime = "\\u00ad\\u200b\\u200d"\n'
    ),
    "format_cf_astral": (
        '[test]\n'
        'runtime = "\\u2060\\ufeff\\U0001d173"\n'
    ),
    "line_paragraph_separators": (
        '[test]\n'
        'runtime = "a\\u2028b\\u2029c"\n'
    ),
    "non_ascii_spaces": (
        '[test]\n'
        'runtime = "a\\u00a0b\\u2000c\\u3000d"\n'
    ),
    "private_use_bmp": (
        '[test]\n'
        'runtime = "\\ue000\\uf8ff"\n'
    ),
    "private_use_astral": (
        '[test]\n'
        'runtime = "\\U000f0000\\U0010fffd"\n'
    ),
    "unassigned_bmp": (
        '[test]\n'
        'runtime = "a\\u0378b"\n'
    ),
    "unassigned_astral": (
        '[test]\n'
        'runtime = "\\U0003134a\\U0010ffff"\n'
    ),
    "mixed_printable": (
        '[test]\n'
        'runtime = "café中😀\\u00ad\\u2028"\n'
    ),
    "double_quote_branch": (
        '[test]\n'
        'runtime = "it\'s \\u200b\\u2028\\ue000\\u00a0ok"\n'
    ),
    "single_quote_branch": (
        '[test]\n'
        'runtime = "a\\"b\'c\\\\d\\u0085\\u2028\\ufeff"\n'
    ),
    "backslash_combos": (
        '[test]\n'
        'runtime = "\\\\\\"\'\\\\\\u200b\\\\\\u2029"\n'
    ),
    "literal_utf8_unicode": (
        '[test]\n'
        'runtime = "café\u00ad中\ufeff😀"\n'
    ),
    "key_position_dict": (
        'test = { "a\\u00adb\\u200bc\\u2028d\\ue000e" = true }\n'
    ),
    "key_position_section": (
        '[test]\n'
        'prefix = { "k\\u0085\\u2028\\u3000\\U0010ffff" = 1 }\n'
    ),
    "mixed_sections": (
        'bogus = "a\\u00adb\\u200b"\n'
        '\n'
        '[test]\n'
        'runtime = "it\'s \\ufeff\\ue000"\n'
        '\n'
        '[lint]\n'
        'extra = "x\\u0085y\\u3000z"\n'
    ),
}

# Three exact-surface commands per fixture: root config show (root JSON error
# envelope with input_value), command-local config show (stderr summary), and
# root --json config validate (root JSON error envelope). Command-local
# ``config validate`` has no --json option and routes "Schema Errors:" to
# different streams in Python vs Blood, so it is not an exact-surface vector.
_COMMANDS: tuple[tuple[str, list[str], str], ...] = (
    ("root_show", ["--json", "config", "show"], "config_show"),
    ("local_show", ["config", "show", "--json"], "config_show"),
    ("root_validate", ["--json", "config", "validate"], "config_validate"),
)


def _root() -> Path:
    """Return the repository root for the installed oracle package."""
    return paths.resolve_root()


def _native_binary(root: Path) -> Path | None:
    """Return the opt-in native binary path when comparison is enabled."""
    if os.environ.get(NATIVE_COMPARE_ENV) != "1":
        return None
    override = os.environ.get(NATIVE_BINARY_ENV)
    candidate = Path(override).resolve() if override else root / NATIVE_BINARY
    return candidate if candidate.is_file() else None


def _specs() -> list[dict[str, Any]]:
    """Build declarative additive vector specs for every fixture."""
    specs: list[dict[str, Any]] = []
    for fixture_name, toml in _FIXTURE_TOML.items():
        fixture = {
            "files": {
                "project/gd-tools.toml": toml,
                "project/project.godot": "config_version=5\n",
            }
        }
        for suffix, argv, category in _COMMANDS:
            specs.append(
                {
                    "id": f"config_repr_{fixture_name}_{suffix}",
                    "category": category,
                    "description": (
                        f"RM-19 additive input_value parity for "
                        f"{fixture_name} ({' '.join(argv)})"
                    ),
                    "fixture": fixture,
                    "cwd": "project",
                    "argv": list(argv),
                    "compare": dict(EXACT_COMPARE),
                }
            )
    return specs


def load_additive_vectors(root: Path) -> list[dict[str, Any]]:
    """Load pinned additive expectations captured from the Python oracle."""
    path = root / GOLDEN_DIR / VECTORS_FILE
    return json.loads(path.read_text(encoding="utf-8"))


def regenerate_additive_vectors(root: Path) -> list[dict[str, Any]]:
    """Write fixture TOML files and regenerate pinned oracle expectations."""
    fixture_dir = root / FIXTURE_DIR
    golden_dir = root / GOLDEN_DIR
    fixture_dir.mkdir(parents=True, exist_ok=True)
    golden_dir.mkdir(parents=True, exist_ok=True)
    for name, toml in _FIXTURE_TOML.items():
        (fixture_dir / f"{name}.toml").write_bytes(toml.encode("utf-8"))
    specs = _specs()
    vectors = [_capture_cli_vector(spec) for spec in specs]
    (golden_dir / SPECS_FILE).write_bytes(_serialize_json(specs))
    (golden_dir / VECTORS_FILE).write_bytes(_serialize_json(vectors))
    return vectors


def _first_byte_diff(
    expected: str,
    actual: str,
) -> dict[str, Any] | None:
    """Describe the first differing UTF-8 byte between two surfaces."""
    left = expected.encode("utf-8")
    right = actual.encode("utf-8")
    if left == right:
        return None
    limit = min(len(left), len(right))
    index = next(
        (i for i in range(limit) if left[i] != right[i]),
        limit,
    )
    return {
        "byte_offset": index,
        "expected_len": len(left),
        "actual_len": len(right),
        "expected_context": left[max(0, index - 32) : index + 48].decode(
            "utf-8", errors="replace"
        ),
        "actual_context": right[max(0, index - 32) : index + 48].decode(
            "utf-8", errors="replace"
        ),
    }


def _unescaped_python_str_repr(value: str) -> str:
    """Reproduce the exact pre-Phase-1 byte-oriented ``python_str_repr``.

    ASCII controls, backslashes, and the chosen quote were escaped as before;
    every UTF-8 byte >= 0x80 was emitted raw.
    """
    quote = '"' if "'" in value and '"' not in value else "'"
    quote_code = ord(quote)
    raw = bytearray(quote.encode("ascii"))
    for byte in value.encode("utf-8"):
        needs_escape = (
            byte == 92
            or byte == quote_code
            or byte == 10
            or byte == 13
            or byte == 9
            or byte < 32
            or byte == 127
        )
        if not needs_escape:
            raw.append(byte)
        elif byte == 92:
            raw.extend(b"\\\\")
        elif byte == quote_code:
            raw.extend(b"\\" + quote.encode("ascii"))
        elif byte == 10:
            raw.extend(b"\\n")
        elif byte == 13:
            raw.extend(b"\\r")
        elif byte == 9:
            raw.extend(b"\\t")
        else:
            raw.extend(f"\\x{byte:02x}".encode("ascii"))
    raw.extend(quote.encode("ascii"))
    return raw.decode("utf-8")


def _pydantic_truncate(repr_text: str) -> str:
    """Apply Pydantic's 50-character repr truncation rule."""
    if len(repr_text) <= 50:
        return repr_text
    return repr_text[:25] + "..." + repr_text[-25:]


def _unescaped_value_repr(value: Any) -> str:
    """Build a pre-Phase-1 repr for nested TOML values."""
    if isinstance(value, str):
        return _unescaped_python_str_repr(value)
    if isinstance(value, bool):
        return "True" if value else "False"
    if value is None:
        return "None"
    if isinstance(value, (int, float)):
        return repr(value)
    if isinstance(value, list):
        return "[" + ", ".join(
            _unescaped_value_repr(item) for item in value
        ) + "]"
    if isinstance(value, dict):
        return "{" + ", ".join(
            f"{_unescaped_value_repr(k)}: {_unescaped_value_repr(v)}"
            for k, v in value.items()
        ) + "}"
    return repr(value)


def _collect_values(value: Any) -> list[Any]:
    """Collect container and leaf TOML values in deterministic order."""
    found = [value]
    if isinstance(value, dict):
        for item in value.values():
            found.extend(_collect_values(item))
    elif isinstance(value, list):
        for item in value:
            found.extend(_collect_values(item))
    return found


def _candidate_repr_map(vector: dict[str, Any]) -> dict[str, str]:
    """Map pinned Pydantic ``input_value`` reprs to unescaped candidates."""
    toml = vector["fixture"]["files"]["project/gd-tools.toml"]
    data = tomllib.loads(toml)
    mapping: dict[str, str] = {}
    for value in _collect_values(data):
        pinned = _pydantic_truncate(repr(value))
        candidate = _pydantic_truncate(_unescaped_value_repr(value))
        if pinned in mapping:
            assert mapping[pinned] == candidate
        mapping[pinned] = candidate
    return mapping


def _candidate_envelope(vector: dict[str, Any]) -> dict[str, Any]:
    """Build a pre-Phase-1 unescaped-repr candidate from pinned goldens."""
    mapping = _candidate_repr_map(vector)
    expected = vector["expected"]

    def transform(surface: str) -> str:
        json_escaped = surface.lstrip().startswith("{")

        def replace(match: re.Match[str]) -> str:
            pinned_repr = match.group(1)
            lookup = (
                json.loads(f'"{pinned_repr}"')
                if json_escaped
                else pinned_repr
            )
            if lookup not in mapping:
                raise AssertionError(
                    f"unmapped input_value repr in {vector['id']}: "
                    f"{pinned_repr}"
                )
            candidate = mapping[lookup]
            if json_escaped:
                candidate = json.dumps(
                    candidate, ensure_ascii=False
                )[1:-1]
            return (
                "input_value="
                + candidate
                + ", input_type="
                + match.group(2)
                + "]"
            )

        return _INPUT_VALUE_RE.sub(replace, surface)

    return {
        "exit_code": expected["exit_code"],
        "stdout": transform(expected["stdout"]),
        "stderr": transform(expected["stderr"]),
    }


def build_red_proof(root: Path, binary: Path) -> dict[str, Any]:
    """Prove unescaped repr fails pinned goldens while the fix passes."""
    vectors = load_additive_vectors(root)
    red_vectors: list[dict[str, Any]] = []
    candidate_mismatch_count = 0
    comparator_candidate_rejections = 0
    green_comparator_mismatches = 0
    for vector in vectors:
        candidate = _candidate_envelope(vector)
        candidate_vector = {**vector, "expected": candidate}
        stdout_diff = _first_byte_diff(
            vector["expected"]["stdout"], candidate["stdout"]
        )
        stderr_diff = _first_byte_diff(
            vector["expected"]["stderr"], candidate["stderr"]
        )
        if stdout_diff or stderr_diff:
            candidate_mismatch_count += 1
            candidate_vs_golden = _run_vector(binary, candidate_vector, 30)
            comparator_candidate_rejections += len(candidate_vs_golden)
        else:
            candidate_vs_golden = []
        green_mismatches = _run_vector(binary, vector, 30)
        green_comparator_mismatches += len(green_mismatches)
        red_vectors.append(
            {
                "id": vector["id"],
                "candidate_differs_from_golden": bool(
                    stdout_diff or stderr_diff
                ),
                "stdout_first_byte_diff": stdout_diff,
                "stderr_first_byte_diff": stderr_diff,
                "candidate_comparator_mismatches": len(candidate_vs_golden),
                "fixed_comparator_mismatches": len(green_mismatches),
            }
        )
    return {
        "schema_version": 1,
        "python_version": sys.version.split()[0],
        "binary": str(NATIVE_BINARY),
        "vector_count": len(vectors),
        "candidate_mismatch_vectors": candidate_mismatch_count,
        "comparator_candidate_rejections": comparator_candidate_rejections,
        "fixed_baseline_mismatches": green_comparator_mismatches,
        "vectors": red_vectors,
    }


def _toml_escape_codepoint(cp: int) -> str:
    """Encode one codepoint as a TOML Unicode escape."""
    if cp < 0x10000:
        return f"\\u{cp:04x}"
    return f"\\U{cp:08x}"


def _codepoints_excluding_surrogates() -> list[int]:
    """Return every Unicode scalar value below 0x110000."""
    return [
        cp
        for cp in range(CODEPOINT_LIMIT)
        if not SURROGATE_START <= cp < SURROGATE_END
    ]


def _native_env() -> dict[str, str]:
    """Return deterministic CLI environment for the native binary."""
    return {
        "GD_TOOLS_NO_UPDATE_CHECK": "1",
        "COLUMNS": "10000",
        "NO_COLOR": "1",
    }


def run_exhaustive_codepoint_check(
    root: Path,
    binary: Path,
) -> dict[str, Any]:
    """Compare built CLI ``input_value`` to pinned ``repr()`` exhaustively."""
    codepoints = _codepoints_excluding_surrogates()
    chunks = [
        codepoints[i : i + EXHAUSTIVE_CHUNK_SIZE]
        for i in range(0, len(codepoints), EXHAUSTIVE_CHUNK_SIZE)
    ]
    mismatches: list[dict[str, Any]] = []
    checked_codepoints = 0
    for chunk_index, chunk in enumerate(chunks):
        value = "".join(chr(cp) for cp in chunk)
        toml = (
            '[test]\n'
            'runtime = "'
            + "".join(_toml_escape_codepoint(cp) for cp in chunk)
            + '"\n'
        )
        pinned_repr = repr(value)
        expected_summary = SUMMARY_PREFIX + pinned_repr + SUMMARY_SUFFIX
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp).resolve()
            config_path = work / "gd-tools.toml"
            config_path.write_bytes(toml.encode("utf-8"))
            (work / "project.godot").write_bytes(b"config_version=5\n")
            completed = subprocess.run(
                [str(binary), "--json", "config", "show"],
                cwd=str(work),
                env=_native_env(),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
                timeout=120,
            )
        stdout = completed.stdout.decode("utf-8", errors="surrogateescape")
        stderr = completed.stderr.decode("utf-8", errors="surrogateescape")
        expected_stderr = (
            f"Error: Invalid configuration in {config_path}: "
            f"{expected_summary}\n"
        )
        match = _EXTRACT_REPR_RE.search(stderr)
        actual_repr = match.group(1) if match else None
        expected_envelope_repr = (
            json.dumps(expected_summary, ensure_ascii=False)[1:-1]
        )
        envelope_ok = expected_envelope_repr in stdout
        if (
            completed.returncode != 2
            or stderr != expected_stderr
            or actual_repr != pinned_repr
            or not envelope_ok
        ):
            first_diff = _first_byte_diff(expected_stderr, stderr)
            mismatches.append(
                {
                    "chunk_index": chunk_index,
                    "codepoint_start": chunk[0],
                    "codepoint_end": chunk[-1],
                    "exit_code": completed.returncode,
                    "repr_equal": actual_repr == pinned_repr,
                    "envelope_ok": envelope_ok,
                    "expected_repr_len": len(pinned_repr),
                    "actual_repr_len": (
                        len(actual_repr) if actual_repr is not None else None
                    ),
                    "first_byte_diff": first_diff,
                }
            )
        checked_codepoints += len(chunk)
    report = {
        "schema_version": 1,
        "python_version": sys.version.split()[0],
        "binary": str(NATIVE_BINARY),
        "range": "[0, 0x110000) excluding U+D800..U+DFFF",
        "chunk_size": EXHAUSTIVE_CHUNK_SIZE,
        "chunk_count": len(chunks),
        "codepoints_checked": checked_codepoints,
        "expected_codepoints": len(codepoints),
        "mismatch_count": len(mismatches),
        "mismatches": mismatches,
    }
    proof_path = root / EXHAUSTIVE_PROOF_FILE
    proof_path.parent.mkdir(parents=True, exist_ok=True)
    proof_path.write_bytes(_serialize_json(report))
    return report


class AdditiveOracleVectorTests(unittest.TestCase):
    """Always-on tests over pinned additive goldens and contract baseline."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.root = _root()
        cls.specs = _specs()
        cls.vectors = load_additive_vectors(cls.root)
        cls.contract_baseline = load_contract_baseline(cls.root)

    def tearDown(self) -> None:
        reset_json_mode()

    def test_fixtures_and_goldens_match_pinned_oracle(self) -> None:
        """Every fixture TOML and golden expectation matches pinned Python."""
        self.assertEqual(len(self.vectors), len(self.specs))
        for name, toml in _FIXTURE_TOML.items():
            fixture_path = self.root / FIXTURE_DIR / f"{name}.toml"
            self.assertTrue(
                fixture_path.is_file(),
                f"missing additive fixture {fixture_path}",
            )
            self.assertEqual(
                fixture_path.read_text(encoding="utf-8"),
                toml,
                f"fixture drift in {fixture_path}",
            )
        specs_by_id = {spec["id"]: spec for spec in self.specs}
        self.assertEqual(
            {vector["id"] for vector in self.vectors},
            set(specs_by_id),
        )
        for vector in self.vectors:
            with self.subTest(vector=vector["id"]):
                recaptured = _capture_cli_vector(specs_by_id[vector["id"]])
                self.assertEqual(vector, recaptured)
                self.assertEqual(vector["compare"], EXACT_COMPARE)

    def test_additive_vectors_assert_pinned_input_value(self) -> None:
        """Golden envelopes carry escaped ``input_value`` reprs."""
        with_input_value = [
            vector
            for vector in self.vectors
            if "input_value=" in vector["expected"]["stderr"]
        ]
        self.assertEqual(len(with_input_value), 2 * len(_FIXTURE_TOML))
        for vector in with_input_value:
            with self.subTest(vector=vector["id"]):
                surfaces = (
                    vector["expected"]["stdout"],
                    vector["expected"]["stderr"],
                )
                self.assertTrue(
                    any("input_value=" in surface for surface in surfaces)
                )
                if vector["id"].endswith("_root_show"):
                    self.assertIn(
                        "input_value=", vector["expected"]["stdout"]
                    )
                    self.assertIn(
                        "input_value=", vector["expected"]["stderr"]
                    )
        for suffix in ("root_show", "local_show"):
            group = [
                v for v in self.vectors
                if v["id"].endswith(f"_{suffix}")
            ]
            self.assertEqual(len(group), len(_FIXTURE_TOML))
        root_validate = [
            v for v in self.vectors
            if v["id"].endswith("_root_validate")
        ]
        self.assertEqual(len(root_validate), len(_FIXTURE_TOML))
        self.assertTrue(
            all(
                "schema_errors" in v["expected"]["stdout"]
                for v in root_validate
            )
        )

    def test_exhaustive_codepoint_universe_matches_scalar_count(self) -> None:
        """The exhaustive runner covers every non-surrogate Unicode scalar."""
        expected_scalar_count = (
            CODEPOINT_LIMIT - (SURROGATE_END - SURROGATE_START)
        )
        self.assertEqual(expected_scalar_count, 1112064)
        self.assertEqual(
            len(_codepoints_excluding_surrogates()), expected_scalar_count
        )

    def test_pinned_98_vector_comparator_unchanged(self) -> None:
        """Pinned contract vectors and their expected bytes stay byte-stable."""
        vectors = self.contract_baseline["cli_vectors"]
        self.assertEqual(len(vectors), PINNED_VECTOR_COUNT)
        summary = self.contract_baseline["summary"]["cli_vectors"]
        self.assertEqual(summary["total"], PINNED_VECTOR_COUNT)
        self.assertEqual(summary["strict_stdout"], 73)
        self.assertEqual(summary["exit_only_stdout"], 25)
        committed = json.loads(
            (
                self.root / "compat/goldens/contract/baseline.json"
            ).read_text(encoding="utf-8")
        )
        self.assertEqual(self.contract_baseline, committed)
        self.assertEqual(len(committed["cli_vectors"]), PINNED_VECTOR_COUNT)


class AdditiveNativeComparatorTests(unittest.TestCase):
    """Opt-in native comparisons gated on ``GDTOOLS_NATIVE_COMPARE=1``."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.root = _root()
        cls.binary = _native_binary(cls.root)
        cls.vectors = load_additive_vectors(cls.root)

    @unittest.skipUnless(
        _native_binary(_root()),
        "set GDTOOLS_NATIVE_COMPARE=1 with built blood/.blood/bin/gdtools",
    )
    def test_compare_native_all_additive_vectors_byte_exact(self) -> None:
        """Built binary matches every pinned additive stdout/stderr byte."""
        assert self.binary is not None
        mismatches: list[dict[str, Any]] = []
        for vector in self.vectors:
            with self.subTest(vector=vector["id"]):
                found = _run_vector(self.binary, vector, 30)
                mismatches.extend(found)
                self.assertEqual(found, [], f"native mismatches: {found}")

    @unittest.skipUnless(
        _native_binary(_root()),
        "set GDTOOLS_NATIVE_COMPARE=1 with built blood/.blood/bin/gdtools",
    )
    def test_red_proof_and_green_proof(self) -> None:
        """Unescaped candidate fails; fixed binary passes pinned goldens."""
        assert self.binary is not None
        proof = build_red_proof(self.root, self.binary)
        self.assertEqual(proof["vector_count"], len(self.vectors))
        self.assertGreater(proof["candidate_mismatch_vectors"], 0)
        self.assertGreater(proof["comparator_candidate_rejections"], 0)
        self.assertEqual(proof["fixed_baseline_mismatches"], 0)

    @unittest.skipUnless(
        _native_binary(_root()),
        "set GDTOOLS_NATIVE_COMPARE=1 with built blood/.blood/bin/gdtools",
    )
    def test_exhaustive_codepoint_repr_parity(self) -> None:
        """Every Unicode scalar value matches pinned ``repr()`` byte-exact."""
        assert self.binary is not None
        report = run_exhaustive_codepoint_check(self.root, self.binary)
        self.assertEqual(
            report["codepoints_checked"],
            len(_codepoints_excluding_surrogates()),
        )
        self.assertEqual(
            report["expected_codepoints"],
            len(_codepoints_excluding_surrogates()),
        )
        self.assertEqual(report["mismatch_count"], 0)
        self.assertEqual(report["mismatches"], [])


def main(argv: list[str]) -> int:
    """Regenerate additive goldens or run deterministic proof artifacts."""
    root = _root()
    if "--regenerate" in argv:
        vectors = regenerate_additive_vectors(root)
        print(f"generated {len(vectors)} additive vectors")
        return 0
    if "--red-proof" in argv or "--exhaustive" in argv:
        binary = _native_binary(root)
        if binary is None:
            print("set GDTOOLS_NATIVE_COMPARE=1 with built native binary")
            return 2
        if "--red-proof" in argv:
            proof = build_red_proof(root, binary)
            path = root / RED_PROOF_FILE
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(_serialize_json(proof))
            print(
                "red proof: "
                f"candidate_mismatch_vectors="
                f"{proof['candidate_mismatch_vectors']} "
                f"comparator_candidate_rejections="
                f"{proof['comparator_candidate_rejections']} "
                f"fixed_baseline_mismatches="
                f"{proof['fixed_baseline_mismatches']}"
            )
        if "--exhaustive" in argv:
            report = run_exhaustive_codepoint_check(root, binary)
            print(
                "exhaustive: "
                f"codepoints_checked={report['codepoints_checked']} "
                f"chunks={report['chunk_count']} "
                f"mismatch_count={report['mismatch_count']}"
            )
        return 0
    print(
        "usage: test_config_repr_vectors.py "
        "--regenerate|--red-proof|--exhaustive"
    )
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
