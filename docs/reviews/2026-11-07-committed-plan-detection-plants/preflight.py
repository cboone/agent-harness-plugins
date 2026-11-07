"""Validate fixture forms, imports and unchanged commands in private copies."""
import hashlib
import importlib.util
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
root = Path.cwd()
manifest = json.loads((root / "2026-11-07-committed-plan-detection-plants.json").read_text())
declarations = manifest["variants"] + manifest["controls"]
if any(not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", row["name"]) for row in declarations):
    raise SystemExit("Invalid plant declaration label")
wrapper = root / manifest["check"]
expected = "f38d5c15fd490b7e77492c1d540b2c89175c2ed978bbf4bb404e6a2ab02fdbdf"
if hashlib.sha256(wrapper.read_bytes()).hexdigest() != expected:
    raise SystemExit("Unreviewed fixture wrapper")
for name in (manifest["check"], "tests/plan_handling_test.py", "docs/reviews/2026-11-07-committed-plan-detection-plants/check.py"):
    text = (root / name).read_text()
    if any(token in text for token in ("DEBUG", "BASH_COMMAND", "set -T", "functrace")):
        raise SystemExit("Fixture instrumentation refused")
    if any("trap" + space in text for space in " \t\n\r"):
        raise SystemExit("Fixture instrumentation refused")
# No artifact captures or test doubles: checks call Git and inspect its returned bytes.
for declaration in declarations:
    with tempfile.TemporaryDirectory(prefix="plan-preflight-") as directory:
        copy = Path(directory)
        for name in manifest["inputs"]:
            source = root / name
            if not source.is_file() or source.is_symlink():
                raise SystemExit("Missing or invalid input: " + name)
            target = copy / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
        spec = importlib.util.spec_from_file_location("plan_fixture", copy / "tests/plan_handling_test.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        env = dict(os.environ, REPO_ROOT=str(copy), PYTHONDONTWRITEBYTECODE="1")
        subprocess.run(["bash", "-euo", "pipefail", manifest["check"]], cwd=copy, env=env, check=True)
print("Preflight: fixture forms, Python load and unchanged baselines checked")
