"""K0 (ADR 0079 D6, design PERF-P2 §6.6, §7.8): which backend runs a compiled kernel.

`OFS_KERNEL` selects it:

- `auto` (the default, also when unset): the native kernel if `openflowsheet_native` imports,
  its version is OpenFlowsheet's, its `KERNEL_SOURCE_SHA256` equals the one this package
  commits (`kernel_source.py`) and its qualification table lists the kernel for this platform
  at that hash; otherwise the interpreted reference path. `Selection.reason` says which
  condition decided.
- `native`: the native kernel or an error (`KernelError`) naming the cause and the install,
  never a silent fallback. For tests: qualification is not consulted, and the selection is
  recorded in the run's provenance.
- `reference`: the interpreted path.

Any other value is an error. Nothing here installs or downloads anything: a missing, yanked or
mismatched kernel package is a reason for `auto` and an error for `native` (codex K0-RES Q2). On
Windows the wheel does not carry the Microsoft C++ runtime (K0d, codex K0c-RES 2): when the module
cannot load because `msvcp140.dll` is missing, the reason, and `native`'s error, name the Visual C++
Redistributable that installs it. The kernels come from `openflowsheet[native]`, a binary wheel at
exactly OpenFlowsheet's version. The interpreted functions stay the oracle (ADR 0079 D4); the
native ones are faithful ports, bitwise equal to them on the reference fingerprint.

Step 0 carries the seed only (`cubic_roots`, `_dot` of `methods/cubic_pr.py`): `native_cubic_roots`
and `native_dot` call the module with the output allocated here and assert that it was written in
place (design §6.3). No solver path calls them yet; K1 wires the first kernel through `select`.
"""

from __future__ import annotations

import ctypes
import importlib
import os
import platform
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from functools import cache
from types import ModuleType
from typing import Final, Literal

import numpy as np
from numpy.typing import NDArray

from openflowsheet import __version__
from openflowsheet.kernel_source import KERNEL_SOURCE_SHA256

Array = NDArray[np.float64]

#: The variable and its values (ADR 0079 D6).
VARIABLE: Final = "OFS_KERNEL"
REQUESTS: Final = ("auto", "native", "reference")
#: What `OFS_KERNEL=native`'s error tells the user to install (codex K0-RES Q2).
INSTALL: Final = (
    f'pip install "openflowsheet[native]=={__version__}" --only-binary openflowsheet-native'
)


#: Windows (K0d, codex K0c-RES 2): the runtime the wheel imports and does not bundle, and what
#: installs it.
VC_RUNTIME: Final = "msvcp140.dll"
REDISTRIBUTABLE: Final = (
    "the Microsoft Visual C++ Redistributable for Visual Studio 2015-2022 (x64), "
    "https://aka.ms/vs/17/release/vc_redist.x64.exe"
)


class KernelError(RuntimeError):
    """`OFS_KERNEL` cannot be honoured: an unknown value, or `native` without a usable module."""


@dataclass(frozen=True)
class Selection:
    """The backend one kernel runs on, and why."""

    kernel: str
    requested: Literal["auto", "native", "reference"]
    backend: Literal["native", "reference"]
    reason: str


def platform_tag() -> str:
    """The qualification table's platform key: `linux-x86_64`, `linux-aarch64`, `darwin-arm64`,
    `win32-amd64` on the four CI legs (DECISION K0-4)."""
    return f"{sys.platform}-{platform.machine().lower()}"


def _system() -> str:
    return sys.platform


def _runtime_loads(name: str) -> bool:
    """Whether Windows can load the DLL `name` by its search order (the module's own)."""
    try:
        ctypes.WinDLL(name)  # type: ignore[attr-defined,unused-ignore]
    except OSError:
        return False
    return True


@cache
def _load() -> ModuleType | str:
    """The native module, or the reason it is unavailable. Imported once per process."""
    try:
        return importlib.import_module("openflowsheet_native")
    except ImportError as failure:
        reason = f"openflowsheet_native does not import ({failure})"
        if (
            _system() == "win32"
            and not isinstance(failure, ModuleNotFoundError)
            and not _runtime_loads(VC_RUNTIME)
        ):
            return f"{reason}: {VC_RUNTIME} is not installed; install {REDISTRIBUTABLE}"
        return reason


