"""Shared bounded execution, regular-file IO and evidence publication."""

from contextlib import contextmanager, ExitStack
import errno
import hashlib
import base64
import fcntl
from contextvars import ContextVar
import uuid
import json
import math
import os
from pathlib import Path
import re
import selectors
import signal
import stat
import subprocess
import sys
import threading
import tempfile
import time

OUTPUT_LIMIT = 1024 * 1024
CLEANUP_MARGIN = 15
PLANT_WALL_RATIO = 3
CPU_SAMPLE_INTERVAL = 0.25
IO_LIMIT = 15
ACTIVE_DEADLINE = ContextVar("supervision_deadline", default=None)
ACTIVE_RUNTIME = ContextVar("supervision_runtime", default=None)
AUDIT_CACHE = {}


def remaining(deadline, phase):
    budget = deadline - time.monotonic()
    if budget <= 0:
        raise TimeoutError(f"{phase} deadline exceeded")
    return budget


def deadline_after(limit):
    require(valid_duration(limit) and limit > 0, "invalid fixed wall-clock limit")
    return time.monotonic() + limit


def phase_deadline(deadline, phases_left):
    now = time.monotonic()
    return now + max(0, deadline - now) / phases_left


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def failure_cause(error):
    cause = f"{type(error).__name__}: {error}"
    for name in ("stdout", "stderr"):
        value = getattr(error, name, None)
        if value is not None:
            value = value[:OUTPUT_LIMIT]
            if isinstance(value, bytes):
                value = value.decode("utf-8", errors="replace")
            cause += f"; {name}: {value!r}"
    return "; ".join([cause, *getattr(error, "__notes__", [])])


def attempt_cleanup(cleanup, label, causes=None, *, failure=None):
    try:
        cleanup()
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        cause = label + ": " + failure_cause(error)
        if failure is not None:
            failure.add_note(cause)
        elif causes is not None:
            causes.append(cause)
        else:
            raise


@contextmanager
def cleanup_after(cleanup, label, causes=None):
    try:
        yield
    except BaseException:
        attempt_cleanup(cleanup, label, causes, failure=sys.exception())
        raise
    else:
        attempt_cleanup(cleanup, label, causes)


@contextmanager
def temporary_directory(*, prefix, cleanup_causes=None):
    work = tempfile.TemporaryDirectory(prefix=prefix)
    with cleanup_after(work.cleanup, "temporary directory cleanup", cleanup_causes):
        yield work.name


def write_temporary_bytes(path, content):
    stream = path.open("wb")
    with cleanup_after(stream.close, "temporary file close"):
        stream.write(content)
        stream.flush()


def write_json(path, value):
    content = (encode_json(value, indent=2) + "\n").encode("utf-8")
    temporary = path.with_suffix(".tmp")
    write_temporary_bytes(temporary, content)
    temporary.replace(path)


def relative(value):
    require(isinstance(value, str) and value, "input path must be a string")
    path = Path(value)
    require(not path.is_absolute() and all(p not in ("", ".", "..") for p in value.split("/")),
            "input paths must be normalized relative paths")
    return path


@contextmanager
def regular_file(path, *, root=None, reserve=False, write=False, read=True, lock=None, deadline=None, offset=0):
    current = path.parent.resolve() if root is None else root.resolve()
    parts = (path.name,) if root is None else path.relative_to(root).parts
    for part in parts:
        current = current / part
        require(not current.is_symlink(), "symlinked input paths are unsupported: " + str(path))
    created = False
    flags = os.O_RDWR if reserve else os.O_RDONLY
    try:
        if reserve:
            try:
                descriptor = os.open(current, flags | os.O_NONBLOCK | os.O_CREAT | os.O_EXCL, 0o666)
                created = True
            except FileExistsError:
                descriptor = os.open(current, flags | os.O_NONBLOCK)
        elif write:
            descriptor = os.open(current, os.O_RDWR | os.O_NONBLOCK)
        else:
            descriptor = os.open(current, os.O_RDONLY | os.O_NONBLOCK)
        with cleanup_after(lambda: os.close(descriptor), "regular file descriptor close"):
            info = os.fstat(descriptor)
            require(stat.S_ISREG(info.st_mode), "input must be a regular file")
            if lock is not None:
                active_deadline = ACTIVE_DEADLINE.get()
                if deadline is None:
                    deadline = active_deadline
                elif active_deadline is not None:
                    deadline = min(deadline, active_deadline)
                deadline = deadline if deadline is not None else deadline_after(IO_LIMIT)
                while True:
                    try:
                        fcntl.flock(descriptor, lock | fcntl.LOCK_NB)
                        break
                    except BlockingIOError:
                        if time.monotonic() >= deadline:
                            raise TimeoutError("journal lock deadline exceeded")
                        time.sleep(0.001)
            stream = os.fdopen(descriptor, "r+b" if reserve or write else "rb", closefd=False)
            with cleanup_after(stream.close, "regular file stream close"):
                require(type(offset) is int and 0 <= offset <= info.st_size, "regular input was truncated")
                stream.seek(offset)
                data = stream.read() if read else b""
                yield stream, data, stat.S_IMODE(info.st_mode), created
    except RuntimeError as error:
        raise ValueError(failure_cause(error)) from error


def read_regular(path, *, root=None, lock=False, deadline=None):
    with regular_file(path, root=root, lock=fcntl.LOCK_SH if lock else None, deadline=deadline) as (_, data, mode, _):
        return data, mode


def terminate_group(pid, requested_signal=signal.SIGKILL):
    try:
        os.killpg(pid, requested_signal)
    except ProcessLookupError:
        pass


def launch(argv, *, deadline=None, synchronous=False, **options):
    active = ACTIVE_DEADLINE.get()
    if active is not None:
        deadline = active if deadline is None else min(deadline, active)
    require(deadline is not None, "process launch requires an active deadline")
    token = ACTIVE_DEADLINE.set(deadline)
    try:
        operation = subprocess.run if synchronous else subprocess.Popen
        if synchronous:
            options.update(timeout=remaining(deadline, "process inspection"))
        remaining(ACTIVE_DEADLINE.get(), "process launch")
        return operation(argv, **options)
    finally:
        ACTIVE_DEADLINE.reset(token)


def is_live_state(state):
    if not re.fullmatch(r"[DIRSTtUWXZ][<>+AELNsVWXl]*", state):
        return True
    return state[0] != "Z" and "E" not in state[1:]


def process_rows(stdout):
    # Trust ps to emit documented rows, including nonnegative IDs and flag order.
    # Reject rows that cannot be split into fields or parsed as IDs.
    for line in stdout.splitlines():
        member, group, state = line.split()
        yield int(member), int(group), state


def ps_environment(**overrides):
    return dict(os.environ, COLUMNS="10000", LINES="1000", **overrides)


def live_group(pid, deadline):
    """List live group members. Unknown or malformed member states count as live."""
    listing = launch(["ps", "-axo", "pid=,pgid=,stat="], deadline=deadline, synchronous=True,
                     env=ps_environment(), stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True)
    require(not listing.stderr, "group inspection failed: " + listing.stderr)
    return [member for member, group, state in process_rows(listing.stdout)
            if group == pid and is_live_state(state)]


def process_cpu_reader():
    """Return user + system CPU seconds, including children already waited for."""
    if sys.platform == "linux":
        ticks = os.sysconf("SC_CLK_TCK")

        def read(pid):
            try:
                data, _ = read_regular(Path(f"/proc/{pid}/stat"))
                fields = data.rsplit(b")", 1)[1].split()
            except (FileNotFoundError, ProcessLookupError):
                return 0
            return sum(map(int, fields[11:15])) / ticks

        return read
    require(sys.platform == "darwin", "plant CPU accounting requires macOS or Linux")
    import ctypes

    timebase = (ctypes.c_uint32 * 2)()
    require(ctypes.CDLL(None).mach_timebase_info(timebase) == 0 and all(timebase),
            "could not read the Darwin CPU timebase")
    seconds_per_tick = timebase[0] / timebase[1] / 1e9
    proc_pid_rusage = ctypes.CDLL("/usr/lib/libproc.dylib", use_errno=True).proc_pid_rusage
    proc_pid_rusage.argtypes = (ctypes.c_int, ctypes.c_int, ctypes.c_void_p)
    # rusage_info_v1 contains a 16-byte UUID, 10 process and 6 child counters.
    usage = (ctypes.c_uint64 * 18)()

    def read(pid):
        if proc_pid_rusage(pid, 1, usage) != 0:
            error = ctypes.get_errno()
            if error == errno.ESRCH:
                return 0
            raise OSError(error, os.strerror(error))
        return (usage[2] + usage[3] + usage[12] + usage[13]) * seconds_per_tick

    return read


