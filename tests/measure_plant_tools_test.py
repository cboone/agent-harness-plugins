"""Check file-role classification, observation and owned measurement snapshots."""

import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

import measure_plant_tools as measure


class MeasurementTests(unittest.TestCase):
    def test_roles_follow_location_and_deduplicate_versions(self):
        bundle = Path("/owned/bundle")
        self.assertEqual(measure.category("/owned/bundle/scripts/checked-gate", bundle), "trusted-runner-bundle")
        self.assertEqual(measure.category("/tmp/checked-plant-one/subject/checked-gate", bundle), "variant-subject")
        self.assertEqual(measure.category("/tmp/checked-plant-cache-one/stdout", bundle), "other")
        event = dict(kind="python-code", path="/tmp/checked-plant-one/subject/checked-gate", newly_written=True,
                     device=1, inode=2, birth_ns=3, mtime_ns=4, sha256="a")
        changed = dict(event, sha256="b", mtime_ns=5)
        old = dict(event, newly_written=False)
        counts = measure.count_events([event, copy.deepcopy(event), changed, old], bundle)
        self.assertEqual(counts["variant-subject"], dict(new_code_file_versions=2, launch_or_load_events_of_new_code=3))
        self.assertEqual(counts["trusted-runner-bundle"]["new_code_file_versions"], 0)

    def test_snapshot_rejects_content_modes_and_membership_changes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "snapshot"
            measure.snapshot(root)
            bundle = root / "bundle"
            target = bundle / "scripts/checked-gate"
            original, mode = target.read_bytes(), target.stat().st_mode & 0o7777
            target.write_bytes(original + b"\n")
            with self.assertRaisesRegex(ValueError, "changed"):
                measure.verify_bundle(bundle)
            target.write_bytes(original)
            target.chmod(mode ^ 0o100)
            with self.assertRaisesRegex(ValueError, "changed"):
                measure.verify_bundle(bundle)
            target.chmod(mode)
            extra = bundle / "unexpected"
            extra.write_text("extra")
            with self.assertRaisesRegex(ValueError, "changed"):
                measure.verify_bundle(bundle)
            extra.unlink()
            measure.verify_bundle(bundle)

    @unittest.skipUnless(sys.platform == "darwin", "observer requires macOS file birth times")
    def test_actual_code_loads_and_successful_shell_starts_are_observed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            events = root / "events"
            events.mkdir()
            env = measure.environment()
            env.update(PYTHONPATH=str(measure.FIXTURE), PLANT_MEASURE_EVENTS=str(events),
                       PLANT_MEASURE_START_NS=str(time.time_ns()))
            script = (
                "import os, pathlib, runpy, subprocess; "
                "p=pathlib.Path('sample.py'); p.write_text('value = 1\\n'); runpy.run_path(str(p)); "
                "s=pathlib.Path('sample.sh'); s.write_text('exit 0\\n'); "
                "subprocess.run(['bash', str(s)], check=True)"
            )
            subprocess.run([sys.executable, "-c", script], cwd=root, env=env, check=True)
            observed = measure.read_events(events)
            paths = {Path(event["path"]).name for event in observed if event.get("newly_written")}
            self.assertEqual(paths, {"sample.py", "sample.sh"})
            self.assertTrue(any(event["kind"] == "started" for event in observed))
            counts = measure.count_events(observed, root / "unused-bundle")
            self.assertEqual(counts["other"]["new_code_file_versions"], len(paths))

    def test_missing_or_malformed_observation_refuses_counts(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(ValueError, "never started"):
                measure.read_events(root)
            (root / "1.jsonl").write_text('{"kind":"observer-start","pid":1}\n{"kind":"error","pid":1}\n')
            with self.assertRaisesRegex(ValueError, "incomplete"):
                measure.read_events(root)

    def test_sampler_reads_only_appended_records(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "samples.jsonl"
            historical = b"historical rows are outside the read cursor\n"
            row = dict(time="2026-11-07T00:00:30-05:00", interval_seconds=30, groups={})
            path.write_bytes(historical + json.dumps(row).encode() + b"\n")
            end = measure.datetime.fromisoformat(row["time"]).timestamp()
            observed = measure.sampler_window(path, end - 10, end, len(historical))
            self.assertEqual(observed, [row])


if __name__ == "__main__":
    unittest.main()
