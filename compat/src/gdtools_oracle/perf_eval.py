"""Core CLI, measurement, aggregation, and corpora for the perf harness.

This stdlib-only module is the shared foundation for ``perf_eval`` workload
execution and reporting. Wall-clock timings use a monotonic clock; peak RSS
uses a recorded, platform-specific strategy with an explicit caveat.
"""

from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import os
import platform
import random
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import asdict, dataclass, is_dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

try:
    import resource
except ImportError:  # pragma: no cover - Windows has no resource module
    resource = None  # type: ignore[assignment]

SCHEMA_VERSION = "1.0"
DEFAULT_SAMPLES = 5
DEFAULT_WARMUP = 1
DEFAULT_WORKLOADS = (
    "parse",
    "lint",
    "format",
    "test",
    "coverage",
    "check",
)
VALID_MODES = ("cold", "warm", "both")
DEFAULT_MODE = "both"
DEFAULT_ORACLE_SRC = "gd-tools/src"
TIME_BINARY = "/usr/bin/time"

CORPUS_SEED = 20270101
CORPUS_GENERATOR_VERSION = 1
CORPUS_SIZES = (200, 1000)
CORPUS_SCRIPT_DIR = "scripts"
CORPUS_TEST_DIR = "test"
CORPUS_MANIFEST_PATH = "benchmarks/corpora/manifest.json"

RSS_TIME = "time_rss"
RSS_RUSAGE = "resource_rusage"
RSS_WINDOWS = "windows_ctypes"
RSS_UNAVAILABLE = "unavailable"

RSS_MEASUREMENTS: dict[str, str] = {
    RSS_TIME: "/usr/bin/time -f '%M' per-process maximum resident set size",
    RSS_RUSAGE: "resource.getrusage(RUSAGE_CHILDREN).ru_maxrss",
    RSS_WINDOWS: (
        "ctypes GetProcessTimes and GetProcessMemoryInfo "
        "PeakWorkingSetSize polling"
    ),
    RSS_UNAVAILABLE: "unavailable",
}

RSS_CAVEATS: dict[str, str] = {
    RSS_TIME: (
        "Wall-clock includes /usr/bin/time wrapper startup; peak RSS is "
        "reported in KiB by GNU time and converted to bytes."
    ),
    RSS_RUSAGE: (
        "ru_maxrss is a cumulative high-water mark across all children of "
        "this process, so it can overstate a single invocation; Linux "
        "reports KiB and is converted to bytes."
    ),
    RSS_WINDOWS: (
        "PeakWorkingSetSize is polled while the child runs, so very short "
        "peaks can be missed; ctypes falls back to null RSS when psapi is "
        "unavailable."
    ),
    RSS_UNAVAILABLE: (
        "Peak RSS is unavailable on this host; reported as null and "
        "excluded from RSS aggregates and ratios."
    ),
}


class PerfConfigError(ValueError):
    """Raised when harness flags or runtime paths are invalid."""


@dataclass(frozen=True)
class PerfConfig:
    """Validated configuration for one performance evaluation run."""

    binary: str | None
    build_release: bool
    compare_dev: bool
    dev_binary: str | None
    python: str
    oracle_src: str
    samples: int
    warmup: int
    workloads: tuple[str, ...]
    mode: str
    modes: tuple[str, ...]
    json: str | None
    markdown: str | None
    quiet: bool
    write_corpus_manifest: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable representation of the configuration.

        Returns:
            Dictionary with the same field names as this dataclass.
        """
        return asdict(self)


@dataclass(frozen=True)
class InvocationMeasurement:
    """Timing, RSS, and exit status for one measured invocation."""

    argv: tuple[str, ...]
    cwd: str
    exit_code: int
    elapsed_seconds: float
    peak_rss_bytes: int | None
    rss_measurement: str
    rss_caveat: str | None
    stdout: str = ""
    stderr: str = ""
    files: int = 1

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable representation of this sample.

        Returns:
            Dictionary with the same field names as this dataclass.
        """
        return asdict(self)


def default_python() -> str:
    """Return the platform-specific path to the pinned compatibility venv.

    Returns:
        Relative path to the Python interpreter inside ``compat/.venv``.
    """
    if os.name == "nt":
        return "compat/.venv/Scripts/python.exe"
    return "compat/.venv/bin/python"