def ps_cpu_seconds(value):
    days, separator, clock = value.partition("-")
    seconds = int(days) * 86400 if separator else 0
    fields = (clock if separator else days).split(":")
    return seconds + sum(float(field) * 60 ** place for place, field in enumerate(reversed(fields)))


class PlantClock:
    def __init__(self, pid, allocation, read_cpu):
        self.pid = pid
        self.start = allocation["started_at"]
        self.wall = allocation["execution_deadline"]
        self.limit = allocation["requested"]
        self.read_cpu = read_cpu
        self.sample_at = self.start + CPU_SAMPLE_INTERVAL
        self.cpu = 0.0
        self.expiration = None

    def sample(self):
        listing = launch(["ps", "-axo", "pid=,ppid=,pgid=,time="], deadline=self.wall, synchronous=True,
                         env=ps_environment(), stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True)
        require(not listing.stderr, "CPU process inspection failed: " + listing.stderr)
        children, parents, fallback, group_members = {}, {}, {}, []
        for line in listing.stdout.splitlines():
            pid_text, parent_text, group_text, cpu_text = line.split()
            pid, parent, group = map(int, (pid_text, parent_text, group_text))
            children.setdefault(parent, []).append(pid)
            parents[pid] = parent
            fallback[pid] = cpu_text
            if group == self.pid:
                group_members.append(pid)
        pending, members = [self.pid, *group_members], set()
        for pid in pending:
            if pid not in members:
                members.add(pid)
                pending.extend(children.get(pid, ()))
        # Read ancestors first so a concurrent reap can only move CPU into an
        # already-read record. The following sample picks up the transferred CPU.
        pending = [pid for pid in members if parents.get(pid) not in members]
        seconds, unreadable = 0.0, []
        for pid in pending:
            try:
                seconds += self.read_cpu(pid)
            except PermissionError:
                # A setuid command can deny the native per-process query.
                seconds += ps_cpu_seconds(fallback[pid])
                unreadable.append(pid)
            pending.extend(children.get(pid, ()))
        self.cpu = max(self.cpu, seconds)
        return unreadable

    def remaining(self, *, final=False):
        now = time.monotonic()
        unreadable = []
        if now < self.wall and (final or now >= self.sample_at):
            try:
                unreadable = self.sample()
            except (subprocess.TimeoutExpired, TimeoutError):
                if time.monotonic() < self.wall:
                    raise
            now = time.monotonic()
            self.sample_at = now + CPU_SAMPLE_INTERVAL
        # Samples can lose CPU when a worker leaves the tree, is reaped outside
        # it, or completes between samples. The wall backstop still bounds the phase.
        if self.cpu >= self.limit:
            limit = "cpu"
        elif now >= self.wall:
            limit = "wall"
        else:
            limit = None
        if limit is not None:
            self.expiration = dict(limit=limit, cpu_seconds=self.cpu, wall_seconds=now - self.start)
            return 0
        if final:
            require(not unreadable, f"incomplete CPU accounting for process IDs {unreadable}")
        return min(self.wall, self.sample_at) - now


def leader_identity(pid, deadline):
    result = launch(["ps", "-o", "lstart=", "-o", "command=", "-p", str(pid)], deadline=deadline, synchronous=True,
                    env=ps_environment(LC_ALL="C", TZ="UTC"), stdin=subprocess.DEVNULL,
                    capture_output=True, text=True, check=True)
    require(not result.stderr, "group leader inspection failed: " + result.stderr)
    # Require the documented ps fields and a parseable date. Trust ps to supply the correct weekday.
    fields = result.stdout.strip().split(maxsplit=5)
    require(len(fields) == 6 and fields[-1], "unreadable group leader identity")
    start = " ".join(fields[:5])
    try:
        time.strptime(start, "%a %b %d %H:%M:%S %Y")
    except ValueError as error:
        raise ValueError("unreadable group leader start time") from error
    return dict(start=start, command=fields[-1])


def classify_leader(recorded, current):
    if not all(isinstance(value, dict) and all(isinstance(value.get(key), str) and value[key]
                                             for key in ("start", "command")) for value in (recorded, current)):
        return "unknown"
    if recorded["start"] != current["start"]:
        return "reused"
    return "survivor" if recorded["command"] == current["command"] else "unknown"


def stop_group(pid, deadline, *, phase_expirations=None, term_deadline=None):
    members, error = None, None
    phase_expirations = phase_expirations if phase_expirations is not None else []
    term_deadline = term_deadline if term_deadline is not None else phase_deadline(deadline, 2)
    try:
        members = live_group(pid, phase_deadline(term_deadline, 2))
        if not members:
            return members, None
        for requested_signal, signal_deadline in ((signal.SIGTERM, term_deadline), (signal.SIGKILL, deadline)):
            try:
                terminate_group(pid, requested_signal)
            except PermissionError as failure:
                if failure.errno == errno.EPERM:
                    try:
                        if not live_group(pid, signal_deadline):
                            remaining(signal_deadline, "signal observation")
                            return [], None
                    except (OSError, ValueError, subprocess.SubprocessError) as inspection:
                        failure.add_note("signal observation: " + failure_cause(inspection))
                raise
            while True:
                if time.monotonic() >= signal_deadline:
                    phase_expirations.append(dict(phase=requested_signal.name, cause="signal observation deadline exceeded"))
                    break
                try:
                    members = live_group(pid, signal_deadline)
                except (subprocess.TimeoutExpired, TimeoutError) as failure:
                    phase_expirations.append(dict(phase=requested_signal.name, cause=failure_cause(failure)))
                    if requested_signal != signal.SIGTERM:
                        raise
                    break
                if not members:
                    return members, None
                time.sleep(min(0.01, max(0, signal_deadline - time.monotonic())))
        error = "group shutdown deadline exceeded after SIGKILL"
    except (OSError, ValueError, subprocess.SubprocessError) as failure:
        error = failure_cause(failure)
        try:
            terminate_group(pid)
        except OSError as failure:
            error += "; cleanup: " + failure_cause(failure)
    return members, error


def observe(journal, kind, target, **data):
    if journal is not None:
        try:
            journal.append(kind, target, **data)
        except (OSError, ValueError) as error:
            journal.note_failure(failure_cause(error))


def read_spool(stream):
    stream.seek(0)
    return stream.read(OUTPUT_LIMIT + 1)


def command(argv, root, timeout, *, git_boundary=False, env_overrides=None, journal=None, target=None,
            allocation=None, step=None, stdout_digest=None):
    runtime = ACTIVE_RUNTIME.get()
    require(runtime is not None, "command requires an enclosing supervision deadline")
    require(not runtime.cancelled, "supervisor is terminating; no new command may start")
    allocation = allocation or runtime.allocate(timeout, step=step)
    token = ACTIVE_DEADLINE.set(allocation["deadline"])
    try:
        runtime.validate_allocation(allocation)
        require(runtime.states().get(allocation["scope"], {}).get("parent") == runtime.scope,
                "supervised step has no durable parent record")
        with term_unwind() as interruption:
            return _command(argv, root, timeout, git_boundary=git_boundary, env_overrides=env_overrides,
                            journal=journal, target=target, allocation=allocation, runtime=runtime,
                            interruption=interruption, stdout_digest=stdout_digest)
    finally:
        ACTIVE_DEADLINE.reset(token)


