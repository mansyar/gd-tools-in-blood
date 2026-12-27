"""Normalization helpers for documented volatile oracle fields only.

Only values listed in ``NORMALIZATION_RULES`` are rewritten. All other
bytes, including line endings and ordering, pass through unchanged.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

CHECKOUT_PLACEHOLDER = "<CHECKOUT_ROOT>"
TEMP_PLACEHOLDER = "<TEMP_DIR>"
TIMESTAMP_PLACEHOLDER = "<TIMESTAMP>"
PYTHON_VERSION_PLACEHOLDER = "<PYTHON_VERSION>"

NORMALIZATION_RULES: tuple[dict[str, str], ...] = (
    {
        "id": "checkout-root",
        "placeholder": CHECKOUT_PLACEHOLDER,
        "description": (
            "Absolute checkout/repository root paths become "
            f"{CHECKOUT_PLACEHOLDER}."
        ),
    },
    {
        "id": "temp-paths",
        "placeholder": TEMP_PLACEHOLDER,
        "description": (
            "Explicit temporary directory prefixes become "
            f"{TEMP_PLACEHOLDER}."
        ),
    },
    {
        "id": "timestamps",
        "placeholder": TIMESTAMP_PLACEHOLDER,
        "description": (
            "ISO-8601 date-time timestamps become "
            f"{TIMESTAMP_PLACEHOLDER}."
        ),
    },
    {
        "id": "python-version-banner",
        "placeholder": PYTHON_VERSION_PLACEHOLDER,
        "description": (
            "A standalone Python version banner becomes "
            f"Python {PYTHON_VERSION_PLACEHOLDER}."
        ),
    },
    {
        "id": "lifecycle-python-version",
        "placeholder": PYTHON_VERSION_PLACEHOLDER,
        "description": (
            "Volatile Python runtime strings in lifecycle version output "
            f"become {PYTHON_VERSION_PLACEHOLDER}."
        ),
    },
    {
        "id": "lifecycle-native-divergences",
        "placeholder": "<NATIVE_EXPECTATION>",
        "description": (
            "Documented Python-to-native differences in version keys, "
            "version value, and doctor check names are applied by "
            "lifecycle expectations."
        ),
    },
)

_TIMESTAMP_RE = re.compile(
    r"\b\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}"
    r"(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})\b"
)
_PYTHON_BANNER_RE = re.compile(
    r"(?m)^Python \d+\.\d+\.\d+(?: \([^\r\n]*\))?$"
)


@dataclass(frozen=True)
class NormalizationContext:
    """Caller-supplied paths used for volatile-field normalization."""

    checkout_root: Path | None = None
    temp_dirs: tuple[Path, ...] = field(default_factory=tuple)


def _path_variants(path: Path | str) -> list[str]:
    """Return textual path spellings that should be replaced."""
    text = str(path)
    variants = {text, text.rstrip("/"), text.replace("\\", "/")}
    ordered = sorted(
        (variant for variant in variants if variant), key=len, reverse=True
    )
    return ordered


def _path_prefix_pattern(candidate: str) -> re.Pattern[str]:
    """Build a path-component-boundary regex for one prefix candidate."""
    escaped = re.escape(candidate)
    return re.compile(rf"(?<![\w.\-]){escaped}(?![\w.\-])")


def _replace_paths(
    text: str, paths: Iterable[Path | str], placeholder: str
) -> str:
    """Replace every supplied path prefix with one placeholder."""
    candidates: list[str] = []
    for path in paths:
        candidates.extend(_path_variants(path))
    seen: set[str] = set()
    for candidate in sorted(candidates, key=len, reverse=True):
        if candidate in seen:
            continue
        seen.add(candidate)
        pattern = _path_prefix_pattern(candidate)
        text = pattern.sub(lambda _match: placeholder, text)
    return text


def normalize_text(
    text: str,
    *,
    checkout_root: Path | str | None = None,
    temp_dirs: Iterable[Path | str] = (),
) -> str:
    """Normalize documented volatile fields in oracle text output.

    Args:
        text: Oracle output text.
        checkout_root: Checkout root path to replace with
            ``<CHECKOUT_ROOT>``.
        temp_dirs: Temporary directory prefixes to replace with
            ``<TEMP_DIR>``.

    Returns:
        Text with only documented volatile fields replaced.
    """
    result = text
    if checkout_root is not None:
        result = _replace_paths(
            result, (checkout_root,), CHECKOUT_PLACEHOLDER
        )
    temp_list = list(temp_dirs)
    if temp_list:
        result = _replace_paths(result, temp_list, TEMP_PLACEHOLDER)
    result = _TIMESTAMP_RE.sub(TIMESTAMP_PLACEHOLDER, result)
    result = _PYTHON_BANNER_RE.sub(
        f"Python {PYTHON_VERSION_PLACEHOLDER}", result
    )
    return result


def normalize_bytes(
    data: bytes,
    *,
    checkout_root: Path | str | None = None,
    temp_dirs: Iterable[Path | str] = (),
) -> bytes:
    """Normalize documented volatile fields in oracle byte output.

    Args:
        data: Oracle output bytes.
        checkout_root: Checkout root path to replace.
        temp_dirs: Temporary directory prefixes to replace.

    Returns:
        Bytes with only documented volatile fields replaced. Bytes not
        matched by a rule are preserved exactly.
    """
    text = data.decode("utf-8", errors="surrogateescape")
    normalized = normalize_text(
        text, checkout_root=checkout_root, temp_dirs=temp_dirs
    )
    return normalized.encode("utf-8", errors="surrogateescape")


def normalize_text_with_context(
    text: str, context: NormalizationContext
) -> str:
    """Normalize text using an explicit ``NormalizationContext``.

    Args:
        text: Oracle output text.
        context: Caller-supplied volatile path context.

    Returns:
        Normalized text.
    """
    return normalize_text(
        text,
        checkout_root=context.checkout_root,
        temp_dirs=context.temp_dirs,
    )


def describe_rules() -> list[dict[str, str]]:
    """Return a copy of the documented normalization rules."""
    return [dict(rule) for rule in NORMALIZATION_RULES]
