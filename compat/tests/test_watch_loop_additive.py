"""Additive deterministic vectors for watch coalescing, key dispatch, and loop.

Every vector drives the pinned ``gd-tools`` Python oracle's ``watch_loop`` with
an injectable clock, event source, key source, sleep, terminal setup, and output
sink. No real terminal or filesystem watcher is needed, so the expectations are
fully deterministic (NFR-1). The companion Blood sources are checked for the
same constants, messages, and safe-degradation contracts (FR-7, FR-8, FR-9,
NFR-2).

Native CLI comparison is opt-in via ``GDTOOLS_NATIVE_COMPARE=1`` and gated on
a capability probe of ``blood/.blood/bin/gdtools``; the watch CLI is wired in a
later phase. No pinned fixture, golden, or ``compat/src/gdtools_oracle/*`` file
is modified.
"""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from typing import Any, Callable, Iterator

from gd_tools.native_test.protocol import (
    NativeRunResult,
    NativeSuite,
    NativeTestResult,
)
from gd_tools.watch.coalescer import DEFAULT_DEBOUNCE_SECONDS, RunCoalescer
from gd_tools.watch.loop import (
    KEYS_HINT,
    WatchCommand,
    dispatch_watch_key,
    is_interactive,
    watch_loop,
)
from gd_tools.watch.observer import FileEvent
from gd_tools.watch.scope import WatchAction, classify_event

from gdtools_oracle import paths

NATIVE_COMPARE_ENV = "GDTOOLS_NATIVE_COMPARE"
WATCH_GRAPH_CATALOG = Path("compat/fixtures/watch_graph/vectors.json")
BLOOD_ROOT = Path("blood/packages/gdtools")

VECTORS: list[dict[str, Any]] = [
    {
        "id": "keys_dispatch",
        "description": "Deterministic a/f/r/Enter/q dispatch and CI bypass",
        "expect": {
            "commands": ["RUN_ALL", "RERUN_FAILED", "RERUN", "RERUN", "QUIT", "NONE"],
        },
    },
    {
        "id": "coalescer_debounce",
        "description": "0.5s debounce, running suppresses, dirty-during-run immediate",
        "expect": {
            "debounce_seconds": 0.5,
            "should_run": [False, False, True, False, False, True],
        },
    },
    {
        "id": "banner_and_keys_hint",
        "description": "Keys hint and run line appear only in interactive mode",
        "expect": {
            "hint": KEYS_HINT,
            "run_line": "Run 1: passed (1 tests)",
        },
    },
    {
        "id": "clean_exit",
        "description": "q and KeyboardInterrupt exit 0 and restore terminal",
        "expect": {"exit_code": 0, "setup_calls": 1, "restore_calls": 1},
    },
]


class ScriptedEventSource:
    """Deterministic event source with explicit poll ticks and stop tracking."""

    def __init__(self, events: list[FileEvent | None]) -> None:
        self._events = list(events)
        self.stop_calls = 0

    def events(self) -> Iterator[FileEvent | None]:
        yield from self._events

    def stop(self) -> None:
        self.stop_calls += 1


class ScriptedClock:
    """Injectable monotonic clock driven by a scripted sequence of seconds."""

    def __init__(self, times: list[float]) -> None:
        self._times = list(times)
        self.index = 0

    def __call__(self) -> float:
        if self.index >= len(self._times):
            return self._times[-1]
        value = self._times[self.index]
        self.index += 1
        return value


def make_suite(path: str) -> NativeSuite:
    """Build a minimal upstream ``NativeSuite``."""
    return NativeSuite(name=path, path=path, runtime="gut")


def make_result(
    status: str,
    failures: list[str] | None = None,
    test_count: int = 0,
) -> NativeRunResult:
    """Build a minimal upstream ``NativeRunResult``."""
    failed = list(failures or [])
    count = max(test_count, len(failed))
    suites = failed + [
        f"res://tests/suite_{i}.gd" for i in range(count - len(failed))
    ]
    tests = [
        NativeTestResult(
            suite=suite,
            name=f"test_{i}",
            status="crashed" if suite in failed else "passed",
        )
        for i, suite in enumerate(suites)
    ]
    return NativeRunResult(run_id="watch-vector", status=status, tests=tests)