def _command(argv, root, timeout, *, git_boundary=False, env_overrides=None, journal=None, target=None,
             allocation, runtime, interruption, stdout_digest=None):
    require(callable(getattr(os, "waitid", None)) and hasattr(os, "WNOWAIT"),
            "runtime requires waitid and WNOWAIT for safe group cleanup")
    journal = journal or ACTIVE_JOURNAL.get()
    target = target or "aux/" + uuid.uuid4().hex
    observe(journal, "command", target, argv=argv)
    deadline, execution_deadline = allocation["deadline"], allocation["execution_deadline"]
    read_cpu = process_cpu_reader() if allocation.get("clock") == "cpu" else None
    cache_cleanup = []
    with temporary_directory(prefix="checked-plant-cache-", cleanup_causes=cache_cleanup) as cache:
        env = dict(os.environ, PYTHONPYCACHEPREFIX=cache, PYTHONDONTWRITEBYTECODE="1",
                   CHECKED_STEP_LIMIT=str(timeout), CHECKED_SUPERVISION_AUDIT=str(runtime.journal.path),
                   CHECKED_SUPERVISION_SCOPE=allocation["scope"])
        env.update(env_overrides or {})
        if git_boundary:
            env = {key: value for key, value in env.items() if not key.startswith("GIT_")}
            env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull,
                       GIT_CONFIG_NOSYSTEM="1", GIT_CEILING_DIRECTORIES=str(root.parent.resolve()),
                       GIT_TERMINAL_PROMPT="0")
        with ExitStack() as spools:
            stdout_file = (Path(cache) / "stdout").open("w+b")
            spools.enter_context(cleanup_after(stdout_file.close, "stdout spool close", cache_cleanup))
            stderr_file = (Path(cache) / "stderr").open("w+b")
            spools.enter_context(cleanup_after(stderr_file.close, "stderr spool close", cache_cleanup))
            interruption["protected"] = True
            runtime.record(allocation["scope"], "reserved", reserved=True)
            registration_error = None
            try:
                process = launch(argv, deadline=execution_deadline, cwd=root, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                           start_new_session=True)
            except OSError as error:
                interruption["protected"] = False
                try:
                    runtime.record(allocation["scope"], "spawn-error", gone=True)
                except (OSError, ValueError) as audit_error:
                    error.add_note("spawn audit: " + failure_cause(audit_error))
                observe(journal, "error", target, cause=failure_cause(error))
                raise
            try:
                runtime.record(allocation["scope"], "started", pgid=process.pid)
                runtime.record(allocation["scope"], "identity", leader=leader_identity(process.pid, deadline))
            except (OSError, ValueError, subprocess.SubprocessError) as error:
                registration_error = failure_cause(error)
            observe(journal, "started", target, pgid=process.pid)
            clock = PlantClock(process.pid, allocation, read_cpu) if read_cpu is not None else None
            timed_out, output_truncated, reaped = False, False, False
            termination_requested, capture_error = False, None
            counts = {process.stdout: 0, process.stderr: 0}
            channels = {process.stdout: "stdout", process.stderr: "stderr"}
            try:
                interruption["protected"] = False
                if interruption["requested"]:
                    raise SupervisorTerminated()
                require(registration_error is None, "group registration failed: " + str(registration_error))
                selector = selectors.DefaultSelector()
                with cleanup_after(selector.close, "capture selector close", cache_cleanup):
                    for transport, destination in ((process.stdout, stdout_file), (process.stderr, stderr_file)):
                        os.set_blocking(transport.fileno(), False)
                        selector.register(transport, selectors.EVENT_READ, destination)
                    while selector.get_map():
                        budget = clock.remaining() if clock else execution_deadline - time.monotonic()
                        if budget <= 0:
                            timed_out = True
                            observe(journal, "flags", target, timed_out=True)
                            break
                        for key, _ in selector.select(budget):
                            try:
                                chunk = os.read(key.fd, 65536)
                            except BlockingIOError:
                                continue
                            if not chunk:
                                observe(journal, "eof", target, channel=channels[key.fileobj])
                                selector.unregister(key.fileobj)
                                continue
                            # Fingerprint stdout goes straight to the hash, outside capture.
                            if stdout_digest is not None and key.fileobj is process.stdout:
                                stdout_digest.update(chunk)
                                continue
                            room = OUTPUT_LIMIT - counts[key.fileobj]
                            if chunk[:room]:
                                observe(journal, "bytes", target, channel=channels[key.fileobj], offset=counts[key.fileobj],
                                        base64=base64.b64encode(chunk[:room]).decode("ascii"))
                            key.data.write(chunk[:room])
                            counts[key.fileobj] += min(len(chunk), room)
                            if len(chunk) > room:
                                output_truncated = True
                                observe(journal, "flags", target, output_truncated=True)
                                break
                        if output_truncated:
                            break
                if not (timed_out or output_truncated):
                    while (exited := os.waitid(os.P_PID, process.pid, os.WEXITED | os.WNOWAIT | os.WNOHANG)) is None:
                        budget = clock.remaining() if clock else execution_deadline - time.monotonic()
                        if budget <= 0:
                            timed_out = True
                            observe(journal, "flags", target, timed_out=True)
                            break
                        time.sleep(min(0.01, budget))
                    if exited is not None:
                        if clock and clock.remaining(final=True) <= 0:
                            timed_out = True
                        code = exited.si_status if exited.si_code == os.CLD_EXITED else -exited.si_status
                        observe(journal, "exit", target, code=code)
            except (OSError, ValueError, subprocess.SubprocessError) as error:
                capture_error = failure_cause(error)
                observe(journal, "error", target, cause=capture_error)
            finally:
                interruption["protected"] = True
                cleanup_causes = []
                for stream in (process.stdout, process.stderr):
                    try:
                        stream.close()
                    except OSError as error:
                        cleanup_causes.append("pipe close: " + failure_cause(error))
                # Keep the leader unreaped until its owned group is stopped and checked.
                termination_requested = True
                observe(journal, "flags", target, timed_out=timed_out, output_truncated=output_truncated,
                        termination_requested=True)
                cutoff = clock.start + clock.expiration["wall_seconds"] if clock and clock.expiration else None
                cleanup = runtime.cleanup_allocation(allocation, cutoff=cutoff)
                cleanup_deadline = cleanup["deadline"]
                phase_expirations = []
                remaining_pids, cleanup_error = stop_group(process.pid, cleanup["group_deadline"],
                                                          term_deadline=cleanup["term_deadline"],
                                                          phase_expirations=phase_expirations)
                cleanup_error = "; ".join(filter(None, (cleanup_error, *cleanup_causes))) or None
                observe(journal, "cleanup", target, remaining_pids=remaining_pids, cause=cleanup_error,
                        phase_expirations=phase_expirations)
                if not reaped:
                    try:
                        process.wait(timeout=remaining(cleanup_deadline, "leader reap"))
                        reaped = True
                        observe(journal, "exit", target, code=process.returncode)
                    except (OSError, subprocess.SubprocessError) as error:
                        cause = "leader reap: " + failure_cause(error)
                        cleanup_error = "; ".join(filter(None, (cleanup_error, cause)))
                        observe(journal, "cleanup", target, remaining_pids=remaining_pids, cause=cleanup_error)
                observe(journal, "reap", target, reaped=reaped)
                possibly_live_pgids = []
                try:
                    runtime.record(allocation["scope"], "finished", pgid=process.pid,
                                   gone=remaining_pids == [] and cleanup_error is None and reaped)
                    possibly_live_pgids = runtime.pending(allocation["scope"])
                    if possibly_live_pgids:
                        cleanup_error = "; ".join(filter(None, (cleanup_error,
                            "supervisor lost before confirming descendant groups: " + str(possibly_live_pgids))))
                except (OSError, ValueError) as error:
                    cleanup_error = "; ".join(filter(None, (cleanup_error, "group audit: " + failure_cause(error))))
                    possibly_live_pgids = [None]
                observe(journal, "cleanup", target, remaining_pids=remaining_pids, cause=cleanup_error,
                        phase_expirations=phase_expirations, possibly_live_pgids=possibly_live_pgids,
                        supervision=dict(audit=str(runtime.journal.path), scope=allocation["scope"],
                                         allocation=allocation))
            output = []
            for channel, stream in (("stdout", stdout_file), ("stderr", stderr_file)):
                try:
                    data = read_spool(stream)
                    output.append(data)
                    observe(journal, "loaded", target, channel=channel, sha256=digest(data), size=len(data))
                except OSError as error:
                    cause = failure_cause(error)
                    capture_error = "; ".join(filter(None, (capture_error, cause)))
                    output.append(b"")
                    observe(journal, "capture-error", target, channel=channel, cause=cause)
            output_truncated = output_truncated or any(len(data) > OUTPUT_LIMIT for data in output)
            observe(journal, "flags", target, output_truncated=output_truncated)
            stdout, stderr = [data[:OUTPUT_LIMIT].decode("utf-8", errors="replace") for data in output]
    if cache_cleanup:
        cleanup_error = "; ".join(filter(None, (cleanup_error, *cache_cleanup)))
        observe(journal, "cleanup", target, remaining_pids=remaining_pids, cause=cleanup_error)
    return dict(exit_code=process.returncode, stdout=stdout, stderr=stderr, timed_out=timed_out,
                **({"deadline_exceeded": clock.expiration} if clock and clock.expiration else {}),
                termination_requested=termination_requested, terminated=process.returncode is not None and process.returncode < 0,
                reaped=reaped, output_truncated=output_truncated, capture_error=capture_error,
                pgid=process.pid, remaining_pids=remaining_pids, cleanup_error=cleanup_error,
                phase_expirations=phase_expirations, possibly_live_pgids=possibly_live_pgids,
                supervision=dict(audit=str(runtime.journal.path), scope=allocation["scope"], allocation=allocation))


def valid_step(result):
    return (result["timed_out"] is False and result["reaped"] is True and result["output_truncated"] is False
            and result["capture_error"] is None and result["remaining_pids"] == [] and result["cleanup_error"] is None)


