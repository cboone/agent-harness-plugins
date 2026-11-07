"""Inject one contract-valid read error after observing a stage's first chunk."""

from contextlib import contextmanager
from pathlib import Path
import os
import signal
import stat
import sys
import threading


def main():
    sys.dont_write_bytecode = True
    sys.path.insert(0, sys.argv[1])
    import checked_core as core
    original = core.os.read
    original_write = core.os.write
    original_observe, original_unwind = core.observe, core.term_unwind
    mode = sys.argv[4] if len(sys.argv) > 4 else 'read'
    observed = set()
    first_chunk, eof = threading.Event(), threading.Event()

    def read(descriptor, count):
        identity = (threading.get_ident(), descriptor)
        if mode == 'read' and identity in observed:
            raise OSError('injected capture read failure')
        data = original(descriptor, count)
        if threading.current_thread() is not threading.main_thread() and data.startswith(b'notice '):
            observed.add(identity)
            first_chunk.set()
        return data

    def write(descriptor, data):
        if (mode == 'write' and threading.current_thread() is not threading.main_thread() and data == b'diagnostic'
                and stat.S_ISREG(core.os.fstat(descriptor).st_mode)):
            raise OSError('injected spool write failure')
        return original_write(descriptor, data)

    def observe(journal, kind, target, **data):
        result = original_observe(journal, kind, target, **data)
        if kind == 'eof' and target.endswith('/stage/0') and data.get('channel') == 'stdout':
            eof.set()
        return result

    @contextmanager
    def unwind():
        with original_unwind() as state:
            handler = signal.getsignal(signal.SIGTERM)

            def delayed_handler(signum, frame):
                # Exercise EOF before the controller processes an external signal.
                eof.wait(5)
                handler(signum, frame)

            def interrupt():
                if first_chunk.wait(5):
                    os.killpg(os.getpgrp(), signal.SIGTERM)

            signal.signal(signal.SIGTERM, delayed_handler)
            trigger = threading.Thread(target=interrupt, daemon=True)
            trigger.start()
            try:
                yield state
            finally:
                trigger.join(5)
                signal.signal(signal.SIGTERM, handler)

    core.os.read = read
    core.os.write = write
    if mode == 'signal-race':
        core.observe, core.term_unwind = observe, unwind
    try:
        with core.root_supervision():
            return core.pipeline_worker(Path(sys.argv[2]), Path(sys.argv[3]))
    finally:
        core.os.read = original
        core.os.write = original_write
        core.observe, core.term_unwind = original_observe, original_unwind


if __name__ == '__main__':
    raise SystemExit(main())
