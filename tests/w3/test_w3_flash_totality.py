"""W3-R1-3 (`docs/derivations/W3-round1-rulings.md` §3, §9 row W3-R1-3): the unrestricted flash of
`cubic.pr-v1` on the five W3 records at the states where the PB panel's drum fails.

z is F9 (W3.1a stream 9: EDC, VC, HCl; C2H4 and Cl2 +0.0). The reference is the panel generator's
50-digit PR (`docs/derivations/scripts/w3_vcm_reference.py`: `PR("mp")`, `tp_flash` from Wilson's
K-values), never openflowsheet; PH's is `benchmarks/w3/panel/reference.json` state PB-D.

- T1: TP at T = 380.0 K (the PH bisection's second midpoint on the box (240, 800) K), P in
  {1013250, 1094850, 1094880} Pa: the stable set is two FLUID slots, and the vapour (larger v)
  amount fraction equals the reference's within 1e-12 absolute. PH at (z, ĥ_9 n, 1094850 Pa): T
  within 1e-12 relative of PB-D's and the vapour fraction within 1e-12 absolute.
- T2: at 1094850 and 1094880 Pa (one-root vapour) the closure records no `root_switch` and the
  vapour slot holds root 2. T3: a warm start from the 1094850 closure into 1013250 Pa (three
  roots) returns the reference set, no `root_switch`. T4: TP at z over T = 240 + 10k K
  (k = 0..56) and four pressures: a set at each of the 228 states. T5: the face's `branch` and
  `held_root` at the root table's rows.
- U1 (W3 rulings §13.1, §13.5 row W3-D2-1): TP at the HR drum's x0 state (EDC 60, VC 50, HCl 20
  mol/s, 330 K, 486360 Pa) returns two FLUID slots, β_V, x and y within 1e-8 absolute of the
  50-digit reference, no `stable_within_tau_beta` record, and the vapour slot holds root 2: the
  witness's slot is born holding its root's declared branch at W (at 8f0224d9 it held 0 and,
  carried to the three-root solution, read the liquid root and was dropped).

- S1 (W3 rulings §14.1, §14.5 row W3-D3-1b): the set solve at F9#feed's state (279.15 K,
  2634450 Pa) from one FLUID slot holding F9 (Cl2 0.0), z = F9 with Cl2 1.592282737759279e-17
  mol/s, returns one FLUID slot on root 0 with n = z (1e-15 relative, Cl2 1e-30 absolute): the
  start seeds the component no slot holds. Before the seed it raised `root_absent` (ln 0 in the
  only slot carrying Cl2, NaN amounts).

W3-R1-3-F1 (`docs/W3_DECISIONS.md`): the reference vapour at the two upper pressures has one real
root, which the face reports at index 0, while the flash's vapour slot opened on root 2 at z
(three roots). Rulings §12 (DECISION W3-R1-3b-1): a held root names a density branch, and the
lone root there continues the top branch, so the slot holding 2 reads it (`held_root`).
"""

from __future__ import annotations

import json
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / p) for p in ("tests/w3", "docs/derivations/scripts")]

import mpmath as mp  # noqa: E402
import w3_vcm_reference as vcm  # noqa: E402
from test_w3_records import SUBSTREAM, _lock_of_the_file  # noqa: E402

from openflowsheet.material.phase_id import PhaseId  # noqa: E402
from openflowsheet.methods.native import NativeProvider, compose_method  # noqa: E402
from openflowsheet.methods.phase_model import PhaseModelValues, held_root  # noqa: E402
from openflowsheet.phase.multiphase import FaceFlash, Slot, flash_face, solve_set  # noqa: E402

TOL: Final = 1e-12
T_PROBE: Final = 380.0
PRESSURES: Final = (1013250.0, 1094850.0, 1094880.0)
#: T4's grid: T = 240 + 10k K (k = 0..56) and these pressures (1093524.3882805204 Pa is PB-B
#: hint's iteration-1 drum pressure, W3-R1-3-F3).
T4_TEMPERATURES: Final = tuple(240.0 + 10.0 * k for k in range(57))
T4_PRESSURES: Final = (1013250.0, 1093524.3882805204, 1094850.0, 1094880.0)
PB: Final[dict[str, Any]] = json.loads(
    (ROOT / "benchmarks/w3/panel/reference.json").read_text(encoding="utf-8")
)["phase_boundary"]
PB_D: Final = next(s for s in PB["states"] if s["id"] == "PB-D")
#: F9's amounts (mol/s) in the face's order C2H4, Cl2, EDC, VC, HCl.
Z: Final = np.array([float(PB["n_mol_s"][c]) for c in ("C2H4", "Cl2", "EDC", "VC", "HCl")])


