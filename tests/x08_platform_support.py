"""X08-CI1: where X08's bitwise pins hold, and what holds off that platform.

X08's bitwise pins (`float.hex()`, packed bytes, `repr` digests) were recorded on Linux x86-64
and are not bit-identical on Linux aarch64 (CI run 48909256489), so `conftest`'s
`bitwise_baseline` platforms, which include aarch64, are too wide for them. ADR 0007 D2: a bitwise
assertion holds only where its bits were recorded; elsewhere two floats agree under the K04
numerical policy (D2.1). S07 A31a restricts a bitwise pin to x86-64 the same way
(`tests/test_s07_registration.py`). A class (a phase set, an outcome, a label) is asserted on
every platform; only the bits are restricted. Log: `docs/F6_DECISIONS.md` "X08-CI1".
"""

from __future__ import annotations

from typing import Final

import pytest
from conftest import BITWISE_BASELINE_OFF_PLATFORM, HOST_PLATFORM

#: Where X08's bitwise pins were recorded.
X08_BITWISE_PLATFORM: Final[tuple[str, str]] = ("x86_64", "Linux")
#: True on that platform: a bitwise pin is asserted here.
BITWISE_HERE: Final[bool] = HOST_PLATFORM == X08_BITWISE_PLATFORM


def x08_bitwise_only(row: str) -> pytest.MarkDecorator:
    """Skip a node whose every assertion is bitwise (a digest, a pair of bit patterns) off
    `X08_BITWISE_PLATFORM`, with `conftest`'s skip-reason prefix."""
    return pytest.mark.skipif(
        not BITWISE_HERE,
        reason=f"{BITWISE_BASELINE_OFF_PLATFORM}: {row}: the expectation is bitwise, recorded on "
        f"{X08_BITWISE_PLATFORM}; this is {HOST_PLATFORM} (ADR 0007 D2, X08-CI1)",
    )


def same_or_within_policy(a: float, b: float, floor: float = 0.0) -> bool:
    """`a == b` on `X08_BITWISE_PLATFORM`; elsewhere ADR 0007 D2.1's agreement,
    `|a - b| <= max(1e-9 * max(|a|, |b|), floor)`."""
    if BITWISE_HERE:
        return a == b
    return abs(a - b) <= max(1e-9 * max(abs(a), abs(b)), floor)
