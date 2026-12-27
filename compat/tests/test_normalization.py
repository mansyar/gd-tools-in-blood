"""Tests for documented output normalization helpers."""

from __future__ import annotations

import unittest

from gdtools_oracle.normalization import (
    CHECKOUT_PLACEHOLDER,
    NORMALIZATION_RULES,
    PYTHON_VERSION_PLACEHOLDER,
    TEMP_PLACEHOLDER,
    TIMESTAMP_PLACEHOLDER,
    NormalizationContext,
    describe_rules,
    normalize_bytes,
    normalize_text,
    normalize_text_with_context,
)


class NormalizationTests(unittest.TestCase):
    """Normalization rewrites only documented volatile fields."""

    def test_exact_bytes_preserved_without_volatile_fields(self) -> None:
        data = (
            b"line one\r\n"
            b"  indented\ttabs and  double  spaces\n"
            b"\xff\xfe raw invalid utf-8 bytes\n"
            b"no trailing newline"
        )
        self.assertEqual(normalize_bytes(data), data)

    def test_normalize_text_preserves_order_and_content(self) -> None:
        text = (
            "alpha\n"
            "beta  spacing\tkept\n"
            "gamma without newline"
        )
        self.assertEqual(normalize_text(text), text)

    def test_checkout_root_replaced(self) -> None:
        root = "/work/repo"
        text = f"path={root}/compat/corpus/file.gd\n"
        expected = f"path={CHECKOUT_PLACEHOLDER}/compat/corpus/file.gd\n"
        self.assertEqual(normalize_text(text, checkout_root=root), expected)

    def test_checkout_root_respects_path_component_boundaries(self) -> None:
        root = "/repo"
        text = (
            "/repository stays\n"
            "/work/repo stays\n"
            "/repo\n"
            "/repo/file.gd\n"
            '"/repo"\n'
            "path=/repo:12\n"
        )
        expected = (
            "/repository stays\n"
            "/work/repo stays\n"
            f"{CHECKOUT_PLACEHOLDER}\n"
            f"{CHECKOUT_PLACEHOLDER}/file.gd\n"
            f'"{CHECKOUT_PLACEHOLDER}"\n'
            f"path={CHECKOUT_PLACEHOLDER}:12\n"
        )
        self.assertEqual(
            normalize_text(text, checkout_root=root), expected
        )

    def test_temp_dirs_replaced_longest_prefix_first(self) -> None:
        text = "/tmp/run/nested/a.gd and /tmp/run/b.gd and /tmp/run/"
        normalized = normalize_text(
            text,
            temp_dirs=("/tmp/run", "/tmp/run/nested"),
        )
        self.assertEqual(
            normalized,
            f"{TEMP_PLACEHOLDER}/a.gd and {TEMP_PLACEHOLDER}/b.gd "
            f"and {TEMP_PLACEHOLDER}/",
        )

    def test_timestamps_normalized_only_iso_datetimes(self) -> None:
        text = (
            "start=2026-12-23T12:34:56.789Z\n"
            "naive=2026-12-23T12:34:56\n"
            "offset=2026-12-23T12:34:56+02:00\n"
            "date-only=2026-12-23 stays\n"
        )
        normalized = normalize_text(text)
        self.assertEqual(
            normalized,
            (
                f"start={TIMESTAMP_PLACEHOLDER}\n"
                "naive=2026-12-23T12:34:56\n"
                f"offset={TIMESTAMP_PLACEHOLDER}\n"
                "date-only=2026-12-23 stays\n"
            ),
        )

    def test_python_version_banner_normalized(self) -> None:
        text = (
            "Python 3.11.18 (main, Jan  1 2026, 00:00:00)\n"
            "Python 3.11.18\n"
            "value=Python 3.11.18\n"
            "Python 3.11.18 extra text stays\n"
        )
        normalized = normalize_text(text)
        expected = (
            f"Python {PYTHON_VERSION_PLACEHOLDER}\n"
            f"Python {PYTHON_VERSION_PLACEHOLDER}\n"
            "value=Python 3.11.18\n"
            "Python 3.11.18 extra text stays\n"
        )
        self.assertEqual(normalized, expected)

    def test_normalize_bytes_preserves_surrounding_bytes(self) -> None:
        data = (
            b"\xef\xbb\xbfprefix\r\n"
            b"root=/check/out/file.gd\r\n"
            b"stamp=2026-12-23T00:00:00Z\r\n"
            b"suffix=\xff"
        )
        expected = (
            b"\xef\xbb\xbfprefix\r\n"
            + f"root={CHECKOUT_PLACEHOLDER}/file.gd\r\n".encode("ascii")
            + f"stamp={TIMESTAMP_PLACEHOLDER}\r\n".encode("ascii")
            + b"suffix=\xff"
        )
        self.assertEqual(
            normalize_bytes(data, checkout_root="/check/out"),
            expected,
        )

    def test_context_helper_and_rules_documented(self) -> None:
        context = NormalizationContext(checkout_root="/repo")
        self.assertEqual(
            normalize_text_with_context("/repo/a.gd", context),
            f"{CHECKOUT_PLACEHOLDER}/a.gd",
        )
        rules = describe_rules()
        self.assertEqual(rules, [dict(rule) for rule in NORMALIZATION_RULES])
        self.assertEqual(
            {rule["id"] for rule in rules},
            {
                "checkout-root",
                "temp-paths",
                "timestamps",
                "python-version-banner",
                "lifecycle-python-version",
                "lifecycle-native-divergences",
            },
        )
        rules[0]["id"] = "mutated"
        self.assertNotEqual(
            describe_rules()[0]["id"], "mutated"
        )
