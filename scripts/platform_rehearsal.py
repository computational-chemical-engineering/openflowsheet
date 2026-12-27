"""Rehearse another platform: run pytest with `exp` and `log` moved by one unit in the last place.

    python scripts/platform_rehearsal.py --seed 1 -- -q tests/x13

Another platform's C library rounds `exp` and `log` differently now and then, and a test that holds
on the reference machine only by its rounding fails there. This runs pytest in this process with
`math.exp`, `math.log`, `numpy.exp` and `numpy.log` replaced: one result in four moves by one unit
in the last place, which one and which way being fixed by the bits of the result and the seed. So a
seed is a library: the same argument gives the same value everywhere in the run, through `math` or
`numpy`, as a scalar or in an array. Results that every library returns exactly (0, 1, infinities,
nan) stay (X13-rulings 14, "Reproduced here"; X13-WO12).

**Reached:** every call of the four names made from Python in the test process, the program's and
the tests' own, `from math import exp` included. **Not reached:** the other functions (`expm1`,
`log1p`, `log10`, `pow` and `**`, the trigonometric ones); what is evaluated in compiled code:
CasADi's functions, the C++ kernels, CoolProp, SciPy's own, and OpenBLAS, whose kernels
`OPENBLAS_CORETYPE` selects; and every process that a test starts. So a pass here is no proof of a
pass on that platform.

A node marked `bitwise_baseline` (`tests/conftest.py`, X07a ruling P2) is left out, as on a platform
where its bits were not recorded. The last line printed is the summary, with the failed ids; the
exit code is pytest's.
"""

from __future__ import annotations

import argparse
import math
import os
import struct
import sys
from typing import Any

import numpy as np
import pytest

MASK = (1 << 64) - 1
#: The constants of splitmix64's mixing step.
MIX = ((30, 0xBF58476D1CE4E5B9), (27, 0x94D049BB133111EB))
WEYL = 0x9E3779B97F4A7C15


class Library:
    """The mathematical library of `seed`: `moved` gives its result for the machine's own."""

    def __init__(self, seed: int) -> None:
        self.salt = seed * WEYL & MASK
        self.calls = self.changed = 0

    def drawn(self, bits: Any) -> Any:
        """64 well mixed bits per 64-bit pattern: of a Python integer or a `uint64` array, alike."""
        mixed = (bits ^ self.salt) + WEYL & MASK
        for shift, factor in MIX:
            mixed = (mixed ^ mixed >> shift) * factor & MASK
        return mixed ^ mixed >> 31

    def moved_one(self, value: float) -> float:
        self.calls += 1
        if value in (0.0, 1.0) or not sys.float_info.min <= abs(value) < math.inf:
            return value
        (bits,) = struct.unpack("<Q", struct.pack("<d", value))
        drawn = self.drawn(bits)
        if drawn & 3:
            return value
        self.changed += 1
        moved: float = struct.unpack("<d", struct.pack("<Q", bits + 1 - (drawn >> 1 & 2)))[0]
        return moved

    def moved(self, values: np.ndarray[Any, Any]) -> np.ndarray[Any, Any]:
        """`moved_one` of each."""
        with np.errstate(over="ignore"):
            drawn = self.drawn(values.view(np.uint64))
        kept = ~np.isfinite(values) | (np.abs(values) < sys.float_info.min) | (values == 1.0)
        step = np.where(kept | (drawn & 3 != 0), 0, 1 - (drawn >> 1 & 2).astype(np.int64))
        self.calls += values.size
        self.changed += int(np.count_nonzero(step))
        moved: np.ndarray[Any, Any] = (values.view(np.int64) + step).view(np.float64)
        return moved


class Moved:
    """`function` with its double results moved; its other attributes are its own."""

    def __init__(self, function: Any, library: Library) -> None:
        self._function, self._library = function, library

    def __call__(self, *given: Any, **named: Any) -> Any:
        found = self._function(*given, **named)
        if type(found) is float:
            return self._library.moved_one(found)
        if type(found) is np.float64:
            return np.float64(self._library.moved_one(float(found)))
        if type(found) is np.ndarray and found.dtype == np.float64:
            where = np.broadcast_to(named.get("where", True), found.shape)
            found[where] = self._library.moved(found[where])
        return found

    def __getattr__(self, name: str) -> Any:
        return getattr(self._function, name)


def install(library: Library) -> None:
    for module in (math, np):
        for name in ("exp", "log"):
            setattr(module, name, Moved(getattr(module, name), library))


class Outcome:
    """The pytest plugin: leaves the `bitwise_baseline` nodes out and keeps the ids that failed."""

    def __init__(self) -> None:
        self.passed = self.left_out = 0
        self.failed: list[str] = []

    def pytest_collection_modifyitems(self, config: Any, items: list[Any]) -> None:
        pinned = [item for item in items if item.get_closest_marker("bitwise_baseline")]
        config.hook.pytest_deselected(items=pinned)
        items[:] = [item for item in items if item not in pinned]
        self.left_out = len(pinned)

    def pytest_runtest_logreport(self, report: Any) -> None:
        self.passed += report.when == "call" and report.passed
        if report.failed and report.nodeid not in self.failed:
            self.failed.append(report.nodeid)

    def pytest_collectreport(self, report: Any) -> None:
        if report.failed:
            self.failed.append(report.nodeid)


def main() -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").partition("\n")[0])
    parser.add_argument("--seed", type=int, required=True, help="which library: any integer")
    parser.add_argument("pytest", nargs="*", help="pytest's arguments, after `--`")
    given = parser.parse_args()
    library, outcome = Library(given.seed), Outcome()
    install(library)
    sys.path[0] = ""  # as `python -m pytest` has it, not `scripts/`
    code = int(pytest.main(given.pytest, plugins=[outcome]))
    kernel = os.environ.get("OPENBLAS_CORETYPE", "the host's")
    print(
        f"{'FAIL' if code else 'PASS'} platform rehearsal seed {given.seed}, OpenBLAS kernel "
        f"{kernel}: {outcome.passed} passed, {len(outcome.failed)} failed, {outcome.left_out} "
        f"bitwise baselines left out, {library.changed} of {library.calls} results moved"
        + "".join(f" {node}" for node in outcome.failed)
    )
    return code


if __name__ == "__main__":
    sys.exit(main())
