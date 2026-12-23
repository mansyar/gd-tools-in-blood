"""Deterministic structured diagnostics for oracle exceptions."""

from __future__ import annotations

from typing import Any

from lark.exceptions import (
    UnexpectedCharacters,
    UnexpectedEOF,
    UnexpectedToken,
)


def _optional_int(value: Any) -> int | None:
    """Return an integer value or ``None`` for missing/sentinel values."""
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value
    return None


def _location(exc: BaseException) -> tuple[int | None, int | None, int | None]:
    """Return line, column, and offset metadata for an exception."""
    line = _optional_int(getattr(exc, "line", None))
    column = _optional_int(getattr(exc, "column", None))
    offset = _optional_int(getattr(exc, "pos_in_stream", None))
    token = getattr(exc, "token", None)
    if token is not None:
        if line is None:
            line = _optional_int(getattr(token, "line", None))
        if column is None:
            column = _optional_int(getattr(token, "column", None))
        if offset is None:
            offset = _optional_int(getattr(token, "start_pos", None))
    return line, column, offset


def _token_dict(token: Any) -> dict[str, str]:
    """Return a JSON-serializable token record."""
    return {
        "type": str(getattr(token, "type", "")),
        "value": str(getattr(token, "value", "")),
    }


def _token_repr(token: Any) -> str:
    """Return a deterministic token representation for messages."""
    token_type = getattr(token, "type", "")
    token_value = getattr(token, "value", "")
    return f"Token({token_type!r}, {token_value!r})"


def _sorted_names(values: Any) -> list[str]:
    """Return a sorted list of string names from a set-like value."""
    return sorted(str(value) for value in values)


def _expected_suffix(exc: BaseException) -> list[str]:
    """Return canonical expected-token message fragments."""
    expected = getattr(exc, "expected", None)
    if not expected:
        return []
    names = ", ".join(_sorted_names(expected))
    return [f"Expected one of: {names}."]


def _history_suffix(exc: BaseException) -> list[str]:
    """Return canonical previous-token message fragments."""
    history = getattr(exc, "token_history", None)
    if not history:
        return []
    tokens = ", ".join(_token_repr(token) for token in history)
    return [f"Previous tokens: {tokens}."]


def _canonical_message(exc: BaseException) -> str:
    """Build a deterministic diagnostic message for an exception."""
    if isinstance(exc, UnexpectedToken):
        line, column, _offset = _location(exc)
        token = getattr(exc, "token", None)
        pieces = [
            (
                f"Unexpected token {_token_repr(token)} at line "
                f"{line}, column {column}."
            )
        ]
        pieces.extend(_expected_suffix(exc))
        pieces.extend(_history_suffix(exc))
        return " ".join(pieces)
    if isinstance(exc, UnexpectedCharacters):
        line, column, _offset = _location(exc)
        char = getattr(exc, "char", "")
        pieces = [
            (
                f"No terminal matches {char!r} in the current parser "
                f"context, at line {line}, column {column}."
            )
        ]
        allowed = getattr(exc, "allowed", None)
        if allowed:
            names = ", ".join(_sorted_names(allowed))
            pieces.append(f"Expected one of: {names}.")
        pieces.extend(_history_suffix(exc))
        return " ".join(pieces)
    if isinstance(exc, UnexpectedEOF):
        pieces = ["Unexpected end of input."]
        pieces.extend(_expected_suffix(exc))
        return " ".join(pieces)
    text = str(exc).strip()
    return text or type(exc).__name__


def describe_error(exc: BaseException) -> dict[str, Any]:
    """Return a stable structured record for an oracle exception.

    Args:
        exc: Exception raised by the pinned parser or formatter.

    Returns:
        Record with error kind, canonical message, location fields, and
        Lark-specific token/expected/allowed details where present.
    """
    line, column, offset = _location(exc)
    record: dict[str, Any] = {
        "error_kind": type(exc).__name__,
        "message": _canonical_message(exc),
        "line": line,
        "column": column,
        "offset": offset,
    }
    token = getattr(exc, "token", None)
    if token is not None:
        record["token"] = _token_dict(token)
    expected = getattr(exc, "expected", None)
    if expected:
        record["expected"] = _sorted_names(expected)
    char = getattr(exc, "char", None)
    if char is not None:
        record["char"] = str(char)
    allowed = getattr(exc, "allowed", None)
    if allowed is not None:
        record["allowed"] = _sorted_names(allowed)
    history = getattr(exc, "token_history", None)
    if history is not None:
        record["previous_tokens"] = [
            _token_dict(token) for token in history
        ]
    return record
