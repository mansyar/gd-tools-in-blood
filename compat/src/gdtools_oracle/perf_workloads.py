"""Binary provisioning, pinned oracle drivers, and cold/warm workloads.

This stdlib-only module executes identical workload argv, cwd, and environment
against the Blood release binary (and dev-only ``gdscriptprobe``) and the pinned
Python ``gd-tools`` oracle. Each sampled invocation is checked for exit-code
agreement so the harness never reports timings for a silently failing command.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Callable, Sequence

from gdtools_oracle import perf_eval
from gdtools_oracle.perf_eval import PerfConfig, PerfConfigError

ROOT = Path(__file__).resolve().parents[3]
WORKLOADS_PATH = ROOT / "benchmarks" / "workloads.json"
EXE_SUFFIX = ".exe" if os.name == "nt" else ""

CLI_DRIVER = "from gd_tools.cli import cli; cli()"

PARSE_DRIVER = """\
import json
import sys
from pathlib import Path
from gdtoolkit.parser import parser

args = sys.argv[1:]
if not args or args[0] != '--batch':
    sys.stderr.write('usage: <parse-driver> --batch <path>...\\n')
    sys.exit(2)
inputs = []
failed = False
for path in args[1:]:
    try:
        source = Path(path).read_text(encoding='utf-8')
        parser.parse(source)
        status = 'ok'
    except Exception:
        status = 'error'
        failed = True
    inputs.append({'path': path, 'status': status})
