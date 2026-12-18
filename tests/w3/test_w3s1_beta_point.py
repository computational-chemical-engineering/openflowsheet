"""W3-WO3a-R (W3 rulings §17.6): the βP state point, W3S1.A1 to A11.

The flash layer (A1 to A5): β on a `single` face at C_active > 1 counted by closure character at
β* ∈ {0, 1} (S1-a), the interior refusal kept, the split face's interior β at C_active = 1 by the
collapsed bracket's union (S1-b), and `implicit_rows`' incipient sign from the boundary (S1-a item
7). The material layer (A6 to A10): the XP point as `units_v2.compile` registers it, its values,
its rows against differences of the point re-opened at displaced inputs, three mutations, VCM.A6's
C_active = 1 edges, and the typed refusals of S1-c item 2. A11: the certificate's interim row.

The cubic states are `benchmarks/w3/reference.json`'s (`cubic.pr-v1` on the five W3 records):
stream 12 at its bubble point (β 0, 1215900 Pa, VCM.A7), stream 7's composition at its dew point
(β 1, 2634450 Pa, `saturation_K.Tdew_z7_26atm`). Run with `-s` for the measured numbers.
"""

from __future__ import annotations

import functools
import json
import sys
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests" / "w3"), str(ROOT / "tests" / "f6")]

from sheet_method import M  # noqa: E402
from sheet_method import fresh as sheet_fresh  # noqa: E402
from test_w3_records import SUBSTREAM, _lock_of_the_file  # noqa: E402

from openflowsheet.material.phase_id import PhaseId  # noqa: E402
from openflowsheet.methods.native import NativeProvider, compose_method  # noqa: E402
from openflowsheet.methods.phase_model import LIQUID_LIKE_ABOVE  # noqa: E402
from openflowsheet.phase import multiphase as mp  # noqa: E402
from openflowsheet.phase.multiphase import FaceFlash, Slot, flash_face, implicit_rows  # noqa: E402
from openflowsheet.phase.types import FlashRefusedError  # noqa: E402
from openflowsheet.registry.tokens import Coded  # noqa: E402

REF: Final[dict[str, Any]] = json.loads((ROOT / "benchmarks/w3/reference.json").read_text())
STREAMS: Final = {int(s["stream"]): s for s in REF["streams"]}
#: VCM.A7's bubble T of stream 12 and the dew T of stream 7's composition at 26 atm (K).
T12: Final = 366.72242697504479
T7: Final = 428.83926215174357
P12: Final = 1215900.0
P7: Final = 2634450.0
W_VC: Final = 0.93669828081655125
#: VCM.A7's registered relative tolerance (W3.1a §6).
RELATIVE: Final = 1e-8
#: F5-W2c2's one-sided β-column tolerance and step.
ONE_SIDED: Final = 1e-5
BETA_STEP: Final = 1e-4
TOKEN: Final = "vapour_like"


@functools.cache
def cubic() -> NativeProvider:
    descriptor, lock = _lock_of_the_file()
    provider = compose_method(descriptor, lock, SUBSTREAM, convention="ELEMENTAL-ref-v1")
    assert isinstance(provider, NativeProvider)
    return provider


def feed(stream: int) -> tuple[float, ...]:
    order = cubic().describe().components
    return tuple(float(STREAMS[stream]["n_mol_s"][c]) for c in order)


def _box() -> tuple[float, float]:
    box: tuple[float, float] = cubic().describe().domain["T"]
    return box


@functools.cache
def edge(stream: int) -> FaceFlash:
    """PBETA by character at the stream's edge (stream 12: β 0 at P12; stream 7: β 1 at P7)."""
    beta, p = (0.0, P12) if stream == 12 else (1.0, P7)
    face = cubic().face
    return flash_face(face, feed(stream), "PBETA", p, beta, face.molar_masses, t_box=_box(),
                      phase=TOKEN)  # fmt: skip


def character(slot: Slot, t: float, p: float) -> str:
    pi = mp._at(cubic().face, slot.model, t, p, np.asarray(slot.n), slot.root).pi
    return "liquid_like" if pi > LIQUID_LIKE_ABOVE else "vapour_like"


