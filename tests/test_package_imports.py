"""P00 baseline: the package and its nine declared layers import cleanly.

Guards the src layout, the provisional import name, and the blueprint §3 layer set. It asserts
structure only; none of these modules has behavior yet.
"""

from __future__ import annotations

import ast
import importlib
import tomllib
from pathlib import Path

import pytest

LAYERS = [
    "ir",
    "units",
    "models",
    "thermo",
    "compile",
    "graph",
    "numerics",
    "orchestrator",
    # K04's verifier. A top-level layer because blueprint §8.1's "the verifier shares nothing
    # with the solver" is easier to keep true when it is not a subpackage of the solver.
    "verify",
    # K05's runs, manifests and replay. Above both, because a run is a solve *and* its
    # verification and must not be a subpackage of either.
    "run",
    # M02's external-model adapters and experiment records (blueprint §15): below `application`,
    # which runs them, and above `models`, whose boundary they evaluate.
    "adapters",
    # F7's runs in time (ADR 0066): below `application`, which starts them, above `verify`, whose
    # rank estimate they read.
    "dynamic",
    # X13's reaction equilibrium (ADR 0082): the kernel that the phase service calls.
    "reaction",
    "application",
    # E01's assessment functionals (ADR 0052): post-solve functionals of a verified state,
    # compiled beside (never into) a `CompiledProblem`; below `studies`, which reads them.
    "assessment",
    # M03's studies (blueprint §15's `src/studies/`): sensitivities, sweeps and estimation over a
    # compiled problem's pinned inputs. Above the verifier, because a sensitivity is issued only at
    # a certified root.
    "studies",
    # MSG's message catalogue and renderer (ADR 0058), imported by `application`; the solver path
    # imports only `messages.diagnostic`, and the G3 hooks only `messages.audit`.
    "messages",
    # F1's extension registry (ADR 0060): descriptors, capability tokens, admission and the
    # registry snapshot. It imports `messages.catalogue` at import, to install the catalogue's
    # before-freeze hook (ADR 0076 I-14), and no application module.
    "registry",
    # F3's component data core (ADR 0061): v2 records, their identity and validation. Above the
    # registry, whose record types and correlation forms it validates by.
    "records",
    # F2's material model (ADR 0062): the provider-level state types and phase ids. Below `thermo`,
    # which re-exports them (D2), so it imports nothing of `thermo`.
    "material",
    # F2's v2 revisions (ADR 0062 D11, F2-WO4): parse, validate, canonical. Directly above
    # `material`, whose definitions and layout it reads; below `application`, which dispatches
    # to it.
    "revision_v2",
    # F4's property methods (ADR 0063): the vocabulary, the delegating compositions and the legacy
    # adapters over `thermo`'s providers; read by `material`, `phase` and the verifier.
    "methods",
    # F5's phase service (ADR 0064 D1): stability, flash, order and labels over `material` and
    # `methods`.
    "phase",
    # F6's unit-model framework v2 (ADR 0065 D1, D2): the protocol, manifest, admission and binding.
    "units_v2",
    # F6's expression documents (ADR 0065 D12): grammar, canonical form, dimensions, the row
    # compiler and the verifier's evaluator, which imports no compiler (E-F6-12).
    "expressions",
    # F6's `std.*` seed (ADR 0065 D16): imports only `units_v2`, `material`, `expressions` and the
    # standard library (E-F6-1).
    "std",
    # F7's run-kind and solver-route lookups (ADR 0066 D10): above `application`, whose errors and
    # capability lookup it uses; `application` imports it at its two validation call sites.
    "runs",
    # X07b design section 4: the builder and the locks of the optional environments; imports only
    # `_platform`, `_files` and the standard library.
    "environments",
]


def package_dir() -> Path:
    module = importlib.import_module("openflowsheet")
    assert module.__file__ is not None
    return Path(module.__file__).parent


def test_root_package_exposes_version() -> None:
    """The version is declared twice, `pyproject.toml` and `__version__`, and the two agree (T08
    W4.1; `scripts/t08_dist.py` also checks the built metadata against both)."""
    module = importlib.import_module("openflowsheet")
    project = tomllib.loads((Path(__file__).resolve().parent.parent / "pyproject.toml").read_text())
    assert module.__version__ == project["project"]["version"]


def test_package_ships_py_typed() -> None:
    assert (package_dir() / "py.typed").is_file()


@pytest.mark.parametrize("layer", LAYERS)
def test_layer_imports_and_is_documented(layer: str) -> None:
    module = importlib.import_module(f"openflowsheet.{layer}")
    assert module.__doc__ is not None, f"{layer} has no docstring"
    assert "introduced by package" in module.__doc__, (
        f"{layer} docstring must name the work package that introduces it"
    )


def test_no_unexpected_layers() -> None:
    """`adapters`, clients and the web shell are not created before their packages."""
    present = sorted(
        entry.name
        for entry in package_dir().iterdir()
        if entry.is_dir() and (entry / "__init__.py").is_file()
    )
    assert present == sorted(LAYERS)


def _imported_modules(source: str, package: str) -> set[str]:
    """Every module `source` (a module of `package`) imports, anywhere — module level, function
    bodies (lazy imports) and `TYPE_CHECKING` blocks alike — with relative imports resolved."""
    found: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                parts = package.split(".")
                stem = ".".join(parts[: len(parts) - node.level + 1])
                base = f"{stem}.{node.module}" if node.module else stem
            else:
                base = node.module or ""
            found.add(base)
            found.update(f"{base}.{alias.name}" for alias in node.names)
    return found


def _upward(names: set[str]) -> list[str]:
    application = "openflowsheet.application"
    return sorted(n for n in names if n == application or n.startswith(f"{application}."))


def test_adapters_never_import_application() -> None:
    """R-237 (M02 design note §14 B4): `adapters` sits below `application`; no module of it
    imports `openflowsheet.application`, lazily or not."""
    root = package_dir()
    offending = {}
    for path in sorted((root / "adapters").rglob("*.py")):
        package = ".".join(("openflowsheet", *path.relative_to(root).parts[:-1]))
        found = _upward(_imported_modules(path.read_text(encoding="utf-8"), package))
        if found:
            offending[str(path.relative_to(root))] = found
    assert offending == {}


def test_the_import_scan_sees_lazy_relative_and_type_checking_imports() -> None:
    source = (
        "from typing import TYPE_CHECKING\n"
        "if TYPE_CHECKING:\n    from openflowsheet.application.store import ProjectStore\n"
        "def f():\n    from ...application import store\n    import openflowsheet.application.cli\n"
        "from .. import variants\n"
    )
    found = _imported_modules(source, "openflowsheet.adapters.experiments")
    assert _upward(found) == [
        "openflowsheet.application",
        "openflowsheet.application.cli",
        "openflowsheet.application.store",
        "openflowsheet.application.store.ProjectStore",
    ]
    assert "openflowsheet.adapters.variants" in found
