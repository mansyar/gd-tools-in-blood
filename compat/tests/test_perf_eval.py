"""Unit tests for the core perf_eval CLI, metrics, and corpora."""

from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from gdtools_oracle import perf_eval
from gdtools_oracle.perf_eval import (
    DEFAULT_SAMPLES,
    DEFAULT_WARMUP,
    DEFAULT_WORKLOADS,
    RSS_CAVEATS,
    RSS_MEASUREMENTS,
    RSS_RUSAGE,
    RSS_TIME,
    RSS_UNAVAILABLE,
    RSS_WINDOWS,
    SCHEMA_VERSION,
    InvocationMeasurement,
    PerfConfigError,
    aggregate_samples,
    assert_exit_code_agreement,
    build_corpus_files,
    build_corpus_manifest,
    build_parser,
    compute_ratios,
    default_python,
    detect_exit_code_mismatches,
    environment_metadata,
    generate_corpus,
    load_corpus_manifest,
    main,
    measure_invocation,
    parse_args,
    percentile,
    select_rss_strategy,
    validate_runtime_paths,
    verify_corpus,
    write_json_atomic,
)

# Fixed fixture snapshot used for deterministic aggregation assertions.
SAMPLE_FIXTURE: list[dict] = [
    {"elapsed": 0.20, "rss": 10_000, "exit_code": 0},
    {"elapsed": 0.30, "rss": 12_000, "exit_code": 0},
    {"elapsed": 0.40, "rss": 14_000, "exit_code": 0},
    {"elapsed": 0.50, "rss": 16_000, "exit_code": 0},
    {"elapsed": 1.00, "rss": 20_000, "exit_code": 0},
]


def _measurement(
    elapsed_seconds: float,
    peak_rss_bytes: int | None = 1024,
    exit_code: int = 0,
    *,
    files: int = 1,
    rss_measurement: str = RSS_MEASUREMENTS[RSS_TIME],
) -> InvocationMeasurement:
    """Build a stub measurement for aggregation and mismatch tests."""
    return InvocationMeasurement(
        argv=("stub",),
        cwd=".",
        exit_code=exit_code,
        elapsed_seconds=elapsed_seconds,
        peak_rss_bytes=peak_rss_bytes,
        rss_measurement=rss_measurement,
        rss_caveat=RSS_CAVEATS[RSS_TIME],
        files=files,
    )


def _fixture_samples() -> list[InvocationMeasurement]:
    """Convert the fixed JSON-like fixture into measurement objects."""
    return [
        _measurement(
            entry["elapsed"],
            entry["rss"],
            entry["exit_code"],
            files=200,
        )
        for entry in SAMPLE_FIXTURE
    ]