def identity(info):
    return info.st_dev, info.st_ino


@contextmanager
def reserve_outputs(paths, protected):
    streams, contents, created = [], [], []
    published = False

    def discard():
        if not published:
            errors = []
            for path, reserved in created:
                try:
                    if path.exists() and identity(path.stat()) == reserved:
                        path.unlink()
                except OSError as error:
                    errors.append(f"{path}: {failure_cause(error)}")
            if errors:
                raise OSError("; ".join(errors))

    with ExitStack() as stack:
        with cleanup_after(discard, "output reservation cleanup"):
            for path in paths:
                stream, data, _, is_new = stack.enter_context(regular_file(path, reserve=True))
                if is_new:
                    created.append((path, identity(os.fstat(stream.fileno()))))
                streams.append(stream)
                contents.append(data)
            identities = [identity(os.fstat(stream.fileno())) for stream in streams]
            protected_ids = {identity(path.stat()) for path in protected}
            require(len(set(identities)) == len(identities) and not (set(identities) & protected_ids),
                    "record destination aliases evidence, input or another record")
            yield streams, contents
            published = True


ROW_STATES = {"not-run", "setup-error", "exited", "exit-unknown"}
ROW_FIELDS = {"argv", "pipeline", "state", "exit_code", "duration_seconds", "capture_digests", "result", "cause", "started", "exit_observed", "captures", "input_fingerprints"}


class CommandRow(dict):
    """Constructor provenance retained until an emitted receipt is published."""


def row_for(args, pipeline=None):
    return CommandRow(argv=args, pipeline=pipeline, state="not-run", exit_code=None, duration_seconds=None,
                      capture_digests=None, result=None, cause="not attempted", started=False, exit_observed=False,
                      captures={key: dict(eof_observed=False, loaded=False, cause=None) for key in ("stdout", "stderr")},
                      input_fingerprints={phase: [] for phase in ("start", "end")})


def valid_duration(value):
    return (value is None or type(value) is int and value >= 0
            or type(value) is float and value >= 0 and math.isfinite(value))


def validate_row(row):
    require(isinstance(row, dict) and set(row) == ROW_FIELDS, "invalid command row fields")
    require(row["state"] in ROW_STATES, "unknown command state")
    require(row["cause"] is None or isinstance(row["cause"], str), "invalid command cause")
    require(row["started"] is None or type(row["started"]) is bool, "invalid start fact")
    require(type(row["exit_observed"]) is bool, "invalid exit observation")
    require(set(row["captures"]) == {"stdout", "stderr"}, "missing stream facts")
    for facts in row["captures"].values():
        require(set(facts) == {"eof_observed", "loaded", "cause"}
                and type(facts["eof_observed"]) is bool and type(facts["loaded"]) is bool
                and (facts["cause"] is None or isinstance(facts["cause"], str)), "invalid stream facts")
    require(isinstance(row["input_fingerprints"], dict) and set(row["input_fingerprints"]) == {"start", "end"},
            "missing input fingerprint phases")
    for observations in row["input_fingerprints"].values():
        require(isinstance(observations, list), "invalid input fingerprint observations")
        for observation in observations:
            require(isinstance(observation, dict) and set(observation) == {"phase", "value", "cause"}
                    and observation["phase"] in ("start", "end")
                    and (observation["value"] is None or isinstance(observation["value"], dict))
                    and (observation["cause"] is None or isinstance(observation["cause"], str)), "invalid input fingerprint")
    duration = row["duration_seconds"]
    require(valid_duration(duration),
            "invalid command duration")
    require(row["state"] not in ("not-run", "setup-error") or row["started"] is not True, "observed start cannot be unrun")
    if row["state"] in ("not-run", "setup-error"):
        require(not row["exit_observed"] and row["exit_code"] is None and row["result"] is None and row["capture_digests"] is None,
                "unavailable command result must be null")
        return
    result = row["result"]
    known = row["state"] == "exited"
    require(row["exit_observed"] is known and (not known or row["started"] is True), "inconsistent execution facts")
    require(type(row["exit_code"]) is int if known else row["exit_code"] is None, "inconsistent command exit state")
    require(isinstance(result, dict) and type(result["exit_code"]) is type(row["exit_code"])
            and result["exit_code"] == row["exit_code"], "inconsistent command exit")
    require(all(isinstance(result[key], str) for key in ("stdout", "stderr")), "invalid captures")
    require(row["capture_digests"] == {key: digest(result[key].encode()) for key in ("stdout", "stderr")},
            "capture digest mismatch")
    if row["pipeline"] is not None:
        for stage in result["stages"]:
            validate_row(stage)


def record_result(row, result, duration, *, started=True, captures=None):
    result = dict(result)
    if row["exit_observed"]:
        require(result["exit_code"] is None or result["exit_code"] == row["exit_code"], "conflicting observed exits")
        result["exit_code"] = row["exit_code"]
        if row["result"]["reaped"]:
            result["reaped"] = True
    if row["duration_seconds"] is not None:
        duration = row["duration_seconds"]
    if captures is None:
        eof = not (result["timed_out"] or result["output_truncated"] or result["capture_error"])
        captures = {key: dict(eof_observed=eof, loaded=True, cause=result["capture_error"]) for key in ("stdout", "stderr")}
    for channel, incoming in captures.items():
        previous = row["captures"][channel]
        if previous["loaded"] and not incoming["loaded"]:
            result[channel] = row["result"][channel]
        row["captures"][channel] = dict(eof_observed=previous["eof_observed"] or incoming["eof_observed"],
                                        loaded=previous["loaded"] or incoming["loaded"],
                                        cause=previous["cause"] or incoming["cause"])
    causes = [result[key] for key in ("capture_error", "cleanup_error") if result[key] is not None]
    for key, message in (("timed_out", "timeout"), ("output_truncated", "capture truncated")):
        if result[key]:
            causes.append(message)
    if result["exit_code"] is None:
        causes.append("process exit unavailable")
    if result["remaining_pids"]:
        causes.append("process group cleanup incomplete")
    known = type(result["exit_code"]) is int
    row.update(state="exited" if known else "exit-unknown", started=True if row["started"] is True or known else started,
               exit_observed=known, exit_code=result["exit_code"], result=result, duration_seconds=duration,
               capture_digests={key: digest(result[key].encode()) for key in ("stdout", "stderr")},
               cause="; ".join(causes) if causes else None)
    validate_row(row)


def row_complete(row):
    return (row["state"] == "exited" and row["started"] is True and row["exit_observed"] is True
            and row["duration_seconds"] is not None and valid_step(row["result"])
            and all(facts["eof_observed"] and facts["loaded"] and facts["cause"] is None
                    for facts in row["captures"].values()))


def passed(row, expected):
    return (row["state"] == "exited" and type(row["exit_code"]) is int and row["exit_code"] == expected
            and row_complete(row)
            and (row["pipeline"] is None or row["result"]["pipeline_complete"] is True
                 and all(passed(stage, 0) for stage in row["result"]["stages"])))


def record_error(row, cause, duration):
    require(row["started"] is not True and not row["exit_observed"], "cannot discard observed execution")
    row.update(state="setup-error", started=None, cause=cause, duration_seconds=duration, exit_code=None, result=None, capture_digests=None)
    validate_row(row)


def receipt_rows(value):
    pending = [*value["checks"], value["action"]]
    while pending:
        row = pending.pop()
        yield row
        if isinstance(row.get("result"), dict) and "stages" in row["result"]:
            pending.extend(row["result"]["stages"])


def write_receipt(path, value):
    require(isinstance(value, ReceiptFold), "receipt bypassed journal constructor")
    validate_fold(value)
    for row in receipt_rows(value):
        require(isinstance(row, CommandRow), "receipt row bypassed constructor")
        validate_row(row)
    write_json(path, value)


def parse_json(data):
    def reject(value):
        raise ValueError("non-finite JSON constant: " + value)
    def finite(value):
        result = float(value)
        require(math.isfinite(result), "non-finite JSON number: " + value)
        return result
    return json.loads(data, parse_constant=reject, parse_float=finite)


def encode_json(value, **options):
    return json.dumps(value, allow_nan=False, **options)


FACT_KINDS = {"begin", "manifest", "fingerprint", "allow-action", "refused", "finished", "command",
              "started", "exit", "bytes", "eof", "loaded", "capture-error", "flags", "cleanup", "reap", "error", "journal-error", "supervision"}
ACTIVE_JOURNAL = ContextVar("checked_gate_journal", default=None)


class SupervisorTerminated(SystemExit):
    def __init__(self):
        super().__init__(128 + signal.SIGTERM)


