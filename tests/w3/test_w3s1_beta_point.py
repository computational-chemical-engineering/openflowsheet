"""W3-WO3a-R (W3 rulings §17.6): the βP state point, W3S1.A1 to A11.

The flash layer (A1 to A5): β on a `single` face at C_active > 1 counted by closure character at
β* ∈ {0, 1} (S1-a), the interior refusal kept, the split face's interior β at C_active = 1 by the
collapsed bracket's union (S1-b), and `implicit_rows`' incipient sign from the boundary (S1-a item
7). The material layer (A6 to A10): the XP point as `units_v2.compile` registers it, its values,
its rows against differences of the point re-opened at displaced inputs, three mutations, VCM.A6's
C_active = 1 edges, and the typed refusals of S1-c item 2. A11: the certificate's β spec row
(interim `unsupported` in W3-WO3a-R, evaluated since W3-WO3c; its rows `test_w3s1_beta_rows.py`).

The cubic states are `benchmarks/w3/reference.json`'s (`cubic.pr-v1` on the five W3 records):
stream 12 at its bubble point (β 0, 1215900 Pa, VCM.A7), stream 7's composition at its dew point
(β 1, 2634450 Pa, `saturation_K.Tdew_z7_26atm`). Run with `-s` for the measured numbers.
"""

from __future__ import annotations

import dataclasses
import functools
import json
import struct
import sys
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests" / d) for d in ("w3", "f6", "f4")]

from material_support import POLICY, model_of  # type: ignore[import-not-found]  # noqa: E402
from probe_units import SUBSTREAM as PROBE_SUBSTREAM  # noqa: E402
from probe_units import material as probe_material  # noqa: E402
from sheet_method import SUBSTREAM as SHEET_SUBSTREAM  # noqa: E402
from sheet_method import M  # noqa: E402
from sheet_method import fresh as sheet_fresh  # noqa: E402
from test_w3_records import SUBSTREAM, _lock_of_the_file  # noqa: E402

from openflowsheet.compiled import EvaluationContext  # noqa: E402
from openflowsheet.material import model as model_module  # noqa: E402
from openflowsheet.material.model import (  # noqa: E402
    Composition,
    MaterialModel,
    OutputRequest,
    PhasePolicy,
    StateInputs,
    StatePointRefusedError,
)
from openflowsheet.material.phase_id import PhaseId  # noqa: E402
from openflowsheet.material.point_eval import output_partials  # noqa: E402
from openflowsheet.material.scales import energy_scales  # noqa: E402
from openflowsheet.methods.native import NativeProvider, compose_method  # noqa: E402
from openflowsheet.methods.phase_model import LIQUID_LIKE_ABOVE  # noqa: E402
from openflowsheet.phase import multiphase as mp  # noqa: E402
from openflowsheet.phase.multiphase import FaceFlash, Slot, flash_face, implicit_rows  # noqa: E402
from openflowsheet.phase.types import FlashRefusedError  # noqa: E402
from openflowsheet.registry.tokens import Coded  # noqa: E402
from openflowsheet.units_v2.compile import material_spec  # noqa: E402
from openflowsheet.verify.kind_tolerance import KIND_TOLERANCE  # noqa: E402
from openflowsheet.verify.phase_check import PhasePoint, phase_check  # noqa: E402
from openflowsheet.verify.phase_report import PhaseStabilityEntry, PointPhaseReport  # noqa: E402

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


# -- the material layer (A6 to A10) -----------------------------------------------------------

POINT: Final = "s#xp"
#: The XP point's spec as `units_v2.compile` registers it for X = `vapor_fraction`.
XP_SPEC: Final = material_spec((("beta", "molar"), ("P", "specific")))
#: Richardson central differences (A7): relative step, and the bounds of W3S1.A7.
STEP: Final = 1e-6
CENTRAL: Final = 1e-6


