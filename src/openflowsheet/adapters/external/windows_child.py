"""The bootstrap an external child runs under on Windows (ADR 0033 Amendment 1;
`docs/design/X07b-c1-windows.md` section 3.1).

Run by `adapters.external.launcher` as `python -I -B -X utf8 windows_child.py <child.py>
[--handshake]`. It imports the standard library only and nothing of this package.

A child blocks a thread in a read of its standard input, its lifeline, and only then imports
numpy. On Windows that import hangs while the read is pending (numpy issue 24290). So the pipe is
moved to a private descriptor that `sys.stdin` reads, and descriptor 0 becomes the null device:
a library that asks for the standard input while it loads finds nothing to wait for. The child
itself is unchanged, and its bytes (a variant pins their SHA-256) are the ones run.
"""

from __future__ import annotations

import os
import runpy
import sys


def _no_error_windows() -> None:
    """Let a native crash end the process instead of opening a window that nobody closes."""
    if sys.platform == "win32":
        import msvcrt

        msvcrt.SetErrorMode(
            msvcrt.SEM_FAILCRITICALERRORS
            | msvcrt.SEM_NOGPFAULTERRORBOX
            | msvcrt.SEM_NOOPENFILEERRORBOX
        )


def _private_stdin() -> None:
    """Move the standard input to a private descriptor; descriptor 0 becomes the null device."""
    private = os.dup(0)
    null = os.open(os.devnull, os.O_RDONLY)
    os.dup2(null, 0)
    os.close(null)
    sys.stdin = open(private, encoding="utf-8")


def main() -> None:
    _no_error_windows()
    _private_stdin()
    del sys.argv[0]
    runpy.run_path(sys.argv[0], run_name="__main__")


if __name__ == "__main__":
    main()
