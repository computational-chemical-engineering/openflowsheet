"""F5-W2d2: the adsorbed phase `SOLID(model=<id>)` (Q8.R7, Q4.R1); Q8.A7 (the rest of X08.A14).

On the synthetic Langmuir face (`x08_methods.LangmuirMethod`, DECISION F5-W2d2-3):
q = q_max K p/(1 + K p), q_max = 5 mol/kg, K = 1e-5 1/Pa, pure CO2 gas, 2 kg sorbent (16 mol at
0.125 kg/mol), 10 mol CO2, T 298.15 K (the isotherm has no T dependence).

- C1: P = 1e5 Pa gives q = 2.5 mol/kg, 5 mol adsorbed; P = 1e4 Pa gives q = 0.454 545 454 545 454 5
  mol/kg, 0.909 090 909 090 909 mol adsorbed; within 1e-12 relative.
- C2: a dormant sorbent (+0.0): the adsorbed phase inactive, no stability decision for it (no
  trial, no tm, no record), the gas holding the 10 mol bitwise.
- C3: the sorbent in a `solid` substream is `solid_role_conflict(sorbent)` (Q8.R2), with
  `ValidationContext.confined` derived from the method's description by
  `labels.confined_components` (not the hand-written `context.yaml` list).
- C4: Q8.A7's kinetic heater (Q8.R7's kinetic role) is a strict xfail on finding F5-W2d2-F2: no
  v2 unit carries a `solid` substream through a solve (premise F5-W2d2-1 (b)).
- C5: `implicit_rows` with the adsorbed slot at TP against Richardson central differences of
  `flash_face` in z, T and P (`test_implicit_rows_w2c2.py`), within 1e-6 relative.
- Refusals (owner the design lane): PS, TV, PBETA, TBETA with an active adsorbed slot (no
  flash-level entropy or volume case is registered; PH is admitted by PrISMa registration 1.3 and
  asserted in `tests/prisma/test_prisma_flash.py`, PRISMA.A15), the rows at those specs, and a
  `SOLID(model=<id>)` with no confined component (a solid solution) in the flash and in
  `candidates_of`.
"""

from __future__ import annotations

import struct
import sys
from dataclasses import replace
from pathlib import Path
from typing import Final

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import x08_methods as xm  # noqa: E402
from test_f2_revision_v2 import _patched, _refusal, context  # noqa: E402
from test_implicit_rows_w2c2 import DERIVATIVE_TOL, _differences, _worst  # noqa: E402

from openflowsheet.material.phase_id import PhaseId, render_phase_set  # noqa: E402
from openflowsheet.phase.labels import (  # noqa: E402
    adsorbed,
    candidates_of,
    confined_components,
    label,
    pure_solid,
)
from openflowsheet.phase.multiphase import FaceFlash, Slot, flash_face, implicit_rows  # noqa: E402
from openflowsheet.phase.types import FlashRefusedError  # noqa: E402
from openflowsheet.registry.tokens import Coded  # noqa: E402
from openflowsheet.revision_v2 import parse, validate  # noqa: E402

#: Q8.A7's equilibrium tolerance (relative).
REL: Final = 1e-12
#: Q8.A7's feed: 10 mol CO2 and 2 kg of sorbent.
CO2: Final = 10.0
SORBENT_KG: Final = 2.0
N_SORBENT: Final = SORBENT_KG / xm.LG_M[1]
#: The flash's T (DECISION F5-W2d2-3: not registered, the isotherm has no T dependence).
T_ADS: Final = 298.15


def _flash(
    pressure: float, co2: float = CO2, sorbent: float = N_SORBENT, t: float = T_ADS
) -> FaceFlash:
    return flash_face(xm.langmuir(), (co2, sorbent), "TP", pressure, t, xm.LG_M)


def _slot(found: FaceFlash, model: str) -> Slot:
    (slot,) = [s for s in found.slots if s.model == model]
    return slot


