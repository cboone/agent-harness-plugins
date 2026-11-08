"""Check copied loads, fixture validity and the unchanged plant baseline."""

import ast
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
WRAPPER = (b"#!/usr/bin/env bash\nset -euo pipefail\n\nsource bin/lib/git-environment.bash\n"
           b"uv run --no-project python tests/helper_snapshot_test.py\n")
INVOCATION_WRAPPER = (b"#!/usr/bin/env bash\nset -euo pipefail\n\nexport REPO_ROOT\nREPO_ROOT=\"$(pwd -P)\"\n"
                      b"source \"${REPO_ROOT}/bin/lib/git-environment.bash\"\n"
                      b"uv run --no-project python tests/helper_invocation_test.py\n")


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else "2026-11-07-helper-snapshot-plants.json"
    isolated = re.fullmatch(r"2026-11-07-helper-(snapshot|invocation)-[a-z-]+-plants[.]json", name)
    if name not in ("2026-11-07-helper-snapshot-plants.json", "2026-11-07-helper-invocation-plants.json") and isolated is None:
        raise ValueError("unknown preflight manifest")
    manifest = ROOT / name
    if not manifest.is_file():
        raise ValueError("missing plant manifest")
    value = json.loads(manifest.read_bytes())
    if not isinstance(value, dict) or not {"inputs", "check", "variants", "green"} <= value.keys():
        raise ValueError("invalid plant manifest shape")
    if isolated is None and value["check"] not in ("tests/fixtures/helper-snapshot-proof", "tests/fixtures/helper-invocation-proof"):
        raise ValueError("unknown fixture wrapper")
    if isolated and not (value["check"].startswith("docs/reviews/2026-11-07-helper-snapshot-plants/") and value["check"].endswith("-check")):
        raise ValueError("unknown isolated fixture wrapper")
    if not isinstance(value["inputs"], list) or not value["inputs"]:
        raise ValueError("missing copied inputs")
    for name in value["inputs"]:
        if not isinstance(name, str) or Path(name).is_absolute() or any(part in ("", ".", "..") for part in name.split("/")):
            raise ValueError("input escapes the disposable copy")
    wrapper = ROOT / value["check"]
    invocation = (isolated.group(1) == "invocation") if isolated else value["check"] == "tests/fixtures/helper-invocation-proof"
    expected_wrapper = INVOCATION_WRAPPER if invocation else WRAPPER
    if isolated:
        judge = value.get("judge")
        if not isinstance(judge, str) or not re.fullmatch(r"test_[a-z_]+", judge):
            raise ValueError("missing isolated judge")
        expected_wrapper = expected_wrapper.rstrip() + (" --case " + judge + "\n").encode()
    if wrapper.read_bytes() != expected_wrapper:
        raise ValueError("fixture wrapper differs from its reviewed form")
    fixture_name = "tests/helper_invocation_test.py" if invocation else "tests/helper_snapshot_test.py"
    fixture = ROOT / fixture_name
    for name, expected_hash in value.get("fixture_hashes", {}).items():
        raw = (ROOT / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != expected_hash:
            raise ValueError("reviewed fixture hash changed: " + name)
        text = raw.decode()
        if text.count("  trap cleanup EXIT\n") != 1:
            raise ValueError("fixture cleanup differs from its reviewed form")
        if re.search(r"DEBUG|BASH_COMMAND|trap\s|set -T|functrace", text.replace("  trap cleanup EXIT\n", "")):
            raise ValueError("fixture contains unreviewed shell instrumentation")
    if re.search(r"DEBUG|BASH_COMMAND|trap\s|set -T|functrace", fixture.read_text()):
        raise ValueError("fixture contains unreviewed shell instrumentation")
    tree = ast.parse(fixture.read_text())
    parents = {}
    for node in ast.walk(tree):
        for child in ast.iter_child_nodes(node):
            parents[child] = node
    guarded = {"json_artifact", "text_artifact"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in ("read_bytes", "read_text"):
            ancestor = parents.get(node)
            while ancestor is not None and not isinstance(ancestor, ast.FunctionDef):
                ancestor = parents.get(ancestor)
            if ancestor is None or ancestor.name not in guarded:
                raise ValueError("artifact read outside a shape-checking helper")
        if isinstance(node, ast.ImportFrom) and node.module and "mock" in node.module:
            raise ValueError("test doubles need a contract audit")
        if isinstance(node, (ast.Import, ast.ImportFrom)) and any("mock" in alias.name for alias in node.names):
            raise ValueError("test doubles need a contract audit")
    env = {key: item for key, item in os.environ.items() if not key.startswith("HELPER_")}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    with tempfile.TemporaryDirectory(prefix="helper-snapshot-preflight-") as directory:
        copy = Path(directory).resolve()
        for name in value["inputs"]:
            source, target = ROOT / name, copy / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
        library = copy / "bin/lib/git-environment.bash"
        if not library.is_file():
            raise ValueError("fixture Git environment library missing from copy")
        if invocation:
            code = "import runpy,sys; sys.path.insert(0,'tests'); import helper_snapshot_judge; runpy.run_path('tests/helper_invocation_test.py')"
            libraries = [library, copy / "bin/lib/capture-child.bash"]
        else:
            scripts = copy / "plugins/plant-defects/scripts"
            code = ("import runpy,sys; from pathlib import Path; sys.path.insert(0,'tests'); import helper_snapshot_judge; "
                    f"p=Path({str(scripts)!r}); sys.path.insert(0,str(p)); import helper_snapshot_judge_test; "
                    "import checked_core; "
                    "[runpy.run_path(str(p/name)) for name in ['helper-snapshot','checked-gate','checked-plant']]; "
                    "runpy.run_path('tests/helper_snapshot_test.py')")
            libraries = [*copy.glob("plugins/*/scripts/*.bash"), library]
        subprocess.run([sys.executable, "-B", "-c", code], cwd=copy, env=env, check=True, timeout=60)
        for library in libraries:
            subprocess.run(["bash", "-euo", "pipefail", "-c", 'source "$1"', "_", str(library)],
                           cwd=copy, env=env, check=True, timeout=60)
        if invocation:
            if value.get("setup") != "tests/fixtures/helper-invocation-setup":
                raise ValueError("missing instruction alias setup")
            subprocess.run(["bash", "-euo", "pipefail", value["setup"]], cwd=copy, env=env, check=True, timeout=60)
        subprocess.run(["bash", "-euo", "pipefail", value["check"]], cwd=copy, env=env, check=True, timeout=300)
    print("Preflight: copied loads, guarded artifacts, reviewed instrumentation, pinned wrappers and baseline completed")
    print("Fixture wrapper SHA-256: " + hashlib.sha256(expected_wrapper).hexdigest())


if __name__ == "__main__":
    main()
