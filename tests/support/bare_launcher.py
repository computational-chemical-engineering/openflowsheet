"""A launcher outside a worker, for gate K4 (ADR 0033 Amendment 1): run as
`python bare_launcher.py <child python> <environment root> <attempt directory>`, it launches the
synthetic child to sleep for a minute, writes `launcher.json` (`{launcher, child}`, the two pids)
beside the attempt directory once the child runs, and waits, until the test kills it."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from openflowsheet.adapters.external.launcher import ChildProgram, Limits, launch
from openflowsheet.canonical import file_sha256

SYNTHETIC = Path(__file__).resolve().with_name("synthetic_child.py")


def main() -> None:
    python, root, attempt = (Path(argument) for argument in sys.argv[1:])

    def record(child: int) -> None:
        temporary = attempt.parent / "launcher.tmp"
        temporary.write_text(json.dumps({"launcher": os.getpid(), "child": child}))
        temporary.replace(attempt.parent / "launcher.json")

    launch(
        ChildProgram(python, SYNTHETIC, root),
        {
            "deadline_s": 60.0,
            "expected": {"runner_sha256": file_sha256(SYNTHETIC)},
            "configuration": {"hooks": ["pid", "sleep(60)"]},
        },
        attempt,
        Limits(timeout_s=60.0),
        on_spawn=record,
        allow_unregistered=True,
    )


if __name__ == "__main__":
    main()