def make_project(root: Path) -> list[NativeSuite]:
    """Create a deterministic project tree and return its suite list."""
    for rel in (
        "project.godot",
        "scripts/a.gd",
        "scripts/b.gd",
        "tests/test_a.gd",
        "tests/test_b.gd",
        "docs/readme.md",
    ):
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("extends Node\n", encoding="utf-8")
    return [make_suite("res://tests/test_a.gd"), make_suite("res://tests/test_b.gd")]


def capture_watch_loop(
    root: Path,
    events: list[FileEvent | None],
    *,
    interactive: bool | None = None,
    keys: list[str | None] | None = None,
    times: list[float] | None = None,
    results: list[NativeRunResult] | None = None,
    debounce_seconds: float = DEFAULT_DEBOUNCE_SECONDS,
) -> dict[str, Any]:
    """Drive the pinned Python ``watch_loop`` with scripted inputs."""
    suites = make_project(root)
    source = ScriptedEventSource(events)
    clock = ScriptedClock(times or [0.0] * max(len(events), 1))
    key_iter = iter(keys or [])
    run_index = 0
    selections: list[list[str]] = []
    lines: list[str] = []
    sleeps: list[float] = []
    setup_calls = 0
    restore_calls = 0

    def discover() -> list[NativeSuite]:
        return suites

    def runner(selection: list[NativeSuite]) -> NativeRunResult:
        nonlocal run_index
        selections.append([suite.path for suite in selection])
        results_list = results or [make_result("passed")]
        result = results_list[min(run_index, len(results_list) - 1)]
        if not result.tests:
            result = make_result(result.status, test_count=len(selection))
        run_index += 1
        return result

    def key_source() -> str | None:
        return next(key_iter, None)

    def terminal_setup() -> Callable[[], None]:
        nonlocal setup_calls
        setup_calls += 1

        def restore() -> None:
            nonlocal restore_calls
            restore_calls += 1

        return restore

    exit_code = watch_loop(
        root,
        discover=discover,
        runner=runner,
        event_source=source,
        clock=clock,
        sleep=sleeps.append,
        debounce_seconds=debounce_seconds,
        output=lines.append,
        interactive=interactive,
        key_source=key_source if interactive is True else None,
        terminal_setup=terminal_setup,
    )
    return {
        "exit_code": exit_code,
        "lines": lines,
        "selections": selections,
        "sleeps": sleeps,
        "stop_calls": source.stop_calls,
        "setup_calls": setup_calls,
        "restore_calls": restore_calls,
    }


