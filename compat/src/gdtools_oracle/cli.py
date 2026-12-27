"""Command-line interface for the compatibility oracle harness."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from gdtools_oracle import paths
from gdtools_oracle.environment import check_environment
from gdtools_oracle.errors import OracleError
from gdtools_oracle.manifest import (
    check_manifest,
    load_manifest,
    manifest_counts,
    write_manifest,
)


def _emit(payload: dict[str, Any]) -> None:
    """Write deterministic JSON to stdout."""
    print(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False))


def _parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="gdtools_oracle",
        description="Pinned gdtoolkit 4.8.0 compatibility oracle harness",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    env_parser = subparsers.add_parser(
        "env",
        help="verify the pinned Python oracle environment",
    )
    env_parser.add_argument(
        "--check",
        action="store_true",
        help="verify pins and imports (default behavior)",
    )

    manifest_parser = subparsers.add_parser(
        "manifest",
        help="generate or check the pinned corpus manifest",
    )
    manifest_parser.add_argument(
        "--check",
        action="store_true",
        help="verify the committed manifest without writing",
    )

    subparsers.add_parser(
        "generate",
        help="generate deterministic golden baselines",
    )
    subparsers.add_parser(
        "verify",
        help="verify committed golden baselines",
    )
    compare_parser = subparsers.add_parser(
        "compare-native",
        help="compare committed contract vectors against a native binary",
    )
    compare_parser.add_argument(
        "--binary",
        required=True,
        help="path to the native executable to compare",
    )
    compare_parser.add_argument(
        "--json",
        action="store_true",
        help="accepted for symmetry; report output is always JSON",
    )
    parser_compare_parser = subparsers.add_parser(
        "compare-native-parser",
        help="compare native parser observations against parser goldens",
    )
    parser_compare_parser.add_argument(
        "--binary",
        required=True,
        help="path to the native probe executable to compare",
    )
    parser_compare_parser.add_argument(
        "--json",
        action="store_true",
        help="accepted for symmetry; report output is always JSON",
    )
    runner_compare = subparsers.add_parser(
        "compare-native-test-runner",
        help=(
            "compare native test-runner contract vectors against a "
            "native binary"
        ),
    )
    runner_compare.add_argument(
        "--binary",
        required=True,
        help="path to the native executable to compare",
    )
    runner_compare.add_argument(
        "--json",
        action="store_true",
        help="accepted for symmetry; report output is always JSON",
    )
    linter_compare = subparsers.add_parser(
        "compare-native-linter",
        help=(
            "compare native linter observations and CLI runner parity "
            "against linter goldens"
        ),
    )
    linter_compare.add_argument(
        "--probe",
        required=True,
        help="path to the native lint probe executable to compare",
    )
    linter_compare.add_argument(
        "--binary",
        required=True,
        help="path to the native gdtools CLI executable to compare",
    )
    linter_compare.add_argument(
        "--json",
        action="store_true",
        help="accepted for symmetry; report output is always JSON",
    )
    formatter_compare = subparsers.add_parser(
        "compare-native-formatter",
        help=(
            "compare native formatter observations and CLI runner parity "
            "against formatter goldens"
        ),
    )
    formatter_compare.add_argument(
        "--probe",
        required=True,
        help="path to the native format probe executable to compare",
    )
    formatter_compare.add_argument(
        "--binary",
        required=True,
        help="path to the native gdtools CLI executable to compare",
    )
    formatter_compare.add_argument(
        "--json",
        action="store_true",
        help="accepted for symmetry; report output is always JSON",
    )
    lifecycle_compare = subparsers.add_parser(
        "compare-native-lifecycle",
        help=(
            "compare native lifecycle command vectors against lifecycle "
            "goldens"
        ),
    )
    lifecycle_compare.add_argument(
        "--binary",
        required=True,
        help="path to the native gdtools executable to compare",
    )
    lifecycle_compare.add_argument(
        "--suite",
        default=None,
        help=(
            "comma-separated subset of lifecycle suites to compare "
            "(default: all suites)"
        ),
    )
    lifecycle_compare.add_argument(
        "--profile",
        default="native",
        help=(
            "expectation profile (native or python; python self-verifies "
            "the pinned oracle)"
        ),
    )
    lifecycle_compare.add_argument(
        "--json",
        action="store_true",
        help="accepted for symmetry; report output is always JSON",
    )
    addon_parser = subparsers.add_parser(
        "addon-assets",
        help=(
            "generate or check the bundled managed addon modules "
            "(test and coverage)"
        ),
    )
    addon_parser.add_argument(
        "--check",
        action="store_true",
        help="verify the committed module without writing",
    )
    return parser


def _environment_failure(command: str) -> int:
    """Emit environment errors and return a nonzero exit code."""
    report = check_environment()
    if report["status"] == "ok":
        return 0
    _emit(
        {
            "command": command,
            "status": "error",
            "errors": report["errors"],
        }
    )
    return 1


def _dispatch(args: argparse.Namespace) -> int:
    """Execute one parsed CLI command."""
    if args.command == "env":
        report = check_environment()
        payload: dict[str, Any] = {
            "command": "env",
            "mode": "check",
            **report,
        }
        _emit(payload)
        return 0 if report["status"] == "ok" else 1

    env_exit = _environment_failure(args.command)
    if env_exit != 0:
        return env_exit

    root = paths.resolve_root()
    if args.command == "manifest":
        if args.check:
            errors = check_manifest(root)
            if errors:
                _emit(
                    {
                        "command": "manifest",
                        "mode": "check",
                        "status": "error",
                        "errors": errors,
                        "manifest": paths.MANIFEST_PATH.as_posix(),
                    }
                )
                return 1
            manifest = load_manifest(root)
            _emit(
                {
                    "command": "manifest",
                    "mode": "check",
                    "status": "ok",
                    "manifest": paths.MANIFEST_PATH.as_posix(),
                    "counts": manifest_counts(manifest),
                }
            )
            return 0
        manifest = write_manifest(root)
        _emit(
            {
                "command": "manifest",
                "mode": "write",
                "status": "ok",
                "manifest": paths.MANIFEST_PATH.as_posix(),
                "counts": manifest_counts(manifest),
            }
        )
        return 0

    if args.command == "compare-native":
        from gdtools_oracle.compare_native import compare_native

        result = compare_native(Path(args.binary), root)
        _emit(result)
        return 0 if result["status"] == "ok" else 1

    if args.command == "compare-native-parser":
        from gdtools_oracle.parser_compare import compare_native_parser

        result = compare_native_parser(Path(args.binary), root)
        _emit(result)
        return 0 if result["status"] == "ok" else 1

    if args.command == "compare-native-test-runner":
        from gdtools_oracle.test_runner_compare import (
            compare_native_runner,
        )

        result = compare_native_runner(Path(args.binary), root)
        _emit(result)
        return 0 if result["status"] == "ok" else 1

    if args.command == "compare-native-linter":
        from gdtools_oracle.linter_compare import compare_native_linter

        result = compare_native_linter(
            Path(args.probe),
            Path(args.binary),
            root,
        )
        _emit(result)
        return 0 if result["status"] == "ok" else 1

    if args.command == "compare-native-formatter":
        from gdtools_oracle.formatter_compare import compare_native_formatter

        result = compare_native_formatter(
            Path(args.probe),
            Path(args.binary),
            root,
        )
        _emit(result)
        return 0 if result["status"] == "ok" else 1

    if args.command == "compare-native-lifecycle":
        from gdtools_oracle.lifecycle_compare import compare_native_lifecycle

        result = compare_native_lifecycle(
            Path(args.binary),
            root,
            suite=args.suite,
            profile=args.profile,
        )
        _emit(result)
        return 0 if result["status"] == "ok" else 1

    if args.command == "addon-assets":
        from gdtools_oracle.addon_assets import (
            verify_addon_assets,
            write_addon_assets_module,
        )

        if args.check:
            result = verify_addon_assets(root)
        else:
            result = write_addon_assets_module(root)
        _emit(result)
        return 0 if result["status"] == "ok" else 1

    if args.command == "generate":
        from gdtools_oracle.pipeline import generate_goldens

        result = generate_goldens(root)
        _emit(result)
        return 0 if result["status"] == "ok" else 1

    if args.command == "verify":
        from gdtools_oracle.pipeline import verify_goldens

        result = verify_goldens(root)
        _emit(result)
        return 0 if result["status"] == "ok" else 1

    _emit(
        {
            "command": str(args.command),
            "status": "error",
            "errors": [
                {
                    "code": "unknown_command",
                    "message": f"unknown command: {args.command}",
                }
            ],
        }
    )
    return 1


def main(argv: list[str] | None = None) -> int:
    """Run the oracle CLI.

    Args:
        argv: Optional argument list, defaults to ``sys.argv[1:]``.

    Returns:
        Process exit code.
    """
    parser = _parser()
    args = parser.parse_args(argv)
    try:
        return _dispatch(args)
    except OracleError as exc:
        _emit(
            {
                "command": args.command,
                "status": "error",
                "errors": [exc.to_record()],
            }
        )
        return 1