def build_parser() -> argparse.ArgumentParser:
    """Build the ``perf_eval`` argument parser with documented defaults.

    Returns:
        Configured argparse parser exposing all harness flags.
    """
    parser = argparse.ArgumentParser(
        prog="python -m gdtools_oracle.perf_eval",
        description=(
            "Informational performance comparison between the Blood "
            "gdtools binary and the pinned Python gd-tools oracle."
        ),
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--binary",
        default=None,
        help="Path to a prebuilt Blood executable.",
    )
    parser.add_argument(
        "--build-release",
        action="store_true",
        help="Build the Blood --release binary (default when --binary absent).",
    )
    parser.add_argument(
        "--compare-dev",
        action="store_true",
        help="Also measure a dev Blood build alongside the release build.",
    )
    parser.add_argument(
        "--dev-binary",
        default=None,
        help=(
            "Prebuilt dev Blood executable, required with "
            "--binary --compare-dev."
        ),
    )
    parser.add_argument(
        "--python",
        default=default_python(),
        help="Path to the pinned Python interpreter.",
    )
    parser.add_argument(
        "--oracle-src",
        default=DEFAULT_ORACLE_SRC,
        help="Path to the read-only gd-tools Python source tree.",
    )
    parser.add_argument(
        "--samples",
        type=int,
        default=DEFAULT_SAMPLES,
        help="Number of measured samples per workload and mode (>= 1).",
    )
    parser.add_argument(
        "--warmup",
        type=int,
        default=DEFAULT_WARMUP,
        help="Number of unmeasured warmup invocations (>= 0).",
    )
    parser.add_argument(
        "--workloads",
        default=",".join(DEFAULT_WORKLOADS),
        help="Comma-separated workload families to measure.",
    )
    parser.add_argument(
        "--modes",
        choices=VALID_MODES,
        default=DEFAULT_MODE,
        help="Cold, warm, or both measurement modes.",
    )
    parser.add_argument(
        "--json",
        default=None,
        help="Write the structured JSON result to this path.",
    )
    parser.add_argument(
        "--markdown",
        default=None,
        help="Write the Markdown comparison table to this path.",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Suppress progress output on stdout.",
    )
    parser.add_argument(
        "--write-corpus-manifest",
        default=None,
        help=(
            "Write the deterministic corpus seed and digest manifest to "
            "this path and exit."
        ),
    )
    return parser


def _parse_workloads(raw: str) -> tuple[str, ...]:
    """Split and validate a comma-separated workload list."""
    requested = [part.strip() for part in raw.split(",")]
    if not requested or any(not part for part in requested):
        raise PerfConfigError(
            "--workloads must be a non-empty comma-separated list"
        )
    unknown = sorted(set(requested) - set(DEFAULT_WORKLOADS))
    if unknown:
        raise PerfConfigError(
            "unknown workload(s): %s; valid families are %s"
            % (", ".join(unknown), ", ".join(DEFAULT_WORKLOADS))
        )
    return tuple(dict.fromkeys(requested))


def parse_args(argv: Sequence[str] | None = None) -> PerfConfig:
    """Parse and validate harness flags without invoking external tools.

    Args:
        argv: Optional argument vector; ``None`` reads ``sys.argv[1:]``.

    Returns:
        Validated ``PerfConfig`` instance.

    Raises:
        PerfConfigError: If flags conflict or values are out of range.
    """
    args = build_parser().parse_args(argv)
    if args.binary and args.build_release:
        raise PerfConfigError(
            "--binary and --build-release are mutually exclusive"
        )
    if args.compare_dev and args.binary and not args.dev_binary:
        raise PerfConfigError(
            "--compare-dev with --binary requires --dev-binary"
        )
    if args.dev_binary and not args.compare_dev:
        raise PerfConfigError("--dev-binary requires --compare-dev")
    if args.samples < 1:
        raise PerfConfigError("--samples must be >= 1")
    if args.warmup < 0:
        raise PerfConfigError("--warmup must be >= 0")
    workloads = _parse_workloads(args.workloads)
    modes = ("cold", "warm") if args.modes == "both" else (args.modes,)
    return PerfConfig(
        binary=args.binary,
        build_release=args.build_release,
        compare_dev=args.compare_dev,
        dev_binary=args.dev_binary,
        python=args.python,
        oracle_src=args.oracle_src,
        samples=args.samples,
        warmup=args.warmup,
        workloads=workloads,
        mode=args.modes,
        modes=modes,
        json=args.json,
        markdown=args.markdown,
        quiet=args.quiet,
        write_corpus_manifest=args.write_corpus_manifest,
    )


def _require_executable(
    value: str,
    label: str,
    hint: str | None = None,
) -> str:
    """Resolve an executable path or fail with an actionable message."""
    candidate = Path(value)
    if candidate.is_file():
        if os.access(candidate, os.X_OK) or os.name == "nt":
            return str(candidate)
        raise PerfConfigError("%s is not executable: %s" % (label, value))
    resolved = shutil.which(value)
    if resolved:
        return resolved
    message = "%s not found or not executable: %s" % (label, value)
    if hint:
        message += "; " + hint
    raise PerfConfigError(message)


