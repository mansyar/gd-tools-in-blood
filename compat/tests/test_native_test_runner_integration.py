"""GODOT_BIN-gated end-to-end tests for the native ``gdtools test`` command.

Most tests run the built Blood binary against a temp copy of
``compat/fixtures/native_test_project/`` with a real Godot engine, so generated
addons, imports, logs and artifacts never touch the repository. Every scenario
starts without an ``addons/`` directory and relies on the CLI's own managed
addon sync; nothing is pre-staged by this harness. They are skipped unless
``GODOT_BIN`` points at a supported Godot 4.5+ binary.

The import and preflight interrupt scenarios point ``GODOT_BIN`` at the stub
engine below instead. The stub records its arguments and then blocks, which
makes those two phases interruptible deterministically: the real engine's
startup is fast enough that a signal could race the phase boundary, while the
stub holds the child open until the harness confirms it reached the phase
under test.
"""

from __future__ import annotations

import hashlib
import json
import os
import signal
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

from gdtools_oracle import paths

try:
    from .support import copy_native_test_project
except ImportError:
    from support import copy_native_test_project

GODOT_BIN = os.environ.get("GODOT_BIN")

# Built by `cd blood && blood build gdtools.main -o .blood/bin/gdtools`.
NATIVE_BINARY = Path("blood") / ".blood" / "bin" / "gdtools"

ADDON_RELATIVE_DIR = Path("addons") / "gd-tools-test"
COVERAGE_ADDON_RELATIVE_DIR = Path("addons") / "gd-tools-coverage"

# Pinned snapshot digests for the coverage addon that the native test runner
# preloads (`res://addons/gd-tools-coverage/coverage_core.gd`). The CLI deploys
# both managed addons from generated Blood assets.
COVERAGE_ADDON_EXPECTATIONS = {
    "coverage.gd": {
        "sha256": (
            "4c991eb3035c85e6dcb010a9502a0b2f1a13e4f1be12d922fb7fffd9fc24d237"
        ),
        "size": 21634,
    },
    "coverage_core.gd": {
        "sha256": (
            "227aece5e13b9bfd7696588ac1212ee22bc31d571c1a362813c218c882c35914"
        ),
        "size": 22301,
    },
}

# The Blood runtime stamps its own package version, which the upstream addon
# ships as `1.0.0`; the comparator pins the same marker for both addons.
ADDON_VERSION_MARKER = "0.1.0\n"

RUN_TIMEOUT = 300

# Stub engine for the import/preflight interrupt scenarios. It answers the
# `--version` probe like a supported Godot, records the arguments of every other
# invocation in ``GD_TOOLS_FAKE_TRACE`` and blocks in the phase selected by
# ``GD_TOOLS_FAKE_IMPORT_WAIT`` / ``GD_TOOLS_FAKE_SCRIPT_WAIT``.
STUB_ENGINE_SCRIPT = """#!/bin/sh
case " $* " in
  *" --version "*) printf '4.8.1.stable.official.stub\\n'; exit 0 ;;
esac
printf '%s\\n' "$*" >> "$GD_TOOLS_FAKE_TRACE"
case " $* " in
  *" --import "*)
    if [ "$GD_TOOLS_FAKE_IMPORT_WAIT" = "1" ]; then sleep 30; fi
    ;;
  *)
    if [ "$GD_TOOLS_FAKE_SCRIPT_WAIT" = "1" ]; then sleep 30; fi
    ;;
esac
exit 0
"""


def _environment() -> dict[str, str]:
    """Environment for a native run: real engine, color and updates off."""
    environment = dict(os.environ)
    environment["GODOT_BIN"] = GODOT_BIN or ""
    environment["GD_TOOLS_NO_UPDATE_CHECK"] = "1"
    environment["NO_COLOR"] = "1"
    environment["COLUMNS"] = "10000"
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    return environment


