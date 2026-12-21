"""PRISMA-WO2 part 1: the flash with the production isotherm at TP and PH (registration
`docs/derivations/PrISMa-registration.md` §3.4, §6, §7 A9-A15, A20).

The face is registration 3.2's synthetic ideal gas beside `langmuir-iast-v1` (`prisma_face`), so
every expectation is the generator's (`benchmarks/prisma/reference.json` `flash_cases`) and
independent of any EOS. A13 runs as two TP flashes (no heater test face exists below the compiled
route; DECISION PRISMA-WO2-4). The PH bracket takes the T box `BOX` (DECISION PRISMA-WO2-3).
"""

from __future__ import annotations

import struct
import sys
import time
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "tests" / "f5"))
sys.path.insert(0, str(ROOT / "tests" / "prisma"))

from prisma_face import PrismaFace  # noqa: E402
from test_implicit_rows_w2c2 import DERIVATIVE_TOL, _differences, _worst  # noqa: E402
from test_isotherm_model import GAS, REFERENCE, TOL, parameters  # noqa: E402

from openflowsheet.material.phase_id import render_phase_set  # noqa: E402
from openflowsheet.methods.isotherm import out_of_domain  # noqa: E402
from openflowsheet.phase import multiphase as mp  # noqa: E402
from openflowsheet.phase.multiphase import FaceFlash, flash_face, implicit_rows  # noqa: E402
from openflowsheet.phase.types import FlashRefusedError  # noqa: E402
from openflowsheet.registry.tokens import Coded  # noqa: E402

CASES: Final = {c["id"]: c for c in REFERENCE["flash_cases"]}
GASES: Final = ("CO2", "N2")
#: The PH bracket's T box: 200 K keeps a gas slot at this feed (at 150 K the sorbent takes the
#: whole gas, `flash_face:adsorbed_alone`; DECISION PRISMA-WO2-3, A28).
BOX: Final = (200.0, 1500.0)
#: The worst errors seen, by assertion (printed with `-s`; logged in docs/PRISMA_DECISIONS.md).
WORST: dict[str, float] = {}


def _record(name: str, error: float) -> float:
    WORST[name] = max(WORST.get(name, 0.0), error)
    return error


def face(
    name: str, molar_mass: float | None = None, validity: tuple[float, float] | None = None
) -> PrismaFace:
    """The ideal gas over CO2, N2 beside set `name` on sorbent S (registration 3.1, 3.2)."""
    cp = tuple(float(GAS[g]["cp"]) for g in GASES)
    masses = tuple(float(GAS[g]["M"]) for g in GASES)
    p = parameters(name, molar_mass=molar_mass, validity=validity)
    return PrismaFace(p, GASES, cp, masses)


def _feed(case: dict[str, Any]) -> tuple[float, float, float]:
    feed = case["feed"]
    return float(feed["CO2"]), float(feed["N2"]), float(feed["S"])


def _tp(case: dict[str, Any], t: float | None = None, molar_mass: float | None = None) -> FaceFlash:
    f = face(case["set"], molar_mass)
    temperature = float(case["T"] if t is None else t)
    return flash_face(f, _feed(case), "TP", float(case["P"]), temperature, f.molar_masses)


def _enthalpy(f: PrismaFace, found: FaceFlash) -> float:
    """H of the converged slots (J, the face's native datum)."""
    return mp._extensive(f, found.slots, found.temperature, found.pressure, "h")


def _split(found: FaceFlash, model: str) -> tuple[dict[str, float], dict[str, float]]:
    """(gas, adsorbed) amounts of CO2 and N2."""
    (gas,) = [s for s in found.slots if s.model == "VAPOR"]
    (sorbed,) = [s for s in found.slots if s.model == model]
    return dict(zip(GASES, gas.n[:2], strict=True)), dict(zip(GASES, sorbed.n[:2], strict=True))


def _amounts_within(
    found: FaceFlash, model: str, gas: dict[str, float], adsorbed: dict[str, float], name: str
) -> None:
    got_gas, got_ads = _split(found, model)
    for g in GASES:
        for got, ref in ((got_gas[g], gas[g]), (got_ads[g], adsorbed[g])):
            error = abs(got - ref) / abs(ref)
            assert _record(name, error) <= TOL["flash_amount_rel"], (name, g, got, ref)