print(json.dumps({'schema_version': 1, 'inputs': inputs}))
sys.exit(1 if failed else 0)
"""


def sha256_file(path: str | Path) -> str:
    """Return the hexadecimal SHA-256 digest of a file's bytes.

    Args:
        path: Path to the file to hash.

    Returns:
        Hexadecimal SHA-256 digest string.
    """
    hasher = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def blood_version(blood_exe: str = "blood") -> str | None:
    """Return the installed ``blood --version`` line, or None if unavailable.

    Args:
        blood_exe: Blood executable name or path.

    Returns:
        Stripped version output, or ``None`` when Blood cannot be queried.
    """
    try:
        completed = subprocess.run(
            [blood_exe, "--version"],
            capture_output=True,
            text=True,
            check=False,
            timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if completed.returncode != 0:
        return None
    return completed.stdout.strip() or None


def _blood_workspace(workspace: str | Path | None = None) -> Path:
    """Resolve the Blood workspace directory containing ``workspace.blood``."""
    if workspace is not None:
        return Path(workspace)
    return ROOT / "blood"


def build_blood_binary(
    output: str | Path,
    *,
    release: bool = True,
    workspace: str | Path | None = None,
    blood_exe: str = "blood",
    timeout: float = 600.0,
) -> Path:
    """Build a Blood CLI binary with ``blood build gdtools.main``.

    Args:
        output: Destination executable path.
        release: Pass ``--release`` when True, otherwise build a dev binary.
        workspace: Blood workspace directory; defaults to ``<root>/blood``.
        blood_exe: Blood executable name or path.
        timeout: Subprocess timeout in seconds.

    Returns:
        Path to the produced executable.

    Raises:
        PerfConfigError: If the build fails or produces no executable.
    """
    cmd = [blood_exe, "build", "gdtools.main"]
    if release:
        cmd.append("--release")
    cmd.extend(["-o", str(output)])
    try:
        completed = subprocess.run(
            cmd,
            cwd=str(_blood_workspace(workspace)),
            capture_output=True,
            text=True,
            check=False,
            timeout=timeout,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise PerfConfigError("blood build failed: %s" % exc) from exc
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout).strip()
        raise PerfConfigError(
            "blood build gdtools.main failed (exit %d): %s"
            % (completed.returncode, detail or "no diagnostic output")
        )
    target = Path(output)
    if not target.is_file():
        raise PerfConfigError(
            "blood build did not produce an executable at %s" % output
        )
    return target


def build_probe_binary(
    output: str | Path,
    *,
    release: bool = True,
    workspace: str | Path | None = None,
    blood_exe: str = "blood",
    timeout: float = 600.0,
) -> Path:
    """Build the dev-only ``gdscriptprobe`` parser observation binary.

    Args:
        output: Destination executable path.
        release: Pass ``--release`` when True.
        workspace: Blood workspace directory; defaults to ``<root>/blood``.
        blood_exe: Blood executable name or path.
        timeout: Subprocess timeout in seconds.

    Returns:
        Path to the produced probe executable.

    Raises:
        PerfConfigError: If the build fails or produces no executable.
    """
    cmd = [blood_exe, "build", "gdscriptprobe.main"]
    if release:
        cmd.append("--release")
    cmd.extend(["-o", str(output)])
    try:
        completed = subprocess.run(
            cmd,
            cwd=str(_blood_workspace(workspace)),
            capture_output=True,
            text=True,
            check=False,
            timeout=timeout,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise PerfConfigError("blood probe build failed: %s" % exc) from exc
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout).strip()
        raise PerfConfigError(
            "blood build gdscriptprobe.main failed (exit %d): %s"
            % (completed.returncode, detail or "no diagnostic output")
        )
    target = Path(output)
    if not target.is_file():
        raise PerfConfigError(
            "blood probe build did not produce an executable at %s" % output
        )
    return target


def _binary_metadata(
    path: str | Path,
    build_mode: str,
    build_flags: Sequence[str],
    *,
    provisioned: bool,
) -> dict[str, Any]:
    """Build the recorded metadata entry for one Blood executable."""
    return {
        "path": str(path),
        "sha256": sha256_file(path),
        "build_mode": build_mode,
        "build_flags": list(build_flags),
        "provisioned": provisioned,
    }


def provision_binaries(
    config: PerfConfig,
    temp_root: str | Path,
    *,
    need_probe: bool = True,
    blood_exe: str = "blood",
    workspace: str | Path | None = None,
) -> dict[str, Any]:
    """Provision and fingerprint release, optional dev, and parser binaries.

    Args:
        config: Validated harness configuration.
        temp_root: Temporary directory owned by the caller for built binaries.
        need_probe: Build ``gdscriptprobe`` when the parse workload is present.
        blood_exe: Blood executable name or path.
        workspace: Blood workspace directory; defaults to ``<root>/blood``.

    Returns:
        Metadata dictionary with ``release``, ``dev``, ``probe``, and
        ``dev_probe`` entries and the recorded ``blood_version`` string.
        ``dev_probe`` is populated when ``parse`` and ``--compare-dev`` are
        both active, so the dev parse column uses ``gdscriptprobe --batch``
        argv rather than the ``gdtools.main`` CLI.

    Raises:
        PerfConfigError: If provisioning fails.
    """
    temp_dir = Path(temp_root)
    if config.binary:
        release_path = os.path.abspath(config.binary)
        release = _binary_metadata(release_path, "prebuilt", (),
                                   provisioned=False)
    else:
        release_path = temp_dir / ("gdtools-release" + EXE_SUFFIX)
        build_blood_binary(
            release_path,
            release=True,
            workspace=workspace,
            blood_exe=blood_exe,
        )
        release = _binary_metadata(release_path, "release", ("--release",),
                                   provisioned=True)

    dev = None
    if config.compare_dev:
        if config.dev_binary:
            dev_path = os.path.abspath(config.dev_binary)
            dev = _binary_metadata(dev_path, "prebuilt", (),
                                   provisioned=False)
        else:
            dev_path = temp_dir / ("gdtools-dev" + EXE_SUFFIX)
            build_blood_binary(
                dev_path,
                release=False,
                workspace=workspace,
                blood_exe=blood_exe,
            )
            dev = _binary_metadata(dev_path, "dev", (), provisioned=True)

    probe = None
    dev_probe = None
    if need_probe:
        probe_path = temp_dir / ("gdscriptprobe-release" + EXE_SUFFIX)
        build_probe_binary(
            probe_path,
            release=True,
            workspace=workspace,
            blood_exe=blood_exe,
        )
        probe = _binary_metadata(
            probe_path, "release", ("--release",), provisioned=True
        )
        if config.compare_dev:
            dev_probe_path = temp_dir / ("gdscriptprobe-dev" + EXE_SUFFIX)
            build_probe_binary(
                dev_probe_path,
                release=False,
                workspace=workspace,
                blood_exe=blood_exe,
            )
            dev_probe = _binary_metadata(
                dev_probe_path, "dev", (), provisioned=True
            )

    return {
        "release": release,
        "dev": dev,
        "probe": probe,
        "dev_probe": dev_probe,
        "blood_version": blood_version(blood_exe),
    }


def load_workloads(path: str | Path | None = None) -> dict[str, Any]:
    """Load the pinned workload definitions JSON document.

    Args:
        path: Optional override for ``benchmarks/workloads.json``.

    Returns:
        Parsed workload manifest dictionary.

    Raises:
        PerfConfigError: If the file is missing or malformed.
    """
    target = Path(path) if path is not None else WORKLOADS_PATH
    if not target.is_file():
        raise PerfConfigError(
            "workload definitions not found: %s" % target
        )
    try:
        document = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise PerfConfigError(
            "invalid workload definitions %s: %s" % (target, exc)
        ) from exc
    if not isinstance(document.get("workloads"), dict):
        raise PerfConfigError(
            "workload definitions must contain a 'workloads' object"
        )
    return document


def workload_spec(
    name: str,
    workloads: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Return one validated workload case specification.

    Args:
        name: Workload family name.
        workloads: Optional preloaded workload manifest.

    Returns:
        Workload specification dictionary.

    Raises:
        PerfConfigError: If the workload is unknown or malformed.
    """
    document = workloads if workloads is not None else load_workloads()
    spec = document["workloads"].get(name)
    if not isinstance(spec, dict):
        raise PerfConfigError("unknown workload definition: %s" % name)
    if spec.get("driver") not in ("cli", "parse"):
        raise PerfConfigError(
            "unsupported workload driver for %s: %r"
            % (name, spec.get("driver"))
        )
    return spec


