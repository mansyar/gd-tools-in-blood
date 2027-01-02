"""Unit tests for perf_eval binary provisioning and pinned workloads."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from gdtools_oracle import perf_eval, perf_workloads
from gdtools_oracle.perf_eval import (
    DEFAULT_WORKLOADS,
    RSS_CAVEATS,
    RSS_UNAVAILABLE,
    InvocationMeasurement,
    PerfConfigError,
)


def _measurement(
    argv: list[str],
    cwd: str,
    exit_code: int = 0,
    stdout: str = "{}",
    files: int = 1,
) -> InvocationMeasurement:
    """Return a deterministic InvocationMeasurement for mocked runs."""
    return InvocationMeasurement(
        argv=tuple(argv),
        cwd=cwd,
        exit_code=exit_code,
        elapsed_seconds=0.001,
        peak_rss_bytes=None,
        rss_measurement=RSS_UNAVAILABLE,
        rss_caveat=RSS_CAVEATS[RSS_UNAVAILABLE],
        stdout=stdout,
        stderr="",
        files=files,
    )


class WorkloadManifestTests(unittest.TestCase):
    """Validate the six pinned workload definitions."""

    def test_manifest_has_six_pinned_workloads(self) -> None:
        document = perf_workloads.load_workloads()
        workloads = document["workloads"]
        self.assertEqual(tuple(workloads), DEFAULT_WORKLOADS)
        self.assertEqual(document["schema_version"], "1.0")
        self.assertEqual(document["defaults"]["corpus_seed"], 20270101)
        for name, spec in workloads.items():
            with self.subTest(workload=name):
                self.assertIn(spec["driver"], ("cli", "parse"))
                self.assertGreater(int(spec["files"]), 0)
                self.assertTrue(spec["argv"])
                self.assertEqual(
                    spec["input"]["kind"] in ("corpus", "fixture"), True
                )
        self.assertEqual(workloads["coverage"]["input"]["kind"], "fixture")
        self.assertTrue(
            (perf_workloads.ROOT / workloads["coverage"]["input"]["path"])
            .is_dir()
        )
        for name in ("test", "check"):
            self.assertTrue(workloads[name]["stage_addons"])
            self.assertTrue(workloads[name]["requires_godot"])

    def test_unknown_workload_raises(self) -> None:
        with self.assertRaises(PerfConfigError):
            perf_workloads.workload_spec("unknown")

    def test_missing_manifest_raises(self) -> None:
        with self.assertRaises(PerfConfigError):
            perf_workloads.load_workloads(
                Path(tempfile.gettempdir()) / "no-such-workloads.json"
            )


class WorkloadArgvTests(unittest.TestCase):
    """Verify argv construction and cold cache bypass."""

    def setUp(self) -> None:
        self.workloads = perf_workloads.load_workloads()["workloads"]

    def test_cold_inserts_no_cache_only_when_supported(self) -> None:
        spec = self.workloads["lint"]
        self.assertEqual(
            perf_workloads.workload_argv(spec, ".", mode="warm"),
            ["lint", "--report-format", "json", "scripts"],
        )
        self.assertEqual(
            perf_workloads.workload_argv(spec, ".", mode="cold"),
            ["lint", "--no-cache", "--report-format", "json", "scripts"],
        )
        parse = self.workloads["parse"]
        self.assertEqual(
            perf_workloads.workload_argv(parse, ".", mode="cold"),
            ["--batch"],
        )

    def test_parse_glob_expands_sorted_script_paths(self) -> None:
        spec = self.workloads["parse"]
        with tempfile.TemporaryDirectory() as temporary:
            scripts = Path(temporary) / "scripts"
            scripts.mkdir()
            for name in ("b.gd", "a.gd"):
                (scripts / name).write_text("pass\n", encoding="utf-8")
            argv = perf_workloads.workload_argv(spec, temporary, mode="cold")
            self.assertEqual(
                argv, ["--batch", "scripts/a.gd", "scripts/b.gd"]
            )


class InputPreparationTests(unittest.TestCase):
    """Verify identical, seeded, and pinned workload inputs."""

    def setUp(self) -> None:
        self.workloads = perf_workloads.load_workloads()["workloads"]

    def test_corpus_digest_matches_pinned_manifest(self) -> None:
        manifest = perf_eval.load_corpus_manifest(
            perf_workloads.ROOT / perf_eval.CORPUS_MANIFEST_PATH
        )
        spec = self.workloads["lint"]
        with tempfile.TemporaryDirectory() as temporary:
            perf_workloads.prepare_input(spec, temporary)
            expected = manifest["corpora"]["200"]["digest"]
            files = perf_eval.build_corpus_files(
                200, seed=perf_eval.CORPUS_SEED
            )
            self.assertEqual(perf_eval.corpus_digest(files), expected)
            on_disk = [
                path for path in Path(temporary).rglob("*") if path.is_file()
            ]
            self.assertEqual(len(on_disk), 203)
            self.assertEqual(
                sum(1 for path in on_disk if path.suffix == ".gd"), 201
            )

    def test_fixture_copies_planner_outputs(self) -> None:
        spec = self.workloads["coverage"]
        with tempfile.TemporaryDirectory() as temporary:
            perf_workloads.prepare_input(spec, temporary)
            root = Path(temporary)
            self.assertTrue(
                (root / ".gd-tools" / "coverage" / "plan.json").is_file()
            )
            self.assertTrue(
                (root / ".gd-tools" / "coverage" / "coverage.json").is_file()
            )

    def test_addon_staging_is_identical_for_both_runners(self) -> None:
        spec = self.workloads["test"]
        oracle_src = perf_workloads.ROOT / "gd-tools" / "src"
        with tempfile.TemporaryDirectory() as temporary:
            perf_workloads.prepare_input(
                spec, temporary, oracle_src=oracle_src
            )
            addons = Path(temporary) / "addons"
            for name in ("gd-tools-test", "gd-tools-coverage"):
                with self.subTest(addon=name):
                    target = addons / name
                    self.assertTrue(target.is_dir())
                    self.assertEqual(
                        (target / "_version.txt").read_text(
                            encoding="utf-8"
                        ),
                        "1.0.0\n",
                    )
                    self.assertTrue(
                        any(path.suffix == ".gd" for path in target.iterdir())
                    )


class InvocationTests(unittest.TestCase):
    """Verify launcher construction and parse observation checks."""

    def test_invocations_share_workload_argv_and_venv_python(self) -> None:
        config = perf_eval.parse_args([])
        argv = ["lint", "--report-format", "json", "scripts"]
        blood = perf_workloads.blood_invocation("/tmp/gdtools", argv)
        python = perf_workloads.python_invocation(config, argv)
        self.assertEqual(blood[1:], argv)
        self.assertEqual(python[3:], argv)
        self.assertEqual(python[0], os.path.abspath(config.python))
        self.assertIn("gd_tools.cli", python[2])
        parse_cmd = perf_workloads.python_invocation(
            config, ["--batch", "a.gd"], driver="parse"
        )
        self.assertIn("gdtoolkit.parser", parse_cmd[2])
        self.assertEqual(parse_cmd[3:], ["--batch", "a.gd"])
        with self.assertRaises(PerfConfigError):
            perf_workloads.python_invocation(config, argv, driver="unknown")

    def test_oracle_environment_sets_identical_pythonpath(self) -> None:
        config = perf_eval.parse_args([])
        env = perf_workloads.oracle_environment(config)
        self.assertEqual(env["PYTHONPATH"], os.path.abspath(config.oracle_src))
        self.assertEqual(env["GD_TOOLS_NO_UPDATE_CHECK"], "1")
        self.assertEqual(env["NO_COLOR"], "1")
        self.assertEqual(env["COLUMNS"], "10000")
        self.assertEqual(env["PYTHONDONTWRITEBYTECODE"], "1")

    def test_parse_statuses_and_agreement(self) -> None:
        stdout = json.dumps(
            {
                "schema_version": 1,
                "inputs": [
                    {"path": "scripts/a.gd", "status": "ok"},
                    {"path": "scripts/b.gd", "status": "error"},
                ],
            }
        )
        self.assertEqual(
            perf_workloads.parse_statuses(stdout),
            {"scripts/a.gd": "ok", "scripts/b.gd": "error"},
        )
        sample = _measurement(["--batch"], ".", stdout=stdout)
        perf_workloads.assert_parse_agreement(sample, sample)
        other = _measurement(
            ["--batch"],
            ".",
            stdout=json.dumps(
                {
                    "inputs": [
                        {"path": "scripts/a.gd", "status": "ok"},
                        {"path": "scripts/b.gd", "status": "ok"},
                    ]
                }
            ),
        )
        with self.assertRaisesRegex(PerfConfigError, "parse-status"):
            perf_workloads.assert_parse_agreement(sample, other)
        with self.assertRaises(PerfConfigError):
            perf_workloads.parse_statuses("not json")

    def test_sha256_file(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "sample.bin"
            path.write_bytes(b"abc")
            self.assertEqual(
                perf_workloads.sha256_file(path),
                hashlib.sha256(b"abc").hexdigest(),
            )


class ProvisioningTests(unittest.TestCase):
    """Verify binary build flags and failure capture."""

    def test_build_failure_captures_stderr(self) -> None:
        completed = subprocess.CompletedProcess(
            args=["blood", "build", "gdtools.main", "--release"],
            returncode=1,
            stdout="",
            stderr="compile error in main.blood",
        )
        with mock.patch.object(
            perf_workloads.subprocess, "run", return_value=completed
        ) as run:
            with self.assertRaisesRegex(PerfConfigError, "compile error"):
                perf_workloads.build_blood_binary("/tmp/gdtools-release")
        self.assertIn("--release", run.call_args.args[0])
        self.assertEqual(run.call_args.kwargs["cwd"], str(
            perf_workloads.ROOT / "blood"
        ))

    def test_build_success_returns_output_path(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "test-gdtools-build"

            def _create(_cmd: list[str], **_kwargs: object):
                output.write_bytes(b"binary")
                return subprocess.CompletedProcess(
                    args=_cmd, returncode=0, stdout="ok", stderr=""
                )

            with mock.patch.object(
                perf_workloads.subprocess, "run", side_effect=_create
            ):
                result = perf_workloads.build_blood_binary(str(output))
            self.assertEqual(result, output)
            result.unlink(missing_ok=True)

    def test_provision_binaries_uses_prebuilt_and_builds_probe(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            config = perf_eval.parse_args(
                ["--binary", os.path.abspath(__file__), "--workloads", "lint"]
            )
            binary = Path(temporary) / "gdscriptprobe-release"
            binary.write_bytes(b"probe")

            def _build_probe(output: str | Path, **_kwargs: object) -> Path:
                Path(output).write_bytes(b"probe")
                return Path(output)

            with mock.patch.object(
                perf_workloads, "build_probe_binary",
                side_effect=_build_probe,
            ), mock.patch.object(
                perf_workloads, "blood_version", return_value="blood 0.0.19"
            ):
                info = perf_workloads.provision_binaries(
                    config, temporary, need_probe=True
                )
            self.assertEqual(info["release"]["build_mode"], "prebuilt")
            self.assertFalse(info["release"]["provisioned"])
            self.assertIsNone(info["dev"])
            self.assertEqual(info["probe"]["build_mode"], "release")
            self.assertEqual(info["blood_version"], "blood 0.0.19")
            self.assertEqual(
                info["probe"]["sha256"],
                hashlib.sha256(b"probe").hexdigest(),
            )
            self.assertIsNone(info["dev_probe"])

    def test_provision_binaries_builds_dev_probe_for_compare_dev_parse(
        self,
    ) -> None:
        suffix = perf_workloads.EXE_SUFFIX
        with tempfile.TemporaryDirectory() as temporary:
            config = perf_eval.parse_args(
                ["--compare-dev", "--workloads", "parse"]
            )
            calls: list[tuple[str, bool]] = []

            def _build(
                output: str | Path,
                *,
                release: bool = True,
                **_kwargs: object,
            ) -> Path:
                calls.append((Path(output).name, release))
                Path(output).write_bytes(b"binary")
                return Path(output)

            with mock.patch.object(
                perf_workloads, "build_blood_binary", side_effect=_build
            ), mock.patch.object(
                perf_workloads, "build_probe_binary", side_effect=_build
            ), mock.patch.object(
                perf_workloads, "blood_version", return_value="blood 0.0.19"
            ):
                info = perf_workloads.provision_binaries(
                    config, temporary, need_probe=True
                )
            self.assertEqual(
                calls,
                [
                    ("gdtools-release" + suffix, True),
                    ("gdtools-dev" + suffix, False),
                    ("gdscriptprobe-release" + suffix, True),
                    ("gdscriptprobe-dev" + suffix, False),
                ],
            )
            self.assertEqual(info["dev"]["build_mode"], "dev")
            self.assertEqual(info["probe"]["build_mode"], "release")
            self.assertEqual(info["dev_probe"]["build_mode"], "dev")
            self.assertEqual(info["dev_probe"]["build_flags"], [])


class RunCaseTests(unittest.TestCase):
    """Verify cold/warm lifecycle and correctness gating."""

    def setUp(self) -> None:
        self.workloads = perf_workloads.load_workloads()["workloads"]
        self.config = perf_eval.parse_args(
            ["--samples", "2", "--warmup", "1", "--workloads", "lint"]
        )
        self.binary = Path(__file__)
        self.binaries = {
            "release": perf_workloads._binary_metadata(
                self.binary, "prebuilt", (), provisioned=False
            ),
            "dev": None,
            "probe": None,
            "blood_version": "blood 0.0.19",
        }
        self.env = perf_workloads.oracle_environment(self.config)

    def test_cold_uses_fresh_temp_copy_per_sample(self) -> None:
        calls: list[tuple[str, list[str]]] = []

        def _measure(
            argv: list[str], **kwargs: object
        ) -> InvocationMeasurement:
            cwd = str(kwargs["cwd"])
            calls.append((cwd, list(argv)))
            return _measurement(argv, cwd, files=200)

        with mock.patch.object(
            perf_workloads.perf_eval, "measure_invocation", side_effect=_measure
        ):
            case = perf_workloads.run_case(
                self.config,
                self.workloads["lint"],
                mode="cold",
                binaries=self.binaries,
                env=self.env,
            )
        self.assertEqual(len(calls), 6)
        self.assertEqual(len({cwd for cwd, _ in calls}), 3)
        self.assertEqual(len(case["samples"]["blood"]), 2)
        self.assertEqual(case["workload"], "lint")
        self.assertEqual(case["mode"], "cold")
        self.assertEqual(case["files"], 200)
        self.assertTrue(
            all("--no-cache" in argv for _, argv in calls)
        )
        self.assertEqual(
            list(case["samples"]["blood"][0]["argv"])[1:],
            case["argv"],
        )

    def test_warm_reuses_one_directory_with_caches_enabled(self) -> None:
        calls: list[tuple[str, list[str]]] = []

        def _measure(
            argv: list[str], **kwargs: object
        ) -> InvocationMeasurement:
            cwd = str(kwargs["cwd"])
            calls.append((cwd, list(argv)))
            return _measurement(argv, cwd, files=200)

        with mock.patch.object(
            perf_workloads.perf_eval, "measure_invocation", side_effect=_measure
        ):
            case = perf_workloads.run_case(
                self.config,
                self.workloads["lint"],
                mode="warm",
                binaries=self.binaries,
                env=self.env,
            )
        self.assertEqual(len(calls), 6)
        self.assertEqual(len({cwd for cwd, _ in calls}), 1)
        self.assertEqual(len(case["samples"]["python"]), 2)
        self.assertEqual(case["mode"], "warm")
        self.assertNotIn("--no-cache", case["argv"])

    def test_exit_code_disagreement_raises(self) -> None:
        counter = {"n": 0}

        def _measure(
            argv: list[str], **kwargs: object
        ) -> InvocationMeasurement:
            counter["n"] += 1
            return _measurement(
                argv,
                str(kwargs["cwd"]),
                exit_code=0 if counter["n"] % 2 else 1,
                files=200,
            )

        with mock.patch.object(
            perf_workloads.perf_eval, "measure_invocation", side_effect=_measure
        ):
            with self.assertRaisesRegex(PerfConfigError, "exit-code"):
                perf_workloads.run_case(
                    self.config,
                    self.workloads["lint"],
                    mode="warm",
                    binaries=self.binaries,
                    env=self.env,
                )

    def test_compare_dev_parse_selects_dev_probe(self) -> None:
        config = perf_eval.parse_args(
            [
                "--samples", "1",
                "--warmup", "0",
                "--workloads", "parse",
                "--compare-dev",
            ]
        )
        dev_probe = Path(__file__).resolve()
        binaries = {
            "release": perf_workloads._binary_metadata(
                self.binary, "release", ("--release",), provisioned=True
            ),
            "dev": perf_workloads._binary_metadata(
                self.binary, "dev", (), provisioned=True
            ),
            "probe": perf_workloads._binary_metadata(
                self.binary, "release", ("--release",), provisioned=True
            ),
            "dev_probe": perf_workloads._binary_metadata(
                dev_probe, "dev", (), provisioned=True
            ),
            "blood_version": "blood 0.0.19",
        }
        parse_stdout = json.dumps(
            {"inputs": [{"path": "scripts/a.gd", "status": "ok"}]}
        )
        calls: list[list[str]] = []

        def _measure(
            argv: list[str], **kwargs: object
        ) -> InvocationMeasurement:
            calls.append(list(argv))
            return _measurement(
                argv, str(kwargs["cwd"]), stdout=parse_stdout
            )

        with mock.patch.object(
            perf_workloads.perf_eval, "measure_invocation", side_effect=_measure
        ):
            case = perf_workloads.run_case(
                config,
                self.workloads["parse"],
                mode="cold",
                binaries=binaries,
                env=perf_workloads.oracle_environment(config),
            )
        self.assertEqual(len(calls), 3)
        self.assertEqual(
            calls[0][0], os.path.abspath(binaries["probe"]["path"])
        )
        self.assertEqual(calls[2][0], os.path.abspath(str(dev_probe)))
        self.assertEqual(calls[0][1:], calls[2][1:])
        self.assertEqual(len(case["samples"]["dev"]), 1)

    def test_compare_dev_parse_requires_dev_probe(self) -> None:
        config = perf_eval.parse_args(
            [
                "--samples", "1",
                "--warmup", "0",
                "--workloads", "parse",
                "--compare-dev",
            ]
        )
        binaries = dict(self.binaries)
        binaries["dev"] = perf_workloads._binary_metadata(
            self.binary, "dev", (), provisioned=True
        )
        binaries["probe"] = perf_workloads._binary_metadata(
            self.binary, "release", ("--release",), provisioned=True
        )
        with self.assertRaisesRegex(PerfConfigError, "dev_probe"):
            perf_workloads.run_case(
                config,
                self.workloads["parse"],
                mode="cold",
                binaries=binaries,
                env=perf_workloads.oracle_environment(config),
            )

    def test_perf_eval_main_dispatches_workloads(self) -> None:
        result = {"schema_version": "1.0", "cases": []}
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "result.json"
            config = perf_eval.parse_args(
                [
                    "--workloads",
                    "parse",
                    "--samples",
                    "1",
                    "--warmup",
                    "0",
                    "--modes",
                    "cold",
                    "--json",
                    str(output),
                ]
            )
            with mock.patch.object(
                perf_workloads, "run_workloads", return_value=result
            ) as run:
                code = perf_eval.main(
                    [
                        "--workloads", "parse",
                        "--samples", "1",
                        "--warmup", "0",
                        "--modes", "cold",
                        "--json", str(output),
                    ]
                )
            self.assertEqual(code, 0)
            run.assert_called_once()
            self.assertEqual(run.call_args.args[0], config)
            payload = json.loads(output.read_text())
            self.assertEqual(
                payload["schema_version"], result["schema_version"]
            )
            self.assertEqual(payload["cases"], result["cases"])
            self.assertEqual(
                payload["report"]["schema_version"], result["schema_version"]
            )


if __name__ == "__main__":
    unittest.main()