@pytest.fixture(scope="module", autouse=True)
def _reference_digits() -> Iterator[None]:
    """The reference's own precision: it sets `mp.dps` at import, and a module imported after it
    (30 or 40 digits) would leave its flash short of its tolerance."""
    with mp.workdps(vcm.DIGITS):
        yield


@pytest.fixture(scope="module")
def provider() -> NativeProvider:
    descriptor, lock = _lock_of_the_file()
    composed = compose_method(descriptor, lock, SUBSTREAM, convention="ELEMENTAL-ref-v1")
    assert isinstance(composed, NativeProvider)
    return composed


def reference(p: float) -> tuple[Any, int]:
    """The 50-digit TP flash at (z, 380.0 K, `p`): the vapour fraction and the vapour's number of
    real PR roots (Z > B)."""
    z = vcm.norm({c: vcm.D(v) for c, v in PB["n_mol_s"].items()})
    t, pressure = vcm.D(T_PROBE), vcm.D(p)
    pr = vcm.PRM
    k = {
        c: pr.Pc[c] / pressure * mp.exp(vcm.D("5.373") * (1 + pr.w[c]) * (1 - pr.Tc[c] / t))
        for c in z
    }
    beta, _, y = vcm.tp_flash(z, t, pressure, k)
    return beta, pr.phase(y, t, pressure, "V")["nroots"]


def _vapour_fraction(result: FaceFlash) -> float:
    """The amount fraction of the slot of largest molar volume."""
    _, n = max(zip(result.v, (sum(s.n) for s in result.slots), strict=True))
    return float(n) / float(Z.sum())


def test_the_reference_vapour_has_one_root_above_p_star() -> None:
    """The root table's fact behind F1: three roots at 1013250 Pa, one at 1094850 and 1094880."""
    assert [reference(p)[1] for p in PRESSURES] == [3, 1, 1]


def _tp(provider: NativeProvider, p: float, t: float, warm: Any = None) -> FaceFlash:
    face = provider.face
    return flash_face(
        face, Z, "TP", p, t, face.molar_masses,
        t_box=provider.describe().domain["T"], keys=provider.keys, warm=warm,
    )  # fmt: skip


@pytest.mark.parametrize("p", PRESSURES)
def test_tp_at_380_k_returns_the_reference_set(provider: NativeProvider, p: float) -> None:
    """T1 (TP)."""
    result = _tp(provider, p, T_PROBE)
    beta, _ = reference(p)
    found = _vapour_fraction(result)
    print(f"TP {p}: {[s.render() for s in result.signature]}, beta_V {found!r}, ref {beta}")
    assert [s.render() for s in result.signature] == ["FLUID", "FLUID.2"]
    assert abs(found - float(beta)) <= TOL


@pytest.mark.parametrize("p", PRESSURES[1:])
def test_the_one_root_vapour_closes_on_root_2_without_a_switch(
    provider: NativeProvider, p: float
) -> None:
    """T2: the closure at a one-root vapour reads the lone top root as the held 2."""
    result = _tp(provider, p, T_PROBE)
    assert not [r for r in result.records if r.startswith("root_switch")], result.records
    vapour = max(zip(result.v, result.slots, strict=True), key=lambda pair: pair[0])[1]
    assert vapour.root == 2


def test_a_warm_start_from_the_one_root_closure_keeps_the_vapour(provider: NativeProvider) -> None:
    """T3: warm from the 1094850 Pa closure into 1013250 Pa (three roots): the vapour slot reads
    root 2, the vapour (F2's hazard is a warm start onto the liquid root)."""
    closure = _tp(provider, 1094850.0, T_PROBE)
    result = _tp(provider, 1013250.0, T_PROBE, warm=closure.slots)
    beta, _ = reference(1013250.0)
    assert [s.render() for s in result.signature] == ["FLUID", "FLUID.2"]
    assert abs(_vapour_fraction(result) - float(beta)) <= TOL
    assert not [r for r in result.records if r.startswith("root_switch")], result.records


