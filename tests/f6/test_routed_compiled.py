"""X08.A16 through compiled units (F6-W4b2b C1, C4): `probe_routed_units.ProbeDrum` routed T3
`{vapor: vapor, light_to_heavy: [light, heavy]}` on `cubic.pr-v1` W/HO (PR-INV), its routed
outlet rows the framework's (`V2Problem`). Registration `docs/derivations/X08-decanter-
registration.md` (PR-INV 113-116, A16 223-227); values `benchmarks/x08/reference.json`."""

from __future__ import annotations

from typing import Final

from probe_routed_units import POINT, UNIT, Drum
from routed_support import MASSES, REFERENCE, P, Z, pr_inv

from openflowsheet.units_v2.routing import Routing

INV: Final = REFERENCE["values"]["PR_INVERSION"]
T3: Final = Routing("drum", "vapor", ("light", "heavy"))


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