def workload_argv(
    spec: dict[str, Any],
    workdir: str | Path,
    *,
    mode: str = "warm",
    no_cache_flag: str = "--no-cache",
) -> list[str]:
    """Materialize the workload argv for one prepared working directory.

    Args:
        spec: Workload specification.
        workdir: Prepared working directory used to expand ``argv_glob``.
        mode: ``cold`` appends ``--no-cache`` when the workload supports it.
        no_cache_flag: Cache-bypass flag from the manifest defaults.

    Returns:
        Argument vector shared by both implementations (excluding launcher).
    """
    root = Path(workdir)
    argv = [str(part) for part in spec["argv"]]
    glob_pattern = spec.get("argv_glob")
    if glob_pattern:
        matches = sorted(root.glob(glob_pattern))
        argv.extend(
            path.relative_to(root).as_posix()
            for path in matches
            if path.is_file()
        )
    if mode == "cold" and spec.get("supports_no_cache"):
        insert_at = 1 if argv and not argv[0].startswith("-") else 0
        argv.insert(insert_at, no_cache_flag)
    return argv


def _stage_pinned_addons(
    workdir: Path,
    oracle_src: str | Path | None = None,
) -> None:
    """Copy read-only pinned GDScript addon assets into a temp input copy.

    Both implementations receive the identical staged copy. The native runner
    overwrites managed addons with its own bundled version during sync, while
    the Python runner requires the upstream addon files to be present.
    """
    source_root = Path(oracle_src).absolute() if oracle_src else (
        ROOT / "gd-tools" / "src"
    )
    addons_dir = source_root / "gd_tools" / "addons"
    for name in ("gd-tools-test", "gd-tools-coverage"):
        source = addons_dir / name
        if not source.is_dir():
            raise PerfConfigError(
                "pinned addon directory not found: %s; %s"
                % (source, "run 'bash compat/bootstrap.sh'")
            )
        target = workdir / "addons" / name
        target.mkdir(parents=True, exist_ok=True)
        for item in sorted(source.iterdir()):
            if item.is_file():
                shutil.copy2(item, target / item.name)
        (target / "_version.txt").write_text("1.0.0\n", encoding="utf-8")


