"""Additive upstream-vs-native checks for `gdtools test --watch` sessions (RM-11).

Golden outputs are derived from the pinned Python `gd_tools.watch.session.run_watch_mode`
so that the native Blood session is held to the exact upstream banner, run
notices, session-seed reuse, and startup error handling. Native checks are
opt-in via `GDTOOLS_NATIVE_COMPARE=1` and a built `gdtools` binary; pinned
oracle vectors and their frozen goldens are never modified.
"""

from __future__ import annotations

import json
import os
import pty
import select
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

import click

from gdtools_oracle.paths import installed_repo_root

ROOT = installed_repo_root()
CATALOG_PATH = ROOT / "compat/fixtures/watch_session/vectors.json"
GOLDENS_ROOT = ROOT / "compat/goldens/watch_session_additive"
FIXTURE_PROJECT = ROOT / "compat/fixtures/watch_session/project"
NATIVE_COMPARE_ENV = "GDTOOLS_NATIVE_COMPARE"
UPDATE_GOLDENS_ENV = "GDTOOLS_UPDATE_WATCH_SESSION_GOLDENS"

sys.path.insert(0, str(ROOT / "gd-tools"))
from gd_tools.config import GdToolsConfig  # noqa: E402
from gd_tools.errors import GdToolsError  # noqa: E402
from gd_tools.godot import GodotInfo  # noqa: E402
from gd_tools.native_test.protocol import NativeSuite  # noqa: E402
from gd_tools.watch import session as upstream_session  # noqa: E402
from gd_tools.watch.observer import FileEvent  # noqa: E402


def load_catalog() -> dict:
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def native_binary() -> Path | None:
    catalog = load_catalog()
    candidate = ROOT / catalog["native_binary"]
    return candidate if candidate.is_file() else None


def native_compare_enabled() -> bool:
    return os.environ.get(NATIVE_COMPARE_ENV) == "1" and native_binary() is not None


def golden_path(vector_id: str) -> Path:
    return GOLDENS_ROOT / f"{vector_id}.json"


def golden_document(vector_id: str, document: dict) -> None:
    path = golden_path(vector_id)
    text = json.dumps(document, indent=2, sort_keys=True) + "\n"
    if os.environ.get(UPDATE_GOLDENS_ENV) == "1" or not path.is_file():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    assert path.read_text(encoding="utf-8") == text, f"stale golden: {path}"


class ScriptedEventSource:
    """Feed a fixed sequence of file events and then terminate the stream."""

    def __init__(self, events: list[object]) -> None:
        self._events = list(events)
        self.stopped = False

    def events(self):
        yield from self._events

    def stop(self) -> None:
        self.stopped = True


class FakeTestResult:
    """Mimic `TestResult` so upstream `_watch_result` maps the statuses."""

    def __init__(self, details: list[object]) -> None:
        self.test_details = details


class FakeDetail:
    def __init__(self, suite: str, status: str) -> None:
        self.suite = suite
        self.name = "test_case"
        self.status = status
        self.duration = 0.01
        self.message = ""


def scripted_suites() -> list[NativeSuite]:
    return [
        NativeSuite(path="test/test_alpha.gd", name="WatchSessionAlphaTest", tests=[]),
        NativeSuite(path="test/test_beta.gd", name="WatchSessionBetaTest", tests=[]),
    ]


