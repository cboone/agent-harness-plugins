"""Bound a review runner invocation and stop its group if the fixture expires."""

from contextlib import suppress
import os
import signal
import subprocess
import sys


def handle_term(signum, _frame):
    raise SystemExit(128 + signum)


def main():
    signal.signal(signal.SIGTERM, handle_term)
    with subprocess.Popen(sys.argv[1:], start_new_session=True) as child:
        try:
            return child.wait(timeout=5)
        except subprocess.TimeoutExpired:
            return 124
        finally:
            if child.returncode is None:
                with suppress(ProcessLookupError):
                    os.killpg(child.pid, signal.SIGKILL)


if __name__ == "__main__":
    sys.exit(main())