def prepare_input(
    spec: dict[str, Any],
    workdir: str | Path,
    *,
    oracle_src: str | Path | None = None,
) -> None:
    """Materialize one identical workload input copy in ``workdir``.

    Args:
        spec: Workload specification containing an ``input`` object.
        workdir: Destination directory; created if needed.
        oracle_src: Optional path to the read-only Python oracle source.

    Raises:
        PerfConfigError: If the input kind or fixture path is invalid.
    """
    root = Path(workdir)
    root.mkdir(parents=True, exist_ok=True)
    inp = spec["input"]
    kind = inp.get("kind")
    if kind == "corpus":
        perf_eval.generate_corpus(
            root,
            int(inp["size"]),
            seed=int(inp.get("seed", perf_eval.CORPUS_SEED)),
        )
    elif kind == "fixture":
        fixture = ROOT / str(inp["path"])
        if not fixture.is_dir():
            raise PerfConfigError(
                "workload fixture directory not found: %s" % fixture
            )
        shutil.copytree(fixture, root, dirs_exist_ok=True)
    else:
        raise PerfConfigError("unknown workload input kind: %r" % (kind,))
    if spec.get("stage_addons"):
        _stage_pinned_addons(root, oracle_src=oracle_src)


def oracle_environment(config: PerfConfig) -> dict[str, str]:
    """Build the identical environment for Blood and Python invocations.

    ``PYTHONPATH`` points at the read-only oracle source tree for both sides;
    Blood ignores it while the pinned Python uses it to import ``gd_tools``.

    Args:
        config: Validated harness configuration.

    Returns:
        Environment dictionary for subprocess execution.
    """
    env = os.environ.copy()
    env.update(
        {
            "GD_TOOLS_NO_UPDATE_CHECK": "1",
            "COLUMNS": "10000",
            "NO_COLOR": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONPATH": os.path.abspath(config.oracle_src),
        }
    )
    return env


def blood_invocation(binary: str | Path, argv: Sequence[str]) -> list[str]:
    """Build the Blood subprocess argv for one workload case."""
    return [os.path.abspath(binary), *argv]


def python_invocation(
    config: PerfConfig,
    argv: Sequence[str],
    *,
    driver: str = "cli",
) -> list[str]:
    """Build the pinned Python oracle subprocess argv for one workload case.

    Args:
        config: Validated harness configuration.
        argv: Workload argument vector (identical to the Blood invocation).
        driver: ``cli`` for ``gd_tools.cli:cli`` or ``parse`` for the
            ``gdtoolkit.parser.parser`` batch driver.

    Returns:
        Python launcher command and workload argv.
    """
    if driver == "parse":
        code = PARSE_DRIVER
    elif driver == "cli":
        code = CLI_DRIVER
    else:
        raise PerfConfigError("unknown Python driver: %s" % driver)
    # Preserve the venv symlink path: Path.resolve() would point at system
    # python and lose compat/.venv's site-packages.
    return [os.path.abspath(config.python), "-c", code, *argv]


def parse_statuses(stdout: str) -> dict[str, str]:
    """Extract per-path parse statuses from probe or driver JSON output.

    Args:
        stdout: Captured stdout from the parse workload invocation.

    Returns:
        Mapping from relative path to ``ok`` or ``error``.

    Raises:
        PerfConfigError: If stdout is not valid parse observation JSON.
    """
    try:
        payload = json.loads(stdout)
        inputs = payload["inputs"]
        return {str(item["path"]): str(item["status"]) for item in inputs}
    except (KeyError, TypeError, ValueError) as exc:
        raise PerfConfigError(
            "invalid parse observation JSON: %s" % exc
        ) from exc


