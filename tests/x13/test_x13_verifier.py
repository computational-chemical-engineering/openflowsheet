"""The verifier's own checks of a reactor at equilibrium (`verify/reaction_check.py`; X13-spec
sections 4 and 7, A25): what it may import, and the named check that catches each defect put into
the solver. The verifier is not changed by any test here."""

from __future__ import annotations

import ast
import dataclasses
import sys
from fractions import Fraction
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from unit_support import SHIFT, UNIT, document, failing, run

from openflowsheet.reaction import response
from openflowsheet.reaction.state import GibbsPoint
from openflowsheet.verify import reaction_check
from openflowsheet.verify.reaction_check import ConservedLaw, conserved_law, formable

SHIFT_SET = ["CO", "H2O", "CO2", "H2"]
#: What the solver computes reactions with: the kernel, its use by the flash and the binding.
SOLVER = ("openflowsheet.reaction", "openflowsheet.phase.reactive", "openflowsheet.units_v2")


def _imports(path: Path) -> set[str]:
    found: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text("utf-8"))):
        if isinstance(node, ast.Import):
            found |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            found |= {node.module} | {f"{node.module}.{alias.name}" for alias in node.names}
    return found


def test_imports_nothing_of_the_solver() -> None:
    assert reaction_check.__file__ is not None
    used = _imports(Path(reaction_check.__file__))
    assert {m for m in used if m.startswith("openflowsheet")} <= {
        "openflowsheet.verify",
        "openflowsheet.verify.CheckResult",
        "openflowsheet.verify.evaluated",
        "openflowsheet.verify.unsupported",
    }
    folder = Path(reaction_check.__file__).parent
    for path in sorted(folder.glob("*.py")):
        named = {m for m in _imports(path) if m.startswith(SOLVER[:2])}
        assert not named, path.name


def _heated(**changes: Any) -> dict[str, Any]:
    return document(
        "std.gibbs_reactor", SHIFT_SET, [({"CO": 1.0, "H2O": 3.0}, 700.0)], 25e5,
        temperature=700.0, **changes,
    )  # fmt: skip


def _failed(revision: dict[str, Any]) -> set[str]:
    found = run(revision)
    assert found.result.outcome == "CONVERGED"
    assert found.certificate.verification_status == "FAILED"
    return {name for name, _ in failing(found)}


def test_an_entropy_defect_is_caught(monkeypatch: pytest.MonkeyPatch) -> None:
    """s° of CO2 0.01 J/(mol K) too large in the solver's standard potentials: V2."""
    exact = response.standard_potentials

    def wrong(face: Any, temperature: float, h: Any, s: Any) -> tuple[float, ...]:
        moved = [a + 0.01 * (i == SHIFT_SET.index("CO2")) for i, a in enumerate(s)]
        return exact(face, temperature, h, moved)

    monkeypatch.setattr(response, "standard_potentials", wrong)
    assert f"reaction_equilibrium.{UNIT}.1" in _failed(_heated())


def test_a_fugacity_defect_is_caught(monkeypatch: pytest.MonkeyPatch) -> None:
    """ln φ of H2O 1 % too large in the solver's kernel: V2."""
    exact = GibbsPoint._on

    def wrong(self: GibbsPoint, values: Any, root: Any) -> Any:
        fluid = exact(self, values, root)
        factor = np.where(np.asarray(self.species) == SHIFT_SET.index("H2O"), 1.01, 1.0)
        return dataclasses.replace(fluid, ln_phi=fluid.ln_phi * factor)

    monkeypatch.setattr(GibbsPoint, "_on", wrong)
    assert f"reaction_equilibrium.{UNIT}.1" in _failed(_heated())


def _law(basis: Any, reactions: Any = ()) -> ConservedLaw:
    elements = {
        "CO": {"C": 1, "O": 1}, "H2O": {"H": 2, "O": 1}, "CO2": {"C": 1, "O": 2},
        "H2": {"H": 2}, "Ar": {"Ar": 1},
    }  # fmt: skip
    records = [(c, {"elements": e}) for c, e in elements.items()]
    return conserved_law(basis, records, reactions)


def test_conserved_rows_are_exact() -> None:
    """The element matrix, and for the shift reaction integer rows orthogonal to its ν."""
    law = _law("elements")
    assert law.names == ("Ar", "C", "H", "O")
    assert law.rows[3] == (1, 1, 2, 0, 0)
    shift = {c: Fraction(a) for c, a in SHIFT.items()}
    declared = _law("references", [shift])
    assert len(declared.rows) == 4
    nu = [shift.get(c, Fraction(0)) for c in declared.components]
    for row in declared.rows:
        assert sum(a * b for a, b in zip(row, nu, strict=True)) == 0
        assert all(a.denominator == 1 for a in row)


@pytest.mark.parametrize(
    ("fed", "formed"),
    [
        ({"CO", "H2O"}, {"CO", "H2O", "CO2", "H2"}),
        ({"CO"}, {"CO"}),
        ({"CO2", "H2"}, {"CO", "H2O", "CO2", "H2"}),
        ({"Ar", "CO2"}, {"Ar", "CO2"}),
    ],
)
def test_what_the_inlets_can_form(fed: set[str], formed: set[str]) -> None:
    law = _law("elements")
    index = law.components.index
    found = formable(law, frozenset(map(index, fed)))
    assert {law.components[i] for i in found} == formed


def test_the_solver_modules_are_loaded_apart() -> None:
    """The names patched above are the solver's own: the check module holds none of them."""
    held = {id(v) for v in vars(reaction_check).values()}
    for name in [m for m in sys.modules if m.startswith("openflowsheet.reaction")]:
        own = {
            id(v) for v in vars(sys.modules[name]).values()
            if getattr(v, "__module__", "").startswith("openflowsheet.reaction")
        }  # fmt: skip
        assert not held & own, name