def _rel(found: float, expected: float) -> float:
    return abs(found - expected) / abs(expected)


# -- the flash layer (A1 to A5) ---------------------------------------------------------------


@pytest.mark.parametrize(
    ("stream", "t_ref", "bulk", "incipient"),
    [(12, T12, "liquid_like", "vapour_like"), (7, T7, "vapour_like", "liquid_like")],
)
def test_a1_the_edges_by_character(stream: int, t_ref: float, bulk: str, incipient: str) -> None:
    """W3S1.A1: T at VCM.A7's bubble point and at stream 7's dew point; one FLUID slot of the
    bulk's character; the incipient of the other character at (T, P, W, its root)."""
    found = edge(stream)
    error = _rel(found.temperature, t_ref)
    assert found.incipient is not None
    w = found.incipient.n
    print(f"\nA1 stream {stream}: T {found.temperature!r} rel {error:.2e}; {found.characters}; "
          f"incipient root {found.incipient.root}, sum W {sum(w)!r}")  # fmt: skip
    assert error <= RELATIVE
    assert tuple(p.render() for p in found.signature) == ("FLUID",)
    assert found.characters == (bulk,)
    assert character(found.incipient, found.temperature, found.pressure) == incipient
    if stream == 12:
        vc = w[cubic().describe().components.index("VC")]
        print(f"A1 stream 12: W_VC {vc!r} rel {_rel(vc, W_VC):.2e}")
        assert _rel(vc, W_VC) <= RELATIVE


@pytest.mark.parametrize(("stream", "t", "beta", "p_ref"), [(12, T12, 0.0, P12), (7, T7, 1.0, P7)])
def test_a2_tbeta_controls(stream: int, t: float, beta: float, p_ref: float) -> None:
    """W3S1.A2: TBETA at the reference T reaches the registered P."""
    face = cubic().face
    found = flash_face(face, feed(stream), "TBETA", None, beta, face.molar_masses,
                       temperature=t, phase=TOKEN)  # fmt: skip
    error = _rel(found.pressure, p_ref)
    print(f"\nA2 stream {stream}: P {found.pressure!r} rel {error:.2e}")
    assert error <= RELATIVE


def test_a3_an_interior_beta_keeps_its_refusal() -> None:
    """W3S1.A3: β 0.5 by character at C_active > 1 is refused as before (S1-a item 2)."""
    face = cubic().face
    with pytest.raises(FlashRefusedError) as refused:
        flash_face(face, feed(12), "PBETA", P12, 0.5, face.molar_masses, t_box=_box(), phase=TOKEN)
    assert refused.value.coded == Coded(
        "construct_unavailable",
        {"construct": "flash_face:PBETA:vapour_like", "foundation": "design-lane"},
    )


def test_a4_a_split_face_interior_beta_at_one_component() -> None:
    """W3S1.A4: pure B on the sheet's split face, β 0.25 of VAPOR at 1e5 Pa: T_sat 360 K, the
    lever amounts, stable, through the collapsed bracket's union (S1-b)."""
    _, provider = sheet_fresh()
    box: tuple[float, float] = provider.describe().domain["T"]
    found = flash_face(provider.face, (0.0, 1.0, 0.0), "PBETA", 1e5, 0.25, (M,) * 3,
                       t_box=box, phase="VAPOR")  # fmt: skip
    amounts = {s.model: sum(s.n) for s in found.slots}
    union = [r for r in found.records if r.startswith("set change at [")]
    print(f"\nA4: T {found.temperature!r}; {amounts}; {union}; {found.records[-1]}")
    assert _rel(found.temperature, 360.0) <= 1e-12
    assert sorted(amounts) == ["LIQUID", "VAPOR"]
    assert abs(amounts["VAPOR"] - 0.25) <= 1e-12 and abs(amounts["LIQUID"] - 0.75) <= 1e-12
    assert found.stability.witness is None
    assert len(union) == 1 and union[0].endswith("]: union of 2 slots")