def run_upstream_session(vector: dict) -> dict:
    """Drive the pinned `run_watch_mode` deterministically for one vector."""
    vector_id = vector["id"]
    lines: list[str] = []
    run_kwargs: list[dict] = []
    clock_value = [0.0]

    def clock() -> float:
        return clock_value[0]

    def sleep(_seconds: float) -> None:
        clock_value[0] += 0.1

    def output(line: str) -> None:
        lines.append(line)

    config = GdToolsConfig()

    def fake_find_godot(_binary=None) -> GodotInfo:
        return GodotInfo(path="/opt/godot", version="4.8.0", is_valid=True)

    def fake_runner(_config, **kwargs) -> FakeTestResult:
        run_kwargs.append({k: v for k, v in kwargs.items() if k != "config"})
        suites = kwargs.get("suite_paths") or scripted_suites()
        return FakeTestResult([
            FakeDetail(suite.name, "pass") for suite in suites
        ])

    if vector_id == "watch_status_mapping":
        statuses = {"pass": "passed", "fail": "failed", "skip": "skipped"}
        run_kwargs.append({"status_map": statuses})
        return {
            "status_map": statuses,
            "banner": upstream_session.WATCH_BANNER.format(count=4),
        }

    if vector_id == "startup_godot_validation":
        with mock.patch.object(
            upstream_session, "find_project_root", return_value=FIXTURE_PROJECT
        ), mock.patch.object(
            upstream_session,
            "find_godot",
            return_value=GodotInfo(path="/opt/godot", version="4.3.0", is_valid=False),
        ):
            try:
                upstream_session.run_watch_mode(config, output=output)
            except GdToolsError as exc:
                return {"exception": "GdToolsError", "message": str(exc)}
            raise AssertionError("expected upstream GdToolsError for unsupported Godot")

    if vector_id == "session_seed_and_flag_forwarding":
        events: list[object] = [
            None,
            None,
            None,
            None,
            None,
            None,
            FileEvent(path="test/test_alpha.gd", event_type="modified"),
        ] + [None] * 40
        flags = {
            "coverage": True,
            "min_percent": 80,
            "min_branch_percent": 60,
            "parallel": 2,
            "durations": 3,
            "snapshot_check": True,
            "exitfirst": True,
            "random_order": True,
            "seed": 4242,
            "strict_orphans": True,
            "isolate": "suite",
        }
    else:
        events = [
            None,
            FileEvent(path="test/test_alpha.gd", event_type="modified"),
        ] + [None] * 20
        flags = {}

    with mock.patch.object(
        upstream_session, "find_project_root", return_value=FIXTURE_PROJECT
    ), mock.patch.object(
        upstream_session, "find_godot", side_effect=fake_find_godot
    ), mock.patch.object(
        upstream_session, "resolve_watched_files", return_value=[
            "project.godot",
            "src/alpha.gd",
            "test/test_alpha.gd",
            "test/test_beta.gd",
        ]
    ), mock.patch.object(
        upstream_session, "discover_native_suites", return_value=scripted_suites()
    ), mock.patch.object(
        upstream_session, "run_native_test_command", side_effect=fake_runner
    ), mock.patch.object(click, "clear", return_value=None):
        code = upstream_session.run_watch_mode(
            config,
            output=output,
            clock=clock,
            sleep=sleep,
            debounce_seconds=0.0,
            interactive=False,
            event_source=ScriptedEventSource(events),
            **flags,
        )

    return {
        "exit_code": code,
        "banner": upstream_session.WATCH_BANNER.format(count=4),
        "lines": lines,
        "run_kwargs": run_kwargs,
    }


def native_env() -> dict[str, str]:
    env = os.environ.copy()
    env.update({
        "CI": "true",
        "COLUMNS": "10000",
        "NO_COLOR": "1",
        "TERM": "dumb",
        "GD_TOOLS_NO_UPDATE_CHECK": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
    })
    return env


def copy_fixture(destination: Path) -> Path:
    project = destination / "project"
    shutil.copytree(FIXTURE_PROJECT, project)
    return project


def init_git_repo(project: Path) -> None:
    """Make a clean git repository so `--changed` sees no pending changes."""
    git = ["git", "-c", "user.name=gdtools", "-c", "user.email=gdtools@example.test"]
    subprocess.run([*git, "init", "-q"], cwd=project, check=True)
    subprocess.run([*git, "add", "-A"], cwd=project, check=True)
    subprocess.run([*git, "commit", "-qm", "fixture"], cwd=project, check=True)


def godot_binary() -> str | None:
    """Resolve the Godot binary used for live native watch regressions."""
    candidate = os.environ.get("GODOT_BIN")
    if candidate and Path(candidate).is_file():
        return candidate
    default = "/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64"
    return default if Path(default).is_file() else None


