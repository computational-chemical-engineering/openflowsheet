"""W3-R1-3 (`docs/derivations/W3-round1-rulings.md` §3, §9 row W3-R1-3): the unrestricted flash of
`cubic.pr-v1` on the five W3 records at the states where the PB panel's drum fails.

z is F9 (W3.1a stream 9: EDC, VC, HCl; C2H4 and Cl2 +0.0). The reference is the panel generator's
50-digit PR (`docs/derivations/scripts/w3_vcm_reference.py`: `PR("mp")`, `tp_flash` from Wilson's
K-values), never openflowsheet; PH's is `benchmarks/w3/panel/reference.json` state PB-D.

- TP at T = 380.0 K (the PH bisection's second midpoint on the box (240, 800) K), P in {1013250,
  1094850, 1094880} Pa: the stable set is two FLUID slots, and the vapour (larger v) amount
  fraction equals the reference's within 1e-8 absolute.
- PH at (z, ĥ_9 n, 1094850 Pa): T within 1e-8 relative of PB-D's and the vapour fraction within
  1e-8 absolute.

The two upper pressures and PH are strict xfails at W3-R1-3-F1 (STOP, §11 Q-4): the reference
vapour there has one real root, which the face reports at index 0, while the flash's vapour slot
opened on root 2 at z (three roots); `_at` raises `root_absent` (`docs/W3_DECISIONS.md`).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / p) for p in ("tests/w3", "docs/derivations/scripts")]

import mpmath as mp  # noqa: E402
import w3_vcm_reference as vcm  # noqa: E402
from test_w3_records import SUBSTREAM, _lock_of_the_file  # noqa: E402

from openflowsheet.methods.native import NativeProvider, compose_method  # noqa: E402
from openflowsheet.phase.multiphase import FaceFlash, flash_face  # noqa: E402
from openflowsheet.phase.types import FlashError  # noqa: E402

TOL: Final = 1e-8
T_PROBE: Final = 380.0
PRESSURES: Final = (1013250.0, 1094850.0, 1094880.0)
PB: Final[dict[str, Any]] = json.loads(
    (ROOT / "benchmarks/w3/panel/reference.json").read_text(encoding="utf-8")
)["phase_boundary"]
PB_D: Final = next(s for s in PB["states"] if s["id"] == "PB-D")
#: F9's amounts (mol/s) in the face's order C2H4, Cl2, EDC, VC, HCl.
Z: Final = np.array([float(PB["n_mol_s"][c]) for c in ("C2H4", "Cl2", "EDC", "VC", "HCl")])
F1: Final = (
    "W3-R1-3-F1 (STOP, Q-4): the reference vapour at 380.0 K has one real root (index 0 on the "
    "face); the vapour slot opened on root 2 raises root_absent"
)
STOPPED: Final = pytest.mark.xfail(strict=True, raises=FlashError, reason=F1)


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


@pytest.mark.parametrize(
    "p",
    [pytest.param(p, marks=[STOPPED] if p > 1.05e6 else []) for p in PRESSURES],
)
def test_tp_at_380_k_returns_the_reference_set(provider: NativeProvider, p: float) -> None:
    face = provider.face
    result = flash_face(
        face, Z, "TP", p, T_PROBE, face.molar_masses,
        t_box=provider.describe().domain["T"], keys=provider.keys,
    )  # fmt: skip
    beta, _ = reference(p)
    found = _vapour_fraction(result)
    print(f"TP {p}: {[s.render() for s in result.signature]}, beta_V {found!r}, ref {beta}")
    assert [s.render() for s in result.signature] == ["FLUID", "FLUID.2"]
    assert abs(found - float(beta)) <= TOL


@STOPPED
def test_ph_at_h9_and_1094850_pa_is_pb_d(provider: NativeProvider) -> None:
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