def requested(environ: Mapping[str, str] | None = None) -> Literal["auto", "native", "reference"]:
    value = (os.environ if environ is None else environ).get(VARIABLE, "auto")
    if value == "auto":
        return "auto"
    if value == "native":
        return "native"
    if value == "reference":
        return "reference"
    raise KernelError(f"{VARIABLE}={value!r}: expected one of {', '.join(REQUESTS)}")


def select(kernel: str, environ: Mapping[str, str] | None = None) -> Selection:
    """The backend `kernel` runs on under `OFS_KERNEL` (module docstring)."""
    request = requested(environ)
    if request == "reference":
        return Selection(kernel, request, "reference", f"{VARIABLE}=reference")
    loaded = _load()
    if isinstance(loaded, str):
        unusable: str | None = loaded
    elif getattr(loaded, "__version__", None) != __version__:
        unusable = (
            f"openflowsheet_native {getattr(loaded, '__version__', '(no version)')} is "
            f"installed, this package needs {__version__}"
        )
    elif loaded.KERNEL_SOURCE_SHA256 != KERNEL_SOURCE_SHA256:
        unusable = (
            f"openflowsheet_native was built from sources {loaded.KERNEL_SOURCE_SHA256}, "
            f"this package expects {KERNEL_SOURCE_SHA256}"
        )
    else:
        unusable = None
    if request == "native":
        if unusable is not None:
            # The package is installed when the runtime is what is missing: its reason names the
            # Redistributable, and the package's install line would not help.
            remedy = "" if REDISTRIBUTABLE in unusable else f"; install it with {INSTALL}"
            raise KernelError(f"{VARIABLE}=native: {unusable}{remedy}")
        return Selection(kernel, request, "native", f"{VARIABLE}=native")
    if unusable is not None:
        return Selection(kernel, request, "reference", unusable)
    assert not isinstance(loaded, str)
    tag = platform_tag()
    if any(
        row[0] == tag and row[1] == kernel and row[2] == KERNEL_SOURCE_SHA256
        for row in loaded.QUALIFIED
    ):
        return Selection(kernel, request, "native", f"qualified on {tag}")
    return Selection(kernel, request, "reference", f"{kernel} is not qualified on {tag}")


def native_module() -> ModuleType:
    """The native module as `OFS_KERNEL=native` would use it (hash checked), or `KernelError`."""
    select("seed", {VARIABLE: "native"})
    loaded = _load()
    assert not isinstance(loaded, str)
    return loaded


def provenance(environ: Mapping[str, str] | None = None) -> dict[str, str] | None:
    """The run's kernel provenance (ADR 0079 D6, OQ-5): `None` when every kernel runs on the
    interpreted path, which is what a manifest without the member has always meant; otherwise
    the backend and the kernel hash (DECISION K0-5)."""
    selection = select("seed", environ)
    if selection.backend == "reference":
        return None
    return {"backend": selection.backend, "kernel_source_sha256": KERNEL_SOURCE_SHA256}


def _written_in_place(pointer: int, out: Array) -> Array:
    if pointer != out.__array_interface__["data"][0]:
        raise KernelError("the native kernel did not write into the output it was given")
    out.flags.writeable = False
    return out


def native_cubic_roots(big_a: Array, big_b: Array) -> Array:
    """`methods.cubic_pr.cubic_roots` on the native seed: (N, 3), ascending, NaN padded."""
    a = np.ascontiguousarray(big_a, dtype=np.float64)
    b = np.ascontiguousarray(big_b, dtype=np.float64)
    out = np.empty((a.shape[0], 3))
    return _written_in_place(native_module().cubic_roots(a, b, out), out)


def native_dot(a: Array, b: Array | float) -> Array:
    """`methods.cubic_pr._dot` on the native seed, with the oracle's broadcasting."""
    left, right = np.broadcast_arrays(np.asarray(a, dtype=np.float64), np.asarray(b, np.float64))
    lead = left.shape[:-1]
    width = left.shape[-1]
    flat_a = np.ascontiguousarray(left.reshape(-1, width))
    flat_b = np.ascontiguousarray(right.reshape(-1, width))
    out = np.empty(flat_a.shape[0])
    _written_in_place(native_module().dot(flat_a, flat_b, out), out)
    return out.reshape(lead)


__all__ = [
    "INSTALL",
    "REDISTRIBUTABLE",
    "REQUESTS",
    "VARIABLE",
    "VC_RUNTIME",
    "KernelError",
    "Selection",
    "native_cubic_roots",
    "native_dot",
    "native_module",
    "platform_tag",
    "provenance",
    "requested",
    "select",
]
