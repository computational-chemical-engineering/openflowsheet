"""openflowsheet-native: OpenFlowsheet's compiled kernels (ADR 0079), Step 0.

`KERNEL_SOURCE_SHA256` is the hash of the C++ sources this build was compiled from (design
PERF-P2 §6.6); OpenFlowsheet commits the same value and refuses a mismatched module.
`QUALIFIED` is the qualification table (§7.8) shipped with the build: a tuple of
`(platform, kernel, kernel_source_sha256, ci_run)` rows.
"""

from __future__ import annotations

import tomllib
from importlib.resources import files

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
    table = tomllib.loads(files(__name__).joinpath("qualified.toml").read_text("utf-8"))
    return tuple(
        (row["platform"], row["kernel"], row["kernel_source_sha256"], row["ci_run"])
        for row in table["qualified"]
    )


QUALIFIED = _qualified()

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
