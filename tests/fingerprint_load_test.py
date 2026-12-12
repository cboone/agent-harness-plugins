"""Run gate fingerprints with verified Git and process inspection stubs."""

import contextlib
import importlib.machinery
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
from unittest import mock

sys.dont_write_bytecode = True
import checked_gate_test as fixtures


class FailingClose:
    def __init__(self, stream, message):
        self.stream, self.message = stream, message

    def __getattr__(self, name):
        return getattr(self.stream, name)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def close(self):
        self.stream.close()
        raise OSError(self.message)


class FingerprintTests(fixtures.GateFixture):
    def setUp(self):
        stubs = Path(__file__).resolve().parent / "fixtures" / "fingerprint-tools"
        real_tools = {name: shutil.which(name) for name in ("git", "ps")}
        for name, path in real_tools.items():
            self.assertIsNotNone(path, f"missing underlying {name}")
            self.assertNotEqual(Path(path).resolve(), stubs / name)
        self.enterContext(mock.patch.dict(os.environ, {
            "PATH": str(stubs) + os.pathsep + os.environ["PATH"],
            "FINGERPRINT_REAL_GIT": real_tools["git"],
            "FINGERPRINT_REAL_PS": real_tools["ps"],
            "FINGERPRINT_GIT_MODE": "",
            "FINGERPRINT_PS_MODE": "",
        }))
        for name in real_tools:
            self.assertEqual(shutil.which(name), str(stubs / name))
        super().setUp()
        self.marker = self.work / "stub-ran"
        self.enterContext(mock.patch.dict(os.environ, FINGERPRINT_MARKER=str(self.marker)))

    def test_slow_git(self):
        with mock.patch.dict(os.environ, FINGERPRINT_GIT_MODE="slow"):
            receipt = self.run_gate()
        self.assertTrue(self.marker.exists())
        self.assertTrue(receipt["success"], receipt["cause"])
        self.assertEqual(self.code, 0)
        self.assertTrue(self.action.exists())

    def test_slow_ps(self):
        with mock.patch.dict(os.environ, FINGERPRINT_PS_MODE="slow"):
            receipt = self.run_gate()
        self.assertTrue(self.marker.exists())
        self.assertTrue(receipt["success"], receipt["cause"])
        self.assertEqual(self.code, 0)
        self.assertTrue(self.action.exists())

    def test_nested_gate_caps_fingerprint_limit(self):
        core = fixtures.core
        self.manifest["checks"][0]["timeout"] = 10
        self.manifest["action_timeout"] = 10
        self.path.write_text(json.dumps(self.manifest))
        out = self.work / "nested-out"
        result = core.command(
            [sys.executable, str(fixtures.GATE), "run", str(self.path), str(out), "--root", str(self.root)],
            self.root, 50,
        )
        receipt_path = out / "receipt.json"
        self.assertTrue(receipt_path.is_file(), result)
        receipt = json.loads(receipt_path.read_text())
        self.assertTrue(receipt["success"], receipt["cause"])
        self.assertEqual(result["exit_code"], 0, result)
        self.assertTrue(core.valid_step(result), result)
        self.assertEqual(self.action.read_text(), "action\n")

    def test_cleanup_preserves_scan_failure(self):
        core = fixtures.core
        real_scan, real_wait = core.live_group, subprocess.Popen.wait
        failed_group = None

        def scan(pid, deadline):
            nonlocal failed_group
            if failed_group is None:
                failed_group = pid
                raise subprocess.TimeoutExpired(["ps"], 1, stderr=b"fixture scan timeout")
            return real_scan(pid, deadline)

        def wait(process, *args, **kwargs):
            result = real_wait(process, *args, **kwargs)
            if process.pid == failed_group:
                raise PermissionError("fixture reap denied")
            return result

        with mock.patch.object(core, "live_group", side_effect=scan), \
                mock.patch.object(subprocess.Popen, "wait", wait):
            receipt = self.run_gate()
        self.assertEqual(self.code, 1)
        self.assertRegex(receipt["cause"], r"fingerprint unavailable:.*fixture scan timeout.*fixture reap denied")
        self.assertFalse(self.action.exists())

    def test_cache_creation_failure_is_reported(self):
        with mock.patch.object(fixtures.core.tempfile, "mkdtemp",
                               side_effect=OSError("fixture cache creation refused")):
            try:
                receipt = self.run_gate()
            except RuntimeError as error:
                self.fail(f"cache creation failure escaped the gate: {error}")
        self.assertEqual(self.code, 1)
        self.assertIn("root fingerprint unavailable: OSError: fixture cache creation refused", receipt["cause"])
        self.assertFalse(self.action.exists())

    def test_spool_and_cache_cleanup_keep_exit_and_captures(self):
        core = fixtures.core
        original_open = Path.open
        original_cleanup = core.tempfile.TemporaryDirectory.cleanup
        original_selector = core.selectors.DefaultSelector

        def open_file(path, *args, **kwargs):
            stream = original_open(path, *args, **kwargs)
            if path.name in {"stdout", "stderr"} and path.parent.name.startswith("checked-plant-cache-"):
                return FailingClose(stream, f"fixture {path.name} close failed")
            return stream

        def cleanup(directory):
            original_cleanup(directory)
            if Path(directory.name).name.startswith("checked-plant-cache-"):
                raise OSError("fixture cache removal failed")

        with mock.patch.object(Path, "open", open_file), \
                mock.patch.object(core.tempfile.TemporaryDirectory, "cleanup", cleanup), \
                mock.patch.object(core.selectors, "DefaultSelector", side_effect=lambda: FailingClose(
                    original_selector(), "fixture selector close failed"
                )):
            try:
                result = core.command(["sh", "-c", "echo original; echo diagnostic >&2; exit 7"], self.root, 10)
            except OSError as error:
                self.fail(f"cleanup replaced command result: {error}")
        self.assertEqual((result["exit_code"], result["stdout"], result["stderr"]),
                         (7, "original\n", "diagnostic\n"))
        for message in ("fixture stdout close failed", "fixture stderr close failed", "fixture cache removal failed",
                        "fixture selector close failed"):
            self.assertIn(message, result["cleanup_error"] or "")

    def test_later_spool_read_keeps_original_capture_error(self):
        core = fixtures.core
        with mock.patch.object(core, "read_spool", side_effect=[
            OSError("fixture stdout read failed"), OSError("fixture stderr read failed"),
        ]):
            result = core.command(["sh", "-c", "exit 7"], self.root, 10)
        self.assertEqual(result["exit_code"], 7)
        self.assertRegex(result["capture_error"], r"fixture stdout read failed.*fixture stderr read failed")

    def test_cleanup_adds_to_original_exception(self):
        core = fixtures.core
        for name, manager in [
            ("temporary", lambda: core.temporary_directory(prefix="checked-plant-test-")),
            ("supervision", core.root_supervision),
        ]:
            with self.subTest(name=name):
                owner, method = ((core.tempfile.TemporaryDirectory, "cleanup") if name == "temporary"
                                 else (core.SupervisionRuntime, "finish"))
                original = getattr(owner, method)

                def fail_cleanup(resource):
                    original(resource)
                    raise OSError("fixture cleanup failed")

                try:
                    with mock.patch.object(owner, method, fail_cleanup), manager():
                        raise ValueError("fixture primary failure")
                except (ValueError, OSError) as error:
                    self.assertIsInstance(error, ValueError)
                    self.assertRegex(core.failure_cause(error), r"fixture primary failure.*fixture cleanup failed")
                else:
                    self.fail("missing primary failure")

    def test_regular_stream_and_descriptor_close_keep_read_error(self):
        core = fixtures.core
        original_fdopen, original_close = os.fdopen, os.close
        descriptors = set()

        def open_descriptor(descriptor, *args, **kwargs):
            descriptors.add(descriptor)
            return FailingClose(original_fdopen(descriptor, *args, **kwargs), "fixture stream close failed")

        def close_descriptor(descriptor):
            original_close(descriptor)
            if descriptor in descriptors:
                raise OSError("fixture descriptor close failed")

        try:
            with mock.patch.object(os, "fdopen", open_descriptor), mock.patch.object(os, "close", close_descriptor):
                with core.regular_file(self.root / "subject", offset=1000):
                    self.fail("fixture read should have failed")
        except (ValueError, OSError) as error:
            self.assertRegex(core.failure_cause(error),
                             r"regular input was truncated.*fixture stream close failed.*fixture descriptor close failed")

    def test_json_close_keeps_write_error(self):
        original = Path.open

        class FailingWrite(FailingClose):
            def write(self, _):
                raise OSError("fixture JSON write failed")

        def open_file(path, *args, **kwargs):
            stream = original(path, *args, **kwargs)
            return FailingWrite(stream, "fixture JSON close failed")

        with mock.patch.object(Path, "open", open_file), self.assertRaises(OSError) as caught:
            fixtures.core.write_json(self.work / "sample.json", {})
        self.assertRegex(fixtures.core.failure_cause(caught.exception),
                         r"fixture JSON write failed.*fixture JSON close failed")

    def test_output_discard_keeps_render_error(self):
        first, second = (self.work / name for name in ("first", "second"))
        original = Path.unlink

        def unlink(path, *args, **kwargs):
            if path == first:
                raise OSError("fixture output discard failed")
            original(path, *args, **kwargs)

        try:
            with mock.patch.object(Path, "unlink", unlink), fixtures.core.reserve_outputs([first, second], set()):
                raise ValueError("fixture rendering failed")
        except (OSError, ValueError) as error:
            self.assertRegex(fixtures.core.failure_cause(error), r"fixture rendering failed.*fixture output discard failed")
        self.assertFalse(second.exists())

    def test_receipt_publication_keeps_refusal(self):
        gate = fixtures.gate
        write_receipt = gate.write_receipt

        def write(path, receipt):
            if receipt["complete"]:
                raise OSError("fixture final receipt write failed")
            write_receipt(path, receipt)

        self.manifest["checks"][0]["argv"] = ["sh", "-c", "echo original; exit 7"]
        with mock.patch.object(gate, "write_receipt", write), self.assertRaises((OSError, ValueError)) as caught:
            self.run_gate()
        self.assertRegex(fixtures.core.failure_cause(caught.exception),
                         r"check failed, incomplete or unrun.*fixture final receipt write failed")
        facts = [json.loads(line) for line in (self.out / "facts.jsonl").read_text().splitlines() if line]
        row = fixtures.core.fold_receipt(facts)["checks"][0]
        self.assertEqual((row["exit_code"], row["result"]["stdout"]), (7, "original\n"))
        self.assertFalse(self.action.exists())

    def test_receipt_setup_keeps_manifest_failure(self):
        gate = fixtures.gate
        self.path.write_text("not JSON")
        with mock.patch.object(gate, "write_receipt", side_effect=OSError("fixture initial receipt write failed")), \
                self.assertRaises((OSError, ValueError)) as caught:
            gate.run(self.path, self.work / "out", self.root)
        self.assertRegex(fixtures.core.failure_cause(caught.exception),
                         r"JSONDecodeError:.*fixture initial receipt write failed")

    def test_pipeline_directory_cleanup_keeps_stage_failure(self):
        core = fixtures.core
        original = core.tempfile.TemporaryDirectory.cleanup

        def cleanup(directory):
            original(directory)
            if Path(directory.name).name.startswith("checked-gate-pipeline-"):
                raise OSError("fixture pipeline directory removal failed")

        self.manifest["checks"] = [dict(pipeline=[["sh", "-c", "echo stage; exit 7"], ["cat"]], inputs=["tree"])]
        with mock.patch.object(core.tempfile.TemporaryDirectory, "cleanup", cleanup):
            receipt = self.run_gate()
        row = receipt["checks"][0]
        first_stage = row["result"]["stages"][0]
        self.assertEqual((first_stage["exit_code"], first_stage["result"]["stdout"]), (7, "stage\n"))
        self.assertIn("fixture pipeline directory removal failed", row["cause"] or "")
        self.assertEqual(self.code, 1)

    def test_worker_cleanup_failure_prevents_successful_exit(self):
        core = fixtures.core
        args = ["checked_core.py", "pipeline-worker", str(self.path), str(self.work / "response")]
        with mock.patch.object(sys, "argv", args), mock.patch.object(core, "pipeline_worker", return_value=0) as worker, \
                mock.patch.object(core.SupervisionRuntime, "finish", side_effect=OSError("fixture supervision failed")), \
                self.assertRaisesRegex(OSError, "fixture supervision failed"):
            try:
                core.main()
            except SystemExit as error:
                self.fail(f"worker exited before reporting failed cleanup: {error.code}")
        worker.assert_called_once()

    def test_pipeline_reload_keeps_original_capture_failure(self):
        core = fixtures.core
        journal = core.FactJournal(self.work / "pipeline-facts", create=True)
        original_read = core.read_regular
        stages = [["sh", "-c", "echo stage"], ["cat"]]

        def command(argv, root, timeout, *, journal, target, allocation):
            stage = f"{target}/stage/0"
            journal.append("command", stage, argv=stages[0])
            journal.append("started", stage, pgid=os.getpgrp())
            journal.append("exit", stage, code=7)
            journal.append("capture-error", stage, channel="stdout", cause="fixture initial capture failure")

        for index, diagnostic in enumerate(("stage reload failed", "capture file differs from observed bytes")):
            with self.subTest(diagnostic=diagnostic):
                def read(path, **kwargs):
                    if path.name == "stage-0-stdout":
                        if index == 0:
                            raise OSError("fixture stage reload failed")
                        return b"unexpected spool content", 0o600
                    return original_read(path, **kwargs)

                target = f"check/{index}"
                with mock.patch.object(core, "command", command), mock.patch.object(core, "read_regular", read):
                    core.pipeline_command(stages, self.root, 10, journal=journal, target=target)
                row = core.fold_command(journal.facts(), f"{target}/stage/0", stages[0])
                self.assertEqual(row["exit_code"], 7)
                self.assertRegex(row["captures"]["stdout"]["cause"], r"initial capture failure.*" + diagnostic)

    def test_pipeline_cleanup_keeps_capture_failure_and_reports_final_write(self):
        core = fixtures.core
        journal = core.FactJournal(self.work / "facts", create=True)
        request, response = (self.work / name for name in ("request.json", "response.json"))
        core.write_json(request, dict(stages=[["sh", "-c", "echo stage"], ["cat"]], journal=str(journal.path),
                                      target="check/0", deadline=core.deadline_after(5),
                                      cleanup_deadline=core.deadline_after(10)))
        original_launch, original_read, original_write = core.launch, os.read, core.write_json
        captured = []

        def launch(args, **kwargs):
            process = original_launch(args, **kwargs)
            if args[0] == "sh":
                captured.append(process.stdout.fileno())
                process.stdout = FailingClose(process.stdout, "fixture pipeline transport close failed")
            else:
                process.stdin = FailingClose(process.stdin, "fixture pipeline stdin close failed")
            return process

        def read(descriptor, size):
            if size == 65536 and descriptor in captured:
                raise OSError("fixture pipeline read failed")
            return original_read(descriptor, size)

        original_regular = core.regular_file

        @contextlib.contextmanager
        def regular(path, **kwargs):
            with original_regular(path, **kwargs) as (stream, data, mode, created):
                if path.name == "stage-0-stdout":
                    def flush():
                        raise OSError("fixture pipeline spool flush failed")
                    with mock.patch.object(stream, "flush", flush):
                        yield stream, data, mode, created
                else:
                    yield stream, data, mode, created

        def write(path, report):
            if any(fact["kind"] == "cleanup" for fact in journal.facts()):
                raise OSError("fixture final response write failed")
            original_write(path, report)

        with mock.patch.object(core, "launch", launch), mock.patch.object(os, "read", read), \
                mock.patch.object(core, "regular_file", regular), mock.patch.object(core, "write_json", write):
            try:
                code = core.pipeline_worker(request, response)
            except OSError as error:
                self.fail(f"cleanup replaced pipeline result: {error}")
        self.assertEqual(code, 1)
        facts = journal.facts()
        causes = [fact["data"]["cause"] for fact in facts if fact["data"].get("cause")]
        self.assertTrue(any(all(message in cause for message in (
            "fixture pipeline read failed", "fixture pipeline transport close failed",
            "fixture pipeline stdin close failed", "fixture pipeline spool flush failed",
        )) for cause in causes), causes)
        self.assertIn("pipeline response finalization: OSError: fixture final response write failed", causes)
        self.assertTrue(any(fact["kind"] == "reap" and fact["target"] == "check/0/stage/1" for fact in facts))

    def plant_fixture(self):
        runner_path = fixtures.PLANT
        loader = importlib.machinery.SourceFileLoader("checked_plant_audit", str(runner_path))
        spec = importlib.util.spec_from_loader(loader.name, loader)
        runner = importlib.util.module_from_spec(spec)
        loader.exec_module(runner)
        (self.work / "check").write_text("echo green")
        (self.work / "patch").write_text("fixture")
        self.path.write_text(json.dumps(dict(
            inputs=["check", "patch"], check="check", green=dict(exit_code=0, contains=["green"]),
            variants=[dict(name="fixture", patch="patch", red=dict(exit_code=1, contains=["red"]))],
        )))
        return runner

    def test_plant_materialization_keeps_write_failure(self):
        runner = self.plant_fixture()
        original = Path.open

        class FailingWrite(FailingClose):
            def write(self, _):
                raise OSError("fixture plant file write failed")

        for name in ("check", "variant.patch"):
            with self.subTest(name=name):
                def open_file(path, *args, **kwargs):
                    stream = original(path, *args, **kwargs)
                    if path.name == name and args == ("wb",):
                        return FailingWrite(stream, "fixture plant file close failed")
                    return stream

                with mock.patch.object(Path, "open", open_file), contextlib.redirect_stdout(io.StringIO()):
                    output = self.work / f"out-{name}"
                    code = runner.run(self.path, output)
                self.assertEqual(code, 1)
                result = json.loads((output / "results.json").read_text())
                self.assertRegex(result["results"][0]["reason"],
                                 r"fixture plant file write failed.*fixture plant file close failed")

    def test_plant_directory_and_result_errors_keep_variant_failure(self):
        core = fixtures.core
        runner = self.plant_fixture()
        original_cleanup = core.tempfile.TemporaryDirectory.cleanup

        def cleanup(directory):
            original_cleanup(directory)
            if Path(directory.name).name.startswith("checked-plant-"):
                raise OSError("fixture variant directory removal failed")

        def variant(parent, manifest, contents, declaration, row, markers):
            row.update(status="setup-error", reason="fixture variant assertion missing")

        def write(path, report):
            if report["complete"]:
                raise OSError("fixture final result write failed")
            core.write_json(path, report)

        with mock.patch.object(runner, "run_variant", variant), \
                mock.patch.object(core.tempfile.TemporaryDirectory, "cleanup", cleanup), \
                mock.patch.object(runner, "write_json", write), self.assertRaises((OSError, ValueError)) as caught:
            runner.run(self.path, self.work / "out")
        self.assertRegex(core.failure_cause(caught.exception),
                         r"fixture variant assertion missing.*fixture variant directory removal failed"
                         r".*fixture final result write failed")

    def test_changed(self):
        self.manifest["checks"] = [
            dict(argv=["sh", "-c", script], inputs=["tree"])
            for script in ('printf changed > subject', 'printf "valid\\n" > subject')
        ]
        receipt = self.run_gate()
        self.assertEqual(receipt["before"], receipt["after_checks"])
        self.assertEqual([row["exit_code"] for row in receipt["checks"]], [0, 0])
        self.assertEqual(self.code, 1)
        self.assertIn("check input boundary changed: check 1 end", receipt["cause"])
        self.assertNotIn("unavailable", receipt["cause"])
        self.assertFalse(self.action.exists())

    def test_unavailable(self):
        original = fixtures.gate.fingerprint

        def fingerprint(*args, **kwargs):
            mode = "unavailable" if kwargs["prefix"] == "check/0/start" else ""
            with mock.patch.dict(os.environ, FINGERPRINT_GIT_MODE=mode):
                return original(*args, **kwargs)

        with mock.patch.object(fixtures.gate, "fingerprint", side_effect=fingerprint):
            receipt = self.run_gate()
        self.assertEqual(receipt["before"], receipt["after_checks"])
        self.assertEqual(receipt["checks"][0]["exit_code"], 0)
        self.assertEqual(self.code, 1)
        self.assertRegex(receipt["cause"], r"check input boundary unavailable: check 1 start:.*fixture add unavailable")
        self.assertNotIn("boundary changed", receipt["cause"])
        self.assertFalse(self.action.exists())


if __name__ == "__main__":
    unittest.main()