@pytest.mark.parametrize(("case", "name"), [("F1", "A9"), ("F2", "A10")])
def test_a9_a10_tp(case: str, name: str) -> None:
    """A9, A10: F1 (equal capacities) and F2 (the IAST root) at TP, gas and adsorbed amounts of
    CO2 and N2 within 1e-9 relative."""
    c = CASES[case]
    found = _tp(c)
    assert render_phase_set(found.signature) == f"VAPOR+SOLID(model={c['set'].lower()})"
    _amounts_within(found, f"SOLID(model={c['set'].lower()})", c["gas"], c["adsorbed"], name)
    h = _enthalpy(face(c["set"]), found)
    _record(f"{name} H rel (not gated)", abs(h - c["H"]) / (abs(c["H"]) + 8.314 * c["T"]))


def test_a11_formula_unit_invariance() -> None:
    """A11: F3 (M_s 1.25 kg/mol, 1.6 mol, c_p 1125 J/(mol K)) equals F2's references and the
    implementation's own F2 within 1e-9 relative, in amounts and H."""
    c3, c2 = CASES["F3"], CASES["F2"]
    m_s = float(c3["sorbent_M"])
    assert m_s * float(REFERENCE["sorbent"]["cp_mass"]) == 1125.0
    f3 = face("NE", m_s)
    found3, found2 = _tp(c3, molar_mass=m_s), _tp(c2)
    _amounts_within(found3, "SOLID(model=ne)", c2["gas"], c2["adsorbed"], "A11")
    own_gas, own_ads = _split(found2, "SOLID(model=ne)")
    _amounts_within(found3, "SOLID(model=ne)", own_gas, own_ads, "A11 own")
    h3, h2 = _enthalpy(f3, found3), _enthalpy(face("NE"), found2)
    for ref in (float(c3["H"]), h2):
        assert _record("A11 H", abs(h3 - ref) / abs(ref)) <= TOL["invariance_rel"], (h3, ref)


def _ph(h: float, z: tuple[float, ...] | None = None, p: float | None = None) -> FaceFlash:
    c = CASES["F4"]
    f = face("NE")
    feed = _feed(c) if z is None else z
    pressure = float(c["P"]) if p is None else p
    return flash_face(f, feed, "PH", pressure, h, f.molar_masses, t_box=BOX)


def test_a12_ph() -> None:
    """A12: F4 at PH (H = 25283.654666666665 J, the unmixed feed at 310.15 K): a converged PH
    flash, T within 1e-6 K of 322.95849852991336 K, amounts within 1e-9 relative."""
    c = CASES["F4"]
    assert c["H_spec"] == 25283.654666666665
    found = _ph(float(c["H_spec"]))
    assert render_phase_set(found.signature) == "VAPOR+SOLID(model=ne)"
    assert found.stability.witness is None
    error = abs(found.temperature - float(c["T"]))
    assert _record("A12 T abs K", error) <= TOL["flash_T_abs"], found.temperature
    _amounts_within(found, "SOLID(model=ne)", c["gas"], c["adsorbed"], "A12")
    h = _enthalpy(face("NE"), found)
    assert _record("A12 H rel", abs(h - c["H_spec"]) / abs(c["H_spec"])) <= 1e-12


def test_a13_heater_duty() -> None:
    """A13 (two TP flashes, DECISION PRISMA-WO2-4): F5's duty H(393.15 K) − H(310.15 K) of the
    closed inventory within 1e-9 relative of 206966.9926986426 J; outlet amounts within 1e-9."""
    c = CASES["F5"]
    f = face("NE")
    inlet, outlet = _tp(c, t=float(c["T_in"])), _tp(c, t=float(c["T_out"]))
    duty = _enthalpy(f, outlet) - _enthalpy(f, inlet)
    error = abs(duty - float(c["duty"])) / float(c["duty"])
    assert _record("A13 duty rel", error) <= TOL["flash_duty_rel"], duty
    _amounts_within(outlet, "SOLID(model=ne)", c["gas_out"], c["adsorbed_out"], "A13")


def test_a14_ph_rows_against_central_differences() -> None:
    """A14: `implicit_rows` at PH with the adsorbed slot (F4's state) against Richardson central
    differences of `flash_face` in z, H and P, within `DERIVATIVE_TOL`."""
    c = CASES["F4"]
    theta = np.array([*_feed(c), float(c["H_spec"]), float(c["P"])])

    def solve(th: Any) -> FaceFlash:
        return _ph(float(th[3]), tuple(float(v) for v in th[:3]), float(th[4]))

    found = solve(theta)
    f = face("NE")
    rows = implicit_rows(
        f, found.slots, theta[:3].copy(), found.pressure, found.temperature, "PH",
        float(theta[3]), (np.zeros(3), 1.0),
    )  # fmt: skip
    gas = [k for k, s in enumerate(found.slots) if s.model == "VAPOR"][0]
    assert all(struct.pack("<d", v) == struct.pack("<d", 0.0) for v in rows.amounts[gas, 2])
    differences = _differences(solve, theta, (0, 1, 2, 3, 4), 1e-6)
    worst, vanishing = _worst(found, rows, differences)
    print(f"\nA14 PH rows (F4): max relative error {worst:.2e}, {vanishing} vanishing")
    assert _record("A14 rows rel", worst) <= DERIVATIVE_TOL