def assert_parse_agreement(
    blood_sample: perf_eval.InvocationMeasurement,
    python_sample: perf_eval.InvocationMeasurement,
) -> None:
    """Verify per-file parse statuses agree between probe and Python driver.

    Args:
        blood_sample: ``gdscriptprobe`` invocation measurement.
        python_sample: Python parser driver invocation measurement.

    Raises:
        PerfConfigError: If statuses disagree or cannot be compared.
    """
    blood_statuses = parse_statuses(blood_sample.stdout)
    python_statuses = parse_statuses(python_sample.stdout)
    if blood_statuses != python_statuses:
        disagreements = [
            (path, blood_statuses.get(path), python_statuses.get(path))
            for path in sorted(set(blood_statuses) | set(python_statuses))
            if blood_statuses.get(path) != python_statuses.get(path)
        ]
        raise PerfConfigError(
            "parse-status disagreement between Blood probe and Python "
            "gdtoolkit: %s" % (disagreements[:10],)
        )


def _case_result(
    name: str,
    spec: dict[str, Any],
    mode: str,
    argv: list[str],
    blood_samples: list[perf_eval.InvocationMeasurement],
    python_samples: list[perf_eval.InvocationMeasurement],
    dev_samples: list[perf_eval.InvocationMeasurement],
) -> dict[str, Any]:
    """Assemble the structured result for one workload and mode."""
    files = int(spec["files"])
    blood_agg = perf_eval.aggregate_samples(blood_samples, files=files)
    python_agg = perf_eval.aggregate_samples(python_samples, files=files)
    case: dict[str, Any] = {
        "workload": name,
        "mode": mode,
        "driver": spec["driver"],
        "argv": argv,
        "cwd": ".",
        "files": files,
        "input": spec["input"],
        "blood": blood_agg,
        "python": python_agg,
        "ratios": perf_eval.compute_ratios(blood_agg, python_agg),
        "samples": {
            "blood": [sample.to_dict() for sample in blood_samples],
            "python": [sample.to_dict() for sample in python_samples],
        },
    }
    if dev_samples:
        dev_agg = perf_eval.aggregate_samples(dev_samples, files=files)
        case["dev"] = dev_agg
        case["dev_ratios"] = perf_eval.compute_ratios(dev_agg, python_agg)
        case["samples"]["dev"] = [sample.to_dict() for sample in dev_samples]
    return case


