"""Inject one contract-valid read error after observing a stage's first chunk."""

from pathlib import Path
import stat
import sys
import threading


def main():
    sys.dont_write_bytecode = True
    sys.path.insert(0, sys.argv[1])
    import checked_core as core
    original = core.os.read
    original_write = core.os.write
    mode = sys.argv[4] if len(sys.argv) > 4 else 'read'
    observed = set()

    def read(descriptor, count):
        identity = (threading.get_ident(), descriptor)
        if mode == 'read' and identity in observed:
            raise OSError('injected capture read failure')
        data = original(descriptor, count)
        if threading.current_thread() is not threading.main_thread() and data.startswith(b'notice '):
            observed.add(identity)
        return data

    def write(descriptor, data):
        if (mode == 'write' and threading.current_thread() is not threading.main_thread() and data == b'diagnostic'
                and stat.S_ISREG(core.os.fstat(descriptor).st_mode)):
            raise OSError('injected spool write failure')
        return original_write(descriptor, data)

    core.os.read = read
    core.os.write = write
    try:
        with core.root_supervision():
            return core.pipeline_worker(Path(sys.argv[2]), Path(sys.argv[3]))
    finally:
        core.os.read = original
        core.os.write = original_write


if __name__ == '__main__':
    raise SystemExit(main())
