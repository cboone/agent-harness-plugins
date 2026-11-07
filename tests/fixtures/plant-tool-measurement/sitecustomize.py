"""Opt-in process and code-load observation for the plant-tool measurement."""

import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import time


def install():
    directory = os.environ.get("PLANT_MEASURE_EVENTS")
    if directory is None:
        return
    destination = Path(directory) / f"{os.getpid()}.jsonl"
    start = int(os.environ["PLANT_MEASURE_START_NS"])
    busy = False

    def emit(value):
        descriptor = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        try:
            data = (json.dumps(dict(pid=os.getpid(), time_ns=time.time_ns(), **value)) + "\n").encode()
            if os.write(descriptor, data) != len(data):
                raise OSError("short measurement event write")
        finally:
            os.close(descriptor)

    def code(path, kind):
        nonlocal busy
        if busy or not isinstance(path, (str, bytes, os.PathLike)) or str(path).startswith("<"):
            return
        busy = True
        try:
            target = Path(os.fsdecode(path)).absolute()
            info = target.stat()
            if not stat.S_ISREG(info.st_mode):
                return
            birth = getattr(info, "st_birthtime", None)
            if birth is None:
                raise RuntimeError("file birth time required for measurement")
            birth_ns = int(birth * 1_000_000_000)
            newly_written = max(birth_ns, info.st_mtime_ns) >= start
            emit(dict(kind=kind, path=str(target), device=info.st_dev, inode=info.st_ino,
                      birth_ns=birth_ns, mtime_ns=info.st_mtime_ns, mode=stat.S_IMODE(info.st_mode),
                      newly_written=newly_written,
                      sha256=hashlib.sha256(target.read_bytes()).hexdigest() if newly_written else None))
        except FileNotFoundError:
            emit(dict(kind="missing-code", path=os.fsdecode(path)))
        except Exception as error:
            emit(dict(kind="error", cause=repr(error)))
        finally:
            busy = False

    original = subprocess.Popen.__init__

    def started(process, *args, **kwargs):
        original(process, *args, **kwargs)
        argv = kwargs.get("args", args[0] if args else None)
        if not isinstance(argv, (list, tuple)) or not argv:
            emit(dict(kind="unsupported-launch", argv=repr(argv)))
            return
        executable = os.fsdecode(kwargs.get("executable") or argv[0])
        target = shutil.which(executable, path=(kwargs.get("env") or os.environ).get("PATH"))
        if target is not None:
            code(target, "process-executable")
        if Path(executable).name in ("bash", "sh", "zsh") and "-c" not in argv:
            for operand in argv[1:]:
                if operand == "pipefail" or operand.startswith("-"):
                    continue
                candidate = Path(operand)
                if not candidate.is_absolute():
                    candidate = Path(kwargs.get("cwd") or os.getcwd()) / candidate
                code(candidate, "shell-script")
                break
        emit(dict(kind="started", child_pid=process.pid, argv=list(map(os.fsdecode, argv))))

    def audit(event, args):
        if event == "exec":
            code(args[0].co_filename, "python-code")

    subprocess.Popen.__init__ = started
    sys.addaudithook(audit)
    emit(dict(kind="observer-start", observer=str(Path(__file__).absolute())))


install()