@contextmanager
def term_unwind():
    require(threading.current_thread() is threading.main_thread(), "supervision requires the signal-handling thread")
    state = dict(protected=False, requested=False)
    previous = signal.getsignal(signal.SIGTERM)
    def stop(signum, frame):
        if state["requested"]:
            return
        state["requested"] = True
        runtime = ACTIVE_RUNTIME.get()
        if runtime is not None:
            runtime.cancelled = True
        if not state["protected"]:
            raise SupervisorTerminated()
    signal.signal(signal.SIGTERM, stop)
    try:
        yield state
        if state["requested"]:
            raise SupervisorTerminated()
    finally:
        signal.signal(signal.SIGTERM, previous)


def validate_fixed_limits(steps, parent_limit=None):
    if parent_limit is not None:
        require(valid_duration(parent_limit) and parent_limit > 0, "invalid declared parent limit")
    for step in steps:
        limit = step["timeout"]
        require(valid_duration(limit) and limit > 0, "invalid fixed wall-clock limit")
        require(parent_limit is None or limit <= parent_limit, "nested fixed limit exceeds its parent")


def execution_budget(timeout, *, clock=None, pipeline=False):
    reserve = min(CLEANUP_MARGIN, timeout / (4 if pipeline else 3))
    execution = PLANT_WALL_RATIO * timeout if clock == "cpu" else timeout - 2 * reserve
    return execution, reserve


class SupervisionRuntime:
    def __init__(self, journal, scope, cancellation=None):
        self.journal, self.scope = journal, scope
        self.sealed = False
        self.cancellation = cancellation if cancellation is not None else dict(cancelled=False)
        self.cache = AUDIT_CACHE.setdefault(str(journal.path), dict(offset=0, identity=None, states={}, children={}))

    def record(self, scope, event, **data):
        self.journal.append("supervision", scope, event=event, **data)

    @property
    def cancelled(self):
        return self.cancellation["cancelled"]

    @cancelled.setter
    def cancelled(self, value):
        self.cancellation["cancelled"] = value

    def allocate(self, timeout, *, step=None, pipeline=False):
        parent = os.environ.get("CHECKED_STEP_LIMIT")
        validate_fixed_limits([dict(timeout=timeout)], float(parent) if parent is not None else None)
        now = time.monotonic()
        clock = step.get("clock") if step else None
        execution, reserve = execution_budget(timeout, clock=clock, pipeline=pipeline)
        execution_deadline = now + execution
        deadline = execution_deadline + 2 * reserve
        allocation = dict(scope=uuid.uuid4().hex, parent=self.scope, started_at=now,
                          deadline=deadline, execution_deadline=execution_deadline,
                          term_deadline=deadline - reserve, group_deadline=deadline - reserve / 2,
                          reserve=reserve, requested=timeout, step=step)
        if clock == "cpu":
            allocation["clock"] = clock
        if pipeline:
            allocation["worker_deadline"] = execution_deadline - reserve
        self.validate_allocation(allocation)
        token = ACTIVE_DEADLINE.set(deadline)
        try:
            self.record(allocation["scope"], "allocated", **{k: v for k, v in allocation.items() if k != "scope"})
        finally:
            ACTIVE_DEADLINE.reset(token)
        return allocation

    def validate_allocation(self, value):
        require(value["parent"] == self.scope, "supervised step has the wrong parent")
        require(allocation_matches_limit(value),
                "supervised step differs from its fixed limit")

    def cleanup_allocation(self, value, *, cutoff=None):
        unused = max(0, value["execution_deadline"] - cutoff) if cutoff is not None else 0
        return {key: value[key] - unused for key in ("deadline", "term_deadline", "group_deadline")}

    def states(self):
        self.journal.flush()
        states = self.cache["states"]
        with regular_file(self.journal.path, lock=fcntl.LOCK_SH,
                          offset=self.cache["offset"]) as (stream, data, _, _):
            file_identity = identity(os.fstat(stream.fileno()))
            require(self.cache["identity"] in (None, file_identity), "supervision audit identity changed")
            require(not data or data.endswith(b"\n"), "incomplete supervision audit")
            for line in data.splitlines():
                if not line.strip():
                    continue
                fact = parse_json(line)
                require(fact["schema"] == 1 and fact["kind"] == "supervision", "incomplete supervision audit")
                row = states.setdefault(fact["target"], {})
                row.update(fact["data"])
                self.cache["children"].setdefault(row.get("parent"), set()).add(fact["target"])
            self.cache.update(offset=stream.tell(), identity=file_identity)
        return states

    def descendants(self, scope=None):
        scope = scope or self.scope
        self.states()
        descendants, pending = set(), list(self.cache["children"].get(scope, []))
        while pending:
            child = pending.pop()
            if child not in descendants:
                descendants.add(child)
                pending.extend(self.cache["children"].get(child, []))
        return descendants

    def pending(self, scope=None):
        descendants = self.descendants(scope)
        states = self.cache["states"]
        return sorted({states[name].get("pgid") for name in descendants
                       if states[name].get("reserved") and not states[name].get("gone")},
                      key=lambda value: -1 if value is None else value)

    def reconcile(self):
        pending = self.pending()
        if not pending:
            return
        deadline = deadline_after(IO_LIMIT)
        listing = launch(["ps", "-axo", "pid=,pgid=,stat="], deadline=deadline, synchronous=True,
                         env=ps_environment(), stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True)
        require(not listing.stderr, "group inspection failed: " + listing.stderr)
        live = {group for _, group, state in process_rows(listing.stdout) if is_live_state(state)}
        for scope, row in self.states().items():
            if type(row.get("pgid")) is int and row["pgid"] in pending and row["pgid"] not in live:
                self.record(scope, "absent", gone=True, confirmed_by="ps absence; no signal sent")
            elif type(row.get("pgid")) is int and row["pgid"] in pending:
                try:
                    current = leader_identity(row["pgid"], deadline)
                except (OSError, ValueError, subprocess.SubprocessError) as error:
                    self.record(scope, "identity-unavailable", identity_error=failure_cause(error))
                else:
                    if classify_leader(row.get("leader"), current) == "reused":
                        self.record(scope, "reused", gone=True, confirmed_by="different leader start time; no signal sent",
                                    replacement_leader=current)
                        continue
                if not live_group(row["pgid"], deadline):
                    self.record(scope, "absent", gone=True, confirmed_by="ps absence after identity read; no signal sent")

    def finish(self):
        try:
            self.reconcile()
            pending = self.pending()
            causes = [row["identity_error"] for row in self.cache["states"].values()
                      if row.get("pgid") in pending and row.get("identity_error")]
            require(not pending, "unconfirmed possibly live groups: " + str(pending)
                    + ("; leader identity: " + "; ".join(causes) if causes else ""))
        finally:
            self.sealed = True


@contextmanager
def root_supervision(directory=None):
    # Contexts carry containment ownership, never a cumulative execution budget.
    current = ACTIVE_RUNTIME.get()
    if current is not None:
        runtime = SupervisionRuntime(current.journal, uuid.uuid4().hex, current.cancellation)
        runtime.record(runtime.scope, "in-process", parent=current.scope)
    else:
        audit = os.environ.get("CHECKED_SUPERVISION_AUDIT")
        parent = os.environ.get("CHECKED_SUPERVISION_SCOPE")
        require((audit is None) == (parent is None), "incomplete inherited supervision context")
        if audit is None:
            directory = Path(directory) if directory is not None else Path(tempfile.mkdtemp(prefix="checked-supervision-"))
            journal = FactJournal(directory / "groups.jsonl", create=True)
        else:
            journal = FactJournal(Path(audit))
        runtime = SupervisionRuntime(journal, uuid.uuid4().hex)
        if parent is not None:
            require(runtime.states().get(parent, {}).get("reserved"), "inherited context has no held enclosing group")
        runtime.record(runtime.scope, "root" if audit is None else "inherited", parent=parent)
    def finish():
        if not runtime.sealed:
            runtime.finish()

    token = ACTIVE_RUNTIME.set(runtime)
    try:
        with cleanup_after(finish, "supervision cleanup"):
            yield runtime
    finally:
        ACTIVE_RUNTIME.reset(token)


class StepPlan:
    def __init__(self, steps):
        parent = os.environ.get("CHECKED_STEP_LIMIT")
        validate_fixed_limits(steps, float(parent) if parent is not None else None)
        self.steps = steps
        self.executed = set()
        self.observations = []

    def take(self, name):
        matches = [step for step in self.steps if step["name"] == name]
        require(len(matches) == 1 and name not in self.executed, "missing or repeated execution-plan step: " + name)
        self.executed.add(name)
        return matches[0]

    def run(self, name, argv, root, *, runner=command, **options):
        step = self.take(name)
        result = runner(argv, root, step["timeout"], step=step, **options)
        self.observations.append(dict(step=step, supervision=result.get("supervision")))
        return result


