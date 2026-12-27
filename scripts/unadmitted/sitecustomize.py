"""Lets Ipopt solve on a platform `closure.AUDITED_PLATFORMS` does not hold yet, for the CI job
`environments` only (X07b design sections 3.1 and 7).

A platform is admitted after gates G5 and G6 have passed there, and both need solves, so the job
has to solve before the admission. `site` imports a module of this name from `PYTHONPATH` in every
interpreter, a job's worker process too; `scripts/environments_leg.py` puts this folder there, and
nothing else does. The folder is in no wheel and there is no variable, option or setting for it.

Only the platform is added: the extra, the licences' acceptance and the environment record are
still asked for. Every report made this way says so in `solver.detail`, which then reads
`audited by docs/m03-ipopt-audit.md (G-A10; NOT ADMITTED: <platform>, ...)`. On an admitted platform
nothing changes.
"""

from __future__ import annotations

import sys
from collections.abc import Sequence
from importlib.abc import MetaPathFinder
from importlib.machinery import ModuleSpec, PathFinder
from types import ModuleType
from typing import Any, Final

CLOSURE: Final = "openflowsheet.studies.nlp.closure"
TRACE: Final = "NOT ADMITTED: {}, solved by the CI job `environments` for its audit"


def _admit_running_platform(closure: Any) -> None:
    running = closure.running_platform()
    if running not in closure.AUDITED_PLATFORMS:
        closure.AUDITED_PLATFORMS = (*closure.AUDITED_PLATFORMS, running)
        closure.AUDIT_GATE = f"{closure.AUDIT_GATE}; {TRACE.format(running)}"


class _AfterClosure(MetaPathFinder):
    """Finds `closure` as Python does, and changes it once it has been executed. It is not imported
    here: the inventory records what each order of imports loads."""

    def find_spec(
        self, fullname: str, path: Sequence[str] | None, target: ModuleType | None = None
    ) -> ModuleSpec | None:
        spec = PathFinder.find_spec(fullname, path) if fullname == CLOSURE else None
        if spec is None or spec.loader is None:
            return None
        execute = spec.loader.exec_module

        def exec_module(module: ModuleType) -> None:
            execute(module)
            _admit_running_platform(module)

        spec.loader.exec_module = exec_module  # type: ignore[method-assign]
        return spec


sys.meta_path.insert(0, _AfterClosure())