def run_case(
    config: PerfConfig,
    spec: dict[str, Any],
    *,
    mode: str,
    binaries: dict[str, Any],
    env: dict[str, str],
    samples: int | None = None,
    warmup: int | None = None,
    on_sample: Callable[[str, str, int], None] | None = None,
) -> dict[str, Any]:
    """Run warmups and measured samples for one workload in one mode.

    Cold mode creates a fresh temporary input copy for every warmup and sample
    (with ``--no-cache`` when supported); warm mode reuses one working
    directory across all warmups and samples with caches enabled.

    Args:
        config: Validated harness configuration.
        spec: Workload specification.
        mode: ``cold`` or ``warm``.
        binaries: Provisioned binary metadata dictionary.
        env: Identical subprocess environment for both implementations.
        samples: Optional override for ``config.samples``.
        warmup: Optional override for ``config.warmup``.
        on_sample: Optional callback receiving ``(workload, mode, index)``.

    Returns:
        Structured case result dictionary.

    Raises:
        PerfConfigError: If a mode is invalid or exit codes disagree.
    """
    if mode not in ("cold", "warm"):
        raise PerfConfigError("unknown measurement mode: %s" % mode)
    sample_count = config.samples if samples is None else samples
    warmup_count = config.warmup if warmup is None else warmup
    driver = spec["driver"]
    probe = binaries.get("probe")
    if driver == "parse" and probe is None:
        raise PerfConfigError("parse workload requires a provisioned probe")
    blood_binary = probe["path"] if driver == "parse" else (
        binaries["release"]["path"]
    )
    dev_binary = None
    if config.compare_dev:
        dev_key = "dev_probe" if driver == "parse" else "dev"
        dev_binary = binaries.get(dev_key)
        if dev_binary is None:
            raise PerfConfigError(
                "missing %s binary for --compare-dev %s workload"
                % (dev_key, driver)
            )
    files = int(spec["files"])
    strategy = perf_eval.select_rss_strategy()
    no_cache_flag = str(
        load_workloads().get("defaults", {}).get("no_cache_flag", "--no-cache")
    )
    blood_samples: list[perf_eval.InvocationMeasurement] = []
    python_samples: list[perf_eval.InvocationMeasurement] = []
    dev_samples: list[perf_eval.InvocationMeasurement] = []
    final_argv: list[str] = []

    def _measure(workdir: Path, measured: bool, index: int) -> None:
        nonlocal final_argv
        argv = workload_argv(
            spec, workdir, mode=mode, no_cache_flag=no_cache_flag
        )
        final_argv = argv
        blood = perf_eval.measure_invocation(
            blood_invocation(blood_binary, argv),
            cwd=workdir,
            env=env,
            rss_strategy=strategy,
            files=files,
        )
        python = perf_eval.measure_invocation(
            python_invocation(config, argv, driver=driver),
            cwd=workdir,
            env=env,
            rss_strategy=strategy,
            files=files,
        )
        perf_eval.assert_exit_code_agreement([blood], [python])
        if driver == "parse":
            assert_parse_agreement(blood, python)
        dev = None
        if dev_binary is not None:
            dev = perf_eval.measure_invocation(
                blood_invocation(dev_binary["path"], argv),
                cwd=workdir,
                env=env,
                rss_strategy=strategy,
                files=files,
            )
            perf_eval.assert_exit_code_agreement([dev], [python])
        if measured:
            blood_samples.append(blood)
            python_samples.append(python)
            if dev is not None:
                dev_samples.append(dev)
            if on_sample is not None:
                on_sample(spec["family"], mode, index)

    total = warmup_count + sample_count
    if mode == "cold":
        for index in range(total):
            with tempfile.TemporaryDirectory(
                prefix="perf-eval-cold-"
            ) as temporary:
                workdir = Path(temporary)
                prepare_input(spec, workdir, oracle_src=config.oracle_src)
                _measure(workdir, index >= warmup_count, index - warmup_count)
    else:
        with tempfile.TemporaryDirectory(
            prefix="perf-eval-warm-"
        ) as temporary:
            workdir = Path(temporary)
            prepare_input(spec, workdir, oracle_src=config.oracle_src)
            for index in range(total):
                _measure(workdir, index >= warmup_count, index - warmup_count)

    return _case_result(
        spec["family"],
        spec,
        mode,
        final_argv,
        blood_samples,
        python_samples,
        dev_samples,
    )


def run_workloads(
    config: PerfConfig,
    *,
    on_progress: Callable[[str, str], None] | None = None,
) -> dict[str, Any]:
    """Execute the configured workload sweep in cold and/or warm modes.

    Args:
        config: Validated harness configuration.
        on_progress: Optional callback receiving ``(workload, mode)``.

    Returns:
        Schema-versioned result dictionary ready for JSON reporting.

    Raises:
        PerfConfigError: If provisioning, path validation, or any sample fails.
    """
    perf_eval.validate_runtime_paths(config)
    document = load_workloads()
    workloads = document["workloads"]
    for name in config.workloads:
        if name not in workloads:
            raise PerfConfigError("unknown workload definition: %s" % name)
    need_probe = "parse" in config.workloads
    env = oracle_environment(config)
    cases: list[dict[str, Any]] = []
    with tempfile.TemporaryDirectory(
        prefix="perf-eval-binaries-"
    ) as temp_root:
        binaries = provision_binaries(
            config, temp_root, need_probe=need_probe
        )
        for name in config.workloads:
            spec = workload_spec(name, document)
            for mode in config.modes:
                if on_progress is not None:
                    on_progress(name, mode)
                cases.append(
                    run_case(
                        config,
                        spec,
                        mode=mode,
                        binaries=binaries,
                        env=env,
                    )
                )
    return {
        "schema_version": perf_eval.SCHEMA_VERSION,
        "generator": "gdtools_oracle.perf_eval",
        "environment": perf_eval.environment_metadata(),
        "config": config.to_dict(),
        "binaries": binaries,
        "cases": cases,
    }
