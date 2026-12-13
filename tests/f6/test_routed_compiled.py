"""X08.A16 through compiled units (F6-W4b2b C1, C4): `probe_routed_units.ProbeDrum` routed T3
`{vapor: vapor, light_to_heavy: [light, heavy]}` on `cubic.pr-v1` W/HO (PR-INV), its routed
outlet rows the framework's (`V2Problem`). X08.A18 (F6-W4b2c C2): MG-LL routed
`{light_to_heavy: [light, heavy]}` (no vapour port) through the same drum, against the hand-built
probe's densities (`test_routing_probes.py`), and its slot-ordinal mutation. Registration
`docs/derivations/X08-decanter-registration.md` (PR-INV 113-116, MG-LL 79, A16 223-227, A18
230-231); values `benchmarks/x08/reference.json`."""

from __future__ import annotations

from typing import Final

import numpy as np
import pytest
from probe_routed_units import POINT, POLICY, UNIT, Drum
from probe_routing import face_phases
from routed_support import MASSES, MG_MASSES, MG_P, MG_Z, REFERENCE, P, Z, mg_ll, pr_inv
from x08_methods import MG_M, mg  # type: ignore[import-not-found]

from openflowsheet.numerics.newton import Trace
from openflowsheet.phase.contract import solve
from openflowsheet.phase.multiphase import flash_face
from openflowsheet.units_v2 import routing
from openflowsheet.units_v2.routing import Routing

INV: Final = REFERENCE["values"]["PR_INVERSION"]
T3: Final = Routing("drum", "vapor", ("light", "heavy"))
D: Final = Routing("drum", None, ("light", "heavy"))


def _solved(t: float, t0: float) -> tuple[Drum, object]:
    drum = Drum(pr_inv(), T3, MASSES, Z, P, t)
    return drum, drum.solve(t0)


def _check_ports(drum: Drum, result: object) -> None:
    """Each routed port's amounts equal its slots' `PhaseOutlet.n` sums within the row
    tolerance, and the densities are within 1e-8 relative of the registration."""
    problem = drum.problem
    x = result.x  # type: ignore[attr-defined]
    found = problem.model.discover(POINT, problem.point_inputs(POINT, x))
    amounts = {p.phase.render(): p.n for p in found.phases}
    assignment = problem._assignments[UNIT]  # noqa: SLF001
    for port, phases in assignment.ports:
        for k in range(2):
            row = f"{UNIT}.route_{port}_{k}"
            expected = sum((amounts[ph][k] for ph in phases), 0.0)
            assert (
                abs(problem.at(drum.outlets[port][f"n{k}"], x) - expected)
                <= (problem.row_tolerance[row])
            )


def _rho(drum: Drum, result: object) -> dict[str, float]:
    problem = drum.problem
    found = problem.model.discover(POINT, problem.point_inputs(POINT, result.x))  # type: ignore[attr-defined]
    return {p.phase.render(): 1.0 / p.v for p in found.phases}


def test_c1_at_300_k_oil_light_water_heavy_no_flag() -> None:
    drum, result = _solved(300.0, 300.0)
    assert result.outcome == "CONVERGED", result.render()  # type: ignore[attr-defined]
    assert len(result.attempts) == 1  # type: ignore[attr-defined]
    assignment = drum.problem._assignments[UNIT]  # noqa: SLF001
    assert dict(assignment.ports) == {"vapor": (), "light": ("FLUID",), "heavy": ("FLUID.2",)}
    assert result.near_threshold == {UNIT: ()}  # type: ignore[attr-defined]
    rho = _rho(drum, result)
    assert abs(rho["FLUID"] / float(INV["T_a"]["rho_oil"]) - 1.0) <= 1e-8
    assert abs(rho["FLUID.2"] / float(INV["T_a"]["rho_aq"]) - 1.0) <= 1e-8
    _check_ports(drum, result)


