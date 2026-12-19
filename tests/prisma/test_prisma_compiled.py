"""PRISMA-FIX2: the adsorbed phase on the compiled route (`prisma_sheet`: the PrISMa face under a
`MaterialModel`, a `std.heater` in T mode into a sink).

- A13 through `std.heater` (review N5, reversing DECISION PRISMA-WO2-4): F5's feed at 310.15 K
  heated to 393.15 K; the duty within 1e-9 relative of 206966.9926986426 J and the outlet's gas
  and adsorbed amounts within 1e-9 relative (registration §6, §7 A13). `test_prisma_flash`'s
  two-TP A13 stays.
- Review M1 on the compiled route (DECISION PRISMA-FIX-2's left item): with NE's validity
  [273.15, 473.15] K, the outlet's XP point opens at 393.15 K and the solve's first iterate
  evaluates it at the specified 500 K, through `solve_set` (not a flash); the run ends in the
  point's typed refusal `out_of_domain` with the set's params (A18's), not `IsothermRefusedError`.

Run with `-s` for the measured numbers.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any, Final

import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
for part in ("tests", "tests/f6", "tests/prisma"):
    sys.path.insert(0, str(ROOT / part))

from prisma_sheet import GASES, PrismaSheet, prisma_face  # noqa: E402
from sheet_method import ids, pin, pins, solve_from, start  # noqa: E402
from test_isotherm_model import REFERENCE, TOL  # noqa: E402
from test_std_heater import DUTY, SheetHeater  # noqa: E402
from test_std_heater_modes import SPEC, outlet_spec  # noqa: E402

from openflowsheet.material.model import StatePointRefusedError  # noqa: E402
from openflowsheet.methods.isotherm import out_of_domain  # noqa: E402
from openflowsheet.phase import multiphase as mp  # noqa: E402
from openflowsheet.phase.contract import ContractResult  # noqa: E402
from openflowsheet.registry.tokens import Coded  # noqa: E402
from openflowsheet.std.sink import Sink  # noqa: E402

F5: Final = next(c for c in REFERENCE["flash_cases"] if c["id"] == "F5")
FEED: Final = (float(F5["feed"]["CO2"]), float(F5["feed"]["N2"]), float(F5["feed"]["S"]))
P: Final = float(F5["P"])
VALIDITY: Final = (273.15, 473.15)


def _h_in(validity: tuple[float, float] | None) -> float:
    """ĥ_I (J/kg) of F5's feed at T_in: the face's TP flash, H / ṁ (the method's shift is 0 on
    this lock; the duty against the registration would show one)."""
    face = prisma_face("NE", validity)
    found = mp.flash_face(face, FEED, "TP", P, float(F5["T_in"]), face.molar_masses)
    enthalpy = mp._extensive(face, found.slots, found.temperature, found.pressure, "h")
    return enthalpy / math.fsum(a * m for a, m in zip(FEED, face.molar_masses, strict=True))


def run_heater(
    t_out: float, t_start: float, validity: tuple[float, float] | None = None
) -> tuple[Any, ContractResult]:
    """`std.heater` in T mode (outlet `{derived: T, stream: O}` = `t_out`) on F5's feed at T_in,
    started with the outlet at the inlet's amounts and ĥ, the X input at `t_start`."""
    h_in = _h_in(validity)
    sheet = PrismaSheet(validity=validity)
    sheet.add(SheetHeater(0.0), "heater", {"inlet": ["I"], "outlet": ["O"]})
    sheet.add(Sink(), "sink", {"inlet": ["O"]})
    i = ids(sheet.connections["I"])
    sheet.specifications.extend(pins(sheet.connections["I"], FEED))
    sheet.specifications.append(pin(i["h"], "specific_enthalpy", h_in))
    sheet.specifications.append(pin(i["P"], "pressure", P))
    sheet.specifications.append(outlet_spec("T", t_out))
    problem = sheet.problem()
    o = ids(problem.topology.layouts["O"])
    values = {
        **dict(zip(i["n"], FEED, strict=True)), i["h"]: h_in, i["P"]: P,
        **dict(zip(o["n"], FEED, strict=True)), o["h"]: h_in, o["P"]: P,
        f"{SPEC}~x[T]": t_start,
    }  # fmt: skip
    return problem, solve_from(problem, start(problem, values))


def test_a13_through_std_heater() -> None:
    """A13: F5 through a compiled `std.heater` (T mode, 310.15 -> 393.15 K): the duty within 1e-9
    relative of 206966.9926986426 J; the outlet's gas and adsorbed CO2, N2 within 1e-9 relative;
    the outlet point at 393.15 K holding VAPOR and the adsorbed phase."""
    t_out = float(F5["T_out"])
    problem, result = run_heater(t_out, t_out)
    assert result.outcome == "CONVERGED", result.message
    duty = problem.at(DUTY, result.x)
    errors = {"duty": abs(duty - float(F5["duty"])) / float(F5["duty"])}
    xp = problem.model.evaluate(f"{SPEC}#xp", problem.point_inputs(f"{SPEC}#xp", result.x))
    signature = problem.model.signature(f"{SPEC}#xp")
    assert signature == ("VAPOR", "SOLID(model=ne)")
    assert xp.temperature == t_out
    gas, sorbed = (xp.phase_amounts[signature.index(p)] for p in signature)
    for k, g in enumerate(GASES):
        for got, ref in ((gas[k], F5["gas_out"][g]), (sorbed[k], F5["adsorbed_out"][g])):
            errors[g] = max(errors.get(g, 0.0), abs(got - ref) / abs(ref))
    print(f"\nA13 (std.heater): duty {duty!r}; relative errors {errors}")
    assert errors["duty"] <= TOL["flash_duty_rel"], duty
    assert max(errors[g] for g in GASES) <= TOL["flash_amount_rel"], errors


def test_m1_the_compiled_route_refuses_outside_the_validity_typed() -> None:
    """Review M1 on the compiled route: the opened XP point evaluated at 500 K (outside NE's
    validity) ends the solve in `StatePointRefusedError(out_of_domain)` with A18's params; it
    raised `IsothermRefusedError` before (from `solve_set`, untyped)."""
    with pytest.raises(StatePointRefusedError) as refused:
        run_heater(500.0, float(F5["T_out"]), VALIDITY)
    expected = out_of_domain(500.0, *VALIDITY)
    assert refused.value.coded == Coded(expected.code, expected.params)
    assert expected.params["what"] == "temperature" and expected.params["value"] == "500.0"


def test_m1_inside_the_validity_the_heater_runs() -> None:
    """The control: with NE's validity, A13's heater (393.15 K, inside it) converges to the same
    duty as without (the validity changes no number inside the range)."""
    t_out = float(F5["T_out"])
    with_validity = run_heater(t_out, t_out, VALIDITY)
    without = run_heater(t_out, t_out)
    assert with_validity[1].outcome == without[1].outcome == "CONVERGED"
    duties = [problem.at(DUTY, result.x) for problem, result in (with_validity, without)]
    assert duties[0] == duties[1]