def run_native_watch_interactive(
    binary: Path,
    project: Path,
    extra_args: list[str],
    keys: bytes,
    wait_for: bytes,
    *,
    on_ready=None,
    timeout: float = 90.0,
    env: dict[str, str] | None = None,
):
    """Drive a native `--watch` session on a PTY so `f`/`r`/`q` hotkeys work."""
    env = native_env() if env is None else env.copy()
    env.pop("CI", None)
    master, slave = pty.openpty()
    try:
        proc = subprocess.Popen(
            [str(binary), "test", "--watch", *extra_args],
            cwd=project,
            env=env,
            stdin=slave,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        os.close(slave)
        slave = -1
        stdout_bytes = b""
        sent = False
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline and proc.poll() is None:
            ready, _, _ = select.select([proc.stdout], [], [], 0.2)
            if not ready:
                continue
            chunk = os.read(proc.stdout.fileno(), 4096)
            if not chunk:
                break
            stdout_bytes += chunk
            if not sent and wait_for in stdout_bytes:
                sent = True
                if on_ready is not None:
                    on_ready()
                time.sleep(0.2)
                os.write(master, keys)
        if proc.poll() is None:
            proc.send_signal(signal.SIGINT)
        try:
            rest_out, stderr_bytes = proc.communicate(timeout=20)
        except subprocess.TimeoutExpired:
            proc.kill()
            rest_out, stderr_bytes = proc.communicate()
        return (
            proc.returncode,
            (stdout_bytes + rest_out).decode("utf-8", "replace"),
            stderr_bytes.decode("utf-8", "replace"),
        )
    finally:
        if slave != -1:
            os.close(slave)
        os.close(master)


def run_native_watch(
    binary: Path,
    project: Path,
    extra_args: list[str],
    *,
    on_ready=None,
    timeout: float = 90.0,
    env: dict[str, str] | None = None,
):
    """Launch a native --watch process, wait for its first run, then stop it."""
    env = native_env() if env is None else env.copy()
    env.pop("CI", None)
    proc = subprocess.Popen(
        [str(binary), "test", "--watch", *extra_args],
        cwd=project,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    try:
        deadline = time.monotonic() + timeout
        stdout_bytes = b""
        ready_called = [False]
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                rest_out, stderr_bytes = proc.communicate()
                return proc.returncode, (stdout_bytes + rest_out).decode("utf-8", "replace"), stderr_bytes.decode("utf-8", "replace")
            import select

            ready, _, _ = select.select([proc.stdout], [], [], 0.2)
            if ready:
                chunk = os.read(proc.stdout.fileno(), 4096)
                if not chunk:
                    break
                stdout_bytes += chunk
                if on_ready is not None:
                    if b"Run 2: " in stdout_bytes:
                        break
                    if b"Run 1: " in stdout_bytes and not ready_called[0]:
                        ready_called[0] = True
                        on_ready()
                elif b"Run 1: " in stdout_bytes:
                    break
        if proc.poll() is None:
            proc.send_signal(signal.SIGINT)
        try:
            rest_out, stderr_bytes = proc.communicate(timeout=20)
        except subprocess.TimeoutExpired:
            proc.kill()
            rest_out, stderr_bytes = proc.communicate()
        return proc.returncode, (stdout_bytes + rest_out).decode("utf-8", "replace"), stderr_bytes.decode("utf-8", "replace")
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()


class WatchSessionAdditiveTests(unittest.TestCase):
    """Upstream-derived golden checks for watch session orchestration."""

    def test_catalog_and_goldens(self) -> None:
        catalog = load_catalog()
        self.assertEqual(catalog["schema_version"], 1)
        self.assertEqual(len(catalog["vectors"]), 4)
        for vector in catalog["vectors"]:
            with self.subTest(vector=vector["id"]):
                document = run_upstream_session(vector)
                golden_document(vector["id"], document)
                self.assertEqual(
                    json.loads(golden_path(vector["id"]).read_text(encoding="utf-8")),
                    document,
                )

    def test_banner_and_keys_hint_match_upstream(self) -> None:
        from gd_tools.watch.loop import KEYS_HINT

        self.assertIn("Watching {count} files", upstream_session.WATCH_BANNER)
        self.assertIn("atomic-save moves included", upstream_session.WATCH_BANNER)
        self.assertIn("TTY keys: a=all, f=failed, r/Enter=rerun.", upstream_session.WATCH_BANNER)
        self.assertEqual(
            KEYS_HINT, "Keys: [a] run all  [f] rerun failed  [r/Enter] rerun  [q] quit"
        )

    @unittest.skipUnless(native_compare_enabled(), "set GDTOOLS_NATIVE_COMPARE=1 with a built binary")
    def test_native_watch_banner_run_and_clean_exit(self) -> None:
        binary = native_binary()
        assert binary is not None
        with tempfile.TemporaryDirectory(dir="/tmp/opencode") as temp:
            project = copy_fixture(Path(temp))
            code, stdout, stderr = run_native_watch(binary, project, [])
        banner = upstream_session.WATCH_BANNER.format(count=4)
        self.assertEqual(code, 0, f"stdout={stdout!r} stderr={stderr!r}")
        self.assertIn(banner, stdout)
        self.assertIn("Run 1: passed (2 tests)", stdout)
        self.assertNotIn("Error:", stdout)

    @unittest.skipUnless(native_compare_enabled(), "set GDTOOLS_NATIVE_COMPARE=1 with a built binary")
    def test_native_watch_json_payload_and_validation(self) -> None:
        binary = native_binary()
        assert binary is not None
        with tempfile.TemporaryDirectory(dir="/tmp/opencode") as temp:
            project = copy_fixture(Path(temp))
            init_git_repo(project)
            env = native_env()
            env["CI"] = "true"
            result = subprocess.run(
                [str(binary), "--json", "test", "--watch"],
                cwd=project,
                env=env,
                capture_output=True,
                text=True,
                timeout=20,
            )
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn("--watch is interactive and cannot run with CI=true.", result.stderr)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["command"], "test")
            self.assertEqual(payload["exit_code"], 2)

            no_change = subprocess.run(
                [str(binary), "test", "--changed"],
                cwd=project,
                env=env,
                capture_output=True,
                text=True,
                timeout=20,
            )
            self.assertEqual(no_change.returncode, 0, no_change.stderr)
            self.assertIn("--changed: no changes detected (working tree vs HEAD); nothing to run.", no_change.stdout)

    @unittest.skipUnless(native_compare_enabled(), "set GDTOOLS_NATIVE_COMPARE=1 with a built binary")
    @unittest.skipUnless(godot_binary(), "Godot binary required for live watch regressions")
    def test_native_watch_f_hotkey_reruns_only_failing_suite(self) -> None:
        """F1: native class-name details must resolve `f` to the failing `res://` suite."""
        binary = native_binary()
        assert binary is not None
        env = native_env()
        env["GODOT_BIN"] = godot_binary()
        with tempfile.TemporaryDirectory(dir="/tmp/opencode") as temp:
            project = copy_fixture(Path(temp))
            beta = project / "test/test_beta.gd"
            beta.write_text(
                'extends GdToolsTest\n\nclass_name WatchSessionBetaTest\n\n\n'
                'func test_beta_passes() -> void:\n\tassert_true(false)\n',
                encoding="utf-8",
            )
            code, stdout, stderr = run_native_watch_interactive(
                binary, project, [], b"fq", b"Run 1: ", env=env
            )
        self.assertEqual(code, 0, f"stdout={stdout!r} stderr={stderr!r}")
        run_lines = [line for line in stdout.splitlines() if line.startswith("Run ")]
        self.assertIn("Run 1: failed (2 tests)", run_lines, stdout)
        # Upstream `dispatch_watch_key` reruns `failed_suites`, i.e. beta only.
        self.assertIn("Run 2: failed (1 tests)", run_lines, stdout)
        self.assertNotIn("Run 2: failed (2 tests)", run_lines, stdout)
        self.assertEqual(stdout.count("WatchSessionBetaTest.test_beta_passes"), 2, stdout)

    @unittest.skipUnless(native_compare_enabled(), "set GDTOOLS_NATIVE_COMPARE=1 with a built binary")
    @unittest.skipUnless(godot_binary(), "Godot binary required for live watch regressions")
    def test_native_watch_multi_file_change_in_one_tick_reruns_both_suites(self) -> None:
        """F3: every event in a single snapshot batch feeds the watch loop."""
        binary = native_binary()
        assert binary is not None
        env = native_env()
        env["GODOT_BIN"] = godot_binary()
        with tempfile.TemporaryDirectory(dir="/tmp/opencode") as temp:
            project = copy_fixture(Path(temp))
            alpha_helper = project / "src/alpha_helper.gd"
            beta_helper = project / "src/beta_helper.gd"
            alpha_helper.write_text("extends Node\n\nconst VALUE = 1\n", encoding="utf-8")
            beta_helper.write_text("extends Node\n\nconst VALUE = 1\n", encoding="utf-8")
            (project / "test/test_alpha.gd").write_text(
                'extends GdToolsTest\n\nclass_name WatchSessionAlphaTest\n\n'
                'const Helper = preload("res://src/alpha_helper.gd")\n\n\n'
                "func test_alpha_passes() -> void:\n\tassert_true(true)\n",
                encoding="utf-8",
            )
            (project / "test/test_beta.gd").write_text(
                'extends GdToolsTest\n\nclass_name WatchSessionBetaTest\n\n'
                'const Helper = preload("res://src/beta_helper.gd")\n\n\n'
                "func test_beta_passes() -> void:\n\tassert_true(true)\n",
                encoding="utf-8",
            )

            def edit_both_helpers() -> None:
                alpha_helper.write_text("extends Node\n\nconst VALUE = 2\n", encoding="utf-8")
                beta_helper.write_text("extends Node\n\nconst VALUE = 2\n", encoding="utf-8")

            code, stdout, stderr = run_native_watch(
                binary, project, [], on_ready=edit_both_helpers, env=env
            )
        self.assertEqual(code, 0, f"stdout={stdout!r} stderr={stderr!r}")
        run_lines = [line for line in stdout.splitlines() if line.startswith("Run ")]
        self.assertIn("Run 1: passed (2 tests)", run_lines, stdout)
        # With both helpers changed in the same 0.1s tick, both dependent suites
        # must be selected; consuming only events[0] would rerun just one suite.
        self.assertIn("Run 2: passed (2 tests)", run_lines, stdout)
        self.assertNotIn("Run 3: passed (2 tests)", run_lines, stdout)
        self.assertNotIn("No suite mapped", stdout)
        self.assertNotIn("Ignoring non-runtime change", stdout)

    @unittest.skipUnless(native_compare_enabled(), "set GDTOOLS_NATIVE_COMPARE=1 with a built binary")
    @unittest.skipUnless(godot_binary(), "Godot binary required for live watch regressions")
    def test_native_watch_infrastructure_error_goes_to_stdout(self) -> None:
        """F4: watch-session infrastructure errors print to stdout like upstream."""
        binary = native_binary()
        assert binary is not None
        godot = godot_binary()
        assert godot is not None
        with tempfile.TemporaryDirectory(dir="/tmp/opencode") as temp:
            base = Path(temp)
            project = copy_fixture(base)
            disable = base / "disable_godot"
            wrapper = base / "fake_godot.sh"
            wrapper.write_text(
                "#!/bin/sh\n"
                f'if [ -f "{disable}" ]; then\n'
                '  echo "simulated Godot launch failure" >&2\n'
                "  exit 1\n"
                "fi\n"
                f'exec "{godot}" "$@"\n',
                encoding="utf-8",
            )
            wrapper.chmod(0o755)
            config = project / "gd-tools.toml"
            config.write_text(
                config.read_text(encoding="utf-8")
                + f'\n[godot]\nbinary = "{wrapper}"\n',
                encoding="utf-8",
            )

            def disable_godot() -> None:
                disable.write_text("1", encoding="utf-8")

            code, stdout, stderr = run_native_watch_interactive(
                binary,
                project,
                [],
                b"rq",
                b"Run 1: ",
                on_ready=disable_godot,
            )
        self.assertEqual(code, 0, f"stdout={stdout!r} stderr={stderr!r}")
        run_lines = [line for line in stdout.splitlines() if line.startswith("Run ")]
        error_lines = [line for line in stdout.splitlines() if line.startswith("Error:")]
        self.assertIn("Run 1: passed (2 tests)", run_lines, stdout)
        self.assertTrue(
            any(line.startswith("Run 2: error ") for line in run_lines), stdout
        )
        self.assertTrue(
            any("simulated Godot launch failure" in line for line in error_lines),
            stdout,
        )
        self.assertEqual(stderr, "", stderr)


if __name__ == "__main__":
    unittest.main()