@unittest.skipUnless(GODOT_BIN, "GODOT_BIN is not set")
class NativeTestRunnerIntegrationTests(unittest.TestCase):
    """End-to-end coverage of ``gdtools test`` over the native fixture."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.repo_root = paths.installed_repo_root()
        cls.binary = cls.repo_root / NATIVE_BINARY
        if not cls.binary.is_file() or not os.access(cls.binary, os.X_OK):
            raise AssertionError(
                f"native binary is not built at {cls.binary}; run "
                "'cd blood && blood build gdtools.main -o .blood/bin/gdtools'"
            )
        cls.env = _environment()

    def setUp(self) -> None:
        self._temp = tempfile.TemporaryDirectory(prefix="gdtools-native-")
        self.addCleanup(self._temp.cleanup)
        self.project = copy_native_test_project(
            self.repo_root, Path(self._temp.name) / "project"
        )

    # -- helpers ---------------------------------------------------------

    def assert_managed_addons_synced(self) -> None:
        """Assert both managed addons were deployed byte-identically."""
        addon_dir = self.project / ADDON_RELATIVE_DIR
        coverage_dir = self.project / COVERAGE_ADDON_RELATIVE_DIR
        self.assertTrue(addon_dir.is_dir(), f"missing {addon_dir}")
        self.assertTrue(coverage_dir.is_dir(), f"missing {coverage_dir}")
        for directory in (addon_dir, coverage_dir):
            self.assertEqual(
                (directory / "_version.txt").read_text(encoding="utf-8"),
                ADDON_VERSION_MARKER,
            )

        expectations = self.addon_expectations()
        self.assertTrue(expectations)
        for relative, spec in expectations.items():
            with self.subTest(relative=relative):
                payload = (self.project / relative).read_bytes()
                self.assertEqual(len(payload), spec["size"])
                self.assertEqual(
                    hashlib.sha256(payload).hexdigest(), spec["sha256"]
                )
        for name, spec in COVERAGE_ADDON_EXPECTATIONS.items():
            relative = COVERAGE_ADDON_RELATIVE_DIR / name
            with self.subTest(relative=str(relative)):
                path = self.project / relative
                self.assertTrue(path.is_file(), f"missing {path}")
                payload = path.read_bytes()
                self.assertEqual(len(payload), spec["size"])
                self.assertEqual(
                    hashlib.sha256(payload).hexdigest(), spec["sha256"]
                )

    def run_command(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [str(self.binary), *args],
            cwd=self.project,
            env=self.env,
            capture_output=True,
            text=True,
            timeout=RUN_TIMEOUT,
        )

    def envelope(self, result: subprocess.CompletedProcess) -> dict:
        return json.loads(result.stdout)

    def run_data(self, result: subprocess.CompletedProcess) -> dict:
        return self.envelope(result)["data"]

    def junit_text(self, relative: str = ".gd-tools/results.xml") -> str:
        return (self.project / relative).read_text(encoding="utf-8")

    def addon_expectations(self) -> dict:
        baseline_file = (
            self.repo_root
            / "compat"
            / "goldens"
            / "test_runner"
            / "baseline.json"
        )
        baseline = json.loads(baseline_file.read_text(encoding="utf-8"))
        return {
            relative: spec
            for relative, spec in baseline["addon_files"].items()
            if relative.endswith(".gd")
        }

    def godot_processes(self) -> list[str]:
        """Command lines of live engine processes started from GODOT_BIN."""
        target = Path(GODOT_BIN).resolve() if GODOT_BIN else None
        found: list[str] = []
        if target is None:
            return found
        for entry in Path("/proc").iterdir():
            if not entry.name.isdigit():
                continue
            try:
                executable = os.readlink(entry / "exe")
            except OSError:
                continue
            if Path(executable) != target:
                continue
            try:
                raw = (entry / "cmdline").read_bytes()
            except OSError:
                raw = b""
            command = raw.replace(b"\0", b" ").decode("utf-8", "replace").strip()
            found.append(command or executable)
        return found

    def assert_no_godot_processes(self) -> None:
        deadline = time.monotonic() + 5.0
        found = self.godot_processes()
        while found and time.monotonic() < deadline:
            time.sleep(0.1)
            found = self.godot_processes()
        self.assertEqual(found, [], "the engine process tree outlived the run")

    def write_slow_suite(self) -> None:
        """Add a suite that runs long enough to interrupt deterministically."""
        source = (
            "extends GdToolsTest\n"
            "\n"
            "class_name SlowSuite\n"
            "\n"
            'const TAGS = ["slow"]\n'
            "\n"
            "\n"
            "func test_slow() -> void:\n"
            "\tOS.delay_msec(15000)\n"
        )
        (self.project / "test" / "slow_suite.gd").write_text(source, encoding="utf-8")

    def wait_for_suite_process(self, suite_name: str, timeout: float = 120.0) -> int | None:
        """Wait until an engine child is running the named suite.

        The runner child is exported with ``GD_TOOLS_SUITE_NAME=<suite>``, so polling
        ``/proc`` for that marker identifies the execution phase deterministically
        instead of racing a fixed sleep against engine startup.
        """
        target = Path(GODOT_BIN).resolve() if GODOT_BIN else None
        marker = f"GD_TOOLS_SUITE_NAME={suite_name}".encode("utf-8")
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            for entry in Path("/proc").iterdir():
                if not entry.name.isdigit():
                    continue
                try:
                    if Path(os.readlink(entry / "exe")) != target:
                        continue
                    environment = (entry / "environ").read_bytes().split(b"\0")
                except OSError:
                    continue
                if marker in environment:
                    return int(entry.name)
            time.sleep(0.1)
        return None

    def install_stub_engine(self) -> tuple[Path, Path]:
        """Write the stub engine and return it with its argument trace path.

        The stub answers the ``--version`` probe like a supported Godot and, for
        every other invocation, appends its arguments to the trace file before
        blocking, so the import and preflight phases are observable without
        racing engine startup.
        """
        binary = Path(self._temp.name) / "stub-godot"
        binary.write_text(STUB_ENGINE_SCRIPT, encoding="utf-8")
        binary.chmod(0o755)
        return binary, Path(self._temp.name) / "stub-godot-trace.txt"

    def stub_environment(
        self,
        binary: Path,
        trace: Path,
        *,
        import_wait: bool = False,
        script_wait: bool = False,
    ) -> dict[str, str]:
        """Environment that points ``gdtools`` at the stub engine."""
        environment = _environment()
        environment["GODOT_BIN"] = str(binary)
        environment["GD_TOOLS_FAKE_TRACE"] = str(trace)
        environment["GD_TOOLS_FAKE_IMPORT_WAIT"] = "1" if import_wait else "0"
        environment["GD_TOOLS_FAKE_SCRIPT_WAIT"] = "1" if script_wait else "0"
        return environment

    def stub_trace_lines(self, trace: Path) -> list[str]:
        """Arguments of every stub-engine invocation so far, oldest first."""
        if not trace.exists():
            return []
        return trace.read_text(encoding="utf-8").splitlines()

    def wait_for_stub_engine(
        self, trace: Path, phase: str, count: int, timeout: float = 120.0
    ) -> None:
        """Wait until the stub blocks in ``phase`` on its ``count``-th call.

        The stub records its arguments *before* blocking, so the phase under
        test is confirmed deterministically instead of racing a fixed sleep.
        """
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            lines = self.stub_trace_lines(trace)
            if len(lines) >= count and phase in lines[count - 1]:
                return
            time.sleep(0.05)
        self.fail(
            f"the stub engine never reached the {phase!r} phase: "
            f"{self.stub_trace_lines(trace)!r}"
        )

    def stub_engine_processes(self, marker: str) -> list[str]:
        """Command lines of live stub-engine processes carrying ``marker``."""
        wanted = marker.encode("utf-8")
        found: list[str] = []
        for entry in Path("/proc").iterdir():
            if not entry.name.isdigit():
                continue
            try:
                environment = (entry / "environ").read_bytes().split(b"\0")
                command = (entry / "cmdline").read_bytes()
            except OSError:
                continue
            if wanted not in environment:
                continue
            found.append(
                command.replace(b"\0", b" ").decode("utf-8", "replace").strip()
            )
        return found

    def assert_no_stub_engine_processes(self, marker: str) -> None:
        deadline = time.monotonic() + 5.0
        found = self.stub_engine_processes(marker)
        while found and time.monotonic() < deadline:
            time.sleep(0.1)
            found = self.stub_engine_processes(marker)
        self.assertEqual(found, [], "the stub engine process tree outlived the run")

    def assert_interrupted_run(
        self, process: subprocess.Popen, stdout: str, stderr: str
    ) -> dict:
        """Assert the shared interrupt contract for an interrupted ``test`` run."""
        self.assertEqual(
            process.returncode, 130, f"stdout={stdout!r} stderr={stderr!r}"
        )
        self.assertIn("Test run interrupted", stderr)

        envelope = json.loads(stdout)
        self.assertEqual(envelope["schema_version"], 1)
        self.assertEqual(envelope["command"], "test")
        self.assertFalse(envelope["ok"])
        self.assertEqual(envelope["exit_code"], 130)
        self.assertEqual(envelope["errors"][0]["code"], "CommandError")
        self.assertEqual(envelope["data"]["status"], "interrupted")
        self.assertFalse(
            (self.project / ".gd-tools" / "results.xml").exists(),
            "an interrupted run must not leave a JUnit report behind",
        )
        return envelope

    # -- tests -----------------------------------------------------------

    def test_interrupt_during_execution_exits_130_and_kills_the_engine(self):
        self.write_slow_suite()
        process = subprocess.Popen(
            [
                str(self.binary),
                "--json",
                "test",
                "--test-timeout",
                "60",
                "--isolate=suite",
            ],
            cwd=self.project,
            env=self.env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            start_new_session=True,
        )
        try:
            engine = self.wait_for_suite_process("SlowSuite")
            self.assertIsNotNone(engine, "the slow suite never reached execution")
            process.send_signal(signal.SIGINT)
            stdout, stderr = process.communicate(timeout=RUN_TIMEOUT)
        finally:
            if process.poll() is None:
                process.kill()
                stdout, stderr = process.communicate()

        self.assertEqual(
            process.returncode, 130, f"stdout={stdout!r} stderr={stderr!r}"
        )
        self.assertIn("Test run interrupted", stderr)

        envelope = json.loads(stdout)
        self.assertEqual(envelope["schema_version"], 1)
        self.assertEqual(envelope["command"], "test")
        self.assertFalse(envelope["ok"])
        self.assertEqual(envelope["exit_code"], 130)
        self.assertEqual(envelope["data"]["status"], "interrupted")
        self.assertFalse(
            (self.project / ".gd-tools" / "results.xml").exists(),
            "an interrupted run must not leave a JUnit report behind",
        )
        self.assert_no_godot_processes()

    def test_default_run_reports_failures_and_writes_the_default_junit(self):
        result = self.run_command("--json", "test")

        self.assertEqual(result.returncode, 1)
        self.assertEqual(len(result.stdout.splitlines()), 1)
        self.assertTrue(result.stderr, "human output must go to stderr")

        envelope = self.envelope(result)
        self.assertEqual(envelope["schema_version"], 1)
        self.assertEqual(envelope["command"], "test")
        self.assertFalse(envelope["ok"])
        self.assertEqual(envelope["exit_code"], 1)
        self.assertEqual(
            envelope["errors"][0]["code"],
            "TestFailureError",
        )

        data = envelope["data"]
        self.assertEqual(data["status"], "failed")
        self.assertEqual(data["total"], 12)
        self.assertEqual(data["passed"], 8)
        self.assertEqual(data["failed"], 2)
        self.assertEqual(data["skipped"], 2)
        self.assertNotIn("Compile Error", result.stderr)
        self.assertNotIn("Failed to compile dep", result.stderr)
        self.assertIsNone(data["coverage_data_path"])
        artifact_index = data["artifact_index_path"]
        self.assertIsNotNone(artifact_index)
        self.assertRegex(
            artifact_index,
            r"/\.gd-tools/artifacts/[0-9a-f]{32}/artifacts\.json$",
        )
        self.assertTrue(Path(artifact_index).is_file())
        self.assertIn(
            f'<property name="artifact_index" value="{artifact_index}" />',
            self.junit_text(),
        )
        self.assertEqual(
            envelope["errors"][0]["message"], f"{data['failed']} test(s) failed"
        )
        failures = {
            f"{entry['suite']}.{entry['test']}": entry for entry in data["failures"]
        }
        self.assertIn("PassFailSkipSuite.test_fails", failures)
        self.assertIn(
            "intentional fixture failure",
            failures["PassFailSkipSuite.test_fails"]["message"],
        )
        self.assertIn("PerTestTimeoutSuite.test_times_out", failures)

        default_report = self.project / ".gd-tools" / "results.xml"
        self.assertEqual(Path(data["junit_xml_path"]), default_report)
        report = self.junit_text()
        self.assertIn('<testsuite name="gd-tools-native"', report)
        self.assertIn("<failure", report)
        self.assertIn("<skipped", report)
        self.assertIn("PassFailSkipSuite", result.stderr)

    def test_fresh_project_without_addons_runs_suites_and_deploys_both_addons(self):
        self.assertFalse(
            (self.project / "addons").exists(),
            "the fixture copy must start without pre-staged addons",
        )

        result = self.run_command("--json", "test", "--tag", "ordering")

        self.assertEqual(
            result.returncode,
            0,
            f"stdout={result.stdout!r} stderr={result.stderr!r}",
        )
        self.assertNotIn("Compile Error", result.stderr)
        self.assertNotIn("Failed to compile dep", result.stderr)
        envelope = self.envelope(result)
        self.assertTrue(envelope["ok"])
        self.assertEqual(envelope["errors"], [])
        data = envelope["data"]
        self.assertEqual(data["status"], "passed")
        self.assertEqual(data["total"], 2)
        self.assertEqual(data["passed"], 2)
        self.assertEqual(data["failed"], 0)
        self.assertEqual(data["skipped"], 0)
        self.assertEqual(data["failures"], [])
        self.assert_managed_addons_synced()

    def test_addon_sync_deploys_byte_identical_assets(self):
        result = self.run_command("--json", "test", "--tag", "ordering")

        self.assertEqual(result.returncode, 0)
        self.assert_managed_addons_synced()

    def test_tag_filter_runs_only_matching_suites_in_engine_order(self):
        result = self.run_command("--json", "test", "--tag", "ordering")

        self.assertEqual(result.returncode, 0)
        envelope = self.envelope(result)
        self.assertTrue(envelope["ok"])
        self.assertEqual(envelope["errors"], [])

        data = envelope["data"]
        self.assertEqual(data["status"], "passed")
        self.assertEqual(data["total"], 2)
        self.assertEqual(data["passed"], 2)
        self.assertEqual(data["failed"], 0)
        self.assertEqual(data["failures"], [])

        report = self.junit_text()
        self.assertLess(
            report.index('classname="OrderingAlphaSuite"'),
            report.index('classname="OrderingBetaSuite"'),
        )

    def test_suite_and_parameterized_test_selectors_narrow_the_run(self):
        result = self.run_command(
            "--json",
            "test",
            "--suite",
            "ParameterizedSelectorSuite",
            "--test",
            "test_ranked[1-admin]",
        )

        self.assertEqual(result.returncode, 0)
        data = self.run_data(result)
        self.assertEqual(data["status"], "passed")
        self.assertGreaterEqual(data["total"], 1)
        self.assertEqual(data["passed"], data["total"])
        self.assertEqual(data["failed"], 0)

        report = self.junit_text()
        self.assertIn("ParameterizedSelectorSuite", report)
        self.assertNotIn("PassFailSkipSuite", report)

    def test_skip_status_is_reported_as_skipped_not_failed(self):
        result = self.run_command(
            "--json", "test", "--suite", "PassFailSkipSuite", "--test", "test_skips"
        )

        self.assertEqual(result.returncode, 0)
        envelope = self.envelope(result)
        self.assertTrue(envelope["ok"])

        data = envelope["data"]
        self.assertEqual(data["status"], "passed")
        self.assertEqual(data["total"], 1)
        self.assertEqual(data["skipped"], 1)
        self.assertEqual(data["failed"], 0)
        self.assertEqual(data["failures"], [])

        self.assertIn("<skipped", self.junit_text())

    def test_retry_flaky_test_passes_and_is_reported_as_flaky(self):
        result = self.run_command("--json", "test", "--suite", "RetryFlakySuite")

        self.assertEqual(result.returncode, 0)
        data = self.run_data(result)
        self.assertEqual(data["status"], "passed")
        self.assertEqual(data["total"], 1)
        self.assertEqual(data["passed"], 1)
        self.assertEqual(data["failed"], 0)

        self.assertIn("Flaky tests (1):", result.stderr)
        self.assertIn(
            "RetryFlakySuite.test_recovers_on_retry passed on attempt 2",
            result.stderr,
        )
        self.assertIn("    first attempt fails", result.stderr)

        report = self.junit_text()
        self.assertIn('<property name="flaky" value="true" />', report)
        self.assertIn('<property name="attempts" value="2" />', report)

    def test_per_test_timeout_fails_the_run_and_leaves_no_engine_processes(self):
        result = self.run_command("--json", "test", "--suite", "PerTestTimeoutSuite")

        self.assertEqual(result.returncode, 1)
        data = self.run_data(result)
        self.assertEqual(data["status"], "failed")
        self.assertEqual(data["failed"], 1)
        self.assertEqual(data["failures"][0]["test"], "test_times_out")
        self.assertLess(data["duration"], 60.0)

        self.assert_no_godot_processes()

    def test_lifecycle_hooks_run_in_order_around_the_test(self):
        result = self.run_command("--json", "test", "--tag", "lifecycle")

        self.assertEqual(result.returncode, 0)
        data = self.run_data(result)
        self.assertEqual(data["status"], "passed")
        self.assertEqual(data["total"], 1)

        lifecycle_log = (self.project / "lifecycle.log").read_text(
            encoding="utf-8"
        )
        self.assertEqual(
            lifecycle_log.splitlines(),
            [
                "before_all",
                "before_each",
                "test_lifecycle_pass",
                "after_each",
                "after_all",
            ],
        )

    def test_junit_xml_option_resolves_against_the_working_directory(self):
        result = self.run_command(
            "--json", "test", "--tag", "extended", "--junit-xml", "out/report.xml"
        )

        self.assertEqual(result.returncode, 0)
        data = self.run_data(result)
        expected = self.project / "out" / "report.xml"
        self.assertEqual(Path(data["junit_xml_path"]), expected)
        self.assertTrue(expected.is_file())
        self.assertIn('tests="1"', self.junit_text("out/report.xml"))

    def test_no_exit_code_reports_a_failure_without_failing_the_process(self):
        result = self.run_command(
            "--json", "test", "--tag", "smoke", "--no-exit-code"
        )

        self.assertEqual(result.returncode, 0)
        envelope = self.envelope(result)
        self.assertTrue(envelope["ok"])
        self.assertEqual(envelope["errors"], [])

        data = envelope["data"]
        self.assertEqual(data["status"], "failed")
        self.assertEqual(data["passed"], 1)
        self.assertEqual(data["failed"], 1)
        self.assertEqual(data["skipped"], 2)

    def test_human_output_without_json_is_printed_on_stdout(self):
        result = self.run_command("test", "--tag", "extended")

        self.assertEqual(result.returncode, 0)
        self.assertIn("Test Results", result.stdout)
        self.assertIn("┃ Total ┃ Passed ┃ Failed ┃ Skipped ┃ Duration ┃", result.stdout)
        self.assertIn("[OK] All 1 test(s) passed.", result.stdout)
        self.assertNotIn("schema_version", result.stdout)

    def test_missing_engine_binary_is_an_infrastructure_error(self):
        environment = dict(self.env)
        environment["GODOT_BIN"] = str(self.project / "missing-godot")
        result = subprocess.run(
            [str(self.binary), "--json", "test"],
            cwd=self.project,
            env=environment,
            capture_output=True,
            text=True,
            timeout=RUN_TIMEOUT,
        )

        self.assertEqual(result.returncode, 2)
        envelope = self.envelope(result)
        self.assertFalse(envelope["ok"])
        self.assertEqual(envelope["exit_code"], 2)
        self.assertEqual(envelope["data"]["status"], "error")
        self.assertTrue(envelope["errors"])
        self.assertIn("Error: ", result.stderr)

    def test_interrupt_during_import_exits_130_and_skips_the_rest_of_the_run(self):
        binary, trace = self.install_stub_engine()
        environment = self.stub_environment(binary, trace, import_wait=True)
        process = subprocess.Popen(
            [str(self.binary), "--json", "test"],
            cwd=self.project,
            env=environment,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            start_new_session=True,
        )
        try:
            self.wait_for_stub_engine(trace, "--import", 1)
            process.send_signal(signal.SIGINT)
            stdout, stderr = process.communicate(timeout=RUN_TIMEOUT)
        finally:
            if process.poll() is None:
                process.kill()
                stdout, stderr = process.communicate()

        self.assert_interrupted_run(process, stdout, stderr)

        # The run stopped inside the import: no preflight, no suite dispatch.
        lines = self.stub_trace_lines(trace)
        self.assertEqual(len(lines), 1, lines)
        self.assertIn("--import", lines[0])
        self.assert_no_stub_engine_processes(f"GD_TOOLS_FAKE_TRACE={trace}")

    def test_interrupt_during_preflight_exits_130_and_skips_the_suites(self):
        binary, trace = self.install_stub_engine()
        environment = self.stub_environment(binary, trace, script_wait=True)
        process = subprocess.Popen(
            [str(self.binary), "--json", "test"],
            cwd=self.project,
            env=environment,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            start_new_session=True,
        )
        try:
            self.wait_for_stub_engine(trace, "--script", 2)
            process.send_signal(signal.SIGINT)
            stdout, stderr = process.communicate(timeout=RUN_TIMEOUT)
        finally:
            if process.poll() is None:
                process.kill()
                stdout, stderr = process.communicate()

        self.assert_interrupted_run(process, stdout, stderr)

        # Import and preflight were dispatched; the interrupt stopped the run
        # before any suite reached the engine.
        lines = self.stub_trace_lines(trace)
        self.assertEqual(len(lines), 2, lines)
        self.assertIn("--import", lines[0])
        self.assertIn("gd_tools_test_preflight.gd", lines[1])
        for line in lines:
            self.assertNotIn("res://test/", line)
        self.assert_no_stub_engine_processes(f"GD_TOOLS_FAKE_TRACE={trace}")


if __name__ == "__main__":
    unittest.main()