def _relative(value: float, reference: float) -> float:
    return abs(value - reference) / abs(reference)


def test_adsorbed_head() -> None:
    """Q4.R1/F2: the adsorbed phase renders `SOLID(model=<id>)`; its sorbent is confined to it
    (`confined_components`), and it sorts after the fluid chain."""
    method = xm.langmuir()
    assert confined_components(method.describe_method()) == ("sorbent",)  # type: ignore[arg-type]
    assert render_phase_set(candidates_of(method)) == f"VAPOR+{xm.LG_SOLID}"  # type: ignore[arg-type]
    assert label(xm.LG_SOLID) == PhaseId("SOLID", "model=langmuir-co2", 1)
    assert adsorbed(xm.LG_SOLID) == "langmuir-co2"
    assert adsorbed("SOLID(CO2)") is None
    assert pure_solid(xm.LG_SOLID) is None


@pytest.mark.parametrize(
    ("pressure", "q"),
    [(1e5, 2.5), (1e4, 0.4545454545454545)],
)
def test_q8_a7_langmuir(pressure: float, q: float) -> None:
    """C1: VAPOR beside the adsorbed slot; q and the adsorbed amount within 1e-12 relative of the
    closed form, the sorbent in the adsorbed slot only (+0.0 in the gas)."""
    found = _flash(pressure)
    assert render_phase_set(found.signature) == f"VAPOR+{xm.LG_SOLID}"
    gas, sorbed = _slot(found, "VAPOR"), _slot(found, xm.LG_SOLID)
    assert struct.pack("<d", gas.n[1]) == struct.pack("<d", 0.0)
    amount = q * SORBENT_KG
    measured = sorbed.n[0] / SORBENT_KG
    error_q, error_n = _relative(measured, q), _relative(sorbed.n[0], amount)
    assert error_q <= REL
    assert error_n <= REL
    assert _relative(sorbed.n[1], N_SORBENT) <= REL
    assert _relative(gas.n[0] + sorbed.n[0], CO2) <= REL
    print(
        f"\nQ8.A7 P = {pressure:g} Pa: q {measured!r} (rel {error_q:.1e}), adsorbed "
        f"{sorbed.n[0]!r} mol (rel {error_n:.1e})"
    )


def test_q8_a7_dormant_sorbent() -> None:
    """C2 (Q8.R7, Q1.R4): sorbent +0.0, the adsorbed phase is inactive, the test records nothing
    for its model, and the gas holds the feed bitwise."""
    found = _flash(1e5, sorbent=0.0)
    assert render_phase_set(found.signature) == "VAPOR"
    (gas,) = found.slots
    assert struct.pack("<2d", *gas.n) == struct.pack("<2d", CO2, 0.0)
    report = found.stability
    assert report.witness is None
    assert report.solids == ()
    assert [o.model for o in report.trials] == ["VAPOR"]
    assert all(o.model == "VAPOR" for o in report.minima)
    assert not [r for r in (*found.records, *report.records) if "SOLID" in r]


def test_q8_a7_role_conflict_from_the_method() -> None:
    """C3 (Q8.R2, Q8.R7): `confined` from the Langmuir method's description refuses the sorbent
    in a `solid` substream; with no confined component the same document is admitted."""
    description = xm.langmuir().describe_method()
    derived = replace(context(), confined=frozenset(confined_components(description)))  # type: ignore[arg-type]
    document = parse(_patched(_refusal("solid_role_conflict_confined")))
    errors, _ = validate(document, derived)
    assert list(errors) == [Coded("solid_role_conflict", {"component": "sorbent"})]
    admitted, _ = validate(document, replace(context(), confined=frozenset()))
    assert list(admitted) == []