class CliParsingTests(unittest.TestCase):
    """Flag definitions, defaults, and validation errors."""

    def test_help_lists_all_required_flags_and_defaults(self) -> None:
        buffer = io.StringIO()
        with self.assertRaises(SystemExit) as raised:
            with contextlib.redirect_stdout(buffer):
                main(["--help"])
        self.assertEqual(raised.exception.code, 0)
        help_text = buffer.getvalue()
        required = (
            "--binary",
            "--build-release",
            "--compare-dev",
            "--dev-binary",
            "--python",
            "--oracle-src",
            "--samples",
            "--warmup",
            "--workloads",
            "--modes",
            "--json",
            "--markdown",
            "--quiet",
        )
        for flag in required:
            self.assertIn(flag, help_text)
        help_text = " ".join(help_text.split())
        self.assertIn("(default: %d)" % DEFAULT_SAMPLES, help_text)
        self.assertIn("(default: %d)" % DEFAULT_WARMUP, help_text)
        self.assertIn("(default: both)", help_text)
        self.assertIn("(default: " + ",".join(DEFAULT_WORKLOADS) + ")",
                      help_text)
        self.assertIn("(default: " + default_python() + ")", help_text)
        self.assertIn("(default: gd-tools/src)", help_text)

    def test_defaults_match_spec(self) -> None:
        config = parse_args([])
        self.assertIsNone(config.binary)
        self.assertFalse(config.build_release)
        self.assertFalse(config.compare_dev)
        self.assertIsNone(config.dev_binary)
        self.assertEqual(config.python, default_python())
        self.assertEqual(config.oracle_src, "gd-tools/src")
        self.assertEqual(config.samples, DEFAULT_SAMPLES)
        self.assertEqual(config.warmup, DEFAULT_WARMUP)
        self.assertEqual(config.workloads, DEFAULT_WORKLOADS)
        self.assertEqual(config.mode, "both")
        self.assertEqual(config.modes, ("cold", "warm"))
        self.assertIsNone(config.json)
        self.assertIsNone(config.markdown)
        self.assertFalse(config.quiet)
        self.assertEqual(
            tuple(config.to_dict()["workloads"]), DEFAULT_WORKLOADS
        )

    def test_custom_flags_and_mode_normalization(self) -> None:
        config = parse_args([
            "--binary", "blood/.blood/bin/gdtools",
            "--compare-dev",
            "--dev-binary", "blood/.blood/bin/gdtools-dev",
            "--python", "compat/.venv/bin/python",
            "--oracle-src", "gd-tools/src",
            "--samples", "3",
            "--warmup", "2",
            "--workloads", "lint,parse,lint",
            "--modes", "warm",
            "--json", "out.json",
            "--markdown", "out.md",
            "--quiet",
        ])
        self.assertEqual(config.binary, "blood/.blood/bin/gdtools")
        self.assertTrue(config.compare_dev)
        self.assertEqual(config.dev_binary, "blood/.blood/bin/gdtools-dev")
        self.assertEqual(config.samples, 3)
        self.assertEqual(config.warmup, 2)
        self.assertEqual(config.workloads, ("lint", "parse"))
        self.assertEqual(config.modes, ("warm",))
        self.assertEqual(config.json, "out.json")
        self.assertEqual(config.markdown, "out.md")
        self.assertTrue(config.quiet)

    def test_mutually_exclusive_binary_and_build_release(self) -> None:
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            code = main(["--binary", "gdtools", "--build-release"])
        self.assertEqual(code, 2)
        self.assertIn("mutually exclusive", stderr.getvalue())

    def test_compare_dev_with_binary_requires_dev_binary(self) -> None:
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            code = main(["--binary", "gdtools", "--compare-dev"])
        self.assertEqual(code, 2)
        self.assertIn("--dev-binary", stderr.getvalue())

    def test_dev_binary_requires_compare_dev(self) -> None:
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            code = main(["--dev-binary", "gdtools-dev"])
        self.assertEqual(code, 2)
        self.assertIn("--compare-dev", stderr.getvalue())

    def test_invalid_numeric_and_enum_values_exit_two(self) -> None:
        cases = (
            ["--samples", "0"],
            ["--warmup", "-1"],
            ["--modes", "none"],
            ["--workloads", "lint,unknown"],
            ["--workloads", ""],
        )
        for argv in cases:
            with self.subTest(argv=argv):
                stderr = io.StringIO()
                with contextlib.redirect_stderr(stderr):
                    try:
                        code = main(argv)
                    except SystemExit as raised:
                        code = raised.code
                self.assertEqual(code, 2)
                self.assertTrue(stderr.getvalue().strip())

    def test_runtime_path_validation_messages(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            missing = str(Path(tmp) / "missing-bin")
            with self.assertRaises(PerfConfigError) as raised:
                validate_runtime_paths(parse_args(["--binary", missing]))
            self.assertIn("not found or not executable", str(
                raised.exception
            ))
            non_exec = Path(tmp) / "not-exec"
            non_exec.write_text("data", encoding="utf-8")
            os.chmod(non_exec, 0o644)
            with self.assertRaises(PerfConfigError) as raised:
                validate_runtime_paths(parse_args(["--binary", str(
                    non_exec
                )]))
            self.assertIn("not executable", str(raised.exception))
            with self.assertRaises(PerfConfigError) as raised:
                validate_runtime_paths(
                    parse_args(["--oracle-src", str(Path(tmp) / "no-src")])
                )
            self.assertIn("compat/bootstrap.sh", str(raised.exception))

    def test_default_configuration_validates_on_this_host(self) -> None:
        validate_runtime_paths(parse_args([]))
        stdout = io.StringIO()
        result = {"schema_version": SCHEMA_VERSION, "cases": []}
        with mock.patch(
            "gdtools_oracle.perf_workloads.run_workloads",
            return_value=result,
        ):
            with contextlib.redirect_stdout(stdout):
                self.assertEqual(main([]), 0)
            self.assertIn("perf_eval: completed 0 case(s)", stdout.getvalue())
            self.assertEqual(main(["--quiet"]), 0)

    def test_write_corpus_manifest_option(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "nested" / "manifest.json"
            self.assertEqual(
                main(["--write-corpus-manifest", str(target), "--quiet"]),
                0,
            )
            self.assertEqual(
                load_corpus_manifest(target), build_corpus_manifest()
            )
            self.assertEqual(
                load_corpus_manifest(target)["schema_version"],
                SCHEMA_VERSION,
            )


class MeasurementTests(unittest.TestCase):
    """Monotonic clock and portable peak-RSS strategies."""

    def test_select_strategy_is_platform_portable(self) -> None:
        self.assertEqual(select_rss_strategy("win32"), RSS_WINDOWS)
        self.assertEqual(select_rss_strategy("linux"), RSS_TIME)
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(
                select_rss_strategy(
                    "linux", time_binary=str(Path(tmp) / "no-time")
                ),
                RSS_RUSAGE,
            )
        self.assertIn(RSS_UNAVAILABLE, RSS_MEASUREMENTS)
        self.assertIn(RSS_UNAVAILABLE, RSS_CAVEATS)

    def test_measure_invocation_uses_monotonic_clock(self) -> None:
        fake = subprocess.CompletedProcess(
            args=["stub"],
            returncode=3,
            stdout="out",
            stderr="err",
        )
        with mock.patch.object(
            perf_eval.time, "perf_counter_ns", side_effect=[1000, 2_500_001_000]
        ), mock.patch.object(
            perf_eval.subprocess, "run", return_value=fake
        ) as runner:
            sample = measure_invocation(
                ["stub", "--flag"],
                rss_strategy=RSS_UNAVAILABLE,
                files=200,
            )
        runner.assert_called_once()
        self.assertEqual(sample.elapsed_seconds, 2.5)
        self.assertEqual(sample.exit_code, 3)
        self.assertEqual(sample.stdout, "out")
        self.assertEqual(sample.stderr, "err")
        self.assertIsNone(sample.peak_rss_bytes)
        self.assertEqual(sample.rss_measurement, RSS_MEASUREMENTS[
            RSS_UNAVAILABLE
        ])
        self.assertIn("null", sample.rss_caveat or "")
        self.assertEqual(sample.files, 200)

    def test_windows_strategy_mocked_ctypes_and_no_time_dependency(
        self,
    ) -> None:
        self.assertEqual(select_rss_strategy("win32"), RSS_WINDOWS)
        counters = perf_eval._ProcessMemoryCounters()
        counters.cb = 0
        with mock.patch.object(
            perf_eval.subprocess,
            "Popen",
        ) as popen_cls, mock.patch.object(
            perf_eval, "_windows_peak_working_set", return_value=4096
        ), mock.patch.object(
            perf_eval, "_windows_times_available", return_value=True
        ), mock.patch.object(
            perf_eval.ctypes, "windll", create=True
        ) as windll:
            process = popen_cls.return_value
            process.pid = 123
            process.poll.side_effect = [None, 0]
            process.communicate.return_value = ("ok", "")
            process.returncode = 0
            windll.kernel32.OpenProcess.return_value = 42
            windll.kernel32.CloseHandle.return_value = 1
            sample = measure_invocation(
                ["gdtools.exe", "--version"],
                rss_strategy=RSS_WINDOWS,
            )
        self.assertEqual(sample.exit_code, 0)
        self.assertEqual(sample.peak_rss_bytes, 4096)
        self.assertEqual(sample.rss_measurement, RSS_MEASUREMENTS[RSS_WINDOWS])
        self.assertIn("polled", sample.rss_caveat or "")

    def test_windows_ctypes_enforces_timeout_on_hung_process(self) -> None:
        # perf_counter calls: deadline, first poll, expired second poll.
        with mock.patch.object(
            perf_eval.subprocess, "Popen",
        ) as popen_cls, mock.patch.object(
            perf_eval, "_windows_peak_working_set", return_value=4096
        ), mock.patch.object(
            perf_eval, "_windows_times_available", return_value=True
        ), mock.patch.object(
            perf_eval.ctypes, "windll", create=True
        ) as windll, mock.patch.object(
            perf_eval.time, "perf_counter", side_effect=[0.0, 0.0, 0.2]
        ), mock.patch.object(perf_eval.time, "sleep") as sleeper:
            process = popen_cls.return_value
            process.pid = 123
            process.poll.return_value = None
            process.communicate.return_value = ("", "child output")
            windll.kernel32.OpenProcess.return_value = 42
            windll.kernel32.CloseHandle.return_value = 1
            with self.assertRaises(subprocess.TimeoutExpired) as raised:
                measure_invocation(
                    ["gdtools.exe"],
                    rss_strategy=RSS_WINDOWS,
                    timeout=0.05,
                )
        self.assertAlmostEqual(raised.exception.timeout, 0.05)
        self.assertEqual(raised.exception.stderr, "child output")
        process.kill.assert_called_once()
        process.communicate.assert_called_once_with()
        windll.kernel32.CloseHandle.assert_called_once_with(42)
        sleeper.assert_called_once_with(0.001)

    def test_strip_time_stderr_filters_note_after_child_output(self) -> None:
        stderr = (
            "child warning: invalid config\n"
            "Command exited with non-zero status 2\n"
        )
        self.assertEqual(
            perf_eval._strip_time_stderr(stderr),
            "child warning: invalid config\n",
        )
        self.assertEqual(
            perf_eval._strip_time_stderr(
                "child output\nCommand terminated by signal 9\n"
            ),
            "child output\n",
        )
        self.assertEqual(
            perf_eval._strip_time_stderr("plain stderr\n"),
            "plain stderr\n",
        )

    def test_windows_ctypes_fallback_to_null_rss(self) -> None:
        with mock.patch.object(
            perf_eval,
            "_run_with_windows_ctypes",
            return_value=(0.01, None, 0, "", "", RSS_UNAVAILABLE),
        ):
            sample = measure_invocation(
                ["gdtools.exe"], rss_strategy=RSS_WINDOWS
            )
        self.assertIsNone(sample.peak_rss_bytes)
        self.assertEqual(sample.rss_measurement, RSS_MEASUREMENTS[
            RSS_UNAVAILABLE
        ])
        self.assertIn("null", sample.rss_caveat or "")

    @unittest.skipUnless(
        Path(perf_eval.TIME_BINARY).is_file(),
        "GNU /usr/bin/time is not installed",
    )
    def test_linux_time_rss_reports_positive_rss_and_exit_code(self) -> None:
        sample = measure_invocation(
            [sys.executable, "-c", "print('perf')"],
            rss_strategy=RSS_TIME,
        )
        self.assertEqual(sample.exit_code, 0)
        self.assertEqual(sample.stdout.strip(), "perf")
        self.assertGreater(sample.elapsed_seconds, 0.0)
        self.assertIsNotNone(sample.peak_rss_bytes)
        self.assertGreater(sample.peak_rss_bytes or 0, 0)
        self.assertIn("/usr/bin/time", sample.rss_measurement)

    def test_empty_argv_and_unknown_strategy_rejected(self) -> None:
        with self.assertRaises(ValueError):
            measure_invocation([])
        with self.assertRaises(ValueError):
            measure_invocation(["stub"], rss_strategy="bogus")

    def test_environment_metadata_includes_rss_caveat(self) -> None:
        metadata = environment_metadata(strategy=RSS_UNAVAILABLE)
        self.assertEqual(metadata["rss_strategy"], RSS_UNAVAILABLE)
        self.assertEqual(
            metadata["rss_measurement"], RSS_MEASUREMENTS[RSS_UNAVAILABLE]
        )
        self.assertIn("null", metadata["rss_caveat"])
        self.assertIn("python_version", metadata)


class AggregationTests(unittest.TestCase):
    """Deterministic statistics and exit-code sanity checks."""

    def test_percentile_interpolation(self) -> None:
        values = [0.1, 0.2, 0.3, 0.4, 0.5]
        self.assertAlmostEqual(percentile(values, 0.5), 0.3)
        self.assertAlmostEqual(percentile(values, 0.95), 0.48)
        self.assertAlmostEqual(percentile([0.7], 0.95), 0.7)
        with self.assertRaises(ValueError):
            percentile([], 0.5)
        with self.assertRaises(ValueError):
            percentile(values, 1.5)

    def test_aggregate_fixture_snapshot(self) -> None:
        result = aggregate_samples(_fixture_samples())
        self.assertEqual(result["sample_count"], 5)
        self.assertEqual(result["files"], 200)
        self.assertAlmostEqual(result["median_seconds"], 0.4)
        self.assertAlmostEqual(result["p95_seconds"], 0.9)
        self.assertAlmostEqual(result["min_seconds"], 0.2)
        self.assertAlmostEqual(result["max_seconds"], 1.0)
        self.assertAlmostEqual(result["peak_rss_median_bytes"], 14_000)
        self.assertEqual(result["peak_rss_max_bytes"], 20_000)
        self.assertAlmostEqual(
            result["throughput_files_per_second"], 500.0
        )

    def test_aggregate_null_rss(self) -> None:
        samples = [
            _measurement(0.1, None),
            _measurement(0.3, None),
        ]
        result = aggregate_samples(samples)
        self.assertIsNone(result["peak_rss_median_bytes"])
        self.assertIsNone(result["peak_rss_max_bytes"])
        self.assertAlmostEqual(result["median_seconds"], 0.2)
        self.assertAlmostEqual(result["throughput_files_per_second"], 5.0)

    def test_compute_ratios_and_undefined_cases(self) -> None:
        blood = aggregate_samples(_fixture_samples())
        python = aggregate_samples([
            _measurement(entry["elapsed"] * 2, entry["rss"] * 2, files=200)
            for entry in SAMPLE_FIXTURE
        ])
        ratios = compute_ratios(blood, python)
        self.assertAlmostEqual(ratios["median_seconds"], 0.5)
        self.assertAlmostEqual(ratios["p95_seconds"], 0.5)
        self.assertAlmostEqual(ratios["peak_rss_median_bytes"], 0.5)
        self.assertAlmostEqual(ratios["peak_rss_max_bytes"], 0.5)
        self.assertAlmostEqual(
            ratios["throughput_files_per_second"], 2.0
        )
        missing = compute_ratios(
            aggregate_samples([_measurement(0.1, None)]),
            aggregate_samples([_measurement(0.0, 0)]),
        )
        self.assertTrue(all(value is None for value in missing.values()))

    def test_exit_code_mismatch_detection(self) -> None:
        blood = [_measurement(0.1, exit_code=1)]
        python = [_measurement(0.2, exit_code=1)]
        self.assertEqual(detect_exit_code_mismatches(blood, python), [])
        assert_exit_code_agreement(blood, python)
        different = [_measurement(0.2, exit_code=2)]
        mismatches = detect_exit_code_mismatches(blood, different)
        self.assertEqual(len(mismatches), 1)
        self.assertEqual(mismatches[0]["index"], 0)
        self.assertEqual(mismatches[0]["blood_exit_code"], 1)
        self.assertEqual(mismatches[0]["python_exit_code"], 2)
        with self.assertRaises(PerfConfigError):
            assert_exit_code_agreement(blood, different)
        count = detect_exit_code_mismatches(blood, [])
        self.assertEqual(count[0]["kind"], "sample_count_mismatch")

    def test_fixture_json_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "samples.json"
            payload = {"samples": _fixture_samples()}
            write_json_atomic(target, payload)
            loaded = json.loads(target.read_text(encoding="utf-8"))
            self.assertEqual(len(loaded["samples"]), 5)
            rebuilt = [
                InvocationMeasurement(**entry)
                for entry in loaded["samples"]
            ]
            self.assertAlmostEqual(
                aggregate_samples(rebuilt)["median_seconds"], 0.4
            )
            write_json_atomic(target, {"samples": []})
            self.assertEqual(json.loads(
                target.read_text(encoding="utf-8")
            )["samples"], [])
            self.assertEqual(list(Path(tmp).glob("*.tmp")), [])


class CorpusTests(unittest.TestCase):
    """Deterministic generated corpora and committed manifest."""

    def test_generated_file_counts_and_digest_stability(self) -> None:
        for size in (200, 1000):
            with self.subTest(size=size):
                first = build_corpus_files(size)
                second = build_corpus_files(size)
                self.assertEqual(first, second)
                self.assertEqual(
                    sum(1 for path in first if path.endswith(".gd")),
                    size + 1,
                )
                self.assertEqual(len(first), size + 3)
                self.assertEqual(
                    perf_eval.corpus_digest(first),
                    perf_eval.corpus_digest(second),
                )
                self.assertTrue(
                    all(
                        content.endswith("\n") and "\r" not in content
                        for content in first.values()
                    )
                )

    def test_committed_manifest_matches_generator(self) -> None:
        root = Path(__file__).resolve().parents[2]
        committed = load_corpus_manifest(root / perf_eval.CORPUS_MANIFEST_PATH)
        self.assertEqual(committed, build_corpus_manifest())
        self.assertEqual(committed["seed"], perf_eval.CORPUS_SEED)
        for size in perf_eval.CORPUS_SIZES:
            entry = committed["corpora"][str(size)]
            self.assertEqual(entry["size"], size)
            self.assertEqual(len(entry["digest"]), 64)

    def test_generate_and_verify_corpus_detects_tampering(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "gd_200"
            metadata = generate_corpus(root, 200)
            expected = build_corpus_manifest()["corpora"]["200"]
            self.assertEqual(metadata["digest"], expected["digest"])
            self.assertTrue(verify_corpus(root, expected))
            target = root / "scripts" / "corpus_0000.gd"
            target.write_bytes(target.read_bytes() + b"\n")
            self.assertFalse(verify_corpus(root, expected))

    def test_generated_scripts_follow_canonical_formatting_rules(self) -> None:
        files = build_corpus_files(200)
        for path, content in files.items():
            with self.subTest(path=path):
                lines = content.splitlines()
                for line in lines:
                    self.assertLessEqual(len(line), 100)
                    self.assertEqual(line, line.rstrip())
                if path.endswith(".gd"):
                    self.assertTrue(content.endswith("\n"))
                    indented = [
                        line for line in lines
                        if line.startswith(" ") or line.startswith("\t")
                    ]
                    self.assertTrue(
                        all(line.startswith("\t") for line in indented)
                    )

    def test_manifest_digest_reproducible_in_fresh_interpreter(self) -> None:
        script = (
            "import json; "
            "from gdtools_oracle.perf_eval import build_corpus_manifest; "
            "print(json.dumps(build_corpus_manifest(), sort_keys=True))"
        )
        completed = subprocess.run(
            [sys.executable, "-c", script],
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertEqual(
            json.loads(completed.stdout), build_corpus_manifest()
        )
        self.assertEqual(build_parser().prog, (
            "python -m gdtools_oracle.perf_eval"
        ))


if __name__ == "__main__":
    unittest.main()