def material(provider: Any = None) -> MaterialModel:
    """A fresh material model over `cubic.pr-v1` on the W3 records (or over `provider`)."""
    descriptor, lock = _lock_of_the_file()
    composition = Composition(SUBSTREAM, descriptor.id, descriptor.version, provider or cubic())
    return MaterialModel(lock, [composition], energy_scales(POLICY))


def register(
    model: MaterialModel, mixture: tuple[str, ...] = (), substream: str = SUBSTREAM
) -> None:
    """The XP point (outputs per phase (h, n), candidates "method"); `mixture` adds T for A7."""
    count = len(model._compositions[substream].provider.describe().components)
    model.state_point(
        POINT,
        StateInputs((tuple(f"n{c}" for c in range(count)),), ("beta", "P")),
        XP_SPEC,
        substream,
        PhasePolicy("method", "equilibrium"),
        OutputRequest(per_phase=("h", "n"), mixture=mixture),
    )


def inputs_of(stream: int, beta: float | None = None, p: float | None = None) -> tuple[float, ...]:
    record = STREAMS[stream]
    beta = float(record["beta"]) if beta is None else beta
    p = float(record["P_Pa"]) if p is None else p
    return (*feed(stream), beta, p)


#: The served edges: stream 7's composition at its dew point (β 1, P7) besides the registered.
EDGES: Final = {12: inputs_of(12), 7: (*feed(7), 1.0, P7)}


def opened(inputs: tuple[float, ...], mixture: tuple[str, ...] = ("T",)) -> Any:
    """A fresh model's XP point opened and evaluated at `inputs`: (model, evaluation)."""
    model = material()
    register(model, mixture)
    model.open(POINT, inputs)
    return model, model.evaluate(POINT, inputs)


def bulk_h(t: float, p: float, n: tuple[float, ...], root: int) -> float:
    """The face's molar h at (T, P, n) on `root`, on the convention (the outputs' own path)."""
    found = cubic().evaluate_root("FLUID", t, p, n, ("h",), root)
    return output_partials(cubic(), "FLUID.h", "FLUID", found, n, t)[0]


@pytest.mark.parametrize(("stream", "t_ref"), [(12, T12), (7, T7)])
def test_a6_the_xp_point_values(stream: int, t_ref: float) -> None:
    """W3S1.A6: the XP point as compiled, opened at the edge: T, signature, and `FLUID.n`,
    `FLUID.h` bitwise the bulk-only values (the incipient adds nothing to a value): Σ n_b in
    component order from +0.0 and the face's h at the bulk slot's (T, P, n_b, root). The bulk
    slot holds the feed to the edge solve's roundoff (DECISION W3-WO3a-R-3: n_b is Newton's, not
    z; Σ n_b − Σ z is quoted)."""
    model = material()
    register(model)
    inputs = EDGES[stream]
    model.open(POINT, inputs)
    found = model.evaluate(POINT, inputs)
    error = _rel(found.temperature, t_ref)
    (n,) = found.phase_amounts
    total = 0.0
    for amount in n:
        total += amount
    print(f"\nA6 stream {stream}: T {found.temperature!r} rel {error:.2e}; values "
          f"{found.values}; sum n_b - sum z {total - sum(feed(stream))!r}")  # fmt: skip
    assert error <= RELATIVE
    assert model.signature(POINT) == ("FLUID",)
    (root,) = found.roots
    h = bulk_h(found.temperature, inputs[-1], n, root)
    assert found.values == (h, total)
    assert _rel(total, sum(feed(stream))) <= 1e-15


def _quantities(evaluation: Any) -> dict[str, float]:
    h, n = evaluation.values[1], evaluation.values[2]
    return {"T": evaluation.values[0], "h": h, "n": n, "nh": n * h}


def _analytic(evaluation: Any) -> dict[str, np.ndarray]:
    t, h, n = (np.asarray(r) for r in evaluation.jacobian)
    return {"T": t, "h": h, "n": n, "nh": evaluation.values[2] * h + evaluation.values[1] * n}