def validate_plan_observations(steps, observations):
    require(isinstance(observations, list) and [row["step"] for row in observations] == steps,
            "missing or reordered executed plan steps")
    for row in observations:
        require(isinstance(row["supervision"], dict), "missing step supervision observation")
        allocation = row["supervision"]["allocation"]
        require(allocation["step"] == row["step"] and allocation["requested"] == row["step"]["timeout"],
                "execution budget differs from its plan")
        require(allocation_matches_limit(allocation), "executed limit differs from its plan")


def allocation_matches_limit(value):
    start, execution, deadline = (value[key] for key in ("started_at", "execution_deadline", "deadline"))
    clock = (value["step"] or {}).get("clock")
    if value.get("clock") != clock or not start < execution < value["term_deadline"] < deadline:
        return False
    if clock == "cpu":
        expected, reserve = execution_budget(value["requested"], clock=clock, pipeline="worker_deadline" in value)
        return (math.isclose(execution - start, expected, abs_tol=1e-6)
                and math.isclose(deadline - execution, 2 * reserve, abs_tol=1e-6))
    return math.isclose(deadline - start, value["requested"], abs_tol=1e-6)


class ReceiptFold(dict):
    """A receipt projection created exclusively by folding recorded facts."""


class FactJournal:
    def __init__(self, path, *, create=False, deadline=None):
        self.path = Path(path)
        self.deadline = deadline
        self.pending, self.failures = [], set()
        self.mutex = threading.RLock()
        if create:
            with regular_file(self.path, reserve=True, read=False, lock=fcntl.LOCK_EX, deadline=self.deadline) as (_, _, _, created):
                require(created, "journal already exists")
        else:
            read_regular(self.path, lock=True, deadline=self.deadline)

    def note_failure(self, cause):
        with self.mutex:
            self.failures.add(cause)

    def append(self, kind, target="root", **data):
        with self.mutex:
            require(kind in FACT_KINDS and isinstance(target, str), "unknown journal fact")
            fact = dict(schema=1, id=uuid.uuid4().hex, kind=kind, target=target, at=time.monotonic(), data=data)
            encode_json(fact)
            self.pending.append(fact)
            try:
                self.flush()
            except (OSError, ValueError) as error:
                self.failures.add(failure_cause(error))
                raise
            return fact

    def flush(self):
        with self.mutex:
            if self.failures:
                self.pending.append(dict(schema=1, id=uuid.uuid4().hex, kind="journal-error", target="root",
                                         at=time.monotonic(), data=dict(cause="; ".join(sorted(self.failures)))))
                self.failures.clear()
            if not self.pending:
                return
            with regular_file(self.path, write=True, read=False, lock=fcntl.LOCK_EX, deadline=self.deadline) as (stream, _, _, _):
                while self.pending:
                    fact = self.pending[0]
                    stream.seek(0, os.SEEK_END)
                    stream.write(("\n" + encode_json(fact, separators=(",", ":")) + "\n").encode())
                    stream.flush()
                    self.pending.pop(0)

    def facts(self):
        self.flush()
        facts, failures, seen = [], [], {}
        for line in read_regular(self.path, lock=True, deadline=self.deadline)[0].splitlines():
            if not line.strip():
                continue
            try:
                fact = parse_json(line)
                require(isinstance(fact, dict) and fact.get("schema") == 1 and fact.get("kind") in FACT_KINDS,
                        "invalid journal fact")
                if fact["id"] in seen:
                    require(encode_json(seen[fact["id"]], sort_keys=True) == encode_json(fact, sort_keys=True),
                            "conflicting journal fact identity")
                    continue
                seen[fact["id"]] = fact
                facts.append(fact)
            except (ValueError, TypeError, KeyError) as error:
                failures.append((digest(line), failure_cause(error)))
        recorded = {f["data"].get("fragment") for f in facts if f["kind"] == "journal-error"}
        for fragment, cause in failures:
            if fragment not in recorded:
                facts.append(self.append("journal-error", fragment=fragment, cause=cause))
                recorded.add(fragment)
        return facts

    def receipt(self):
        return fold_receipt(self.facts())


@contextmanager
def journal_context(journal):
    token = ACTIVE_JOURNAL.set(journal)
    try:
        yield
    finally:
        ACTIVE_JOURNAL.reset(token)


def fold_command(facts, target, args, pipeline=None):
    row = row_for(args, pipeline)
    events = [f for f in facts if f["target"] == target]
    if not events:
        return row
    result = dict(exit_code=None, stdout="", stderr="", timed_out=False, termination_requested=False,
                  terminated=False, reaped=False, output_truncated=False, capture_error=None,
                  pgid=None, remaining_pids=None, cleanup_error=None, phase_expirations=[],
                  possibly_live_pgids=[], supervision=None)
    if pipeline is not None:
        result.update(stages=[], pipeline_complete=False)
    buffers = {key: bytearray() for key in ("stdout", "stderr")}
    captures = {key: dict(eof_observed=False, loaded=False, cause=None) for key in buffers}
    errors, started, observed, attempted, start, finish = [], False, False, False, None, None
    for fact in events:
        kind, data = fact["kind"], fact["data"]
        if kind == "command":
            attempted = True
            start = fact["at"] if start is None else start
        elif kind == "fingerprint":
            require(data["phase"] in row["input_fingerprints"], "unknown check boundary")
            row["input_fingerprints"][data["phase"]].append(data)
        elif kind == "started":
            started = True
            result["pgid"] = data["pgid"]
        elif kind == "exit":
            if observed:
                require(result["exit_code"] == data["code"], "conflicting observed exits")
            else:
                result["exit_code"], finish, observed = data["code"], fact["at"], True
        elif kind == "bytes":
            channel, raw = data["channel"], base64.b64decode(data["base64"], validate=True)
            require(data["offset"] == len(buffers[channel]), "noncontiguous captured bytes")
            require(len(buffers[channel]) + len(raw) <= OUTPUT_LIMIT, "journal capture exceeds limit")
            buffers[channel].extend(raw)
        elif kind == "eof":
            captures[data["channel"]]["eof_observed"] = True
        elif kind == "loaded":
            channel = data["channel"]
            captures[channel]["loaded"] = True
            if data["sha256"] != digest(buffers[channel]) or data["size"] != len(buffers[channel]):
                captures[channel]["cause"] = "capture file differs from observed bytes"
        elif kind == "capture-error":
            captures[data["channel"]]["cause"] = data["cause"]
        elif kind == "flags":
            for key in ("timed_out", "termination_requested", "output_truncated"):
                result[key] = result[key] or data.get(key, False)
        elif kind == "cleanup":
            result["remaining_pids"] = data["remaining_pids"]
            result["phase_expirations"] = data.get("phase_expirations", result["phase_expirations"])
            result["possibly_live_pgids"] = data.get("possibly_live_pgids", result["possibly_live_pgids"])
            result["supervision"] = data.get("supervision", result["supervision"])
            if data["cause"]:
                result["cleanup_error"] = data["cause"]
        elif kind == "reap":
            result["reaped"] = result["reaped"] or data["reaped"]
        elif kind == "error":
            errors.append(data["cause"])
    errors.extend(f"{key}: {value['cause']}" for key, value in captures.items() if value["cause"])
    if not attempted and not started and not observed:
        if errors:
            record_error(row, "; ".join(errors), None)
        return row
    duration = (finish if finish is not None else max(f["at"] for f in events)) - start if start is not None else None
    if not started and not observed and errors:
        record_error(row, "; ".join(errors), duration)
        row["started"] = False
        return row
    result.update(stdout=bytes(buffers["stdout"]).decode("utf-8", errors="replace"),
                  stderr=bytes(buffers["stderr"]).decode("utf-8", errors="replace"),
                  capture_error="; ".join(dict.fromkeys(errors)) or None,
                  terminated=observed and result["exit_code"] < 0)
    record_result(row, result, duration, started=started or None, captures=captures)
    return row


def boundary_failure(value):
    changed = None
    try:
        before, checks = value["before"], value["manifest"]["checks"]
        if before is None or len(value["checks"]) != len(checks):
            return "check input boundary unavailable: missing initial or check evidence"
        for number, (row, declaration) in enumerate(zip(value["checks"], checks, strict=True), 1):
            names = set(declaration["inputs"])
            expected = dict(before, index=before["index"] if "index" in names else None,
                            files={name: before["files"][name] for name in names - {"HEAD", "tree", "index"}})
            for phase in ("start", "end"):
                observations = row["input_fingerprints"][phase]
                location = f"check {number} {phase}"
                if len(observations) != 1:
                    return f"check input boundary unavailable: {location}: missing or repeated observation"
                observation = observations[0]
                if observation["cause"] is not None or observation["value"] is None:
                    return f"check input boundary unavailable: {location}: " + (observation["cause"] or "missing fingerprint")
                if observation["value"] != expected and changed is None:
                    changed = f"check input boundary changed: {location}"
        return changed
    except (KeyError, TypeError):
        return "check input boundary unavailable: invalid fingerprint evidence"


