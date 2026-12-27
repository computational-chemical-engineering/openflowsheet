"""What the NLP stack has loaded into this process, judged against the audited environment (audit
section 9; X07b design section 4.4).

The adapter (`studies.nlp.greybox`) asks `environment_problems` before any solve and records
`openmp_runtimes` after the solves. The lists come from `_platform.loaded_libraries`, on every
platform. The judgements (`forbidden_libraries`, `solver_libraries_outside`, `modules_outside`,
`openmp_libraries`) take the paths as text and read a Windows path on any system, so each platform's
file names are tested on all of them. This module imports neither cyipopt nor CasADi.
"""

from __future__ import annotations

import ctypes
import importlib.util
import os
import re
import sys
from collections.abc import Iterable, Mapping
from pathlib import Path, PurePath, PurePosixPath, PureWindowsPath
from typing import Any, Final

from openflowsheet import _platform

#: The solver's own libraries, by file name: one under the CasADi package directory is forbidden
#: (spec section 9 G2), and so is one from outside the environment (X07b review S1).
SOLVER_LIBRARY: Final = re.compile(r"ipopt|mumps|metis", re.IGNORECASE)
#: Loaded from nowhere: an HSL library (spec section 9 G4) and Intel MKL, whose licence the audit
#: does not accept. MKL's files are `mkl_*.dll` on Windows and `libmkl_*` elsewhere.
FORBIDDEN_ANYWHERE: Final = re.compile(r"hsl|\A(?:lib)?mkl_", re.IGNORECASE)
#: The distributions whose compiled code a solve runs. conda's Python enables the user site, so a
#: copy there can shadow the audited one.
AUDITED_MODULES: Final = ("cyipopt", "numpy", "scipy", "casadi")
#: An OpenMP runtime's file name: LLVM's `libomp`, GNU's `libgomp`, Intel's `libiomp5` (`libiomp5md`
#: on Windows) and Microsoft's `vcomp140`.
OPENMP_RUNTIME: Final = re.compile(
    r"\A(?:lib(?:omp|gomp|iomp5|iomp5md)|vcomp140)(?:[.-]|\Z)", re.IGNORECASE
)


def _pure(path: str) -> PurePath:
    """A path as its own platform reads it: only a Windows path holds a backslash."""
    return PureWindowsPath(path) if "\\" in path else PurePosixPath(path)


def forbidden_libraries(paths: Iterable[str], casadi_directory: str | None) -> list[str]:
    """The paths the audit forbids: CasADi's own Ipopt, MUMPS or METIS, any HSL, any MKL."""
    casadi = None if casadi_directory is None else _pure(casadi_directory)
    found = set()
    for path in paths:
        library = _pure(path)
        under_casadi = casadi is not None and casadi in library.parents
        if FORBIDDEN_ANYWHERE.search(library.name) or (
            under_casadi and SOLVER_LIBRARY.search(library.name)
        ):
            found.add(path)
    return sorted(found)


def solver_libraries_outside(paths: Iterable[str], prefix: str) -> list[str]:
    """The loaded Ipopt, MUMPS and METIS that are not under `prefix`: put first by the loader's
    variables, say, and so not the audited ones."""
    root = _pure(prefix)
    return sorted(
        {
            path
            for path in paths
            if SOLVER_LIBRARY.search(_pure(path).name) and root not in _pure(path).parents
        }
    )


def modules_outside(files: Mapping[str, str], prefix: str) -> list[str]:
    """`<module> from <file>` for each module whose file is not under `prefix`."""
    root = _pure(prefix)
    return [
        f"{name} from {file}" for name, file in files.items() if root not in _pure(file).parents
    ]


def openmp_libraries(paths: Iterable[str]) -> list[str]:
    """The paths of the OpenMP runtimes among `paths`, sorted."""
    return sorted({path for path in paths if OPENMP_RUNTIME.match(_pure(path).name)})


def loaded_paths() -> list[str]:
    """The files loaded in this process, links and `..` resolved: a loader gives the path it was
    asked for. A mapping without a file (Linux's `[heap]`) is left out."""
    names = (path.removesuffix(" (deleted)") for path in _platform.loaded_libraries())
    return sorted({os.path.realpath(name) for name in names if os.path.isabs(name)})


def forbidden_loaded_libraries() -> list[str]:
    """`forbidden_libraries` of this process."""
    # Located, not imported: only the compile backend imports CasADi (ADR 0003 D5.7).
    package = importlib.util.find_spec("casadi")
    places = list(package.submodule_search_locations or []) if package is not None else []
    return forbidden_libraries(loaded_paths(), os.path.realpath(places[0]) if places else None)


def foreign_modules() -> list[str]:
    """`modules_outside` of this process: the audited modules already imported, and `sys.prefix`."""
    files = {
        name: os.path.realpath(str(getattr(sys.modules[name], "__file__", None)))
        for name in AUDITED_MODULES
        if name in sys.modules
    }
    return modules_outside(files, os.path.realpath(sys.prefix))


def environment_problems() -> list[str]:
    """Why the loaded NLP stack is not the audited one, or `[]` (audit section 9 items 1 and 4)."""
    problems = []
    if forbidden := forbidden_loaded_libraries():
        problems.append(f"objects the audit forbids are mapped: {forbidden}")
    if outside := solver_libraries_outside(loaded_paths(), os.path.realpath(sys.prefix)):
        problems.append(f"solver libraries from outside the environment {sys.prefix}: {outside}")
    if foreign := foreign_modules():
        problems.append(f"modules loaded from outside the environment {sys.prefix}: {foreign}")
    return problems


def openmp_runtimes() -> list[dict[str, Any]]:
    """Each loaded OpenMP runtime, by file name, with its effective `omp_get_max_threads()`.

    Read through `ctypes` from the library already loaded (`LOADED_LIBRARY_MODE`: nothing new is
    loaded), on the calling thread, after the solves: the value the runtime's thread pool was sized
    by."""
    runtimes = []
    for path in openmp_libraries(loaded_paths()):
        try:
            library = ctypes.CDLL(path, mode=_platform.LOADED_LIBRARY_MODE)
            get_max_threads = library.omp_get_max_threads
        except (OSError, AttributeError):
            threads = None
        else:
            get_max_threads.restype = ctypes.c_int
            get_max_threads.argtypes = []
            threads = int(get_max_threads())
        runtimes.append({"library": Path(path).name, "max_threads": threads})
    return runtimes
