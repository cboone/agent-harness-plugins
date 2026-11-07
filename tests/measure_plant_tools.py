"""Measure selected current source plants and an ordinary plant without changing runners.

The macOS-only observer counts newly written code file versions actually observed
at successful Python-owned process starts or Python exec events. It does not trace
arbitrary shell descendants. The pinned fixtures launch existing system utilities
from shell; all newly written shell entry points are launched by checked_core.
"""

import argparse
import ast
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
FIXTURE = ROOT / "tests/fixtures/plant-tool-measurement"
MANIFESTS = ("2026-11-07-plant-tool-measurement-plants.json",
             "2026-11-07-plant-tool-measurement-ordinary-plants.json")
CATEGORIES = ("trusted-runner-bundle", "variant-subject", "other")
SHELLS = {
    "gate-check.sh": '#!/usr/bin/env bash\nset -euo pipefail\n\nexec uv run --no-project python tests/fixtures/plant-tool-measurement/probe.py\n',
    "ordinary-check.sh": '#!/usr/bin/env bash\nset -euo pipefail\n\nfunction main() {\n  local value\n  value="$(cat docs/reviews/2026-11-07-plant-tool-measurement-plants/subject.txt)"\n  if [[ "${value}" != valid ]]; then\n    echo \'ASSERT ordinary-subject\'\n    return 1\n  fi\n  echo \'OK ordinary-subject\'\n}\n\nmain "$@"\n',
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def load_artifact(path, fields):
    require(path.is_file() and not path.is_symlink(), f"missing regular artifact: {path}")
    value = json.loads(path.read_text())
    require(isinstance(value, dict) and all(name in value for name in fields), f"invalid artifact shape: {path}")
    return value


def save(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def fingerprint(folder):
    require(folder.is_dir() and not folder.is_symlink(), f"not an owned real bundle: {folder}")
    files = {}
    for path in sorted(folder.rglob("*")):
        info = path.lstat()
        require(info.st_uid == os.getuid() and not path.is_symlink(), f"unowned or symlinked bundle member: {path}")
        if stat.S_ISDIR(info.st_mode):
            continue
        require(stat.S_ISREG(info.st_mode), f"nonregular bundle member: {path}")
        files[str(path.relative_to(folder))] = dict(sha256=digest(path.read_bytes()), mode=stat.S_IMODE(info.st_mode))
    return files


def verify_bundle(bundle):
    manifest = load_artifact(bundle.parent / "bundle.json", ("files", "source", "version"))
    require(bundle.stat().st_uid == os.getuid(), "bundle is not owned")
    require(fingerprint(bundle) == manifest["files"], "bundle hash, mode or membership changed")
    return manifest


def snapshot(out):
    out.mkdir(parents=True, exist_ok=False)
    source = ROOT / "plugins/plant-defects"
    original = fingerprint(source)
    bundle = out / "bundle"
    shutil.copytree(source, bundle)
    require(fingerprint(bundle) == original, "snapshot differs from source")
    version = load_artifact(source / ".claude-plugin/plugin.json", ("version",))["version"]
    save(out / "bundle.json", dict(source=str(source), version=version, files=original))
    verify_bundle(bundle)


def input_identity():
    names = {"tests/measure_plant_tools.py", "tests/fixtures/plant-tool-measurement/sitecustomize.py"}
    for name in MANIFESTS:
        manifest = load_artifact(ROOT / name, ("inputs", "check", "variants", "green"))
        names.update([name, *manifest["inputs"]])
    return {name: dict(sha256=digest((ROOT / name).read_bytes()),
                       mode=stat.S_IMODE((ROOT / name).stat().st_mode)) for name in sorted(names)}


def environment():
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    for key in ("PLANT_MEASURE_EVENTS", "PLANT_MEASURE_START_NS", "PYTHONPATH"):
        env.pop(key, None)
    env.update(PYTHONDONTWRITEBYTECODE="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull,
               GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0")
    return env


def run(argv, *, cwd, env, log):
    with log.open("wb") as output:
        subprocess.run(argv, cwd=cwd, env=env, stdout=output, stderr=subprocess.STDOUT, check=True)


def preflight(out):
    out.mkdir(parents=True, exist_ok=False)
    # Fixture shells are allowlisted in full, so multiline instrumentation also fails.
    for name, expected in SHELLS.items():
        text = (FIXTURE / name).read_text()
        require(text == expected, f"fixture shell differs from reviewed form: {name}")
        require(not any(word in text for word in ("DEBUG", "BASH_COMMAND", "trap", "functrace", "set -T")),
                f"fixture shell instrumentation: {name}")
    probe = ast.parse((FIXTURE / "probe.py").read_text())
    for node in ast.walk(probe):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            require("mock" not in ast.unparse(node), "test double requires a real contract")
        if isinstance(node, ast.FunctionDef) and node.name != "receipt":
            require(not any(isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute)
                            and call.func.attr == "load" for call in ast.walk(node)),
                    "receipt reads must use the guarded receipt helper")
    baselines = []
    for name in MANIFESTS:
        manifest = load_artifact(ROOT / name, ("inputs", "check", "variants", "green"))
        require(isinstance(manifest["inputs"], list) and manifest["variants"], "empty preflight manifest")
        for variant in manifest["variants"]:
            with tempfile.TemporaryDirectory(prefix="plant-tool-preflight-") as directory:
                subject = Path(directory)
                for relative in manifest["inputs"]:
                    source = ROOT / relative
                    target = subject / relative
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(source, target)
                label = variant["name"]
                if "ordinary" not in name:
                    # These are the Python modules loaded by the selected probes.
                    imports = (
                        "import sys, importlib.util; from pathlib import Path; "
                        "sys.path.insert(0, str(Path.cwd() / 'plugins/plant-defects/scripts')); "
                        "import checked_core; "
                        "s=importlib.util.spec_from_file_location('probe', 'tests/fixtures/plant-tool-measurement/probe.py'); "
                        "m=importlib.util.module_from_spec(s); s.loader.exec_module(m); m.load_gate()"
                    )
                    run([sys.executable, "-c", imports], cwd=subject, env=environment(), log=out / f"{label}-imports.log")
                log = out / f"{label}-baseline.log"
                run(["bash", "-euo", "pipefail", "--", manifest["check"]], cwd=subject, env=environment(), log=log)
                require(log.is_file(), "baseline log missing")
                output = log.read_text()
                require(all(marker in output for marker in manifest["green"]["contains"]), "baseline verdict missing")
                baselines.append(dict(manifest=name, variant=label, log=str(log)))
    save(out / "preflight.json", dict(inputs=input_identity(), baselines=baselines))


def category(path, bundle):
    candidate = Path(path)
    if candidate.is_relative_to(bundle):
        return "trusted-runner-bundle"
    if any(part.startswith("checked-plant-") and index + 1 < len(candidate.parts)
           and candidate.parts[index + 1] == "subject" for index, part in enumerate(candidate.parts)):
        return "variant-subject"
    return "other"


def read_events(directory):
    require(directory.is_dir(), "observer directory missing")
    events = []
    for path in sorted(directory.glob("*.jsonl")):
        require(path.is_file() and not path.is_symlink(), "observer artifact is not a regular file")
        for line in path.read_text().splitlines():
            event = json.loads(line)
            require(isinstance(event, dict) and "kind" in event and "pid" in event, "observer event malformed")
            events.append(event)
    require(any(event["kind"] == "observer-start" for event in events), "observer never started")
    require(not any(event["kind"] in ("error", "missing-code", "unsupported-launch") for event in events),
            "observer has incomplete events")
    return events


def count_events(events, bundle):
    versions = {name: set() for name in CATEGORIES}
    launches = dict.fromkeys(CATEGORIES, 0)
    for event in events:
        if event["kind"] not in ("python-code", "process-executable", "shell-script") or not event["newly_written"]:
            continue
        name = category(event["path"], bundle)
        versions[name].add(tuple(event[key] for key in ("path", "device", "inode", "birth_ns", "mtime_ns", "sha256")))
        launches[name] += 1
    return {name: dict(new_code_file_versions=len(versions[name]),
                       launch_or_load_events_of_new_code=launches[name]) for name in CATEGORIES}


def sampler_window(path, start, end, offset):
    # Wait for one completed sampler interval that reaches the end of this run.
    # Preserve raw overlapping records; no per-process CPU is inferred from a group.
    samples = []
    with path.open() as stream:
        stream.seek(offset)
        while True:
            position = stream.tell()
            line = stream.readline()
            if line and line.endswith("\n"):
                row = json.loads(line)
                require(isinstance(row, dict) and all(key in row for key in ("time", "interval_seconds", "groups")),
                        "sampler row shape unavailable")
                finish = datetime.fromisoformat(row["time"]).timestamp()
                begin = finish - row["interval_seconds"]
                if begin < end and finish > start:
                    samples.append(row)
                if finish >= end:
                    return samples
            else:
                stream.seek(position)
                time.sleep(1)


def measure(out, bundle, preflight_path, sampler, repeat):
    require(sys.platform == "darwin", "measurement requires macOS file birth times")
    prior = load_artifact(preflight_path, ("inputs", "baselines"))
    require(prior["inputs"] == input_identity() and prior["baselines"], "preflight is stale or incomplete")
    verify_bundle(bundle)
    out.mkdir(parents=True, exist_ok=False)
    runs = []
    for number in range(1, repeat + 1):
        work = out / f"repeat-{number}"
        work.mkdir()
        events = work / "events"
        events.mkdir()
        # Only consume newly appended samples; the historical log can be large.
        # If a write is incomplete, retain that row's start as the read cursor.
        with sampler.open("rb") as stream:
            stream.seek(0, os.SEEK_END)
            sampler_offset = stream.tell()
            if sampler_offset:
                stream.seek(sampler_offset - 1)
                if stream.read(1) != b"\n":
                    while sampler_offset > 0:
                        sampler_offset -= 1
                        stream.seek(sampler_offset)
                        if stream.read(1) == b"\n":
                            sampler_offset += 1
                            break
        start_ns = time.time_ns()
        start_wall = time.monotonic()
        env = environment()
        env.update(PYTHONPATH=str(FIXTURE), PLANT_MEASURE_EVENTS=str(events), PLANT_MEASURE_START_NS=str(start_ns))
        exits = []
        for index, manifest in enumerate(MANIFESTS):
            verify_bundle(bundle)
            log = work / f"plant-{index}.log"
            run(["uv", "run", "--script", str(bundle / "scripts/checked-plant"), "run",
                 str(ROOT / manifest), str(work / f"plant-{index}")], cwd=ROOT, env=env, log=log)
            exits.append(dict(manifest=manifest, log=str(log), exit_code=0))
        elapsed = time.monotonic() - start_wall
        end_ns = time.time_ns()
        observations = read_events(events)
        counts = count_events(observations, bundle)
        row = dict(repeat=number, start_ns=start_ns, end_ns=end_ns, wall_seconds=elapsed, counts=counts, commands=exits)
        save(work / "counts.json", row)
        print(json.dumps(row), flush=True)
        raw = sampler_window(sampler, start_ns / 1e9, end_ns / 1e9, sampler_offset)
        save(work / "sampler-window.json", dict(source=str(sampler), samples=raw))
        row["security_cpu"] = dict(
            scope="whole-host overlapping sampler intervals, includes activity outside the workload",
            grouped_cpu_seconds=sum(sample["groups"]["system:security"]["cpu_seconds"] for sample in raw),
            interval_seconds=sum(sample["interval_seconds"] for sample in raw),
            individual_cpu_seconds={name: None for name in ("XProtect", "syspolicyd", "trustd")},
            unavailable="sampler stores system:security together, without individual process counters",
            loads=[sample["load"] for sample in raw],
        )
        save(work / "counts.json", row)
        runs.append(row)
    save(out / "measurement.json", dict(
        inputs=input_identity(), bundle=str(bundle), bundle_manifest_sha256=digest((bundle.parent / "bundle.json").read_bytes()),
        scope="current action-verdict, tree-guard and codec-bypass source mutations with guarded explicit-verdict probes; ordinary data-file plant",
        limitations=["Python-owned successful process starts and Python exec events; no general shell descendant tracer",
                     "code-load events include Python modules; versions deduplicate path, file identity, content and write time",
                     "trusted bundle snapshot predates each measured run, as with an owned worker snapshot",
                     "preflight and render are outside the measured window; observer adds process and hashing overhead"],
        runs=runs,
    ))


def report(measurement, receipt, destination):
    value = load_artifact(measurement, ("runs", "scope", "limitations", "inputs"))
    require(value["inputs"] == input_identity(), "measurement inputs changed")
    lines = ["TOOLING: runner-cache measurement first, CONDUCTOR gate de902e9b.", "",
             f"Checked measurement and render group: {receipt}", f"Saved output: {measurement}", "",
             value["scope"], "", "Counts: newly written code file versions / launch or load events of those versions."]
    totals = dict.fromkeys(CATEGORIES, 0)
    for row in value["runs"]:
        lines.extend(["", f"Repeat {row['repeat']}: wall {row['wall_seconds']:.6f} seconds."])
        for name in CATEGORIES:
            item = row["counts"][name]
            totals[name] += item["new_code_file_versions"]
            lines.append(f"{name}: {item['new_code_file_versions']} / {item['launch_or_load_events_of_new_code']}.")
        cpu = row["security_cpu"]
        lines.append(f"Combined system:security CPU: {cpu['grouped_cpu_seconds']:.6f} seconds over "
                     f"{cpu['interval_seconds']:.6f} seconds of overlapping whole-host intervals.")
        lines.append(f"Individual XProtect, syspolicyd and trustd: unavailable. {cpu['unavailable']}.")
    lines.extend(["", "Limits:", *["- " + item for item in value["limitations"]]])
    if totals["variant-subject"] > totals["trusted-runner-bundle"]:
        lines.extend(["", "STOP under the measurement-first call: per-variant subjects dominate trusted runner bundles.",
                      "No cache implementation has started. A bundle-only cache does not address the measured source of new code copies.",
                      "Proposed next design: keep subjects private; explicitly separate immutable code phases from per-run writable state, "
                      "with setup effects and restoration specified before implementation. Sharing mutable subjects is not authorized.",
                      "Request a phase/workspace design decision and sampler-data guidance before further implementation."])
    else:
        lines.extend(["", "The saved split needs TOOLING assessment of whether trusted runner files are a meaningful share."])
    destination.write_text("\n".join(lines) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="operation", required=True)
    for name in ("snapshot", "preflight"):
        sub.add_parser(name).add_argument("out", type=Path)
    sub.add_parser("verify-bundle").add_argument("bundle", type=Path)
    execute = sub.add_parser("measure")
    execute.add_argument("out", type=Path)
    execute.add_argument("--bundle", type=Path, required=True)
    execute.add_argument("--preflight", type=Path, required=True)
    execute.add_argument("--sampler", type=Path, required=True)
    execute.add_argument("--repeat", type=int, default=2)
    publish = sub.add_parser("report")
    publish.add_argument("measurement", type=Path)
    publish.add_argument("--receipt", type=Path, required=True)
    publish.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.operation == "snapshot":
        snapshot(args.out.absolute())
    elif args.operation == "verify-bundle":
        verify_bundle(args.bundle.absolute())
    elif args.operation == "preflight":
        preflight(args.out.absolute())
    elif args.operation == "measure":
        require(args.repeat > 0, "positive repeat count required")
        measure(args.out.absolute(), args.bundle.absolute(), args.preflight, args.sampler, args.repeat)
    else:
        report(args.measurement, args.receipt, args.out)


if __name__ == "__main__":
    main()
