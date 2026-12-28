"""LINE08-CI-SPLIT-2: the two parts of the suite side by side on one machine (`check.sh` with
`OPENFLOWSHEET_TEST_PARALLEL=1`, CI's Linux legs).

`python scripts/ci_parallel_tests.py <pytest arguments>` runs `pytest` twice at once, one with
`OPENFLOWSHEET_TEST_PART=1/2` and one with `2/2` (`tests/ci_parts.py`), each with its own
`--basetemp`, cache and log. Both run to their end. Then the two logs are printed one after the
other and, last, one summary line with the sums (`deselected` is left out: each part deselects the
other one). Fails when a part fails or ends without a summary line. With `OPENFLOWSHEET_JUNIT_DIR`
set, `pytest.xml` there is the two junit files joined by `ci_join_junit`.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).resolve().parent))

import ci_join_junit  # noqa: E402

PARTS = ("1/2", "2/2")

#: Seconds between two lines on how far the parts are: all that a job ended by its limit shows.
PROGRESS = 600.0

#: The last line of a `pytest` run, quiet or not; `no tests ran` is not one.
SUMMARY = re.compile(r"^(?:=+ )?(\d+ \w+(?:, \d+ \w+)*) in [\d.]+s(?: \([\d:]+\))?(?: =+)?\s*$")

#: The order in which `pytest` itself names the counts.
ORDER = ("failed", "passed", "skipped", "xfailed", "xpassed", "warnings", "error", "errors")


def counts(log: str) -> Counter[str] | None:
    """The counts of the summary line of one part's log, None when it has none."""
    for line in reversed(log.splitlines()):
        found = SUMMARY.match(line)
        if found:
            total: Counter[str] = Counter()
            for item in found[1].split(", "):
                number, _, word = item.partition(" ")
                total[{"warning": "warnings", "errors": "error"}.get(word, word)] += int(number)
            del total["deselected"]
            return total
    return None


def summary(total: Counter[str], seconds: float) -> str:
    words = sorted(total, key=lambda word: (ORDER.index(word) if word in ORDER else 99, word))
    shown = ", ".join(
        f"{total[word]} {'errors' if word == 'error' and total[word] > 1 else word}"
        for word in words
    )
    return f"{shown or '0 passed'} in {seconds:.2f}s"


def _join(work: Path, out: Path) -> bool:
    """The two parts' junit under one name; no file for a half."""
    try:
        documents = [(work / f"part-{k}" / "pytest.xml").read_bytes() for k in (1, 2)]
        whole = ci_join_junit.joined(documents)
    except (OSError, ValueError, ElementTree.ParseError) as error:
        print(f"junit parts not joined: {error}")
        return False
    out.mkdir(parents=True, exist_ok=True)
    (out / "pytest.xml").write_bytes(whole)
    return True


def _ended(running: list[subprocess.Popen[bytes]], logs: list[Path], start: float) -> list[int]:
    """The exit codes when both parts have ended; meanwhile the last line of each log."""
    codes = []
    for process in running:
        while True:
            try:
                codes.append(process.wait(timeout=PROGRESS))
                break
            except subprocess.TimeoutExpired:
                minutes = (time.monotonic() - start) / 60
                for part, log in zip(PARTS, logs, strict=True):
                    last = (log.read_bytes().splitlines() or [b""])[-1][-100:]
                    shown = last.decode("ascii", errors="replace")
                    print(f"part {part} after {minutes:.0f} min: {shown}", flush=True)
    return codes


def main(arguments: list[str]) -> int:
    junit = os.environ.get("OPENFLOWSHEET_JUNIT_DIR")
    start = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="ofs-parts-") as scratch:
        work = Path(scratch)
        running = []
        for k, part in enumerate(PARTS, 1):
            own = work / f"part-{k}"
            own.mkdir()
            command = ["pytest", *arguments, f"--basetemp={own / 'tmp'}"]
            command += ["-o", f"cache_dir={own / 'cache'}"]
            if junit:
                command.append(f"--junitxml={own / 'pytest.xml'}")
            environment = {**os.environ, "OPENFLOWSHEET_TEST_PART": part}
            print(f"part {part}: started", flush=True)
            with (own / "log").open("wb") as log:
                running.append(
                    subprocess.Popen(command, env=environment, stdout=log, stderr=subprocess.STDOUT)
                )
        logs = [work / f"part-{k}" / "log" for k in (1, 2)]
        codes = _ended(running, logs, start)
        seconds = time.monotonic() - start
        total: Counter[str] = Counter()
        good = True
        verdicts = []
        for k, (part, code) in enumerate(zip(PARTS, codes, strict=True), 1):
            log_bytes = (work / f"part-{k}" / "log").read_bytes()
            print(f"===== part {part}: log =====", flush=True)
            sys.stdout.buffer.write(log_bytes)
            if log_bytes and not log_bytes.endswith(b"\n"):
                sys.stdout.buffer.write(b"\n")
            sys.stdout.buffer.flush()
            found = counts(log_bytes.decode("utf-8", errors="replace"))
            if found is not None:
                total += found
            good = good and code == 0 and found is not None
            missing = "" if found is not None else ", no summary line"
            verdicts.append(f"{part} exit {code}{missing}")
        if junit:
            good = _join(work, Path(junit)) and good
    print(f"===== parts: {'; '.join(verdicts)} =====")
    print(summary(total, seconds))
    return 0 if good else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
