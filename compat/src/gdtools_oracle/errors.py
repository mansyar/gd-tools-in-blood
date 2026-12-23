"""Structured error records for the compatibility oracle harness."""

from __future__ import annotations


def error_record(code: str, message: str, **details: object) -> dict:
    """Build one deterministic error record.

    Args:
        code: Stable machine-readable error identifier.
        message: Human-readable explanation.
        **details: Optional extra fields such as ``path`` or ``expected``.

    Returns:
        A JSON-serializable error dictionary.
    """
    record: dict = {"code": code, "message": message}
    for key in sorted(details):
        record[key] = details[key]
    return record


def sort_errors(errors: list[dict]) -> list[dict]:
    """Return error records in a stable order.

    Args:
        errors: Error records produced by ``error_record``.

    Returns:
        A new list sorted by code, path, and message.
    """
    return sorted(
        errors,
        key=lambda item: (
            str(item.get("code", "")),
            str(item.get("path", "")),
            str(item.get("message", "")),
        ),
    )


class OracleError(Exception):
    """An actionable harness failure with an error code."""

    def __init__(
        self,
        code: str,
        message: str,
        **details: object,
    ) -> None:
        """Initialize the error.

        Args:
            code: Stable machine-readable error identifier.
            message: Human-readable explanation.
            **details: Optional extra structured fields.
        """
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details

    def to_record(self) -> dict:
        """Convert the exception into a structured error record."""
        return error_record(self.code, self.message, **self.details)