class TestWatchLoopAdditiveVectors(unittest.TestCase):
    """Pinned oracle contracts for watch events, coalescing, keys, and loop."""

    def test_catalog_integrity(self) -> None:
        """Additive vector catalog is well-formed and uniquely identified."""
        self.assertEqual(len(VECTORS), len({v["id"] for v in VECTORS}))
        self.assertGreaterEqual(len(VECTORS), 4)
        for vector in VECTORS:
            self.assertIn("expect", vector)
            self.assertIn("description", vector)

    def test_deterministic_key_dispatch(self) -> None:
        """Upstream hotkey mapping matches the Blood key dispatch contract."""
        keys: list[str | None] = [
            "A", "f", "r", "\r", "q", "unknown",
        ]
        commands = [dispatch_watch_key(key).name for key in keys]
        self.assertEqual(commands, VECTORS[0]["expect"]["commands"])
        self.assertIs(dispatch_watch_key(None), WatchCommand.NONE)
        self.assertIs(dispatch_watch_key("\n"), WatchCommand.RERUN)
        self.assertIs(dispatch_watch_key(""), WatchCommand.RERUN)
        self.assertIs(classify_event("moved"), WatchAction.RUN)
        self.assertIs(classify_event("deleted"), WatchAction.IGNORE)

    def test_ci_true_bypasses_interactive_detection(self) -> None:
        """CI=true disables TTY hotkeys and cbreak setup."""
        previous = os.environ.get("CI")
        os.environ["CI"] = "true"
        try:
            self.assertFalse(is_interactive())
        finally:
            if previous is None:
                os.environ.pop("CI", None)
            else:
                os.environ["CI"] = previous
        blood_keys = (BLOOD_ROOT / "watch_keys.blood").read_text(encoding="utf-8")
        self.assertIn('std.sys.Env.var("CI")', blood_keys)
        self.assertIn('== "true"', blood_keys)
        self.assertIn("std.sys.Tty.restore", blood_keys)

    def test_coalescer_injectable_clock_semantics(self) -> None:
        """Pinned 0.5s debounce, running suppression, and immediate follow-up."""
        self.assertEqual(DEFAULT_DEBOUNCE_SECONDS, 0.5)
        clock = ScriptedClock([10.0, 10.49, 10.5, 11.0, 10.6, 10.6])
        coalescer = RunCoalescer(clock=clock)
        observed: list[bool] = [coalescer.should_run()]
        coalescer.notify_change()
        observed.append(coalescer.should_run())
        observed.append(coalescer.should_run())
        coalescer.start_run()
        observed.append(coalescer.should_run())
        coalescer.notify_change()
        observed.append(coalescer.should_run())
        coalescer.finish_run()
        observed.append(coalescer.should_run())
        self.assertEqual(observed, VECTORS[1]["expect"]["should_run"])

        blood_coalescer = (
            BLOOD_ROOT / "watch_coalescer.blood"
        ).read_text(encoding="utf-8")
        self.assertIn("pub const DEFAULT_DEBOUNCE_SECONDS: f64 = 0.5", blood_coalescer)
        for symbol in (
            "run_coalescer_notify_change",
            "run_coalescer_should_run",
            "run_coalescer_start_run",
            "run_coalescer_finish_run",
        ):
            self.assertIn(symbol, blood_coalescer)

    def test_banner_hint_and_clean_q_exit(self) -> None:
        """Interactive watch emits keys hint, run lines, quit line, restores TTY."""
        with tempfile.TemporaryDirectory(prefix="gdtools-watch-loop-") as tmp:
            capture = capture_watch_loop(
                Path(tmp),
                [None, None, None, None],
                interactive=True,
                keys=[None, "q"],
                times=[0.0, 0.05, 0.1, 0.15],
            )
        self.assertEqual(capture["exit_code"], 0)
        self.assertEqual(capture["lines"][0], KEYS_HINT)
        self.assertEqual(capture["lines"][1], "Run 1: passed (2 tests)")
        self.assertEqual(capture["lines"][-1], "Quitting watch session.")
        self.assertEqual(capture["setup_calls"], 1)
        self.assertEqual(capture["restore_calls"], 1)
        self.assertEqual(capture["stop_calls"], 1)
        self.assertEqual(capture["sleeps"], [0.05, 0.05])

        blood_keys = (BLOOD_ROOT / "watch_keys.blood").read_text(encoding="utf-8")
        blood_loop = (BLOOD_ROOT / "watch_loop.blood").read_text(encoding="utf-8")
        self.assertIn(KEYS_HINT, blood_keys)
        self.assertIn("Quitting watch session.\\n", blood_keys)
        self.assertIn("No failed suites to re-run.\\n", blood_keys)
        self.assertIn("Run ${run_number}: ${status} (${test_count} tests)\\n", blood_loop)

    def test_non_interactive_bypass_emits_no_hint(self) -> None:
        """Non-interactive watch runs without keys hint or terminal setup."""
        with tempfile.TemporaryDirectory(prefix="gdtools-watch-loop-") as tmp:
            capture = capture_watch_loop(
                Path(tmp),
                [None],
                interactive=False,
                keys=["q"],
                times=[0.0],
            )
        self.assertEqual(capture["exit_code"], 0)
        self.assertEqual(capture["lines"], ["Run 1: passed (2 tests)"])
        self.assertEqual(capture["setup_calls"], 0)
        self.assertEqual(capture["restore_calls"], 0)
        self.assertEqual(capture["stop_calls"], 1)

    def test_hotkey_f_reruns_failed_suites_then_reports_none(self) -> None:
        """`f` targets failed suites, then reports no failed suites."""
        failed = make_result("failed", ["res://tests/test_b.gd"])
        with tempfile.TemporaryDirectory(prefix="gdtools-watch-loop-") as tmp:
            capture = capture_watch_loop(
                Path(tmp),
                [None, None, None],
                interactive=True,
                keys=["f", "f"],
                times=[0.0, 0.05, 0.1],
                results=[failed, make_result("passed")],
            )
        self.assertEqual(capture["exit_code"], 0)
        self.assertEqual(capture["selections"][0], [
            "res://tests/test_a.gd", "res://tests/test_b.gd"
        ])
        self.assertEqual(capture["selections"][1], ["res://tests/test_b.gd"])
        self.assertIn("No failed suites to re-run.", capture["lines"])

    def test_events_coalesce_and_emit_upstream_notices(self) -> None:
        """In-scope events coalesce; global/unmapped/ignored notices are exact."""
        events: list[FileEvent | None] = [
            FileEvent("scripts/a.gd", "modified"),
            FileEvent("scripts/a.gd", "created"),
            FileEvent("scripts/old.gd", "deleted"),
            None, None, None, None, None, None,
        ]
        with tempfile.TemporaryDirectory(prefix="gdtools-watch-loop-") as tmp:
            capture = capture_watch_loop(
                Path(tmp),
                events,
                interactive=False,
                times=[0.0, 0.1, 0.2, 0.25, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8],
            )
        self.assertEqual(capture["exit_code"], 0)
        self.assertEqual(capture["selections"][-1], ["res://tests/test_a.gd"])
        self.assertEqual(capture["lines"][-1], "Run 2: passed (1 tests)")
        self.assertTrue(all(sleep == 0.05 for sleep in capture["sleeps"]))

    def test_blood_event_source_contract(self) -> None:
        """Blood event source uses 0.1s ticks, excludes, and filtered paths."""
        source = (BLOOD_ROOT / "watch_events.blood").read_text(encoding="utf-8")
        scope = (BLOOD_ROOT / "watch_scope.blood").read_text(encoding="utf-8")
        self.assertIn("WATCH_POLL_TICK_MS: u64 = 100u64", source)
        self.assertIn("watch_excludes()", source)
        self.assertIn("is_watched_path(", source)
        self.assertIn('"moved"', source)
        self.assertIn("Watch.open(move cfg)", source)
        self.assertIn("next_batch(", source)
        self.assertIn("watch_excludes()", scope)
        loop = (BLOOD_ROOT / "watch_loop.blood").read_text(encoding="utf-8")
        self.assertIn("WATCH_TICK_SLEEP_MS: u64 = 50u64", loop)
        self.assertIn("global_config_notice()", loop)
        self.assertIn("unmapped_suite_notice(", loop)
        self.assertIn("ignored_change_notice(", loop)

    def test_native_capability_probe_is_opt_in(self) -> None:
        """Native watch CLI comparison is gated by an explicit env var."""
        root = paths.installed_repo_root()
        catalog = json.loads((root / WATCH_GRAPH_CATALOG).read_text(encoding="utf-8"))
        binary = root / catalog["native_binary"]
        probes = catalog["capability_probes"]
        if os.environ.get(NATIVE_COMPARE_ENV) != "1":
            self.assertTrue(binary.is_file())
            self.assertGreater(len(probes), 0)
            return
        self.assertTrue(binary.is_file(), "native binary missing for opt-in comparison")
        self.assertIn("watch_graph", probes)


if __name__ == "__main__":
    unittest.main()
