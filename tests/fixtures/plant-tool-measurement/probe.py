"""Guarded verdicts for the current gate action, tree and codec source plants."""

import ast
import importlib.machinery
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True


def load_gate():
    scripts = Path.cwd() / "plugins/plant-defects/scripts"
    sys.path.insert(0, str(scripts))
    loader = importlib.machinery.SourceFileLoader("measured_gate", str(scripts / "checked-gate"))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def receipt(gate, path):
    if not path.is_file() or path.is_symlink():
        raise RuntimeError("receipt artifact missing or invalid")
    value = gate.load(path)
    if not isinstance(value, dict) or not isinstance(value.get("checks"), list) or not value["checks"]:
        raise RuntimeError("receipt artifact shape unavailable")
    if type(value.get("success")) is not bool or type(value.get("action_refused")) is not bool:
        raise RuntimeError("receipt artifact outcome unavailable")
    return value


def verdict(condition, name):
    print(("OK " if condition else "ASSERT ") + name)
    return 0 if condition else 1


def main(name):
    gate = load_gate()
    if name == "codec-bypass":
        tree = ast.parse((Path.cwd() / "plugins/plant-defects/scripts/checked-gate").read_text())
        return verdict(not any(isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name)
                               and node.value.id == "json" and node.attr == "loads" for node in ast.walk(tree)), name)
    if name not in ("action-verdict", "tree-guard"):
        raise ValueError("unknown proof")
    with tempfile.TemporaryDirectory(prefix="plant-measure-probe-") as directory:
        work = Path(directory)
        root = work / "repo"
        root.mkdir()

        def git(*args):
            return subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, text=True).stdout.strip()

        git("init", "--quiet", "--template=")
        git("config", "user.name", "Fixture")
        git("config", "user.email", "fixture@example.invalid")
        (root / "subject").write_text("valid\n")
        git("add", "subject")
        head = git("commit-tree", git("write-tree"), "-m", "fixture")
        git("update-ref", "HEAD", head)
        marker = work / "action"
        if name == "action-verdict":
            patch = work / "invalid.patch"
            patch.write_text("not a patch\n")
            check = ["git", "apply", "--check", str(patch)]
        else:
            check = ["bash", "-c", "echo changed > subject"]
        manifest = dict(checks=[dict(argv=check, inputs=["HEAD", "tree"])],
                        action=["bash", "-c", 'echo action > "$1"', "_", str(marker)])
        path = work / "manifest.json"
        path.write_text(json.dumps(manifest))
        code = gate.run(path, work / "out", root)
        value = receipt(gate, work / "out/receipt.json")
        return verdict(code == 1 and value["action_refused"] and not marker.exists(), name)


if __name__ == "__main__":
    for proof in ("action-verdict", "tree-guard", "codec-bypass"):
        code = main(proof)
        if code:
            raise SystemExit(code)
    print("OK all-gate-source-proofs")
