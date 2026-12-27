"""What `scripts/environments_leg.py` runs in the built `nlp` environment's own interpreter: the
probe of its libraries, one solve with its report, and the inventory (X07b design sections 6, 7).

Usage: <environment's python> scripts/environments_child.py probe OUT
       <environment's python> scripts/environments_child.py solve NLP-1 OUT [LOG]
       <environment's python> scripts/environments_child.py inventory PREFIX OUT
"""

from __future__ import annotations

import ctypes
import importlib
import itertools
import json
import os
import platform
import sys
import traceback
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any, Final

ROOT: Final = Path(__file__).resolve().parent.parent
ADMISSION: Final = ROOT / "scripts" / "unadmitted" / "sitecustomize.py"
#: In the order the project imports them; the adapter last.
IMPORTS: Final = (
    "numpy",
    "scipy.sparse.linalg",
    "casadi",
    "cyipopt",
    "openflowsheet.studies.nlp.greybox",
)
#: The variables that decide which libraries are found and how many threads run.
VARIABLES: Final = frozenset(
    "PATH PYTHONPATH PYTHONNOUSERSITE LD_LIBRARY_PATH DYLD_LIBRARY_PATH CONDA_PREFIX "
    "CONDA_DLL_SEARCH_MODIFICATION_ENABLE OMP_NUM_THREADS MKL_NUM_THREADS OPENBLAS_NUM_THREADS "
    "KMP_DUPLICATE_LIB_OK".split()
)


def _write(out: Path, document: Any) -> None:
    text = json.dumps(document, indent=1, sort_keys=True) + "\n"
    out.write_text(text, encoding="utf-8", newline="\n")


def _attempt(name: str) -> str | None:
    """Why the module cannot be imported, or `None`."""
    try:
        importlib.import_module(name)
    except Exception:  # an import that fails is the finding
        return traceback.format_exc()
    return None


def _imports() -> dict[str, dict[str, Any]]:
    """Each module of `IMPORTS`; on Windows a failure is tried again with conda's DLL folder added,
    so that one run tells whether the search path is the reason."""
    found = {name: {"error": _attempt(name)} for name in IMPORTS}
    if sys.platform == "win32" and any(row["error"] for row in found.values()):
        with os.add_dll_directory(str(Path(sys.prefix) / "Library" / "bin")):
            for name, row in found.items():
                if row["error"]:
                    row["error_with_library_bin_added"] = _attempt(name)
    return found


def _openblas_kernels(paths: list[str]) -> dict[str, str | None]:
    """The processor kernel each loaded OpenBLAS chose, `None` for one that does not say: last
    digits can depend on it, and two runners of one platform can have different processors."""
    kernels: dict[str, str | None] = {}
    for path in (path for path in paths if "openblas" in Path(path).name.lower()):
        library = ctypes.CDLL(path)
        label = path if Path(path).name in kernels else Path(path).name
        kernels[label] = None
        for name in ("openblas_get_corename", "scipy_openblas_get_corename"):
            for symbol in (name, f"{name}64_"):
                if (ask := getattr(library, symbol, None)) is not None:
                    ask.restype = ctypes.c_char_p
                    kernels[label] = ask().decode("ascii")
    return kernels


def probe(out: Path) -> int:
    """The interpreter, its imports, the libraries they load and what the adapter says of them."""
    imports = _imports()
    from openflowsheet import _platform
    from openflowsheet.studies.nlp import closure, loaded_stack

    questions: Mapping[str, Callable[[], Any]] = {
        "loaded_libraries": loaded_stack.loaded_paths,
        "openblas_kernels": lambda: _openblas_kernels(loaded_stack.loaded_paths()),
        "openmp_runtimes": loaded_stack.openmp_runtimes,
        "environment_problems": loaded_stack.environment_problems,
        "solver": lambda: closure.audited_solver().as_document(),
    }
    answers: dict[str, Any] = {}
    for name, question in questions.items():
        try:
            answers[name] = question()
        except Exception:  # one answer that fails does not hide the others
            answers[name] = {"error": traceback.format_exc()}
    machine = {
        "platform_id": _platform.platform_id(),
        "system": platform.platform(),
        "machine": platform.machine(),
        "cpus": os.cpu_count(),
        "python": sys.version,
        "executable": sys.executable,
        "variables": {k: v for k, v in sorted(os.environ.items()) if k.upper() in VARIABLES},
    }
    _write(out, machine | {"imports": imports} | answers)
    failed = [name for name, row in imports.items() if row["error"]]
    print(f"{len(IMPORTS) - len(failed)} of {len(IMPORTS)} modules imported", *failed)
    return 1 if failed else 0


def _log_each_start(log: Path) -> None:
    """Ipopt's own iteration log of each start, in `<log>-<start>.txt`. Print options only: the
    leg compares the report with that of a run without them."""
    from openflowsheet.studies.nlp import greybox

    typed, starts = greybox._typed_options, itertools.count()

    def logged(*arguments: Any, **options: Any) -> dict[str, int | float | str]:
        file = f"{log}-{next(starts)}.txt"
        printing: dict[str, int | float | str] = {"output_file": file, "file_print_level": 5}
        return typed(*arguments, **options) | printing

    greybox._typed_options = logged


def solve(problem: str, out: Path, log: Path | None = None) -> int:
    """One registered problem of `tests/m03_support.py` through `closure.optimize`: its report, and
    the libraries loaded after it; with `log`, Ipopt's log of each start too."""
    sys.path.insert(0, str(ROOT / "tests"))
    from m03_support import flowsheet, nlp_formulation

    from openflowsheet.studies.nlp import closure, loaded_stack

    if log is not None:
        _log_each_start(log)
    report = closure.optimize(nlp_formulation(problem), flowsheet({})).as_document()
    _write(out, {"report": report, "loaded_libraries": loaded_stack.loaded_paths()})
    print(problem, report["status"])
    return 0


def inventory(prefix: Path, out: Path) -> int:
    """`scripts/environment_inventory.py`: the record is made and written, whatever it fails on, and
    then compared with the committed one. Its own solves run with `-I`, which ignores `PYTHONPATH`,
    so the admission's lines go before them."""
    import environment_inventory

    solving = environment_inventory.M03
    solving.SOLVE_NLP_1 = ADMISSION.read_text(encoding="utf-8") + solving.SOLVE_NLP_1
    made = environment_inventory.main(["--env", str(prefix), "--out", str(out)])
    if not out.is_file():
        return int(made)
    record = json.loads(out.read_text(encoding="utf-8"))
    name = record["platform"]
    try:
        committed = environment_inventory.committed_record(
            environment_inventory.record_path(name), name
        )
    except environment_inventory.NothingToJudgeError as missing:
        print(missing)
        return 1
    problems = environment_inventory.differences(record, committed)
    print("\n".join(problems) or f"{name}: the committed record is reproduced")
    return 1 if made or problems else 0


def main(arguments: list[str]) -> int:
    command, *rest = arguments
    if command == "solve":
        return solve(rest[0], *(Path(path) for path in rest[1:]))
    return probe(Path(rest[0])) if command == "probe" else inventory(Path(rest[0]), Path(rest[1]))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
