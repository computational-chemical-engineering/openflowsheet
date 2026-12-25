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
from x13_support import REFERENCE

from openflowsheet.reaction import conserved, response
from openflowsheet.reaction.state import GibbsPoint
from openflowsheet.verify import plug_flow_check, rate_check, reaction_check, v2_certificate
from openflowsheet.verify.reaction_check import ConservedLaw, conserved_law, formable
from openflowsheet.verify.v2_certificate import certify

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


def test_the_rate_check_imports_nothing_of_the_solver() -> None:
    """V6's rate law is the verifier's own, and no verifier module reads the solver's."""
    assert rate_check.__file__ is not None
    path = Path(rate_check.__file__)
    used = {m for m in _imports(path) if m.startswith("openflowsheet")}
    assert {m.split(".")[1] for m in used} == {"verify"}
    own = {"openflowsheet.verify", "openflowsheet.verify.reaction_check"}
    assert {m for m in used if m.rpartition(".")[0] not in own} <= own
    for other in sorted(path.parent.glob("*.py")):
        assert not [m for m in _imports(other) if m.endswith("rate_law") or "units_v2.rates" in m]


def test_the_plug_flow_check_imports_nothing_of_the_solver() -> None:
    """V7's coefficients, rates and march are the verifier's own (X13-spec 3.3, section 4); it takes
    a phase's properties as `verify/phase_check.py` does."""
    assert plug_flow_check.__file__ is not None
    path = Path(plug_flow_check.__file__)
    used = {m for m in _imports(path) if m.startswith("openflowsheet")}
    read = "openflowsheet.material.point_eval"
    properties = {read, f"{read}.evaluate_state", f"{read}.extensive"}
    assert {m.split(".")[1] for m in used - properties} == {"compiled", "verify"}
    solver = ("openflowsheet.std", "openflowsheet.units_v2.nodes", "openflowsheet.material.reacted")
    for other in sorted(path.parent.glob("*.py")):
        assert not {m for m in _imports(other) if m.startswith(solver)}, other.name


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


def test_a_formable_species_the_solver_leaves_out_is_caught(monkeypatch: Any) -> None:
    """S1 of the review: EQ3 without CO in the solver's S+ is an equilibrium of the other four, so
    V3 alone fails."""
    case = REFERENCE["equilibrium"]["EQ3"]
    exact, species = conserved.reachable, case["species"]

    def without_co(rows: Any, support: frozenset[int], width: int) -> tuple[int, ...]:
        return tuple(i for i in exact(rows, support, width) if i != species.index("CO"))

    monkeypatch.setattr(conserved, "reachable", without_co)
    feed = dict(zip(species, case["feed"], strict=True))
    given = document(
        "std.gibbs_reactor", species, [(feed, case["T"])], case["P"], temperature=case["T"]
    )
    assert _failed(given) == {f"reaction_support.{UNIT}"}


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


# -- a claim that is not the solver's --------------------------------------------------------------


@pytest.fixture(scope="module")
def shifted() -> Any:
    feed = {"CO": 1.0, "H2O": 3.0, "CO2": 1e-3}
    return run(
        document(
            "std.gibbs_reactor", [*SHIFT_SET, "Ar"], [(feed, 700.0)], 25e5, temperature=700.0
        )
    )  # fmt: skip


def _judged_at(found: Any, change: dict[str, float]) -> set[str]:
    """The failing checks when the one claimed slot holds `change` more of each component."""
    species = [*SHIFT_SET, "Ar"]

    def tampered(claims: Any) -> Any:
        claim = claims[f"{UNIT}#rx"]
        (slot,) = claim.slots
        n = tuple(a + change.get(c, 0.0) for c, a in zip(species, slot.n, strict=True))
        moved = dataclasses.replace(claim, slots=(dataclasses.replace(slot, n=n),))
        return {**claims, f"{UNIT}#rx": moved}

    certified = certify(found.evidence, claim_override=tampered)
    return {c.id for c in certified.certificate.checks if c.result in ("fail", "unsupported")}


def test_the_solvers_own_claim_passes(shifted: Any) -> None:
    assert _judged_at(shifted, {}) == set()


@pytest.mark.parametrize(
    ("change", "caught", "kept"),
    [
        # along the reaction: every element is conserved, the state is not at equilibrium
        ({c: 1e-6 * a for c, a in SHIFT.items()}, f"reaction_equilibrium.{UNIT}.1",
         f"conserved_balance.{UNIT}.C"),
        # 1e-9 mol/s of carbon too much: below the flow tolerance, above V1's
        ({"CO2": 1e-9}, f"conserved_balance.{UNIT}.C", f"conserved_balance.{UNIT}.H"),
    ],
)  # fmt: skip
def test_a_wrong_claim_is_caught(
    shifted: Any, change: dict[str, float], caught: str, kept: str
) -> None:
    failed = _judged_at(shifted, change)
    assert caught in failed and kept not in failed


def test_a_component_nothing_can_form_is_unbound(shifted: Any) -> None:
    """Argon is in no inlet: D1.1's cause `support`, so nothing of the claim is judged."""
    failed = _judged_at(shifted, {"Ar": 1e-9})
    assert f"state_point.{UNIT}#rx" in failed


def test_a_foreign_component_fails_v3(shifted: Any, monkeypatch: Any) -> None:
    """V3's other half, behind that binding: argon in the phase it judges, 1e-9 mol/s."""
    exact = v2_certificate.equilibrium_checks

    def with_argon(unit: str, law: Any, feeds: Any, mixture: Any) -> Any:
        (phase,) = mixture.phases
        amounts = tuple(
            n + 1e-9 * (c == "Ar") for c, n in zip(law.components, phase.amounts, strict=True)
        )
        moved = dataclasses.replace(phase, amounts=amounts)
        return exact(unit, law, feeds, dataclasses.replace(mixture, phases=(moved,)))

    monkeypatch.setattr(v2_certificate, "equilibrium_checks", with_argon)
    failed = _judged_at(shifted, {})
    assert failed == {f"conserved_balance.{UNIT}.Ar", f"reaction_support.{UNIT}"}