def boundaries_match(value):
    return boundary_failure(value) is None


def fold_receipt(facts):
    require(isinstance(facts, list) and facts, "missing fact journal")
    require(facts[0]["kind"] == "begin", "journal has no beginning")
    value = ReceiptFold(schema=1, kind="checked-gate", complete=False, success=False, manifest=None,
                        manifest_sha256=None, checks=[], action=row_for(None), before=None, after_checks=None,
                        after_action=None, action_refused=True, cause="run did not complete", journal_errors=[], journal=facts)
    causes, allowed, requested_success = [], False, False
    for fact in facts:
        require(fact["schema"] == 1 and fact["kind"] in FACT_KINDS, "unknown journal schema")
        kind, data = fact["kind"], fact["data"]
        if fact["target"] != "root":
            continue
        if kind == "manifest":
            value.update(manifest=data["value"], manifest_sha256=data["sha256"])
        elif kind == "fingerprint":
            require(data["phase"] in ("before", "after_checks", "after_action"), "unknown fingerprint phase")
            value[data["phase"]] = data["value"]
        elif kind == "allow-action":
            allowed = True
        elif kind == "refused":
            causes.append(data["cause"])
        elif kind == "finished":
            require(type(data["success"]) is bool, "invalid completion fact")
            value["complete"], requested_success = True, data["success"]
        elif kind == "journal-error":
            value["journal_errors"].append(data["cause"])
    manifest = value["manifest"]
    if isinstance(manifest, dict) and isinstance(manifest.get("checks"), list):
        for index, declaration in enumerate(manifest["checks"]):
            declaration = declaration if isinstance(declaration, dict) else {}
            target = f"check/{index}"
            row = fold_command(facts, target, declaration.get("argv"), declaration.get("pipeline"))
            if isinstance(row["pipeline"], list) and row["result"] is not None:
                row["result"]["stages"] = [fold_command(facts, f"{target}/stage/{i}", argv)
                                             for i, argv in enumerate(row["pipeline"])]
                row["result"]["pipeline_complete"] = all(row_complete(stage) for stage in row["result"]["stages"])
            value["checks"].append(row)
        value["action"] = fold_command(facts, "action", manifest.get("action"))
    value["action_refused"] = not allowed
    causes.extend(value["journal_errors"])
    value["success"] = (value["complete"] and requested_success and not causes and isinstance(manifest, dict)
                        and value["before"] is not None and value["before"] == value["after_checks"] and boundaries_match(value)
                        and len(value["checks"]) == len(manifest["checks"])
                        and all(passed(row, declaration.get("expected_exit", 0)) for row, declaration in
                                zip(value["checks"], manifest["checks"], strict=True))
                        and passed(value["action"], 0))
    value["cause"] = "; ".join(dict.fromkeys(causes)) if causes else None if value["success"] else "run did not complete"
    return value


def validate_fold(value):
    folded = fold_receipt(value["journal"])
    require(encode_json(value, sort_keys=True) == encode_json(folded, sort_keys=True), "receipt bypassed journal fold")
    return folded



def pipeline_worker(request, response):
    with term_unwind() as interruption:
        return _pipeline_worker(request, response, interruption)


def _pipeline_worker(request, response, interruption):
    """Capture, stop and reap every started stage, including partial setup."""
    request_value = parse_json(read_regular(request)[0])
    stages, target = request_value["stages"], request_value["target"]
    deadline = request_value["deadline"]
    cleanup_deadline = request_value["cleanup_deadline"]
    runtime = ACTIVE_RUNTIME.get()
    require(runtime is not None and deadline < cleanup_deadline,
            "pipeline worker requires its enclosing deadline")
    journal = FactJournal(request_value["journal"], deadline=cleanup_deadline)
    current_stage = target
    report = dict(complete=False, stages=[dict(command=args, code=None, elapsed=None) for args in stages], cause=None)
    for row in report["stages"]:
        row.update(started=False, started_at=None, output_truncated=False, capture_error=None,
                   phase_expirations=[],
                   streams={key: dict(eof=False, cause=None) for key in ("stdout", "stderr")})
    processes, threads, spools, pending_pumps = [], [], [], []
    stopping = threading.Event()

    def fail(cause, stage_target):
        if report["cause"] is None:
            report["cause"] = cause
        observe(journal, "error", stage_target, cause=cause)
        if stage_target != target:
            observe(journal, "error", target, cause=cause)

    def collect_exits():
        for index, process in enumerate(processes):
            row = report["stages"][index]
            if row["code"] is None and process.poll() is not None:
                row.update(code=process.returncode, elapsed=time.monotonic() - row["started_at"])
                try:
                    journal.append("exit", f"{target}/stage/{index}", code=process.returncode)
                except (OSError, ValueError) as error:
                    journal.note_failure(failure_cause(error))
                observe(journal, "reap", f"{target}/stage/{index}", reaped=True)

    def pump(transport, destination, spool, row, channel, stage_target):
        count = 0
        cleanup = []
        channel_facts = row["streams"][channel]

        def capture_failed(cause):
            channel_facts["cause"] = "; ".join(filter(None, (channel_facts["cause"], cause)))
            row["capture_error"] = channel_facts["cause"]
            observe(journal, "capture-error", stage_target, channel=channel, cause=channel_facts["cause"])

        try:
            os.set_blocking(transport.fileno(), False)
            if destination is not None:
                os.set_blocking(destination.fileno(), False)
            while True:
                try:
                    chunk = os.read(transport.fileno(), 65536)
                except BlockingIOError:
                    if stopping.is_set():
                        raise OSError("capture ended before EOF during pipeline cleanup")
                    stopping.wait(0.01)
                    continue
                if not chunk:
                    row["streams"][channel]["eof"] = True
                    observe(journal, "eof", stage_target, channel=channel)
                    break
                room = OUTPUT_LIMIT - count
                if chunk[:room]:
                    observe(journal, "bytes", stage_target, channel=channel, offset=count,
                            base64=base64.b64encode(chunk[:room]).decode("ascii"))
                require(os.write(spool.fileno(), chunk[:room]) == min(room, len(chunk)), "short capture write")
                count += min(room, len(chunk))
                if len(chunk) > room:
                    row["output_truncated"] = True
                    row["streams"][channel]["cause"] = "capture truncated"
                    observe(journal, "flags", stage_target, output_truncated=True)
                    break
                if destination is not None:
                    pending = memoryview(chunk)
                    while pending:
                        try:
                            written = os.write(destination.fileno(), pending)
                            require(written > 0, "pipeline forwarding made no progress")
                        except BlockingIOError:
                            if stopping.is_set():
                                if destination is not sys.stdout.buffer:
                                    attempt_cleanup(destination.close, "pipeline destination close", cleanup)
                                destination = None
                                break
                            stopping.wait(0.01)
                            continue
                        except BrokenPipeError:
                            if destination is not sys.stdout.buffer:
                                attempt_cleanup(destination.close, "pipeline destination close", cleanup)
                            destination = None
                            break
                        pending = pending[written:]
        except (OSError, ValueError) as error:
            capture_failed(failure_cause(error))
        finally:
            attempt_cleanup(transport.close, "pipeline transport close", cleanup)
            if destination is not None and destination is not sys.stdout.buffer:
                attempt_cleanup(destination.close, "pipeline destination close", cleanup)
            attempt_cleanup(spool.flush, "pipeline spool flush", cleanup)
            if cleanup:
                capture_failed("; ".join(cleanup))

    def cleanup_started():
        collect_exits()
        until = cleanup_deadline
        for requested_signal, phases_left in ((signal.SIGTERM, 3), (signal.SIGKILL, 2)):
            for index, process in enumerate(processes):
                if process.returncode is None:
                    observe(journal, "flags", f"{target}/stage/{index}", termination_requested=True)
                    try:
                        process.send_signal(requested_signal)
                    except OSError as error:
                        fail(failure_cause(error), f"{target}/stage/{index}")
            signal_deadline = phase_deadline(until, phases_left)
            while True:
                collect_exits()
                if all(p.returncode is not None for p in processes) or time.monotonic() >= signal_deadline:
                    break
                time.sleep(0.01)
            for index, process in enumerate(processes):
                if process.returncode is None:
                    report["stages"][index]["phase_expirations"].append(
                        dict(phase=requested_signal.name, cause="pipeline stage observation deadline exceeded"))
        stopping.set()
        for transport, _, spool, row, channel, stage_target in pending_pumps:
            pump(transport, None, spool, row, channel, stage_target)
        for thread, index, channel in threads:
            thread.join(max(0, until - time.monotonic()))
            if thread.is_alive():
                cause = "capture thread join deadline exceeded"
                report["stages"][index]["capture_error"] = cause
                observe(journal, "capture-error", f"{target}/stage/{index}", channel=channel, cause=cause)
        unjoined = any(thread.is_alive() for thread, _, _ in threads)
        for index, process in enumerate(processes):
            cleanup = []
            if process.stdin is not None and not unjoined:
                attempt_cleanup(process.stdin.close, "pipeline stdin close", cleanup)
            remaining = [] if process.returncode is not None else [process.pid]
            if remaining:
                cleanup.append("pipeline stage reap deadline exceeded after SIGKILL")
            cause = "; ".join(cleanup) or None
            observe(journal, "cleanup", f"{target}/stage/{index}", remaining_pids=remaining, cause=cause,
                    phase_expirations=report["stages"][index]["phase_expirations"])
            observe(journal, "reap", f"{target}/stage/{index}", reaped=not remaining)
            if cause:
                fail(cause, f"{target}/stage/{index}")
        return unjoined

    with ExitStack() as stack:
        try:
            try:
                write_json(response, report)
                for index, row in enumerate(report["stages"]):
                    current_stage = f"{target}/stage/{index}"
                    streams = {}
                    for channel in ("stdout", "stderr"):
                        path = response.parent / f"stage-{index}-{channel}"
                        stream, _, _, _ = stack.enter_context(regular_file(path, reserve=True))
                        streams[channel] = (stream, path)
                    spools.append(streams)
                    if time.monotonic() >= deadline:
                        raise subprocess.TimeoutExpired(row["command"], 0)
                    journal.append("command", current_stage, argv=row["command"])
                    interruption["protected"] = True
                    processes.append(launch(row["command"], deadline=deadline, stdin=subprocess.PIPE if index else subprocess.DEVNULL,
                                                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0))
                    row.update(started=True, started_at=time.monotonic())
                    journal.append("started", current_stage, pgid=os.getpgrp(), pid=processes[-1].pid)
                    interruption["protected"] = False
                    if interruption["requested"]:
                        raise SupervisorTerminated()
                    write_json(response, report)
            except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
                fail(failure_cause(error), current_stage)

            for index, process in enumerate(processes):
                row, streams = report["stages"][index], spools[index]
                next_input = processes[index + 1].stdin if index + 1 < len(processes) else (
                    sys.stdout.buffer if len(processes) == len(stages) and report["cause"] is None else None)
                for transport, destination, channel in ((process.stdout, next_input, "stdout"),
                                                         (process.stderr, None, "stderr")):
                    pending_pumps.append((transport, destination, streams[channel][0], row, channel, f"{target}/stage/{index}"))
            while pending_pumps:
                args = pending_pumps[0]
                index, channel = int(args[-1].rsplit("/", 1)[-1]), args[-2]
                thread = threading.Thread(target=pump, args=args, daemon=True)
                thread.start()
                threads.append((thread, index, channel))
                pending_pumps.pop(0)
            checkpoint = None
            while True:
                collect_exits()
                current = encode_json(report, sort_keys=True)
                if current != checkpoint:
                    write_json(response, report)
                    checkpoint = current
                if report["cause"] is not None or any(row["output_truncated"] or row["capture_error"] for row in report["stages"]):
                    break
                if all(row["code"] is not None for row in report["stages"]) and not any(t.is_alive() for t, _, _ in threads):
                    report["complete"] = True
                    break
                if time.monotonic() >= deadline:
                    fail("pipeline execution deadline expired", target)
                    break
                time.sleep(0.01)
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
            fail(failure_cause(error), target)
        finally:
            interruption["protected"] = True
            if time.monotonic() >= deadline:
                observe(journal, "flags", target, timed_out=True)
                for index, process in enumerate(processes):
                    if process.returncode is None:
                        observe(journal, "flags", f"{target}/stage/{index}", timed_out=True)
            unjoined = cleanup_started()
            try:
                write_json(response, report)
            except (OSError, ValueError) as error:
                report["complete"] = False
                fail("pipeline response finalization: " + failure_cause(error), target)
            if unjoined:
                # Exit before closing descriptors still owned by capture threads.
                os._exit(1)
    return 0 if report["complete"] and all(row["code"] == 0 for row in report["stages"]) else 1


