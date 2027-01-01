"""Schema-versioned JSON and Markdown reporters for the perf harness.

Both reporters consume the structured result produced by ``perf_workloads``,
add environment and timestamp metadata required by the result schema, and
write their output atomically. No third-party dependencies are used.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

from gdtools_oracle import perf_eval
from gdtools_oracle.perf_eval import (
    RSS_CAVEATS,
    RSS_UNAVAILABLE,
    PerfConfigError,
)

COLD_DEFINITION = (
    "Cold mode copies the workload input to a fresh temporary directory "
    "for every warmup and measured sample and passes --no-cache where "
    "supported, isolating startup and cold-cache cost."
)
WARM_DEFINITION = (
    "Warm mode reuses one working directory across all warmups and "
    "measured samples with caches enabled, measuring steady-state "
    "throughput."
)
CORRECTNESS_GATE = (
    "Every paired Blood and Python invocation is checked for identical "
    "exit codes (and identical parse statuses for the parse workload); "
    "harness results are informational and define no pass/fail budget."
)
GODOT_MISSING_MARKER = "Godot binary not found"

_TABLE_HEADER = (
    "| Workload | Mode | Implementation | Median (s) | p95 (s) | "
    "Peak RSS (MiB) | Throughput (files/s) | Median ratio (B/P) | "
    "p95 ratio (B/P) | RSS ratio (B/P) | Throughput ratio (B/P) |"
)
_TABLE_DIVIDER = (
    "| --- | --- | --- | ---: | ---: | ---: | ---: | "
    "---: | ---: | ---: | ---: |"
)
_RATIO_KEYS = (
    "median_seconds",
    "p95_seconds",
    "peak_rss_median_bytes",
    "throughput_files_per_second",
)


class PerfReportError(ValueError):
    """Raised when a result document cannot be rendered as a report."""


def utc_timestamp() -> str:
    """Return the current UTC timestamp in ISO-8601 Z format.

    Returns:
        Timestamp string such as ``2027-01-02T03:04:05Z``.
    """
    return (
        datetime.now(timezone.utc)
        .isoformat(timespec="seconds")
        .replace("+00:00", "Z")
    )


def _require_mapping(value: Any, label: str) -> Mapping[str, Any]:
    """Validate that ``value`` is a mapping or raise PerfReportError."""
    if not isinstance(value, Mapping):
        raise PerfReportError("%s must be an object" % label)
    return value


def _cpu_model() -> str:
    """Return a human-readable CPU model name when the OS exposes one."""
    try:
        with open("/proc/cpuinfo", encoding="utf-8") as handle:
            for line in handle:
                if line.startswith("model name"):
                    _, _, value = line.partition(":")
                    if value.strip():
                        return value.strip()
    except OSError:
        pass
    processor = platform.processor()
    if processor:
        return processor
    return platform.machine()


def _binary_hashes(binaries: Mapping[str, Any]) -> dict[str, str | None]:
    """Extract the SHA-256 hash of each provisioned or prebuilt binary."""
    hashes: dict[str, str | None] = {}
    for name in ("release", "dev", "probe"):
        entry = binaries.get(name)
        if isinstance(entry, Mapping):
            digest = entry.get("sha256")
            hashes[name] = str(digest) if digest is not None else None
        else:
            hashes[name] = None
    return hashes


def build_environment_metadata(
    result: Mapping[str, Any],
    *,
    timestamp: str | None = None,
) -> dict[str, Any]:
    """Collect report environment metadata from the host and result.

    Args:
        result: Schema-versioned result document from ``run_workloads``.
        timestamp: Explicit UTC timestamp override for reproducible tests.

    Returns:
        Environment dictionary with OS, CPU, Python/Blood versions, binary
        hashes, timestamp, and RSS sampling metadata.
    """
    document = _require_mapping(result, "result")
    base = dict(perf_eval.environment_metadata())
    binaries = _require_mapping(document.get("binaries", {}), "binaries")
    result_env = _require_mapping(document.get("environment", {}),
                                  "environment")
    base.update(
        {
            "timestamp": timestamp or utc_timestamp(),
            "cpu": _cpu_model(),
            "blood_version": binaries.get("blood_version"),
            "binary_hashes": _binary_hashes(binaries),
        }
    )
    # Preserve the measured run's recorded RSS strategy, if present.
    for key in ("rss_strategy", "rss_measurement", "rss_caveat"):
        if result_env.get(key):
            base[key] = result_env[key]
    return base


def _missing_godot_case_count(cases: Sequence[Mapping[str, Any]]) -> int:
    """Count cases whose paired samples only hit missing-Godot errors."""
    count = 0
    for case in cases:
        samples = _require_mapping(case.get("samples", {}), "case.samples")
        blood = samples.get("blood", [])
        python = samples.get("python", [])
        if not blood or not python or len(blood) != len(python):
            continue
        if not all(
            _require_mapping(item, "sample").get("exit_code") == 2
            for item in (*blood, *python)
        ):
            continue
        stderr = " ".join(
            str(_require_mapping(item, "sample").get("stderr", ""))
            for item in (*blood, *python)
        )
        if GODOT_MISSING_MARKER in stderr:
            count += 1
    return count


def caveats_for_report(report: Mapping[str, Any]) -> list[str]:
    """Build the explicit methodology and metric caveats for one report.

    Args:
        report: Built JSON report dictionary.

    Returns:
        Ordered list of human-readable caveat strings.
    """
    environment = _require_mapping(report.get("environment", {}),
                                   "environment")
    config = _require_mapping(report.get("config", {}), "config")
    cases = report.get("cases", [])
    if not isinstance(cases, list):
        raise PerfReportError("cases must be a list")
    caveats = [
        COLD_DEFINITION,
        WARM_DEFINITION,
        (
            "Null RSS caveat (whenever RSS is unavailable, including "
            "Windows ctypes fallback runs): "
            + RSS_CAVEATS[RSS_UNAVAILABLE]
            + " Null RSS values render as `—`, and RSS aggregates and "
            "ratios are omitted for those samples."
        ),
        CORRECTNESS_GATE,
    ]
    strategy = environment.get("rss_strategy")
    measurement = environment.get("rss_measurement")
    if strategy and strategy != RSS_UNAVAILABLE and measurement:
        caveats.append(
            "RSS measurement: %s. %s"
            % (measurement, environment.get("rss_caveat") or "")
        )
    caveats.append(
        "Wall-clock uses monotonic time.perf_counter_ns; it includes "
        "process launch and any measurement wrapper overhead. Ratios are "
        "Blood/Python: below 1.0 for time or RSS means Blood is lower; "
        "above 1.0 for throughput means Blood is higher."
    )
    samples = config.get("samples")
    warmup = config.get("warmup")
    if samples is not None and warmup is not None:
        caveats.append(
            "Each case ran %s unmeasured warmup(s) followed by %s "
            "measured invocation(s) per implementation and mode."
            % (warmup, samples)
        )
    missing_godot = _missing_godot_case_count(cases)
    if missing_godot:
        caveats.append(
            "Godot binary not configured: %d case(s) exited 2 on both "
            "implementations at Godot resolution, so those samples "
            "measure only the error path. Set GODOT_BIN to a Godot 4.8+ "
            "binary and re-run to measure full test/check workloads."
            % missing_godot
        )
    return caveats


def build_json_report(
    result: Mapping[str, Any],
    *,
    timestamp: str | None = None,
) -> dict[str, Any]:
    """Validate and enrich a workload result into a schema-versioned report.

    Args:
        result: Result dictionary returned by ``perf_workloads.run_workloads``.
        timestamp: Explicit UTC timestamp override for reproducible tests.

    Returns:
        New report dictionary with environment metadata and caveats.

    Raises:
        PerfReportError: If the result schema is invalid.
    """
    document = _require_mapping(result, "result")
    if document.get("schema_version") != perf_eval.SCHEMA_VERSION:
        raise PerfReportError(
            "unsupported result schema_version: %r; expected %r"
            % (document.get("schema_version"), perf_eval.SCHEMA_VERSION)
        )
    cases = document.get("cases")
    if not isinstance(cases, list):
        raise PerfReportError("cases must be a list")
    for index, case in enumerate(cases):
        entry = _require_mapping(case, "cases[%d]" % index)
        for key in ("workload", "mode", "blood", "python", "ratios",
                    "samples"):
            if key not in entry:
                raise PerfReportError(
                    "cases[%d] is missing required field %r" % (index, key)
                )
        _require_mapping(entry["blood"], "cases[%d].blood" % index)
        _require_mapping(entry["python"], "cases[%d].python" % index)
        _require_mapping(entry["ratios"], "cases[%d].ratios" % index)
        _require_mapping(entry["samples"], "cases[%d].samples" % index)
    timestamp = timestamp or utc_timestamp()
    report = dict(document)
    report["schema_version"] = perf_eval.SCHEMA_VERSION
    report["generator"] = document.get("generator",
                                       "gdtools_oracle.perf_eval")
    report["environment"] = build_environment_metadata(
        document, timestamp=timestamp
    )
    report["report"] = {
        "schema_version": perf_eval.SCHEMA_VERSION,
        "generated_at": timestamp,
        "caveats": [],
    }
    report["report"]["caveats"] = caveats_for_report(report)
    return report


def _atomic_write_text(path: Path, text: str) -> None:
    """Write UTF-8 text via a sibling temp file and atomic rename."""
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(
        prefix=".%s." % destination.name,
        suffix=".tmp",
        dir=destination.parent,
    )
    try:
        with os.fdopen(
            fd, "w", encoding="utf-8", newline="\n"
        ) as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, destination)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


def write_json_report(
    path: str | Path,
    result: Mapping[str, Any],
    *,
    timestamp: str | None = None,
) -> dict[str, Any]:
    """Atomically write the schema-versioned JSON report.

    Args:
        path: Destination ``--json`` path.
        result: Result dictionary from ``perf_workloads.run_workloads``.
        timestamp: Explicit UTC timestamp override for reproducible tests.

    Returns:
        The enriched report dictionary that was written.
    """
    report = build_json_report(result, timestamp=timestamp)
    perf_eval.write_json_atomic(Path(path), report)
    return report


def _cell(value: Any) -> str:
    """Format one Markdown table cell, escaping pipes and newlines."""
    if value is None:
        return "—"
    return str(value).replace("|", "\\|").replace("\n", " ")


def _fmt_seconds(value: Any) -> str:
    """Format a seconds measurement for the Markdown table."""
    return "—" if value is None else "%.4f" % float(value)


def _fmt_mib(value: Any) -> str:
    """Format a byte count as MiB for the Markdown table."""
    return "—" if value is None else "%.2f" % (float(value) / 1048576.0)


def _fmt_throughput(value: Any) -> str:
    """Format files/second for the Markdown table."""
    return "—" if value is None else "%.1f" % float(value)


def _fmt_ratio(value: Any) -> str:
    """Format a Blood/Python ratio for the Markdown table."""
    return "—" if value is None else "%.3f" % float(value)


def _result_row(
    workload: str,
    mode: str,
    implementation: str,
    aggregate: Mapping[str, Any],
    ratios: Mapping[str, Any] | None,
) -> str:
    """Render one Markdown table row for an implementation aggregate."""
    ratio = ratios or {}
    cells = (
        _cell(workload),
        _cell(mode),
        _cell(implementation),
        _fmt_seconds(aggregate.get("median_seconds")),
        _fmt_seconds(aggregate.get("p95_seconds")),
        _fmt_mib(aggregate.get("peak_rss_median_bytes")),
        _fmt_throughput(aggregate.get("throughput_files_per_second")),
        _fmt_ratio(ratio.get(_RATIO_KEYS[0])),
        _fmt_ratio(ratio.get(_RATIO_KEYS[1])),
        _fmt_ratio(ratio.get(_RATIO_KEYS[2])),
        _fmt_ratio(ratio.get(_RATIO_KEYS[3])),
    )
    return "| " + " | ".join(cells) + " |"


def render_markdown_report(report: Mapping[str, Any]) -> str:
    """Render a readable Markdown comparison table for a built report.

    Args:
        report: Report dictionary produced by ``build_json_report``.

    Returns:
        Markdown document with environment header, binary hashes, per-case
        comparison table, and explicit methodology caveats.
    """
    document = _require_mapping(report, "report")
    environment = _require_mapping(document.get("environment", {}),
                                   "environment")
    config = _require_mapping(document.get("config", {}), "config")
    binaries = _require_mapping(document.get("binaries", {}), "binaries")
    cases = document.get("cases", [])
    if not isinstance(cases, list):
        raise PerfReportError("cases must be a list")
    lines = [
        "# Performance Evaluation — Blood vs Python Oracle",
        "",
        "- **Schema version:** `%s`" % _cell(document.get("schema_version")),
        "- **Generated (UTC):** `%s`" % _cell(environment.get("timestamp")),
        "- **OS:** `%s` (`%s`, %s CPUs)"
        % (
            _cell("%s %s" % (environment.get("os", ""),
                             environment.get("os_release", ""))),
            _cell(environment.get("architecture", "")),
            _cell(environment.get("cpu_count", "unknown")),
        ),
        "- **CPU:** `%s`" % _cell(environment.get("cpu", "")),
        "- **Python:** `%s`" % _cell(environment.get("python_version")),
        "- **Blood:** `%s`" % _cell(environment.get("blood_version")),
        "- **RSS strategy:** `%s` — %s"
        % (
            _cell(environment.get("rss_strategy", "")),
            _cell(environment.get("rss_measurement", "")),
        ),
        "- **Workloads:** %s" % _cell(", ".join(config.get("workloads", []))),
        "- **Modes:** %s" % _cell(", ".join(config.get("modes", []))),
        "",
        "## Binary hashes",
        "",
        "| Binary | Build mode | Flags | SHA-256 |",
        "| --- | --- | --- | --- |",
    ]
    for name in ("release", "dev", "probe"):
        entry = binaries.get(name)
        if not isinstance(entry, Mapping):
            continue
        flags = ", ".join(str(flag) for flag in entry.get("build_flags", []))
        lines.append(
            "| %s | %s | %s | `%s` |"
            % (
                _cell(name),
                _cell(entry.get("build_mode", "")),
                _cell(flags or "—"),
                _cell(entry.get("sha256", "")),
            )
        )
    lines.extend(
        [
            "",
            "## Results",
            "",
            "Wall time in seconds; peak RSS in MiB; throughput in "
            "files/second. Ratios are Blood/Python (`—` when undefined).",
            "",
            _TABLE_HEADER,
            _TABLE_DIVIDER,
        ]
    )
    for case in cases:
        entry = _require_mapping(case, "case")
        workload = str(entry.get("workload", ""))
        mode = str(entry.get("mode", ""))
        lines.append(
            _result_row(workload, mode, "Blood",
                        _require_mapping(entry["blood"], "case.blood"),
                        _require_mapping(entry["ratios"], "case.ratios"))
        )
        lines.append(
            _result_row(workload, mode, "Python",
                        _require_mapping(entry["python"], "case.python"),
                        None)
        )
        if entry.get("dev") is not None:
            lines.append(
                _result_row(
                    workload, mode, "Dev",
                    _require_mapping(entry["dev"], "case.dev"),
                    _require_mapping(entry.get("dev_ratios", {}),
                                     "case.dev_ratios"),
                )
            )
    lines.extend(["", "## Methodology and caveats", ""])
    report_section = _require_mapping(document.get("report", {}),
                                      "report section")
    for caveat in report_section.get("caveats", []):
        lines.append("- %s" % _cell(caveat))
    lines.append("")
    return "\n".join(lines)


def write_markdown_report(
    path: str | Path,
    result: Mapping[str, Any],
    *,
    timestamp: str | None = None,
) -> str:
    """Atomically write the Markdown comparison report.

    Args:
        path: Destination ``--markdown`` path.
        result: Result dictionary from ``perf_workloads.run_workloads``.
        timestamp: Explicit UTC timestamp override for reproducible tests.

    Returns:
        Rendered Markdown text that was written.
    """
    report = build_json_report(result, timestamp=timestamp)
    text = render_markdown_report(report)
    _atomic_write_text(Path(path), text)
    return text


def main(argv: Sequence[str] | None = None) -> int:
    """Render a report from an existing JSON result file.

    Args:
        argv: Optional argument vector; ``None`` reads ``sys.argv[1:]``.

    Returns:
        Process exit code (0 on success, 2 on error).
    """
    parser = argparse.ArgumentParser(
        prog="python -m gdtools_oracle.perf_report",
        description="Render JSON or Markdown reports from a perf_eval result.",
    )
    parser.add_argument("result", help="Path to an existing JSON result.")
    parser.add_argument("--json", default=None,
                        help="Write the enriched JSON report here.")
    parser.add_argument("--markdown", default=None,
                        help="Write the Markdown comparison report here.")
    parser.add_argument("--timestamp", default=None,
                        help="Explicit UTC timestamp override.")
    try:
        args = parser.parse_args(argv)
        source = Path(args.result)
        result = json.loads(source.read_text(encoding="utf-8"))
        if args.json:
            write_json_report(
                Path(args.json), result, timestamp=args.timestamp
            )
        if args.markdown:
            write_markdown_report(
                Path(args.markdown), result, timestamp=args.timestamp
            )
    except (OSError, ValueError, PerfConfigError, PerfReportError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
