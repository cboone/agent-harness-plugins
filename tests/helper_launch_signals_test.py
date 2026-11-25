"""Exercise signal forwarding through a verified exec-recorded snapshot."""

import json
import os
from pathlib import Path
import select
import signal
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins/plant-defects"
SIGNALS = (signal.SIGHUP, signal.SIGINT, signal.SIGTERM)

# Insert signals at observable boundaries in the real launcher's process.
RACE_DRIVER = """
import os, runpy, signal, subprocess, sys

phase, pid_file, *sys.argv = sys.argv[1:]
spawn = subprocess.Popen

def observed_spawn(*args, **kwargs):
    if phase == 'before':
        os.kill(os.getpid(), signal.SIGTERM)
    child = spawn(*args, **kwargs)
    with open(pid_file, 'w') as record:
        record.write(str(child.pid))
    if phase == 'after':
        wait = child.wait

        def observed_wait(*args, **kwargs):
            status = wait(*args, **kwargs)
            child.wait = wait
            os.kill(os.getpid(), signal.SIGTERM)
            return status

        child.wait = observed_wait
    return child

subprocess.Popen = observed_spawn
runpy.run_path(sys.argv[0], run_name='__main__')
"""

# Both group members keep stdout open. EOF proves the signal reached both.
BACKEND = """
import os, signal

signal.signal(signal.SIGINT, signal.SIG_DFL)
signal.alarm(15)
if os.fork() == 0:
    signal.alarm(15)
    while True:
        signal.pause()
print(os.getpid(), flush=True)
while True:
    signal.pause()
"""


class LaunchSignalTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory(prefix="helper-launch-signals-")
        self.addCleanup(work.cleanup)
        self.work = Path(work.name).resolve()
        self.snapshot = self.work / "snapshot"
        created = subprocess.run(
            [sys.executable, "-B", PLUGIN / "scripts/helper-snapshot", "create", PLUGIN, self.snapshot],
            capture_output=True, timeout=10,
        )
        self.assertEqual(created.returncode, 0, created.stderr.decode())
        self.digest = json.loads(created.stdout)["manifest_sha256"]
        self.launcher = self.snapshot / "bundle/scripts/helper-snapshot"

    def start(self, invocation, backend, *, phase=None):
        invocation.mkdir(mode=0o700)
        argv = [self.launcher, "exec-recorded", self.snapshot, self.digest, invocation, "a" * 64,
                sys.executable, "-B", "-c", backend]
        if phase:
            argv = ["-c", RACE_DRIVER, phase, self.work / "pid", *argv]
        return subprocess.Popen([sys.executable, "-B", *argv], start_new_session=True,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def stop(self, launcher, backend_pid=None):
        groups = {launcher.pid}
        if backend_pid is not None:
            groups.add(backend_pid)
        for group in groups:
            try:
                os.killpg(group, signal.SIGKILL)
            except ProcessLookupError:
                pass
        launcher.communicate(timeout=5)

    def test_launcher_forwards_to_backend_group(self):
        for signum in SIGNALS:
            with self.subTest(signal=signum.name):
                invocation = self.work / signum.name
                with self.start(invocation, BACKEND) as launcher:
                    backend_pid = None
                    try:
                        ready, _, _ = select.select([launcher.stdout], [], [], 5)
                        self.assertTrue(ready, "backend readiness timed out")
                        pid = launcher.stdout.readline()
                        self.assertTrue(pid.strip().isdigit(), "missing backend readiness PID")
                        backend_pid = int(pid)
                        launcher.send_signal(signum)
                        try:
                            launcher.communicate(timeout=2)
                        except subprocess.TimeoutExpired:
                            self.fail("backend group still holds stdout after launcher signal")
                        self.assertEqual(launcher.returncode, -signum, "launcher signal status")
                        self.assertFalse((invocation / "backend.json").exists())
                    except BaseException:
                        self.stop(launcher, backend_pid)
                        raise

    def test_signal_before_spawn_is_forwarded_after_spawn(self):
        invocation = self.work / "before"
        with self.start(invocation, BACKEND, phase="before") as launcher:
            pid_file = self.work / "pid"
            try:
                try:
                    launcher.communicate(timeout=5)
                except subprocess.TimeoutExpired:
                    self.fail("backend still running after a signal during spawn")
                self.assertTrue(pid_file.is_file(), "child never spawned")
                self.assertEqual(launcher.returncode, -signal.SIGTERM)
                self.assertFalse((invocation / "backend.json").exists())
            except BaseException:
                self.stop(launcher, int(pid_file.read_text()) if pid_file.exists() else None)
                raise

    def test_signal_after_wait_preserves_completed_status(self):
        invocation = self.work / "after"
        with self.start(invocation, "raise SystemExit(37)", phase="after") as launcher:
            try:
                launcher.communicate(timeout=5)
                self.assertEqual(launcher.returncode, 37)
                record = json.loads((invocation / "backend.json").read_bytes())
                self.assertEqual(record["exit_code"], 37)
            except BaseException:
                self.stop(launcher)
                raise


if __name__ == "__main__":
    unittest.main()