def test_tp_returns_a_set_at_every_state_of_the_grid(provider: NativeProvider) -> None:
    """T4: 228 of 228 TP states return a set (no `FlashError`)."""
    failed = []
    for p in T4_PRESSURES:
        for t in T4_TEMPERATURES:
            try:
                result = _tp(provider, p, t)
            except Exception as error:  # noqa: BLE001  (counted and named, then asserted)
                failed.append((t, p, f"{type(error).__name__}: {error}"))
                continue
            assert result.slots, (t, p)
    assert not failed, failed


def test_ph_at_h9_and_1094850_pa_is_pb_d(provider: NativeProvider) -> None:
    """T1 (PH)."""
    face = provider.face
    h = float(PB["h9_J_mol"]) * float(PB["n_tot_mol_s"])
    result = flash_face(
        face, Z, "PH", float(PB_D["p_spec_Pa"]), h, face.molar_masses,
        t_box=provider.describe().domain["T"], keys=provider.keys,
    )  # fmt: skip
    t_ref, beta_ref = float(PB_D["T_K"]), float(PB_D["beta"])
    found = _vapour_fraction(result)
    print(f"PH: T {result.temperature!r} (ref {t_ref!r}), beta_V {found!r} (ref {beta_ref!r})")
    assert abs(result.temperature - t_ref) <= TOL * t_ref
    assert abs(found - beta_ref) <= TOL


def _rows() -> dict[str, tuple[float, float, np.ndarray]]:
    """The root table's rows (`docs/W3_DECISIONS.md` W3-R1-3-F1): (T, P, n in the face's order),
    compositions from the 50-digit references (the TP flash at 380 K, PB-D and PB-E)."""

    def amounts(x: dict[str, Any]) -> np.ndarray:
        return np.array([0.0, 0.0, *(float(x[c]) for c in ("EDC", "VC", "HCl"))])

    z = Z / Z.sum()
    rows: dict[str, tuple[float, float, np.ndarray]] = {}
    for p in PRESSURES:
        zd = vcm.norm({c: vcm.D(v) for c, v in PB["n_mol_s"].items()})
        t, pressure = vcm.D(T_PROBE), vcm.D(p)
        pr = vcm.PRM
        k = {
            c: pr.Pc[c] / pressure * mp.exp(vcm.D("5.373") * (1 + pr.w[c]) * (1 - pr.Tc[c] / t))
            for c in zd
        }
        _, x, y = vcm.tp_flash(zd, t, pressure, k)
        rows[f"x {p}"], rows[f"y {p}"] = (T_PROBE, p, amounts(x)), (T_PROBE, p, amounts(y))
    rows["z 1013250.0"] = (T_PROBE, 1013250.0, z)
    rows["z 1094850.0"] = (T_PROBE, 1094850.0, z)
    for state in (PB_D, next(s for s in PB["states"] if s["id"] == "PB-E")):
        t, p = float(state["T_K"]), float(state["p_spec_Pa"])
        rows[f"{state['id']} x"] = (t, p, amounts(state["x"]))
        rows[f"{state['id']} y"] = (t, p, amounts(state["y"]))
    return rows


THREE_ROOTS: Final = (
    "z 1013250.0", "x 1013250.0", "y 1013250.0", "z 1094850.0", "x 1094850.0",
    "PB-D x", "PB-D y", "PB-E x", "PB-E y",
)  # fmt: skip
TOP_VAPOURS: Final = ("y 1094850.0", "y 1094880.0")


def test_the_face_declares_each_roots_density_branch(provider: NativeProvider) -> None:
    """T5 (rulings §12.1 step 5): `branch` is (0, 1, 2) at the root table's three-root rows and
    (2) at its one-root vapours; at the 1094850 row's x_L at 380 K and 2.0e6 Pa (one root, the
    bottom branch) it is (0). `held_root`: a held 2 reads the lone top root, nothing on the
    bottom branch; a held 1 reads nothing at one root; a held 0 reads index 0 (rule 5)."""
    face = provider.face
    rows = _rows()
    rows["x 1094850.0 at 2.0e6"] = (T_PROBE, 2.0e6, rows["x 1094850.0"][2])

    def values(name: str) -> PhaseModelValues:
        t, p, n = rows[name]
        return face.evaluate("FLUID", np.array([t]), np.array([p]), n[None])

    for name in THREE_ROOTS:
        at = values(name)
        assert at.branch is not None and at.branch.dtype == np.int8, name
        assert at.branch[:, 0].tolist() == [0, 1, 2], name
        assert [held_root(at, r) for r in range(3)] == [0, 1, 2], name
    for name, branch, reads in (
        *((n, [2, -1, -1], [0, None, 0]) for n in TOP_VAPOURS),
        ("x 1094850.0 at 2.0e6", [0, -1, -1], [0, None, None]),
    ):
        at = values(name)
        assert at.present[:, 0].tolist() == [True, False, False], name
        assert at.branch is not None and at.branch[:, 0].tolist() == branch, name
        assert [held_root(at, r) for r in range(3)] == reads, name