def test_a20_dormant_sorbent() -> None:
    """A20 (Q8.A7 C2 on the production model): sorbent +0.0, at TP and at PH, the adsorbed phase
    is inactive, the test records nothing for its model, the gas holds the feed (bitwise at TP)."""
    f = face("NE")
    z = (1.978, 8.022, 0.0)
    tp = flash_face(f, z, "TP", 101325.0, 310.15, f.molar_masses)
    h = _enthalpy(f, tp)
    ph = flash_face(f, z, "PH", 101325.0, h, f.molar_masses, t_box=BOX)
    for found in (tp, ph):
        assert render_phase_set(found.signature) == "VAPOR"
        (gas,) = found.slots
        assert struct.pack("<d", gas.n[2]) == struct.pack("<d", 0.0)
        if found is tp:  # one slot at TP: the balance is set bitwise (F5-W2a3-3); PH solves it
            assert struct.pack("<3d", *gas.n) == struct.pack("<3d", *z)
        for got, ref in zip(gas.n[:2], z[:2], strict=True):
            assert _record("A20 rel", abs(got - ref) / ref) <= TOL["flash_amount_rel"]
        report = found.stability
        assert report.witness is None and report.solids == ()
        assert {o.model for o in report.trials} == {"VAPOR"}
        assert not [r for r in (*found.records, *report.records) if "SOLID" in r]
    assert abs(ph.temperature - 310.15) <= TOL["flash_T_abs"]


def test_a28_adsorbed_alone_refused() -> None:
    """A28 (ruling on DECISION PRISMA-WO2-3): the sorbent takes the whole gas, an adsorbed-only
    state 0.7 does not compute: TP of F4's feed at 150 K, and PH F4 on the box (150, 1500) K
    (its low end is such a state), are `construct_unavailable(flash_face:adsorbed_alone,
    design-lane)`."""
    c = CASES["F4"]
    alone = Coded(
        "construct_unavailable",
        {"construct": "flash_face:adsorbed_alone", "foundation": "design-lane"},
    )
    with pytest.raises(FlashRefusedError) as refused:
        _tp(c, t=150.0)
    assert refused.value.coded == alone
    f = face("NE")
    with pytest.raises(FlashRefusedError) as refused:
        flash_face(f, _feed(c), "PH", float(c["P"]), float(c["H_spec"]), f.molar_masses,
                   t_box=(150.0, 1500.0))  # fmt: skip
    assert refused.value.coded == alone


# -- A18 at the flash (review M1) and PH's box within the validity (review M2) ----------------

#: A18's validity (K).
VALIDITY: Final = (273.15, 473.15)


def _out_of_domain(value: str) -> Coded:
    """A18's refusal at T = `value` K, the set's range and the catalogue's detail."""
    detail = f"temperature {value} K outside [273.15, 473.15] K"
    return Coded(
        "out_of_domain",
        {"what": "temperature", "value": value, "low": "273.15", "high": "473.15", "unit": "K",
         "detail": detail},
    )  # fmt: skip


def test_a18_tp_outside_the_validity_is_refused() -> None:
    """A18 (review M1): F4's feed at TP 500 K with validity [273.15, 473.15] K is the flash's
    typed refusal `out_of_domain` (temperature, 500.0, the range's ends); 393.15 K flashes."""
    c = CASES["F4"]
    f = face("NE", validity=VALIDITY)
    inside = flash_face(f, _feed(c), "TP", float(c["P"]), 393.15, f.molar_masses)
    assert render_phase_set(inside.signature) == "VAPOR+SOLID(model=ne)"
    with pytest.raises(FlashRefusedError) as refused:
        flash_face(f, _feed(c), "TP", float(c["P"]), 500.0, f.molar_masses)
    assert refused.value.coded == _out_of_domain("500.0")