class _Two:
    """The cubic face with a second name for FLUID (the fixed-set seam of probe `pc`), so that a
    fixed-set PBETA solve counts the incipient's continuation by model."""

    phase_models = ("FLUID", "FLUIDX")

    def __getattr__(self, name: str) -> Any:
        return getattr(cubic().face, name)

    def evaluate(self, model: str, t: Any, p: Any, n: Any) -> Any:
        return cubic().face.evaluate("FLUID", t, p, n)


def displaced(stream: int, beta: float) -> tuple[float, list[Slot]]:
    """The edge point continued to an interior `beta` on the two-phase side: the bulk (1 − |β −
    β_b|) z and the incipient's continuation |β − β_b| n W, solved at fixed set (T, slots)."""
    found = edge(stream)
    assert found.incipient is not None
    beta_b = 0.0 if stream == 12 else 1.0
    z = np.asarray(feed(stream))
    n = float(z.sum())
    (bulk,) = found.slots
    step = abs(beta - beta_b)
    b = Slot(PhaseId("FLUID", None, 1), "FLUID", bulk.root, tuple((1.0 - step) * z))
    x = Slot(PhaseId("FLUID", None, 2), "FLUIDX", found.incipient.root,
             tuple(step * n * np.asarray(found.incipient.n)))  # fmt: skip
    counted = "FLUIDX" if beta_b == 0.0 else "FLUID"
    p = found.pressure
    solved, t, *_ = mp.solve_set(_Two(), [b, x], z, p, found.temperature, "PBETA", beta,
                                 model=counted)  # fmt: skip
    return t, solved


def one_sided(f0: float, f1: float, f2: float, h: float) -> float:
    return (-3.0 * f0 + 4.0 * f1 - f2) / (2.0 * h)


def test_a5_the_incipient_sign_comes_from_the_boundary() -> None:
    """W3S1.A5: dT/dβ at stream 12's edge (β_b = 0, the token's incipient) against the one-sided
    difference into the two-phase side; the old rule's sign (−, as at β_b = 1) is off by 2."""
    found = edge(12)
    z = np.asarray(feed(12))
    count = z.size
    rows = implicit_rows(cubic().face, found.slots, z, found.pressure, found.temperature,
                         "PBETA", 0.0, phase=TOKEN, incipient=found.incipient)  # fmt: skip
    (t1, _), (t2, _) = displaced(12, BETA_STEP), displaced(12, 2.0 * BETA_STEP)
    fd = one_sided(found.temperature, t1, t2, BETA_STEP)
    row = float(rows.temperature[count])
    old = implicit_rows(cubic().face, found.slots, z, found.pressure, found.temperature,
                        "PBETA", 1.0, phase=TOKEN, incipient=found.incipient)  # fmt: skip
    wrong = float(old.temperature[count])
    print(f"\nA5 stream 12: dT/dbeta {row!r}, one-sided {fd!r}, rel {_rel(row, fd):.2e}; "
          f"old sign {wrong!r}, rel {_rel(wrong, fd):.2e}")  # fmt: skip
    assert _rel(row, fd) <= ONE_SIDED
    assert _rel(wrong, fd) > 1.0


def test_the_dew_edge_off_the_registered_feed() -> None:
    """DECISION W3-WO3a-R-4: β* = 1 is met with the phase alone by the set, not by Σ n_p / n
    == 1. At stream 7's composition with EDC moved by 1e-6 relative, the one vapour slot's
    amounts are the feed's, yet their sum (left to right) differs from `z.sum()` by an ulp: the
    bracket's end read r = -2.2e-16 and refused the box before."""
    z = list(feed(7))
    z[2] += 1e-6 * z[2]
    assert sum(z) != float(np.asarray(z).sum())  # the premise: two summation orders
    face = cubic().face
    found = flash_face(face, tuple(z), "PBETA", P7, 1.0, face.molar_masses, t_box=_box(),
                       phase=TOKEN)  # fmt: skip
    print(f"\ndew edge off the feed: T {found.temperature!r} rel {_rel(found.temperature, T7):.2e}")
    assert found.characters == ("vapour_like",)
    assert _rel(found.temperature, T7) <= 1e-6