def validate_runtime_paths(config: PerfConfig) -> None:
    """Verify that configured binaries and oracle paths are usable.

    Args:
        config: Parsed harness configuration.

    Raises:
        PerfConfigError: If a required path is missing or non-executable.
    """
    bootstrap_hint = "run 'bash compat/bootstrap.sh' to create compat/.venv"
    if config.binary:
        _require_executable(config.binary, "Blood --binary")
    elif not shutil.which("blood"):
        raise PerfConfigError(
            "blood executable not found on PATH; install Blood 0.0.19 "
            "or pass --binary <path>"
        )
    if config.compare_dev:
        if config.dev_binary:
            _require_executable(config.dev_binary, "Blood --dev-binary")
        elif not shutil.which("blood"):
            raise PerfConfigError(
                "blood executable not found on PATH for --compare-dev"
            )
    _require_executable(config.python, "Python --python", bootstrap_hint)
    oracle = Path(config.oracle_src)
    if not oracle.is_dir():
        raise PerfConfigError(
            "--oracle-src directory not found: %s; %s"
            % (config.oracle_src, bootstrap_hint)
        )


def select_rss_strategy(
    system: str | None = None,
    *,
    time_binary: str | None = None,
) -> str:
    """Choose a peak-RSS sampling strategy for the target platform.

    Args:
        system: Optional ``sys.platform`` override for testing.
        time_binary: Optional override for the GNU ``time`` executable.

    Returns:
        One of the ``RSS_*`` strategy constants.
    """
    platform_name = (system or sys.platform).lower()
    if platform_name.startswith("win"):
        return RSS_WINDOWS
    candidate = time_binary or TIME_BINARY
    if platform_name.startswith("linux"):
        if Path(candidate).is_file() and os.access(candidate, os.X_OK):
            return RSS_TIME
    if resource is not None:
        return RSS_RUSAGE
    return RSS_UNAVAILABLE


def environment_metadata(
    *,
    strategy: str | None = None,
) -> dict[str, Any]:
    """Collect portable environment metadata for a report header.

    Args:
        strategy: Optional RSS strategy override.

    Returns:
        Dictionary describing OS, CPU, Python, and RSS sampling.
    """
    chosen = strategy or select_rss_strategy()
    return {
        "os": platform.system(),
        "os_release": platform.release(),
        "platform": sys.platform,
        "architecture": platform.machine(),
        "cpu_count": os.cpu_count(),
        "python_version": "%d.%d.%d" % sys.version_info[:3],
        "rss_strategy": chosen,
        "rss_measurement": RSS_MEASUREMENTS[chosen],
        "rss_caveat": RSS_CAVEATS[chosen],
    }


def _strip_time_stderr(stderr: str) -> str:
    """Remove GNU time's own non-zero exit note from captured stderr.

    GNU ``time`` appends its note after the child's stderr, so matching note
    lines are filtered from anywhere in the captured output.

    Args:
        stderr: Combined child stderr and GNU time wrapper stderr.

    Returns:
        Child stderr with GNU time note lines removed.
    """
    lines = stderr.splitlines(keepends=True)
    filtered = [
        line
        for line in lines
        if not (
            line.startswith("Command exited with non-zero status ")
            or line.startswith("Command terminated by signal ")
        )
    ]
    return "".join(filtered) if len(filtered) != len(lines) else stderr