@pytest.mark.xfail(
    strict=True,
    raises=ImportError,
    reason="finding F5-W2d2-F2: no v2 unit carries a `solid` substream through a solve (no v2 "
    "heater in `std`; `units_v2.compile` refuses a point on a port of several substreams, "
    "`state_point_substreams`, F6-WO5)",
)
def test_q8_a7_kinetic_heater_keeps_solid_amounts() -> None:
    """C4 (Q8.A7's last clause): sorbent and adsorbed CO2 as `solid`-substream components through
    a v2 heater without rate rows keep their amounts bitwise. Fails at the import until a v2
    heater exists; then this body is to be written (the `pytest.fail` turns the strict xfail
    into a failure, as it should)."""
    from openflowsheet.std.machines import Heater  # type: ignore[attr-defined]  # noqa: F401

    pytest.fail("a v2 heater exists: write Q8.A7's kinetic check here (finding F5-W2d2-F2)")


def test_q8_a7_rows_against_central_differences() -> None:
    """C5: the rows with the adsorbed slot (the sorbent one slot's unknown, no equality row) match
    the flash's differences in z, T and P at 1e4 Pa; the gas's sorbent row is +0.0."""
    theta = np.array([CO2, N_SORBENT, T_ADS, 1e4])

    def solve(th: np.ndarray) -> FaceFlash:
        return _flash(float(th[3]), float(th[0]), float(th[1]), float(th[2]))

    found = solve(theta)
    rows = implicit_rows(xm.langmuir(), found.slots, theta[:2].copy(), 1e4, T_ADS, "TP")
    assert found.slots[0].model == "VAPOR"
    assert all(struct.pack("<d", v) == struct.pack("<d", 0.0) for v in rows.amounts[0, 1])
    differences = _differences(solve, theta, (0, 1, 2, 3), 1e-6)
    worst, vanishing = _worst(found, rows, differences)
    print(f"\nQ8.A7 rows (1e4 Pa): max relative error {worst:.2e}, step 1e-6 relative, "
          f"{vanishing} vanishing")  # fmt: skip
    assert worst <= DERIVATIVE_TOL


def _refused(construct: str) -> Coded:
    return Coded("construct_unavailable", {"construct": construct, "foundation": "design-lane"})


@pytest.mark.parametrize("form", ["PS", "TV", "PBETA", "TBETA"])
def test_other_specs_with_an_adsorbed_slot_refused(form: str) -> None:
    """PRISMA.A15: no flash-level adsorbed-phase entropy or volume is ruled: every spec but TP
    and PH with an active adsorbed slot is refused, bytes unchanged, and so are its rows."""
    fixed_t = form in ("TV", "TBETA")
    with pytest.raises(FlashRefusedError) as refused:
        flash_face(
            xm.langmuir(), (CO2, N_SORBENT), form, None if fixed_t else 1e5, 0.5, xm.LG_M,  # type: ignore[arg-type]
            temperature=T_ADS if fixed_t else None, phase="VAPOR",
        )  # fmt: skip
    assert refused.value.coded == _refused(f"flash_face:{form}:adsorbed")
    found = _flash(1e5)
    with pytest.raises(FlashRefusedError) as rows:
        implicit_rows(xm.langmuir(), found.slots, np.array([CO2, N_SORBENT]), 1e5, T_ADS, form)  # type: ignore[arg-type]
    assert rows.value.coded == _refused(f"implicit_rows:{form}:adsorbed")


def test_solid_solution_refused() -> None:
    """A `SOLID(model=<id>)` whose components another model also holds confines nothing: a solid
    solution, refused in the flash and in `candidates_of`."""
    method = xm.langmuir()
    method.supports = {"VAPOR": xm.LG_COMPONENTS, xm.LG_SOLID: xm.LG_COMPONENTS}
    with pytest.raises(FlashRefusedError) as refused:
        flash_face(method, (CO2, N_SORBENT), "TP", 1e5, T_ADS, xm.LG_M)
    assert refused.value.coded == _refused(f"phase_model:{xm.LG_SOLID}")
    with pytest.raises(FlashRefusedError) as heads:
        candidates_of(method)  # type: ignore[arg-type]
    assert heads.value.coded == _refused(f"phase_model:{xm.LG_SOLID}")