class _RefusedInside(PrismaFace):
    """F4's face whose slot is refused `out_of_domain` at the second temperature away from the
    box ends: the bracket's TP flashes evaluate it at the ends alone and the fixed-set solve
    starts at one interior T, so the refusal is raised by a PH Newton step's iterate."""

    def __init__(self) -> None:
        cp = tuple(float(GAS[g]["cp"]) for g in GASES)
        super().__init__(parameters("NE"), GASES, cp, tuple(float(GAS[g]["M"]) for g in GASES))
        self.inside: list[float] = []

    def evaluate(self, phase: str, temperature: Any, pressure: Any, n: Any) -> Any:
        if phase in self._isotherms:
            for t in np.asarray(temperature, dtype=float):
                if float(t) not in BOX and float(t) not in self.inside:
                    self.inside.append(float(t))
                    if len(self.inside) == 2:
                        raise out_of_domain(float(t), *VALIDITY)
        return super().evaluate(phase, temperature, pressure, n)


def test_a18_a_ph_newton_iterate_outside_the_validity_is_refused() -> None:
    """A18 (review M1): the refusal raised inside a PH Newton step leaves `flash_face` as the
    typed `FlashRefusedError(out_of_domain)`, not as the model's `IsothermRefusedError`."""
    c = CASES["F4"]
    f = _RefusedInside()
    with pytest.raises(FlashRefusedError) as refused:
        flash_face(f, _feed(c), "PH", float(c["P"]), float(c["H_spec"]), f.molar_masses,
                   t_box=BOX)  # fmt: skip
    assert len(f.inside) == 2 and BOX[0] < f.inside[1] < BOX[1]
    assert refused.value.coded == _out_of_domain(repr(f.inside[1]))


@pytest.mark.parametrize("box", [(200.0, 1000.0), BOX, (150.0, 1500.0)])
def test_a12_ph_box_within_the_validity(box: tuple[float, float]) -> None:
    """Review M2 (DECISION LINE07-PRISMA-REV-1): with validity [273.15, 473.15] K, PH's bracket
    takes the box intersected with it, so F4 on l01's `ideal_gas_cp` box (the box production
    passes), on `BOX` and on `flash_face`'s default box gives A12's T within 1e-6 K."""
    c = CASES["F4"]
    f = face("NE", validity=VALIDITY)
    found = flash_face(
        f, _feed(c), "PH", float(c["P"]), float(c["H_spec"]), f.molar_masses, t_box=box
    )
    assert "bracket [273.15, 473.15] K, one set" in found.records
    error = abs(found.temperature - float(c["T"]))
    assert _record("A12 T abs K (validity)", error) <= TOL["flash_T_abs"], found.temperature
    _amounts_within(found, "SOLID(model=ne)", c["gas"], c["adsorbed"], "A12 (validity)")


def test_ph_box_outside_the_validity_is_refused() -> None:
    """Review M2: a box that misses the active set's validity is `out_of_domain` with the set's
    range and the box end nearest it, not an exception; a dormant sorbent narrows nothing."""
    c = CASES["F4"]
    f = face("NE", validity=VALIDITY)
    h = float(c["H_spec"])
    for box, value in (((500.0, 1500.0), "500.0"), ((150.0, 250.0), "250.0")):
        with pytest.raises(FlashRefusedError) as refused:
            flash_face(f, _feed(c), "PH", float(c["P"]), h, f.molar_masses, t_box=box)
        assert refused.value.coded == _out_of_domain(value)
    z = (1.978, 8.022, 0.0)
    tp = flash_face(f, z, "TP", 101325.0, 250.0, f.molar_masses)
    ph = flash_face(f, z, "PH", 101325.0, _enthalpy(f, tp), f.molar_masses, t_box=BOX)
    assert f"bracket [{BOX[0]!r}, {BOX[1]!r}] K, one set" in ph.records
    assert abs(ph.temperature - 250.0) <= TOL["flash_T_abs"]


def test_wall_time_ph_against_tp() -> None:
    """Registration 11 (WO2, no gate): the wall time of one PH point with the slot (F4) against
    one TP point (F2), best of five after a warm-up (printed with `-s`, logged)."""
    c4, c2 = CASES["F4"], CASES["F2"]
    _ph(float(c4["H_spec"])), _tp(c2)

    def best(run: object) -> float:
        times = []
        for _ in range(5):
            start = time.perf_counter()
            run()  # type: ignore[operator]
            times.append(time.perf_counter() - start)
        return min(times)

    ph, tp = best(lambda: _ph(float(c4["H_spec"]))), best(lambda: _tp(c2))
    print(f"\nwall time: PH {ph * 1e3:.2f} ms, TP {tp * 1e3:.2f} ms, ratio {ph / tp:.2f}")


def test_zz_worst_errors() -> None:
    """Print the worst errors by assertion (run with `-s`)."""
    print()
    for name, error in sorted(WORST.items()):
        print(f"  {name}: {error:.3e}")