def test_c1_at_360_k_warm_started_the_inversion_restarts_by_adjacency() -> None:
    drum, result = _solved(360.0, 300.0)
    print(result.render())  # type: ignore[attr-defined]  # the attempt count (pytest -s)
    assert result.outcome == "CONVERGED", result.render()  # type: ignore[attr-defined]
    attempts = result.attempts  # type: ignore[attr-defined]
    assert attempts[0].cause == f"routing_order_changed({UNIT})"
    assert attempts[0].decision == "restart"
    assert attempts[1].opening_source == "closure_projection"
    assert len(attempts) == 2
    assignment = drum.problem._assignments[UNIT]  # noqa: SLF001
    assert dict(assignment.ports) == {"vapor": (), "light": ("FLUID.2",), "heavy": ("FLUID",)}
    assert result.near_threshold == {UNIT: ()}  # type: ignore[attr-defined]
    rho = _rho(drum, result)
    assert abs(rho["FLUID"] / float(INV["T_b"]["rho_oil"]) - 1.0) <= 1e-8
    assert abs(rho["FLUID.2"] / float(INV["T_b"]["rho_aq"]) - 1.0) <= 1e-8
    _check_ports(drum, result)


def test_c4_the_assignment_moves_neither_digest_nor_model_version() -> None:
    first, a = _solved(300.0, 300.0)
    second, b = _solved(360.0, 300.0)
    one = first.problem._assignments[UNIT]  # noqa: SLF001
    two = second.problem._assignments[UNIT]  # noqa: SLF001
    assert one.render() != two.render()
    assert first.compiled.model_version == second.compiled.model_version
    digests = [c.declarations[0].declaration_sha256 for c in (first.compiled, second.compiled)]
    assert digests[0] == digests[1]
    assert first.compiled.declarations[0].routing == (("drum", ("vapor", "light", "heavy")),)


# -- X08.A18 (C2): MG-LL through compiled units --


def _mg_solved() -> tuple[Drum, object]:
    drum = Drum(mg_ll(), D, MG_MASSES, MG_Z, MG_P, 300.0)
    return drum, drum.solve(300.0)


def _c2(drum: Drum, result: object) -> None:
    """X08.A18: LIQUID.2 (744.76 kg/m3) to `light`, LIQUID (1094.35) to `heavy`, the densities
    within 1e-8 relative of the hand-built probe's flash, the routed ports the slots' sums."""
    hand = {p.id: p.rho for p in face_phases(flash_face(mg(), MG_Z, "TP", MG_P, 300.0, MG_M), MG_M)}
    assert round(hand["LIQUID.2"], 2) == 744.76
    assert round(hand["LIQUID"], 2) == 1094.35
    assert result.outcome == "CONVERGED", result.render()  # type: ignore[attr-defined]
    assignment = drum.problem._assignments[UNIT]  # noqa: SLF001
    assert dict(assignment.ports) == {"light": ("LIQUID.2",), "heavy": ("LIQUID",)}
    assert result.near_threshold == {UNIT: ()}  # type: ignore[attr-defined]
    rho = _rho(drum, result)
    assert set(rho) == {"LIQUID", "LIQUID.2"}
    for phase in rho:
        assert abs(rho[phase] / hand[phase] - 1.0) <= 1e-8
    _check_ports(drum, result)


def test_c2_x08_a18_mg_ll_lighter_liquid_to_light() -> None:
    drum, result = _mg_solved()
    _c2(drum, result)


def test_c2_from_outlets_off_the_routing_newton_closes_the_routed_rows() -> None:
    """The warm start satisfies the routed rows exactly (0 iterations); from outlet amounts
    halved and shifted, Newton has to close them."""
    drum = Drum(mg_ll(), D, MG_MASSES, MG_Z, MG_P, 300.0)
    start = drum.start(300.0)
    for out in drum.outlets.values():
        for k in range(len(MG_Z)):
            start[out[f"n{k}"]] = 0.5 * start[out[f"n{k}"]] + 0.05
    x0 = np.array([start.get(v, 0.0) for v in drum.problem.variable_ids], dtype=np.float64)
    result = solve(drum.problem, x0, POLICY, trace=Trace())
    _c2(drum, result)


def test_c2_mutation_routing_by_slot_ordinal_sends_liquid_to_light(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def by_ordinal(phases):  # type: ignore[no-untyped-def]
        vapour = tuple(p.id for p in phases if p.family == "VAPOR")
        return vapour, tuple(p.id for p in phases if p.id not in vapour), ()

    monkeypatch.setattr(routing, "_groups", by_ordinal)
    drum, result = _mg_solved()
    assert dict(drum.problem._assignments[UNIT].ports)["light"] == ("LIQUID",)  # noqa: SLF001
    with pytest.raises(AssertionError):
        _c2(drum, result)
