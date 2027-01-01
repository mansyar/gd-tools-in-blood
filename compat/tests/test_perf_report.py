"""Unit tests for the schema-versioned JSON and Markdown perf reporters."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from gdtools_oracle import perf_eval, perf_report
from gdtools_oracle.perf_eval import (
    RSS_CAVEATS,
    RSS_MEASUREMENTS,
    RSS_TIME,
    RSS_UNAVAILABLE,
    SCHEMA_VERSION,
    write_json_atomic,
)
from gdtools_oracle.perf_report import (
    COLD_DEFINITION,
    WARM_DEFINITION,
    PerfReportError,
    build_environment_metadata,
    build_json_report,
    caveats_for_report,
    main as report_main,
    render_markdown_report,
    utc_timestamp,
    write_json_report,
    write_markdown_report,
)

FIXED_TIMESTAMP = "2027-01-02T03:04:05Z"
RELEASE_SHA = "a" * 64
PROBE_SHA = "b" * 64
DEV_SHA = "c" * 64


def _sample(
    elapsed_seconds: float,
    peak_rss_bytes: int | None,
    *,
    exit_code: int = 0,
    stderr: str = "",
) -> dict:
    """Build one fixed sample matching the perf_eval sample shape."""
    unavailable = peak_rss_bytes is None
    return {
        "argv": ("gdtools", "parse"),
        "cwd": "/tmp/opencode/corpus",
        "exit_code": exit_code,
        "elapsed_seconds": elapsed_seconds,
        "peak_rss_bytes": peak_rss_bytes,
        "rss_measurement": (
            "unavailable" if unavailable else RSS_MEASUREMENTS[RSS_TIME]
        ),
        "rss_caveat": (
            RSS_CAVEATS[RSS_UNAVAILABLE]
            if unavailable else RSS_CAVEATS[RSS_TIME]
        ),
        "stdout": "",
        "stderr": stderr,
        "files": 200,
    }


def _aggregate(
    median: float,
    p95: float,
    peak_rss: int | None,
    throughput: float,
) -> dict:
    """Build one fixed aggregate matching the perf_eval aggregate shape."""
    unavailable = peak_rss is None
    return {
        "sample_count": 2,
        "files": 200,
        "median_seconds": median,
        "p95_seconds": p95,
        "min_seconds": median,
        "max_seconds": p95,
        "peak_rss_median_bytes": peak_rss,
        "peak_rss_max_bytes": peak_rss,
        "throughput_files_per_second": throughput,
        "rss_measurement": (
            "unavailable" if unavailable else RSS_MEASUREMENTS[RSS_TIME]
        ),
        "rss_caveat": (
            RSS_CAVEATS[RSS_UNAVAILABLE]
            if unavailable else RSS_CAVEATS[RSS_TIME]
        ),
    }


def _case(
    workload: str,
    mode: str,
    *,
    rss: int | None = 40_000_000,
    exit_code: int = 0,
    stderr: str = "",
    dev: bool = False,
) -> dict:
    """Build one fixed case with paired samples and ratio fields."""
    blood_samples = [
        _sample(0.20, rss, exit_code=exit_code, stderr=stderr),
        _sample(0.40, rss, exit_code=exit_code, stderr=stderr),
    ]
    python_samples = [
        _sample(2.00, rss * 2 if rss is not None else None,
                exit_code=exit_code, stderr=stderr),
        _sample(4.00, rss * 2 if rss is not None else None,
                exit_code=exit_code, stderr=stderr),
    ]
    rss_median = rss
    rss_python_median = rss * 2 if rss is not None else None
    ratios = {
        "median_seconds": 0.1,
        "p95_seconds": 0.1,
        "peak_rss_median_bytes": (
            0.5 if rss_median and rss_python_median else None
        ),
        "throughput_files_per_second": 10.0,
    }
    case = {
        "workload": workload,
        "mode": mode,
        "driver": "gdtools",
        "argv": ("gdtools", workload),
        "cwd": "/tmp/opencode/corpus",
        "files": 200,
        "input": "generated-corpus",
        "blood": _aggregate(
            0.30, 0.40, rss_median, 200 / 0.30
        ),
        "python": _aggregate(
            3.00, 4.00, rss_python_median, 200 / 3.00
        ),
        "ratios": ratios,
        "samples": {
            "blood": blood_samples,
            "python": python_samples,
        },
    }
    if dev:
        case["dev"] = _aggregate(0.45, 0.50, rss_median, 200 / 0.45)
        case["dev_ratios"] = {
            "median_seconds": 0.15,
            "p95_seconds": 0.125,
            "peak_rss_median_bytes": ratios["peak_rss_median_bytes"],
            "throughput_files_per_second": 6.667,
        }
        case["samples"]["dev"] = [
            _sample(0.45, rss), _sample(0.50, rss)
        ]
    return case


def _fixture_result() -> dict:
    """Return a fixed result document covering normal, null RSS, and errors."""
    return {
        "schema_version": SCHEMA_VERSION,
        "generator": "gdtools_oracle.perf_eval",
        "environment": {
            "rss_strategy": RSS_TIME,
            "rss_measurement": RSS_MEASUREMENTS[RSS_TIME],
            "rss_caveat": RSS_CAVEATS[RSS_TIME],
        },
        "config": {
            "samples": 2,
            "warmup": 1,
            "modes": ["cold", "warm"],
            "workloads": ["parse", "lint", "check"],
        },
        "binaries": {
            "blood_version": "blood 0.0.19",
            "release": {
                "path": ".blood/bin/gdtools",
                "sha256": RELEASE_SHA,
                "build_mode": "release",
                "build_flags": ["--release"],
                "provisioned": True,
            },
            "dev": {
                "path": ".blood/bin/gdtools-dev",
                "sha256": DEV_SHA,
                "build_mode": "dev",
                "build_flags": [],
                "provisioned": True,
            },
            "probe": {
                "path": ".blood/bin/gdtools-probe",
                "sha256": PROBE_SHA,
                "build_mode": "release",
                "build_flags": ["--release"],
                "provisioned": True,
            },
        },
        "cases": [
            _case("parse", "cold", dev=True),
            _case("lint", "warm", rss=None),
            _case(
                "check",
                "cold",
                exit_code=2,
                stderr="Error: Godot binary not found.\n",
            ),
        ],
    }


class EnvironmentAndSchemaTests(unittest.TestCase):
    """Environment metadata and schema-versioned JSON construction."""

    def test_utc_timestamp_format(self) -> None:
        stamp = utc_timestamp()
        self.assertTrue(stamp.endswith("Z"))
        self.assertRegex(stamp, r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")

    def test_environment_metadata_contains_required_fields(self) -> None:
        metadata = build_environment_metadata(
            _fixture_result(), timestamp=FIXED_TIMESTAMP
        )
        for key in (
            "os", "os_release", "platform", "architecture", "cpu",
            "cpu_count", "python_version", "blood_version", "timestamp",
            "binary_hashes", "rss_strategy", "rss_measurement", "rss_caveat",
        ):
            self.assertIn(key, metadata)
        self.assertEqual(metadata["timestamp"], FIXED_TIMESTAMP)
        self.assertEqual(metadata["blood_version"], "blood 0.0.19")
        self.assertEqual(
            metadata["binary_hashes"],
            {"release": RELEASE_SHA, "dev": DEV_SHA, "probe": PROBE_SHA},
        )
        self.assertEqual(metadata["rss_strategy"], RSS_TIME)

    def test_build_json_report_preserves_samples_and_aggregates(self) -> None:
        source = _fixture_result()
        report = build_json_report(source, timestamp=FIXED_TIMESTAMP)
        self.assertEqual(report["schema_version"], SCHEMA_VERSION)
        self.assertEqual(report["cases"], source["cases"])
        self.assertEqual(report["binaries"], source["binaries"])
        self.assertEqual(report["config"], source["config"])
        self.assertEqual(report["report"]["schema_version"], SCHEMA_VERSION)
        self.assertEqual(report["report"]["generated_at"], FIXED_TIMESTAMP)
        self.assertIsInstance(report["report"]["caveats"], list)
        self.assertTrue(report["report"]["caveats"])

    def test_build_json_report_rejects_invalid_schema(self) -> None:
        with self.assertRaises(PerfReportError):
            build_json_report({"schema_version": "0.0", "cases": []})
        broken = _fixture_result()
        broken["cases"] = {}
        with self.assertRaises(PerfReportError):
            build_json_report(broken)
        missing = _fixture_result()
        del missing["cases"][0]["ratios"]
        with self.assertRaises(PerfReportError):
            build_json_report(missing)

    def test_caveats_cover_definitions_and_missing_godot(self) -> None:
        caveats = caveats_for_report(
            build_json_report(_fixture_result(), timestamp=FIXED_TIMESTAMP)
        )
        joined = "\n".join(caveats)
        self.assertIn(COLD_DEFINITION, joined)
        self.assertIn(WARM_DEFINITION, joined)
        self.assertIn("Null RSS caveat", joined)
        self.assertIn(RSS_CAVEATS[RSS_UNAVAILABLE], joined)
        self.assertIn("GODOT_BIN", joined)
        self.assertIn("error path", joined)


class JsonWriterTests(unittest.TestCase):
    """Atomic write and deterministic JSON output."""

    def test_write_json_report_is_atomic_and_reproducible(self) -> None:
        result = _fixture_result()
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "nested" / "baseline.json"
            first = write_json_report(
                target, result, timestamp=FIXED_TIMESTAMP
            )
            raw_first = target.read_bytes()
            write_json_report(target, result, timestamp=FIXED_TIMESTAMP)
            self.assertEqual(target.read_bytes(), raw_first)
            self.assertEqual(
                json.dumps(json.loads(raw_first), sort_keys=True),
                json.dumps(first, sort_keys=True),
            )
            self.assertEqual(sorted(p.name for p in target.parent.iterdir()),
                             ["baseline.json"])
            self.assertTrue(raw_first.endswith(b"\n"))


class MarkdownReporterTests(unittest.TestCase):
    """Markdown header, table, and caveat rendering."""

    def setUp(self) -> None:
        self.report = build_json_report(
            _fixture_result(), timestamp=FIXED_TIMESTAMP
        )
        self.text = render_markdown_report(self.report)

    def test_header_metadata_and_binary_hashes(self) -> None:
        self.assertIn("# Performance Evaluation", self.text)
        self.assertIn("`%s`" % SCHEMA_VERSION, self.text)
        self.assertIn(FIXED_TIMESTAMP, self.text)
        self.assertIn("`blood 0.0.19`", self.text)
        self.assertIn(RELEASE_SHA, self.text)
        self.assertIn(PROBE_SHA, self.text)
        self.assertIn(DEV_SHA, self.text)
        self.assertIn(RSS_MEASUREMENTS[RSS_TIME], self.text)

    def test_table_contains_per_case_metrics_and_ratios(self) -> None:
        self.assertIn("| Workload | Mode | Implementation |", self.text)
        for workload, mode in (
            ("parse", "cold"), ("lint", "warm"), ("check", "cold")
        ):
            self.assertIn("| %s | %s | Blood |" % (workload, mode), self.text)
            self.assertIn("| %s | %s | Python |" % (workload, mode),
                          self.text)
        self.assertIn("| parse | cold | Dev |", self.text)
        self.assertIn("| 0.3000 | 0.4000 | 38.15 | 666.7 | "
                      "0.100 | 0.100 | 0.500 | 10.000 |", self.text)
        self.assertIn("| 3.0000 | 4.0000 | 76.29 | 66.7 | "
                      "— | — | — | — |", self.text)

    def test_null_rss_and_methodology_caveats_are_explicit(self) -> None:
        self.assertIn("| lint | warm | Blood | 0.3000 | 0.4000 | — |",
                      self.text)
        self.assertIn("Null RSS caveat", self.text)
        self.assertIn(RSS_CAVEATS[RSS_UNAVAILABLE], self.text)
        self.assertIn(COLD_DEFINITION, self.text)
        self.assertIn(WARM_DEFINITION, self.text)
        self.assertIn("GODOT_BIN", self.text)

    def test_atomic_markdown_write(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "nested" / "baseline.md"
            text = write_markdown_report(
                target, _fixture_result(), timestamp=FIXED_TIMESTAMP
            )
            self.assertEqual(target.read_text(encoding="utf-8"), text)
            self.assertEqual(sorted(p.name for p in target.parent.iterdir()),
                             ["baseline.md"])


class CliWiringTests(unittest.TestCase):
    """Report CLI and perf_eval main reporter integration."""

    def test_report_main_writes_both_formats(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "result.json"
            json_out = root / "report.json"
            md_out = root / "report.md"
            write_json_atomic(source, _fixture_result())
            self.assertEqual(
                report_main([
                    str(source),
                    "--json", str(json_out),
                    "--markdown", str(md_out),
                    "--timestamp", FIXED_TIMESTAMP,
                ]),
                0,
            )
            payload = json.loads(json_out.read_text(encoding="utf-8"))
            self.assertEqual(payload["report"]["generated_at"],
                             FIXED_TIMESTAMP)
            self.assertIn("# Performance Evaluation",
                          md_out.read_text(encoding="utf-8"))

    def test_report_main_returns_error_on_missing_source(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(
                report_main([str(Path(tmp) / "missing.json")]), 2
            )

    def test_perf_eval_main_wires_reporters(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            json_out = root / "baseline.json"
            md_out = root / "baseline.md"
            with mock.patch.object(
                perf_eval.perf_workloads if hasattr(
                    perf_eval, "perf_workloads"
                ) else __import__(
                    "gdtools_oracle.perf_workloads", fromlist=["run_workloads"]
                ),
                "run_workloads",
                return_value=_fixture_result(),
            ):
                code = perf_eval.main([
                    "--binary", "compat/.venv/bin/python",
                    "--json", str(json_out),
                    "--markdown", str(md_out),
                    "--quiet",
                ])
            self.assertEqual(code, 0)
            payload = json.loads(json_out.read_text(encoding="utf-8"))
            self.assertEqual(payload["schema_version"], SCHEMA_VERSION)
            self.assertEqual(len(payload["cases"]), 3)
            text = md_out.read_text(encoding="utf-8")
            self.assertIn("## Results", text)
            self.assertIn("Null RSS caveat", text)


if __name__ == "__main__":
    unittest.main()