def _differences(stream: int) -> dict[int, dict[str, float]]:
    """Richardson central differences of the re-opened point in each support z and P."""
    base = EDGES[stream]
    count = len(feed(stream))
    out: dict[int, dict[str, float]] = {}
    for j in [*(c for c in range(count) if base[c] > 0.0), count + 1]:
        step = STEP * base[j]

        def at(k: float, j: int = j, step: float = step) -> dict[str, float]:
            moved = list(base)
            moved[j] += k * step
            return _quantities(opened(tuple(moved))[1])

        p1, m1, p2, m2 = at(1.0), at(-1.0), at(2.0), at(-2.0)
        out[j] = {
            key: (4.0 * (p1[key] - m1[key]) / (2 * step) - (p2[key] - m2[key]) / (4 * step)) / 3.0
            for key in p1
        }
    return out


def _beta_differences(stream: int) -> dict[str, float]:
    """A5's one-sided difference into the two-phase side of T and Σ_p n_p h_p (convention)."""
    beta_b = 0.0 if stream == 12 else 1.0
    h = BETA_STEP if beta_b == 0.0 else -BETA_STEP
    p = EDGES[stream][-1]

    def at(beta: float) -> tuple[float, float]:
        t, slots = displaced(stream, beta)
        total = 0.0
        for s in slots:
            total += sum(s.n) * bulk_h(t, p, s.n, s.root)
        return t, total

    found = edge(stream)
    (bulk,) = found.slots
    f0 = (found.temperature, sum(bulk.n) * bulk_h(found.temperature, p, bulk.n, bulk.root))
    f1, f2 = at(beta_b + h), at(beta_b + 2.0 * h)
    return {key: one_sided(f0[k], f1[k], f2[k], h) for k, key in enumerate(("T", "nh"))}


def _worst(
    analytic: dict[str, np.ndarray],
    central: dict[int, dict[str, float]],
    beta: dict[str, float],
    column: int,
) -> tuple[float, float]:
    """The worst relative error over the central columns, and over the β column."""
    worst = 0.0
    for j, by_key in central.items():
        for key, fd in by_key.items():
            row = float(analytic[key][j])
            if fd == 0.0 and row == 0.0:
                continue
            worst = max(worst, abs(row - fd) / max(abs(fd), abs(row)))
    one = max(_rel(float(analytic[key][column]), fd) for key, fd in beta.items())
    return worst, one


@pytest.fixture(scope="module", params=(12, 7))
def a7(request: pytest.FixtureRequest) -> Any:
    """The A7 point's rows and its differences (one fresh opening per displaced input)."""
    stream = request.param
    model, evaluation = opened(EDGES[stream])
    return stream, model, evaluation, _differences(stream), _beta_differences(stream)


def test_a7_the_rows_against_differences(a7: Any) -> None:
    """W3S1.A7: z and P columns of T, `FLUID.n`, `FLUID.h`, n·h against Richardson central
    differences of the re-opened point (≤ 1e-6); β column of T and n·h against the one-sided
    difference (≤ 1e-5)."""
    stream, _, evaluation, central, beta = a7
    column = len(feed(stream))
    worst, one = _worst(_analytic(evaluation), central, beta, column)
    print(f"\nA7 stream {stream}: z and P columns worst {worst:.2e}; beta column worst {one:.2e}")
    assert worst <= CENTRAL
    assert one <= ONE_SIDED


def _mutant(model: MaterialModel, monkeypatch: pytest.MonkeyPatch, name: str, value: Any) -> Any:
    monkeypatch.setattr(model_module, name, value)
    model._cache.pop(POINT, None)
    inputs = model._faces[POINT][0]
    found = model.evaluate(POINT, struct.unpack(f"<{len(inputs) // 8}d", inputs))
    monkeypatch.undo()
    model._cache.pop(POINT, None)
    return found


