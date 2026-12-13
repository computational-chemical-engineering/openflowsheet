"""openflowsheet-native: OpenFlowsheet's compiled kernels (ADR 0079), Step 0.

`KERNEL_SOURCE_SHA256` is the hash of the C++ sources this build was compiled from (design
PERF-P2 §6.6); OpenFlowsheet commits the same value and refuses a mismatched module.
`QUALIFIED` is the qualification table (§7.8) shipped with the build: a tuple of
`(platform, kernel, kernel_source_sha256, ci_run)` rows.
"""

from __future__ import annotations

import os

from openflowsheet_native._core import (
    BUILD_INFO,
    KERNEL_SOURCE_SHA256,
    cubic_roots,
    dot,
    fp_divide,
    fp_selftest,
    noop,
    structured_probe,
)

__version__ = "0.7.0.dev0"


def _qualified() -> tuple[tuple[str, str, str, str], ...]:
    import tomllib  # noqa: PLC0415 - read on first use: tomllib and importlib.resources cost
    # about 20 ms of cold import, twice the K0 budget for importing this module (DECISION K0-3)

    with open(os.path.join(os.path.dirname(__file__), "qualified.toml"), "rb") as handle:
        table = tomllib.load(handle)
    return tuple(
        (row["platform"], row["kernel"], row["kernel_source_sha256"], row["ci_run"])
        for row in table["qualified"]
    )


def __getattr__(name: str) -> object:
    if name == "QUALIFIED":
        value = _qualified()
        globals()["QUALIFIED"] = value
        return value
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    "BUILD_INFO",
    "KERNEL_SOURCE_SHA256",
    "QUALIFIED",
    "cubic_roots",
    "dot",
    "fp_divide",
    "fp_selftest",
    "noop",
    "structured_probe",
]