#: U1's state: the HR drum at x0 (W3.1a panel §4; W3-R1-1-F1), in the face's order C2H4, Cl2,
#: EDC, VC, HCl.
Z_HR: Final = np.array([0.0, 0.0, 60.0, 50.0, 20.0])
T_HR: Final = 330.0
P_HR: Final = 486360.0
U1_ABS: Final = 1e-8


def test_u1_the_hr_drum_state_is_two_phase(provider: NativeProvider) -> None:
    """U1: two FLUID slots on the 50-digit reference (β 0.351408505705), no
    `stable_within_tau_beta`, the vapour slot holding root 2."""
    face = provider.face
    result = flash_face(
        face, Z_HR, "TP", P_HR, T_HR, face.molar_masses,
        t_box=provider.describe().domain["T"], keys=provider.keys,
    )  # fmt: skip
    names = ("EDC", "VC", "HCl")
    z = vcm.norm({c: vcm.D(v) for c, v in zip(names, Z_HR[2:], strict=True)})
    t, pressure = vcm.D(T_HR), vcm.D(P_HR)
    pr = vcm.PRM
    k = {
        c: pr.Pc[c] / pressure * mp.exp(vcm.D("5.373") * (1 + pr.w[c]) * (1 - pr.Tc[c] / t))
        for c in z
    }
    beta, x, y = vcm.tp_flash(z, t, pressure, k)
    assert [s.render() for s in result.signature] == ["FLUID", "FLUID.2"], result.records
    assert not [r for r in result.records if r.startswith("stable_within_tau_beta(")]
    pairs = sorted(zip(result.v, result.slots, strict=True), key=lambda pair: pair[0])
    liquid, vapour = pairs[0][1], pairs[-1][1]
    assert vapour.root == 2
    total = float(Z_HR.sum())
    found_beta = sum(vapour.n) / total
    found_x = np.asarray(liquid.n)[2:] / sum(liquid.n)
    found_y = np.asarray(vapour.n)[2:] / sum(vapour.n)
    db = abs(found_beta - float(beta))
    dx = max(abs(found_x[i] - float(x[c])) for i, c in enumerate(names))
    dy = max(abs(found_y[i] - float(y[c])) for i, c in enumerate(names))
    print(f"U1: beta_V {found_beta!r}, |dbeta| {db:.3e}, |dx| {dx:.3e}, |dy| {dy:.3e}")
    assert liquid.n[:2] == (0.0, 0.0) and vapour.n[:2] == (0.0, 0.0)
    assert db <= U1_ABS
    assert dx <= U1_ABS
    assert dy <= U1_ABS


#: F9#feed's state in PB-B hint (W3 rulings §14.1 (d)) and the Cl2 trace the raw blocked direction
#: put on z there.
T_FEED: Final = 279.15
P_FEED: Final = 2634450.0
CL2_TRACE: Final = 1.592282737759279e-17


def test_s1_the_set_solve_seeds_a_component_no_slot_holds(provider: NativeProvider) -> None:
    z = Z.copy()
    z[1] = CL2_TRACE
    frozen = Slot(PhaseId("FLUID", None, 1), "FLUID", 0, n=tuple(float(v) for v in Z))
    assert frozen.n[1] == 0.0
    solved, t, residual, iterations, records = solve_set(
        provider.face, (frozen,), z, P_FEED, T_FEED, "TP"
    )
    print(f"S1: t {t!r}, residual {residual!r}, iterations {iterations}, n {solved[0].n!r}")
    assert [(s.model, s.root) for s in solved] == [("FLUID", 0)]
    assert t == T_FEED and records == []
    n = np.asarray(solved[0].n)
    assert abs(n[1] - CL2_TRACE) <= 1e-30
    for j in (0, 2, 3, 4):
        assert abs(n[j] - z[j]) <= 1e-15 * z[j]