class _Dropped:
    """The face with the first support component's ln φ d_t entry zeroed (`tests/f5`'s
    `_Dropped`, its component A being that test's first component and support)."""

    def __init__(self, face: Any, index: int) -> None:
        self._face, self._index = face, index

    def __getattr__(self, name: str) -> Any:
        return getattr(self._face, name)

    def evaluate(self, model: str, t: Any, p: Any, n: Any) -> Any:
        values = self._face.evaluate(model, t, p, n)
        dropped = np.array(values.ln_phi.d_t, copy=True)
        dropped[..., self._index] = 0.0
        return dataclasses.replace(values, ln_phi=dataclasses.replace(values.ln_phi, d_t=dropped))


def test_a8_the_mutations(a7: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    """W3S1.A8 on A7: (i) the incipient's rows omitted: the β column of n·h off by > 1e-2;
    (ii) `_Dropped`: worst > 1e-3; (iii) the old sign rule: dT/dβ off by > 1 at stream 12."""
    stream, model, _, central, beta = a7
    column = len(feed(stream))
    omitted = _mutant(model, monkeypatch, "_incipient_rows", lambda *a, **k: None)
    gap = _rel(float(_analytic(omitted)["nh"][column]), beta["nh"])
    first = next(c for c, a in enumerate(feed(stream)) if a > 0.0)
    rows = model_module.implicit_rows

    def dropped(face: Any, *args: Any, **kwargs: Any) -> Any:
        return rows(_Dropped(face, first), *args, **kwargs)

    worst = max(_worst(_analytic(_mutant(model, monkeypatch, "implicit_rows", dropped)), central,
                       beta, column))  # fmt: skip
    print(f"\nA8 stream {stream}: (i) incipient rows omitted: n*h beta column rel {gap:.2e}; "
          f"(ii) _Dropped: worst {worst:.2e}")  # fmt: skip
    assert gap > 1e-2
    assert worst > 1e-3
    if stream != 12:
        return

    def old(*args: Any, **kwargs: Any) -> Any:  # target 1.0: the sign the old rule gave here
        return rows(*args[:6], 1.0, *args[7:], **kwargs)

    sign = float(_analytic(_mutant(model, monkeypatch, "implicit_rows", old))["T"][column])
    print(f"A8 stream 12: (iii) old sign: dT/dbeta {sign!r} rel {_rel(sign, beta['T']):.2e}")
    assert _rel(sign, beta["T"]) > 1.0


#: VCM.A6's C_active = 1 edges (W3.1a; X09's route): stream, β, P, T reference (K).
PURE_EDGES: Final = (
    (11, 1.0, 1215900.0, 246.71306226037426),
    (14, 1.0, 486360.0, 305.38521528149495),
    (15, 0.0, 486360.0, 416.39543335266112),
)


@pytest.mark.parametrize(("stream", "beta", "p", "t_ref"), PURE_EDGES)
def test_a9_the_one_component_edges(stream: int, beta: float, p: float, t_ref: float) -> None:
    """W3S1.A9: VCM.A6 at the material layer: T, signature, the β column of n·h the latent term
    s n (h_inc − h_b) at the two roots, dT/dβ zero."""
    inputs = inputs_of(stream, beta, p)
    model, found = opened(inputs)
    column = len(feed(stream))
    analytic = _analytic(found)
    t = found.temperature
    n = feed(stream)
    total = sum(n)
    (root,) = found.roots
    other = 2 if root == 0 else 0
    sign = 1.0 if beta == 0.0 else -1.0
    w = tuple(a / total for a in n)
    latent = sign * total * (bulk_h(t, p, w, other) - bulk_h(t, p, n, root))
    column_nh = float(analytic["nh"][column])
    d_t = float(analytic["T"][column])
    print(f"\nA9 stream {stream}: T {t!r} rel {_rel(t, t_ref):.2e}; n*h beta column {column_nh!r}"
          f" vs {latent!r} rel {_rel(column_nh, latent):.2e}; dT/dbeta {d_t!r}")  # fmt: skip
    assert _rel(t, t_ref) <= RELATIVE
    assert model.signature(POINT) == ("FLUID",)
    assert _rel(column_nh, latent) <= 1e-10
    assert abs(d_t) <= 1e-12 * t


def _design_lane(construct: str) -> Coded:
    return Coded("construct_unavailable", {"construct": construct, "foundation": "design-lane"})


@pytest.mark.parametrize("beta", [0.0, 1.0])
def test_a10_split_edges_are_refused(beta: float) -> None:
    """W3S1.A10: the sheet's pure B at β 0 and 1: `state_point:PBETA:split_edge`, by `open`
    and `discover` alike."""
    model, _ = sheet_fresh()
    register(model, substream=SHEET_SUBSTREAM)
    inputs = (0.0, 1.0, 0.0, beta, 1e5)
    for call in (model.open, model.discover):
        with pytest.raises(StatePointRefusedError) as refused:
            call(POINT, inputs)
        assert refused.value.coded == _design_lane("state_point:PBETA:split_edge")


@pytest.mark.parametrize("stream", [12, 14])
def test_a10_single_interior_is_refused(stream: int) -> None:
    """W3S1.A10: β 0.5 on the `single` face: `state_point:PBETA:single_interior`."""
    model = material()
    register(model)
    with pytest.raises(StatePointRefusedError) as refused:
        model.open(POINT, inputs_of(stream, 0.5))
    assert refused.value.coded == _design_lane("state_point:PBETA:single_interior")


def test_a10_a_composed_provider_is_refused_at_registration() -> None:
    """W3S1.A10's third clause as F6GAP rulings §2.7 G1.12 moves it: `{beta, P}` on the
    mixture method `composed.wilson-ig-v2` is refused at registration; on the delegating pure
    fluid `composed.iapws95-v1` it registers (`saturated_beta`, rulings §2.1)."""
    with pytest.raises(StatePointRefusedError) as refused:
        register(model_of("composed.wilson-ig-v2", convention=None))
    assert refused.value.coded == _design_lane("state_point_spec:beta/P")
    register(probe_material(), substream=PROBE_SUBSTREAM)


# -- the certificate's interim row (A11) ------------------------------------------------------


def _beta_point(name: str, found: FaceFlash, z: tuple[float, ...], beta: float) -> Any:
    labels = tuple(slot.phase.render() for slot in found.slots)
    point = PhasePoint(
        name,
        z,
        found.temperature,
        found.pressure,
        tuple((label, sum(slot.n)) for label, slot in zip(labels, found.slots, strict=True)),
        ("beta", beta),
        KIND_TOLERANCE["molar_flow"],
        roots=tuple(slot.root for slot in found.slots),
        compositions=tuple(slot.n for slot in found.slots),
    )
    stable = PhaseStabilityEntry("stable", "exact", None, "", "stable", False, None)
    return point, PointPhaseReport(name, "+".join(labels), labels, (), stable)


def test_a11_the_beta_spec_row_is_evaluated() -> None:
    """W3S1.A11, as W3-WO3c leaves it (W3 rulings §17.7; DECISION W3-WO3c-3): a βP point's
    `phase_admissibility.<point>.spec` is evaluated, β* n − Σ_counted n_p within the certificate's
    tolerance, at one component (the sheet's pure B, β 0.25) and at several (stream 12's edge);
    never `not_applicable(TP_POINT)`, nor the interim `unsupported` (W3S1.V4)."""
    _, provider = sheet_fresh()
    box: tuple[float, float] = provider.describe().domain["T"]
    z = (0.0, 1.0, 0.0)
    split = flash_face(provider.face, z, "PBETA", 1e5, 0.25, (M,) * 3, t_box=box, phase="VAPOR")
    cases = (
        (provider, *_beta_point("b25", split, z, 0.25)),
        (cubic(), *_beta_point("s12", edge(12), feed(12), 0.0)),
    )
    for method, point, entry in cases:
        checks = phase_check(method, point, entry, EvaluationContext("w3", ""))
        spec = next(c for c in checks if c.id.endswith(".spec"))
        print(f"\nA11 {point.point_id}: {spec.result}, {spec.value!r}")
        assert spec.result == "pass" and spec.tolerance == KIND_TOLERANCE["molar_flow"]
