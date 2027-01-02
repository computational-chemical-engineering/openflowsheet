"""The error output of a child that stays alive (X27 design note, section 9): a pipe that a thread
of its own empties, so the child never waits for a reader, into a file that never passes its limit.
What comes after the limit is read and thrown away. A pipe does this alike on POSIX and on Windows.
"""

from __future__ import annotations

import threading
from contextlib import suppress
from pathlib import Path
from typing import IO, Final

__all__ = ["ErrorOutput"]

#: The most that is read at once.
CHUNK: Final = 64 * 1024
#: How much of the end is kept in memory, for the child's last words.
TAIL: Final = 4096


class ErrorOutput:
    """Reads `pipe` to its end: the first `limit` bytes go to the new file `path`, the last ones
    stay in `tail`. `passed`: the child has written more than the limit. A process that the child
    left behind may hold the pipe open; the thread, a daemon, then stays with it, and the limit
    holds."""

    def __init__(self, pipe: IO[bytes], path: Path, limit: int) -> None:
        self.passed = False
        self.tail = b""
        self._pipe, self._limit = pipe, limit
        self._file = open(path, "xb", buffering=0)
        self._thread = threading.Thread(target=self._run, name="external-errors", daemon=True)
        self._thread.start()

    def _run(self) -> None:
        room = self._limit
        with suppress(OSError, ValueError), self._pipe:
            while chunk := self._pipe.read1(CHUNK):  # type: ignore[attr-defined]
                self.tail = (self.tail + chunk)[-TAIL:]
                self.passed = self.passed or len(chunk) > room
                kept, room = chunk[:room], max(room - len(chunk), 0)
                if kept:
                    with suppress(OSError):  # a full disk must not stop the reading
                        self._file.write(kept)
        self._file.close()

    def join(self, timeout: float) -> None:
        """Wait for the end of the output, at most `timeout` seconds."""
        self._thread.join(timeout=timeout)