def _run_with_time_wrapper(
    argv: Sequence[str],
    *,
    cwd: str | None,
    env: Mapping[str, str] | None,
    timeout: float | None,
    time_binary: str,
) -> tuple[float, int | None, int, str, str]:
    """Run a command via GNU time and return seconds, RSS bytes, exit, I/O."""
    with tempfile.NamedTemporaryFile(
        mode="w+",
        suffix=".rss",
        delete=False,
        encoding="utf-8",
    ) as handle:
        rss_path = Path(handle.name)
    try:
        wrapped = [
            time_binary,
            "-f",
            "%M",
            "-o",
            str(rss_path),
            "--",
            *argv,
        ]
        started = time.perf_counter_ns()
        completed = subprocess.run(
            wrapped,
            cwd=cwd,
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        elapsed_ns = time.perf_counter_ns() - started
        rss_bytes: int | None = None
        try:
            lines = rss_path.read_text(encoding="utf-8").strip().splitlines()
            if lines:
                rss_bytes = int(lines[-1].strip()) * 1024
        except (OSError, ValueError):
            rss_bytes = None
        return (
            elapsed_ns / 1_000_000_000.0,
            rss_bytes,
            completed.returncode,
            completed.stdout,
            _strip_time_stderr(completed.stderr),
        )
    finally:
        rss_path.unlink(missing_ok=True)


def _run_with_rusage(
    argv: Sequence[str],
    *,
    cwd: str | None,
    env: Mapping[str, str] | None,
    timeout: float | None,
) -> tuple[float, int | None, int, str, str]:
    """Run a command and read ``resource.getrusage`` child high-water RSS."""
    started = time.perf_counter_ns()
    completed = subprocess.run(
        list(argv),
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )
    elapsed_ns = time.perf_counter_ns() - started
    rss_bytes: int | None = None
    if resource is not None:
        max_rss = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
        if max_rss > 0:
            multiplier = 1024 if sys.platform.startswith("linux") else 1
            rss_bytes = max_rss * multiplier
    return (
        elapsed_ns / 1_000_000_000.0,
        rss_bytes,
        completed.returncode,
        completed.stdout,
        completed.stderr,
    )


class _ProcessMemoryCounters(ctypes.Structure):
    """Win32 PROCESS_MEMORY_COUNTERS layout for GetProcessMemoryInfo."""

    _fields_ = [
        ("cb", ctypes.c_ulong),
        ("PageFaultCount", ctypes.c_ulong),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
    ]


class _FileTime(ctypes.Structure):
    """Win32 FILETIME layout for GetProcessTimes."""

    _fields_ = [("dwLowDateTime", ctypes.c_ulong), ("dwHighDateTime",
                                                   ctypes.c_ulong)]


def _windows_peak_working_set(handle: int) -> int:
    """Read the current process peak working set via psapi.dll."""
    counters = _ProcessMemoryCounters()
    counters.cb = ctypes.sizeof(counters)
    ok = ctypes.windll.psapi.GetProcessMemoryInfo(
        ctypes.c_void_p(handle),
        ctypes.byref(counters),
        counters.cb,
    )
    return int(counters.PeakWorkingSetSize) if ok else 0


def _windows_times_available(handle: int) -> bool:
    """Check whether GetProcessTimes succeeds for the given process handle."""
    created, exited, kernel, user = (
        _FileTime(),
        _FileTime(),
        _FileTime(),
        _FileTime(),
    )
    return bool(
        ctypes.windll.kernel32.GetProcessTimes(
            ctypes.c_void_p(handle),
            ctypes.byref(created),
            ctypes.byref(exited),
            ctypes.byref(kernel),
            ctypes.byref(user),
        )
    )


def _run_with_windows_ctypes(
    argv: Sequence[str],
    *,
    cwd: str | None,
    env: Mapping[str, str] | None,
    timeout: float | None,
) -> tuple[float, int | None, int, str, str, str]:
    """Run a command on Windows with ctypes peak working-set sampling.

    The poll loop enforces ``timeout`` with a monotonic deadline so a hung
    child cannot block indefinitely; on expiry it kills and reaps the child
    and raises ``subprocess.TimeoutExpired``.

    Args:
        argv: Command and arguments to execute.
        cwd: Optional working directory for the child process.
        env: Optional environment mapping for the child process.
        timeout: Optional deadline in seconds for the whole invocation.

    Returns:
        Tuple of elapsed seconds, peak RSS bytes, exit code, stdout, stderr,
        and the effective RSS strategy.

    Raises:
        subprocess.TimeoutExpired: If the child does not exit before timeout.
    """
    process = subprocess.Popen(
        list(argv),
        cwd=cwd,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    started = time.perf_counter_ns()
    deadline = (
        time.perf_counter() + timeout if timeout is not None else None
    )
    peak_bytes = 0
    handle = 0
    strategy = RSS_UNAVAILABLE
    timed_out = False
    try:
        try:
            # PROCESS_QUERY_INFORMATION | PROCESS_VM_READ
            handle = int(
                ctypes.windll.kernel32.OpenProcess(0x1000 | 0x0400, False,
                                                   process.pid)
            )
        except (AttributeError, OSError):
            handle = 0
        while process.poll() is None:
            if handle:
                try:
                    peak_bytes = max(
                        peak_bytes, _windows_peak_working_set(handle)
                    )
                except (AttributeError, OSError):
                    handle = 0
            if deadline is not None and time.perf_counter() >= deadline:
                timed_out = True
                break
            time.sleep(0.001)
        if timed_out:
            try:
                process.kill()
            except OSError:
                pass
            stdout, stderr = process.communicate()
        else:
            stdout, stderr = process.communicate(timeout=timeout)
        elapsed_ns = time.perf_counter_ns() - started
        if handle:
            try:
                if _windows_times_available(handle):
                    strategy = RSS_WINDOWS if peak_bytes > 0 else (
                        RSS_UNAVAILABLE
                    )
            except (AttributeError, OSError):
                strategy = RSS_UNAVAILABLE
            ctypes.windll.kernel32.CloseHandle(handle)
    except BaseException:
        process.kill()
        process.communicate()
        raise
    if timed_out:
        raise subprocess.TimeoutExpired(
            cmd=list(argv),
            timeout=timeout,
            output=stdout or "",
            stderr=stderr or "",
        )
    rss_bytes = peak_bytes if strategy == RSS_WINDOWS else None
    return (
        elapsed_ns / 1_000_000_000.0,
        rss_bytes,
        process.returncode,
        stdout or "",
        stderr or "",
        strategy,
    )


def measure_invocation(
    argv: Sequence[str],
    *,
    cwd: str | Path | None = None,
    env: Mapping[str, str] | None = None,
    timeout: float | None = None,
    rss_strategy: str | None = None,
    time_binary: str = TIME_BINARY,
    files: int = 1,
) -> InvocationMeasurement:
    """Measure one invocation with a monotonic clock and peak RSS strategy.

    Args:
        argv: Command and arguments to execute.
        cwd: Optional working directory for the child process.
        env: Optional environment mapping for the child process.
        timeout: Optional timeout in seconds.
        rss_strategy: Override for ``select_rss_strategy()``.
        time_binary: Path to GNU ``time`` for the ``time_rss`` strategy.
        files: Number of input files attributed to this invocation.

    Returns:
        InvocationMeasurement with elapsed seconds, RSS, and exit code.

    Raises:
        ValueError: If ``argv`` is empty or ``rss_strategy`` is unknown.
    """
    if not argv:
        raise ValueError("argv must be non-empty")
    strategy = rss_strategy or select_rss_strategy(time_binary=time_binary)
    if strategy not in RSS_MEASUREMENTS:
        raise ValueError("unknown RSS strategy: %s" % strategy)
    cwd_str = str(cwd) if cwd is not None else str(Path.cwd())
    env_dict = dict(env) if env is not None else None
    argv_tuple = tuple(str(part) for part in argv)
    caveat = RSS_CAVEATS[strategy]
    if strategy == RSS_TIME:
        elapsed, rss, code, out, err = _run_with_time_wrapper(
            argv_tuple,
            cwd=cwd_str,
            env=env_dict,
            timeout=timeout,
            time_binary=time_binary,
        )
    elif strategy == RSS_WINDOWS:
        elapsed, rss, code, out, err, actual = _run_with_windows_ctypes(
            argv_tuple,
            cwd=cwd_str,
            env=env_dict,
            timeout=timeout,
        )
        strategy = actual
        caveat = RSS_CAVEATS[actual]
    elif strategy == RSS_RUSAGE and resource is not None:
        elapsed, rss, code, out, err = _run_with_rusage(
            argv_tuple,
            cwd=cwd_str,
            env=env_dict,
            timeout=timeout,
        )
    else:
        strategy = RSS_UNAVAILABLE
        caveat = RSS_CAVEATS[strategy]
        started = time.perf_counter_ns()
        completed = subprocess.run(
            list(argv_tuple),
            cwd=cwd_str,
            env=env_dict,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        elapsed = (time.perf_counter_ns() - started) / 1_000_000_000.0
        rss, code, out, err = None, completed.returncode, (
            completed.stdout
        ), completed.stderr
    return InvocationMeasurement(
        argv=argv_tuple,
        cwd=cwd_str,
        exit_code=code,
        elapsed_seconds=elapsed,
        peak_rss_bytes=rss,
        rss_measurement=RSS_MEASUREMENTS[strategy],
        rss_caveat=caveat,
        stdout=out,
        stderr=err,
        files=files,
    )


def percentile(values: Sequence[float], fraction: float) -> float:
    """Compute a linearly interpolated percentile of numeric values.

    Args:
        values: Non-empty sequence of numbers.
        fraction: Percentile in ``[0.0, 1.0]``.

    Returns:
        Interpolated percentile value.

    Raises:
        ValueError: If ``values`` is empty or ``fraction`` is out of range.
    """
    if not values:
        raise ValueError("values must be non-empty")
    if not 0.0 <= fraction <= 1.0:
        raise ValueError("fraction must be in [0.0, 1.0]")
    ordered = sorted(values)
    if len(ordered) == 1:
        return float(ordered[0])
    index = (len(ordered) - 1) * fraction
    lower = int(index)
    upper = min(lower + 1, len(ordered) - 1)
    weight = index - lower
    return float(
        ordered[lower] + (ordered[upper] - ordered[lower]) * weight
    )


def aggregate_samples(
    samples: Sequence[InvocationMeasurement],
    *,
    files: int | None = None,
) -> dict[str, Any]:
    """Aggregate wall-clock, peak RSS, and throughput for a sample group.

    Args:
        samples: Non-empty sequence of invocation measurements.
        files: Optional file count override; defaults to the first sample.

    Returns:
        Dictionary containing median/p95/min/max seconds, RSS median/max,
        throughput in files/second, and RSS measurement metadata.

    Raises:
        ValueError: If ``samples`` is empty.
    """
    if not samples:
        raise ValueError("samples must be non-empty")
    elapsed = [float(sample.elapsed_seconds) for sample in samples]
    rss_values = [
        int(sample.peak_rss_bytes)
        for sample in samples
        if sample.peak_rss_bytes is not None
    ]
    median_seconds = percentile(elapsed, 0.5)
    p95_seconds = percentile(elapsed, 0.95)
    file_count = files if files is not None else samples[0].files
    throughput = file_count / median_seconds if median_seconds > 0 else 0.0
    return {
        "sample_count": len(samples),
        "files": file_count,
        "median_seconds": median_seconds,
        "p95_seconds": p95_seconds,
        "min_seconds": min(elapsed),
        "max_seconds": max(elapsed),
        "peak_rss_median_bytes": (
            percentile(rss_values, 0.5) if rss_values else None
        ),
        "peak_rss_max_bytes": max(rss_values) if rss_values else None,
        "throughput_files_per_second": throughput,
        "rss_measurement": samples[0].rss_measurement,
        "rss_caveat": samples[0].rss_caveat,
    }


def _safe_ratio(
    numerator: float | None,
    denominator: float | None,
) -> float | None:
    """Return numerator / denominator or None when undefined."""
    if numerator is None or denominator is None or denominator <= 0:
        return None
    return float(numerator) / float(denominator)


def compute_ratios(
    blood: dict[str, Any],
    python: dict[str, Any],
) -> dict[str, float | None]:
    """Compute Blood/Python ratios for aggregate metrics.

    A ratio below 1.0 means Blood used less time or memory; for throughput
    a ratio above 1.0 means Blood processed more files per second.

    Args:
        blood: Aggregate dictionary for Blood.
        python: Aggregate dictionary for the Python oracle.

    Returns:
        Dictionary of Blood/Python ratios, or ``None`` when undefined.
    """
    keys = (
        "median_seconds",
        "p95_seconds",
        "min_seconds",
        "max_seconds",
        "peak_rss_median_bytes",
        "peak_rss_max_bytes",
        "throughput_files_per_second",
    )
    return {
        key: _safe_ratio(blood.get(key), python.get(key)) for key in keys
    }


def detect_exit_code_mismatches(
    blood_samples: Sequence[InvocationMeasurement],
    python_samples: Sequence[InvocationMeasurement],
) -> list[dict[str, Any]]:
    """Find mismatched exit codes between paired Blood and Python samples.

    Non-zero exit codes are valid when both implementations agree.

    Args:
        blood_samples: Blood measurements in sample order.
        python_samples: Python oracle measurements in sample order.

    Returns:
        List of mismatch records; empty when all exit codes agree.
    """
    mismatches: list[dict[str, Any]] = []
    if len(blood_samples) != len(python_samples):
        mismatches.append(
            {
                "index": None,
                "kind": "sample_count_mismatch",
                "blood_exit_code": None,
                "python_exit_code": None,
                "blood_samples": len(blood_samples),
                "python_samples": len(python_samples),
            }
        )
    for index, (blood, python) in enumerate(
        zip(blood_samples, python_samples)
    ):
        if blood.exit_code != python.exit_code:
            mismatches.append(
                {
                    "index": index,
                    "kind": "exit_code_mismatch",
                    "blood_exit_code": blood.exit_code,
                    "python_exit_code": python.exit_code,
                }
            )
    return mismatches


def assert_exit_code_agreement(
    blood_samples: Sequence[InvocationMeasurement],
    python_samples: Sequence[InvocationMeasurement],
) -> None:
    """Fail fast when Blood and Python exit codes diverge.

    Args:
        blood_samples: Blood measurements in sample order.
        python_samples: Python oracle measurements in sample order.

    Raises:
        PerfConfigError: If any sample pair disagrees on exit code.
    """
    mismatches = detect_exit_code_mismatches(blood_samples, python_samples)
    if mismatches:
        raise PerfConfigError(
            "exit-code disagreement between Blood and Python: %s"
            % json.dumps(mismatches, sort_keys=True)
        )


def build_corpus_files(
    size: int,
    *,
    seed: int = CORPUS_SEED,
) -> dict[str, str]:
    """Generate deterministic, canonical-formatted GDScript project files.

    The generator uses a fixed integer seed and canonical formatting so
    generated scripts pass the pinned formatter and linter on every host
    and line ending is always LF.

    Args:
        size: Number of generated ``.gd`` scripts (> 0).
        seed: Deterministic generator seed.

    Returns:
        Mapping from project-relative path to UTF-8 file content.

    Raises:
        ValueError: If ``size`` is not positive.
    """
    if size < 1:
        raise ValueError("corpus size must be >= 1")
    rng = random.Random(seed ^ (size << 16))
    files: dict[str, str] = {
        "project.godot": (
            '[application]\n'
            'config/name="Perf Eval Generated Corpus"\n'
            'config/features=PackedStringArray("4.8")\n'
            'run/main_scene=""\n'
            'config/icon=""\n'
            '\n'
            '[display]\n'
            'window/size/viewport_width=320\n'
            'window/size/viewport_height=180\n'
            '\n'
            '[rendering]\n'
            'renderer/rendering_method="gl_compatibility"\n'
        ),
        "gd-tools.toml": '[test]\ntest_dirs = ["%s"]\n' % CORPUS_TEST_DIR,
        "%s/corpus_smoke_suite.gd" % CORPUS_TEST_DIR: (
            "class_name CorpusSmokeSuite\n"
            "extends GdToolsTest\n"
            "\n"
            "\n"
            "func test_corpus_pass() -> void:\n"
            "\tassert_true(true)\n"
        ),
    }
    functions = ("accumulate", "combine", "transform", "resolve")
    for index in range(size):
        name = "CorpusScript%04d" % index
        constant = rng.randrange(1, 1000)
        initial = rng.randrange(0, 100)
        threshold = rng.randrange(1, 50)
        steps = rng.randrange(2, 8)
        func_name = functions[rng.randrange(len(functions))]
        lines = [
            "class_name %s" % name,
            "extends RefCounted",
            "",
            "const INDEX := %d" % constant,
            'const LABEL := "corpus-%04d"' % index,
            "",
            "var value: int = %d" % initial,
            "",
            "",
            "func _init(initial: int = 0) -> void:",
            "\tvalue = initial",
            "",
            "",
            "func %s(delta: int) -> int:" % func_name,
            "\tvar total: int = value + delta + INDEX",
            "\tif total < %d:" % threshold,
            "\t\treturn %d" % threshold,
            "\treturn total",
            "",
            "",
            "func scale(factor: int) -> int:",
            "\tvar result: int = value * factor",
            "\tfor step in range(1, %d):" % steps,
            "\t\tresult += step",
            "\treturn result",
            "",
            "",
            "func describe() -> String:",
            '\treturn "%s:%%d" % [LABEL, value]',
            "",
        ]
        files["%s/corpus_%04d.gd" % (CORPUS_SCRIPT_DIR, index)] = (
            "\n".join(lines)
        )
    return files


def corpus_digest(files: Mapping[str, str]) -> str:
    """Compute a stable SHA-256 digest over canonical path/content pairs.

    Args:
        files: Mapping from relative path to UTF-8 content.

    Returns:
        Hexadecimal SHA-256 digest string.
    """
    hasher = hashlib.sha256()
    for relative in sorted(files):
        content = files[relative].encode("utf-8")
        hasher.update(relative.encode("utf-8"))
        hasher.update(b"\0")
        hasher.update(hashlib.sha256(content).hexdigest().encode("ascii"))
        hasher.update(b"\n")
    return hasher.hexdigest()


def corpus_metadata(
    size: int,
    files: Mapping[str, str],
    *,
    seed: int = CORPUS_SEED,
    root: str | None = None,
) -> dict[str, Any]:
    """Build metadata for one generated corpus.

    Args:
        size: Requested number of generated scripts.
        files: Mapping produced by ``build_corpus_files``.
        seed: Deterministic generator seed.
        root: Optional relative root path for the corpus.

    Returns:
        Metadata dictionary including the manifest digest.
    """
    gd_files = sum(1 for path in files if path.endswith(".gd"))
    return {
        "seed": seed,
        "generator_version": CORPUS_GENERATOR_VERSION,
        "size": size,
        "gd_file_count": gd_files,
        "file_count": len(files),
        "digest": corpus_digest(files),
        "root": root or "benchmarks/corpora/gd_%d" % size,
    }


def generate_corpus(
    root: Path,
    size: int,
    *,
    seed: int = CORPUS_SEED,
) -> dict[str, Any]:
    """Write a deterministic corpus into ``root`` and return its metadata.

    Args:
        root: Destination directory; created if needed.
        size: Number of generated ``.gd`` scripts.
        seed: Deterministic generator seed.

    Returns:
        Metadata dictionary including the manifest digest.
    """
    files = build_corpus_files(size, seed=seed)
    root = Path(root)
    for relative, content in files.items():
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content.encode("utf-8"))
    return corpus_metadata(size, files, seed=seed, root=str(root))


def build_corpus_manifest(
    *,
    seed: int = CORPUS_SEED,
    sizes: Sequence[int] = CORPUS_SIZES,
) -> dict[str, Any]:
    """Build the committed seed and digest manifest for scale corpora.

    Args:
        seed: Deterministic generator seed.
        sizes: Corpus sizes to include.

    Returns:
        Schema-versioned manifest dictionary.
    """
    corpora: dict[str, Any] = {}
    for size in sizes:
        files = build_corpus_files(size, seed=seed)
        corpora[str(size)] = corpus_metadata(size, files, seed=seed)
    return {
        "schema_version": SCHEMA_VERSION,
        "generator": "gdtools_oracle.perf_eval",
        "generator_version": CORPUS_GENERATOR_VERSION,
        "seed": seed,
        "corpora": corpora,
    }


def write_corpus_manifest(path: Path) -> dict[str, Any]:
    """Generate and atomically write the corpus manifest.

    Args:
        path: Destination JSON path, typically
            ``benchmarks/corpora/manifest.json``.

    Returns:
        The manifest written to disk.
    """
    manifest = build_corpus_manifest()
    write_json_atomic(Path(path), manifest)
    return manifest


def load_corpus_manifest(path: Path) -> dict[str, Any]:
    """Load a committed corpus manifest.

    Args:
        path: Path to ``manifest.json``.

    Returns:
        Parsed manifest dictionary.
    """
    return json.loads(Path(path).read_text(encoding="utf-8"))


def verify_corpus(
    root: Path,
    expected: Mapping[str, Any],
    *,
    seed: int = CORPUS_SEED,
) -> bool:
    """Verify a corpus directory against expected metadata.

    Args:
        root: Corpus directory to verify.
        expected: Metadata containing ``size``, ``seed``, and ``digest``.
        seed: Generator seed to use when expected metadata has none.

    Returns:
        True when the file count and digest match.
    """
    files = build_corpus_files(
        int(expected["size"]),
        seed=int(expected.get("seed", seed)),
    )
    root = Path(root)
    if sum(1 for path in root.rglob("*") if path.is_file()) != len(files):
        return False
    for relative, content in files.items():
        target = root / relative
        if not target.is_file():
            return False
        if target.read_bytes() != content.encode("utf-8"):
            return False
    return corpus_digest(files) == expected["digest"]


def _json_default(value: Any) -> Any:
    """Serialize dataclass instances encountered in JSON payloads."""
    if is_dataclass(value) and not isinstance(value, type):
        return asdict(value)
    raise TypeError("object is not JSON serializable: %r" % (value,))


def write_json_atomic(path: Path, payload: Any) -> None:
    """Atomically write sorted, UTF-8 JSON with a trailing newline.

    Args:
        path: Destination path; parent directories are created as needed.
        payload: JSON-serializable object (dataclasses are supported).
    """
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
            json.dump(
                payload,
                handle,
                indent=2,
                sort_keys=True,
                default=_json_default,
            )
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, destination)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


def main(argv: Sequence[str] | None = None) -> int:
    """Run the perf_eval CLI: write a manifest or execute the workload sweep.

    Args:
        argv: Optional argument vector; ``None`` reads ``sys.argv[1:]``.

    Returns:
        Process exit code (0 on success, 2 on configuration error).
    """
    parser = build_parser()
    try:
        config = parse_args(argv)
    except PerfConfigError as exc:
        parser.print_usage(sys.stderr)
        print("error: %s" % exc, file=sys.stderr)
        return 2
    if config.write_corpus_manifest:
        manifest = write_corpus_manifest(Path(config.write_corpus_manifest))
        if not config.quiet:
            for size, entry in manifest["corpora"].items():
                print(
                    "corpus %s: seed=%s digest=%s"
                    % (size, entry["seed"], entry["digest"][:16])
                )
        return 0
    from gdtools_oracle import perf_report, perf_workloads

    try:
        result = perf_workloads.run_workloads(config)
        timestamp = perf_report.utc_timestamp()
        if config.json:
            perf_report.write_json_report(
                Path(config.json), result, timestamp=timestamp
            )
        if config.markdown:
            perf_report.write_markdown_report(
                Path(config.markdown), result, timestamp=timestamp
            )
    except (PerfConfigError, perf_report.PerfReportError) as exc:
        parser.print_usage(sys.stderr)
        print("error: %s" % exc, file=sys.stderr)
        return 2
    if not config.quiet:
        print(
            "perf_eval: completed %d case(s) (rss: %s)"
            % (len(result["cases"]), select_rss_strategy())
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