def validate_worker_response(report, stages):
    require(isinstance(report, dict) and type(report.get("complete")) is bool and report["complete"],
            "incomplete worker response")
    require(isinstance(report.get("stages"), list) and len(report["stages"]) == len(stages), "missing worker stage metadata")
    for raw, args in zip(report["stages"], stages, strict=True):
        require(isinstance(raw, dict) and raw["command"] == args and type(raw["started"]) is bool,
                "invalid worker start metadata")
        require(raw["code"] is None or type(raw["code"]) is int, "invalid worker exit metadata")
        require(valid_duration(raw["elapsed"]) and (raw["code"] is None or raw["elapsed"] is not None),
                "missing worker duration")
        for channel in ("stdout", "stderr"):
            facts = raw["streams"][channel]
            require(type(facts["eof"]) is bool and (facts["cause"] is None or isinstance(facts["cause"], str)),
                    "invalid worker stream metadata")


def pipeline_command(stages, root, timeout, *, journal=None, target=None, step=None):
    journal = journal or ACTIVE_JOURNAL.get()
    require(journal is not None and target is not None, "pipeline requires a fact journal")
    runtime = ACTIVE_RUNTIME.get()
    require(runtime is not None, "pipeline requires an enclosing supervision deadline")
    allocation = runtime.allocate(timeout, pipeline=True, step=step)
    token = ACTIVE_DEADLINE.set(allocation["deadline"])
    try:
        cleanup = []
        with temporary_directory(prefix="checked-gate-pipeline-", cleanup_causes=cleanup) as work:
            request, response = Path(work) / "request.json", Path(work) / "response.json"
            write_json(request, dict(stages=stages, journal=str(journal.path), target=target,
                                     deadline=allocation["worker_deadline"], cleanup_deadline=allocation["execution_deadline"]))
            command([sys.executable, str(Path(__file__).resolve()), "pipeline-worker", str(request), str(response)],
                    root, timeout, journal=journal, target=target, allocation=allocation)
            try:
                report = parse_json(read_regular(response)[0])
                validate_worker_response(report, stages)
                if report.get("cause"):
                    journal.append("error", target, cause=report["cause"])
            except (OSError, ValueError, KeyError, TypeError) as error:
                journal.append("error", target, cause=failure_cause(error))
            snapshot = journal.facts()
            supervisor = fold_command(snapshot, target, None)
            for index, args in enumerate(stages):
                stage_target = f"{target}/stage/{index}"
                stage = fold_command(snapshot, stage_target, args)
                if supervisor["result"] is not None:
                    group = supervisor["result"]
                    journal.append("cleanup", stage_target, remaining_pids=group["remaining_pids"], cause=group["cleanup_error"])
                    journal.append("flags", stage_target, termination_requested=group["termination_requested"],
                                   timed_out=group["timed_out"] and not stage["exit_observed"])
                if stage["started"] is not True:
                    continue
                for channel in ("stdout", "stderr"):
                    original = stage["captures"][channel]["cause"]
                    try:
                        data, _ = read_regular(Path(work) / f"stage-{index}-{channel}")
                        journal.append("loaded", stage_target, channel=channel, size=len(data), sha256=digest(data))
                        if original:
                            loaded = fold_command(journal.facts(), stage_target, args)
                            cause = loaded["captures"][channel]["cause"]
                            if cause != original:
                                journal.append("capture-error", stage_target, channel=channel,
                                               cause="; ".join(filter(None, (original, cause))))
                    except (OSError, ValueError) as error:
                        cause = "; ".join(filter(None, (original, failure_cause(error))))
                        journal.append("capture-error", stage_target, channel=channel, cause=cause)
        if cleanup:
            journal.append("error", target, cause="; ".join(cleanup))
        return fold_command(journal.facts(), target, None)["result"]
    finally:
        ACTIVE_DEADLINE.reset(token)


def main():
    if len(sys.argv) != 4 or sys.argv[1] != "pipeline-worker":
        print("Internal pipeline worker arguments required", file=sys.stderr)
        return 2
    with root_supervision():
        return pipeline_worker(Path(sys.argv[2]), Path(sys.argv[3]))


if __name__ == "__main__":
    raise SystemExit(main())
