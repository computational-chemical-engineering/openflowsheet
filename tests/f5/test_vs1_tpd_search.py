"""WO-VS1-1 (ADR 0081 D4.1, D4.2, D6's scan): the verifier's tangent-plane search on a claim.

Exit tests at verifier level: E-VS1-6.2 to 6.8 (6.5 and 6.8 without the case status, which is
WO-VS1-2's), E-VS1-8, E-VS1-9.4, E-VS1-10.8, and the job count on a built drum point (12,
E-VS1-1.3's at the point). Values from `docs/derivations/scripts/vs1_reference.json`
(`[vs1: <key>]`) and `stab1_reference.json`; bands the ADR's. The claims are built at verifier
level: a `PhasePoint` and its `PointPhaseReport` (the solver's `stable`, `local` claim) on a
fresh face, judged by `verify.phase_check` (the rows) or `verify.tpd_search` (the search's
records). `cubic.pr-v1` on X08's W/H records is F5's method (`test_stability_cgt1._pr`); the PR
face's roots are ordered by volume, so the liquid-like root is the least present index and the
vapour-like the largest. The face doubles of STAB1.A18 (b) are `test_stab1_coverage._Double`.
"""

from __future__ import annotations

import ast
import json
import math
import sys
from dataclasses import replace
from decimal import Decimal, localcontext
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Final, Literal

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import x08_methods as xm  # noqa: E402
from test_stab1_coverage import (  # noqa: E402
    ALPHA,
    START_A,
    THREE,
    VOLUMES,
    W0,
    WH_KEYS,
    Z,
    _at_w0,
    _Double,
    _first_scores,
)
from test_stability_cgt1 import _pr  # noqa: E402

import openflowsheet.verify.phase_check as phase_check_module  # noqa: E402
import openflowsheet.verify.tpd_search as search_module  # noqa: E402
from openflowsheet.compiled import EvaluationContext  # noqa: E402
from openflowsheet.methods.phase_model import Field, PhaseModelValues  # noqa: E402
from openflowsheet.phase.multiphase import flash_face  # noqa: E402
from openflowsheet.verify import CheckResult  # noqa: E402
from openflowsheet.verify.phase_check import (  # noqa: E402
    LOCAL_LIMITATION,
    PhasePoint,
    audit_checks,
    phase_check,
)
from openflowsheet.verify.phase_report import PhaseStabilityEntry, PointPhaseReport  # noqa: E402
from openflowsheet.verify.tpd_search import (  # noqa: E402
    IDEAL_VAPOUR,
    WILSON_SKIPPED,
    ClaimedPhase,
    SearchResult,
    scan,
    scan_grid,
    tpd_search,
)
from openflowsheet.verify.verdict import CheckPolicy, grade  # noqa: E402

ROOT: Final = Path(__file__).resolve().parents[2]
SCRIPTS: Final = ROOT / "docs" / "derivations" / "scripts"
VS1: Final = json.loads((SCRIPTS / "vs1_reference.json").read_text("utf-8"))["values"]
STAB1: Final = json.loads((SCRIPTS / "stab1_reference.json").read_text("utf-8"))["values"]
ROWS: Final = ("signature", "amounts", "balance", "equilibrium", "spec", "stability")
P: Final = 101325.0
TAU_E: Final = float(VS1["constants"]["tau_E_W"])
#: The drum's phases in Q4.R3 order (ascending x_W) and their slots.
DRUM: Final = (("L1", "FLUID", "liquid"), ("V", "FLUID.2", "vapour"), ("L2", "FLUID.3", "liquid"))


def _f(value: Any) -> float:
    return float(value)


def _x(x_w: str) -> tuple[float, float]:
    """(x_W, x_H) from the reference's x_W digits, x_H = 1 − x_W taken before rounding (L2's x_H
    is 2.25e-18, below the double spacing at 1)."""
    with localcontext() as context:
        context.prec = 60
        return float(Decimal(x_w)), float(1 - Decimal(x_w))


def _rel(found: float | None, expected: float, band: float) -> bool:
    return found is not None and abs(found - expected) <= band * abs(expected)


def _wh() -> Any:
    return _pr(("W", "H"))


def _root(face: Any, t: float, p: float, x: tuple[float, ...], which: str) -> int:
    """The liquid-like (least present index) or vapour-like (largest) root at x."""
    values = face.evaluate("FLUID", np.array([t]), np.array([p]), np.array([x]))
    present = np.flatnonzero(values.present[:, 0])
    return int(present[0] if which == "liquid" else present[-1])


def _provider(face: Any) -> Any:
    """The provider shape `phase_check` reads (components, description, a fresh `face`)."""
    return SimpleNamespace(
        face=face,
        describe=lambda: SimpleNamespace(components=face.components, data_sha256=""),
        describe_method=lambda: SimpleNamespace(
            fluid_model=face.fluid_model,
            phase_models=tuple(SimpleNamespace(phase=m) for m in face.phase_models),
            shifts={},
            entropy_shifts={},
        ),
    )


def _claim(
    face: Any,
    name: str,
    t: float,
    p: float,
    slots: list[tuple[str, int, tuple[float, ...]]],
    spec: tuple[str, float] | None = None,
    tolerance: float | None = None,
) -> tuple[PhasePoint, PointPhaseReport]:
    """A claim: slots (label, root, component amounts) at (T, P); n their sum; the entry the
    solver's `stable` at claim level `local`."""
    n = tuple(math.fsum(x[i] for _, _, x in slots) for i in range(len(face.components)))
    labels = tuple(label for label, _, _ in slots)
    single = face.fluid_model == "single"
    point = PhasePoint(
        name,
        n,
        t,
        p,
        tuple((label, math.fsum(x)) for label, _, x in slots),
        spec,
        tolerance,
        tuple(root for _, root, _ in slots) if single else (),
        tuple(x for _, _, x in slots),
    )
    entry = PointPhaseReport(
        name,
        "+".join(labels),
        labels,
        (),
        PhaseStabilityEntry("stable", "local", None, "F5-trials-v2", "stable", False, None),
    )
    return point, entry


def _rows(face: Any, point: PhasePoint, entry: PointPhaseReport) -> dict[str, CheckResult]:
    checks = phase_check(_provider(face), point, entry, EvaluationContext("vs1", ""))
    assert tuple(c.id.rsplit(".", 1)[1] for c in checks) == ROWS
    return {c.id.rsplit(".", 1)[1]: c for c in checks}


def _search(face: Any, point: PhasePoint, **seams: Any) -> SearchResult:
    """The search on the claim `point`, its reference the first slot (every slot here holds the
    point's support)."""
    labels = [label for label, _ in point.phases]
    single = face.fluid_model == "single"
    phases = [
        ClaimedPhase(label, "FLUID" if single else label.partition(".")[0], root, x)
        for label, root, x in zip(
            labels, point.roots or (0,) * len(labels), point.compositions, strict=True
        )
    ]
    return tpd_search(face, point.temperature, point.pressure, phases, 0, **seams)


def _w(record: Any) -> float:
    return float(record.w[0] / sum(record.w))


# -- the drum point: 12 jobs (E-VS1-1.3 at the point), a local pass (E-VS1-1.7) --------------


def _drum(face: Any, split_l1: bool = False) -> tuple[PhasePoint, PointPhaseReport, float]:
    """F5's drum claim `[vs1: drum]` at T3, PH; its spec target the face's Σ n h at the claim
    (tolerance τ_E); `split_l1` splits L1 into two slots of equal amounts (E-VS1-8.2)."""
    drum = VS1["drum"]
    t = _f(drum["T3"])
    slots: list[tuple[str, int, tuple[float, ...]]] = []
    for name, label, which in DRUM:
        phase = drum["phases"][name]
        n_total, xs = _f(phase["n_total"]), _x(phase["x_W"])
        slots.append((label, _root(face, t, P, xs, which), (n_total * xs[0], n_total * xs[1])))
    target = 0.0
    for _, root, x in slots:
        values = face.evaluate("FLUID", np.array([t]), np.array([P]), np.array([x]))
        target += math.fsum(x) * float(values.h.value[root, 0])
    if split_l1:
        label, root, x = slots[0]
        half = tuple(a / 2.0 for a in x)
        slots = [("FLUID", root, half), ("FLUID.2", root, half)] + [
            (f"FLUID.{k + 3}", r, xs) for k, (_, r, xs) in enumerate(slots[1:])
        ]
    point, entry = _claim(face, "decanter#drum", t, P, slots, ("h", target), TAU_E)
    return point, entry, target


def test_the_drum_point_runs_twelve_jobs(monkeypatch: pytest.MonkeyPatch) -> None:
    face = _wh()
    point, entry, _ = _drum(face)
    calls: list[int] = []
    minimise = search_module._minimise

    def counted(*args: Any, **kwargs: Any) -> Any:
        calls.append(1)
        return minimise(*args, **kwargs)

    monkeypatch.setattr(search_module, "_minimise", counted)
    found = _search(face, point)
    # the reference names the bases by phase, L1, V, L2 = FLUID, FLUID.2, FLUID.3 (Q4.R3)
    rename = {"[L1]": "[FLUID]", "[V]": "[FLUID.2]", "[L2]": "[FLUID.3]"}
    expected = []
    for job in VS1["start_jobs"]["decanter#drum"]:
        head, bracket, base = job.partition("[")
        if base != "z]":
            expected.append(head + rename.get(bracket + base, bracket + base))
    print(f"\ndrum: {len(found.jobs)} jobs, {found.merged} merges, {len(calls)} minimisations, "
          f"{found.evaluations} evaluations; ends {[e.end for e in found.ends]}; "
          f"value {found.value!r}")  # fmt: skip
    assert len(found.jobs) == VS1["starts"]["decanter#drum"] == 12
    assert list(found.jobs) == expected
    assert found.merged == 0 and len(calls) == 12
    assert found.result == "pass" and found.witness is None
    rows = _rows(face, point, entry)
    assert [rows[r].result for r in ROWS] == ["pass"] * 6, rows
    assert rows["stability"].reason == LOCAL_LIMITATION


# -- E-VS1-6.2 and 6.4: F5's method, one liquid at z_W = 0.0099, 300 K -------------------------


def _pr_tp_liquid(face: Any) -> tuple[PhasePoint, PointPhaseReport]:
    ref = VS1["metastable"]["pr_tp_single_liquid"]
    z = (_f(ref["z_W"]), 1.0 - _f(ref["z_W"]))
    return _claim(face, "pr-tp", 300.0, P, [("FLUID", _root(face, 300.0, P, z, "liquid"), z)])


def test_e_vs1_6_2_single_liquid_at_300_k() -> None:
    face = _wh()
    point, entry = _pr_tp_liquid(face)
    rows = _rows(face, point, entry)
    ref = VS1["metastable"]["pr_tp_single_liquid"]
    found = _search(face, point)
    assert found.witness is not None
    print(f"\n6.2: stability {rows['stability'].value!r}, w_W {_w(found.witness)!r} "
          f"({found.witness.job})")  # fmt: skip
    assert rows["stability"].result == "fail"
    assert _rel(rows["stability"].value, _f(ref["witness_tm_star"]), 1e-3)
    assert _w(found.witness) > 0.99
    assert rows["amounts"].result == "pass" and rows["balance"].result == "pass"
    assert rows["equilibrium"].result == "not_applicable"


def test_e_vs1_6_4_the_methods_own_tp_flashes_pass() -> None:
    """The method's TP flash at 6.2's and 6.3's (T, P, z) gives claims whose stability passes."""
    pr = _wh()
    ref = VS1["metastable"]["pr_tp_single_liquid"]
    z = (_f(ref["z_W"]), 1.0 - _f(ref["z_W"]))
    mg = xm.mg()
    za = _f(VS1["metastable"]["mg_tp_single_liquid"]["z_A"])
    cases = [
        (pr, flash_face(pr, z, "TP", P, 300.0, pr.molar_masses, keys=WH_KEYS), 300.0, P),
        (mg, flash_face(mg, (za, 1.0 - za), "TP", 1e5, 300.0, xm.MG_M), 300.0, 1e5),
    ]
    for face, flashed, t, p in cases:
        slots = [
            (slot.phase.render(), slot.root, tuple(slot.n)) for slot in flashed.slots
        ]  # fmt: skip
        point, entry = _claim(face, "twin", t, p, slots)
        rows = _rows(face, point, entry)
        print(f"\n6.4 {face.fluid_model}: {[s[0] for s in slots]} stability "
              f"{rows['stability'].result} {rows['stability'].value!r}")  # fmt: skip
        assert rows["stability"].result == "pass", rows["stability"]


# -- E-VS1-6.3 and 10.8: MG, one LIQUID at z_A = 0.25 ------------------------------------------


def _mg_liquid() -> tuple[Any, PhasePoint, PointPhaseReport]:
    face = xm.mg()
    za = _f(VS1["metastable"]["mg_tp_single_liquid"]["z_A"])
    point, entry = _claim(face, "mg-300", 300.0, 1e5, [("LIQUID", 0, (za, 1.0 - za))])
    return face, point, entry


def test_e_vs1_6_3_mg_liquid() -> None:
    face, point, entry = _mg_liquid()
    ref = VS1["metastable"]["mg_tp_single_liquid"]
    rows = _rows(face, point, entry)
    found = _search(face, point)
    witness = found.witness
    assert witness is not None
    vapour = [e.tm for e in found.ends if e.model == "VAPOR" and e.end == "stationary"]
    print(f"\n6.3: stability {rows['stability'].value!r}, witness {witness.job} on "
          f"{witness.model} w_A {_w(witness)!r}; VAPOR stationary tm* {vapour}")  # fmt: skip
    assert rows["stability"].result == "fail"
    assert _rel(rows["stability"].value, _f(ref["witness_tm_star"]), 1e-3)
    assert witness.model == "LIQUID" and abs(_w(witness) - _f(ref["witness_w_A"])) <= 1e-3
    held = zip(found.ends, found.witnesses, strict=True)
    assert not any(r is not None for e, r in held if e.model == "VAPOR")
    assert vapour and min(vapour) > 0.0
    assert _rel(min(vapour), _f(ref["vapour_tm_star"]), 1e-3)


def test_e_vs1_10_8_the_scan_on_mixed_models() -> None:
    face, point, _ = _mg_liquid()
    ref = VS1["audit_scan"]["points"]["MG-300"]
    found = scan(face, 300.0, 1e5, ClaimedPhase("LIQUID", "LIQUID", 0, point.compositions[0]))
    liquid, vapour = found.by_model["LIQUID"], found.by_model["VAPOR"]
    print(f"\n10.8: LIQUID {liquid}, VAPOR {vapour}")
    assert found.result == "fail" and found.model == "LIQUID"
    assert _rel(liquid[0], _f(ref["LIQUID"]["least_tm"]), 1e-6) and liquid[1] == 1.8
    assert liquid[2] == ref["LIQUID"]["witness_points"] == 47
    assert vapour[2] == 0 and _rel(vapour[0], _f(ref["VAPOR"]["least_tm"]), 1e-6)
    assert scan_grid().size == 961


def test_e_vs1_10_8_through_the_audit_row() -> None:
    """E-VS1-10.8 through `audit.scan` (`phase_check.audit_checks`, WO-VS1-4): the row fails on
    LIQUID with the least grid tm, its u and the 47 grid witnesses (VAPOR none)."""
    face, point, _ = _mg_liquid()
    ref = VS1["audit_scan"]["points"]["MG-300"]["LIQUID"]
    stability, row = audit_checks(_provider(face), point)
    print(f"\n10.8 (row): {row.id} {row.result} {row.value!r} {row.reason}; {stability.id} "
          f"{stability.result}")  # fmt: skip
    assert row.id == "audit.scan.mg-300" and row.result == "fail"
    assert _rel(row.value, _f(ref["least_tm"]), 1e-6)
    assert "at u 1.8 on LIQUID; 47 grid witnesses" in row.reason
    assert stability.result == "fail"


# -- E-VS1-6.5 and 6.8: WH-340 and WH-338, single L1 -------------------------------------------


def _wh_single(t: float) -> tuple[Any, PhasePoint, PointPhaseReport]:
    face = _wh()
    z = tuple(_f(v) for v in VS1["wh340"]["z"])
    n = (z[0] * 100.0, z[1] * 100.0)
    point, entry = _claim(face, f"wh-{t:g}", t, P, [("FLUID", _root(face, t, P, z, "liquid"), n)])
    return face, point, entry


def test_e_vs1_6_5_wh340_single_l1() -> None:
    face, point, entry = _wh_single(340.0)
    ref = VS1["wh340"]
    rows = _rows(face, point, entry)
    found = _search(face, point)
    assert found.witness is not None
    print(f"\n6.5: stability {rows['stability'].value!r}, witness {found.witness.job} "
          f"w_W {_w(found.witness)!r}")  # fmt: skip
    assert rows["stability"].result == "fail"
    assert _rel(rows["stability"].value, _f(ref["witness_tm_star"]), 1e-3)
    assert abs(_w(found.witness) - _f(ref["witness_w_W"])) <= 1e-3
    assert found.witness.job == IDEAL_VAPOUR
    # the seam: ideal_vapour removed, the row passes `local` (v1's result)
    dropped = _search(face, point, drop=(IDEAL_VAPOUR,))
    v1 = _f(STAB1["states"]["WH-340"]["expected"]["v1"]["tm_min"])
    print(f"6.5 without ideal_vapour: {dropped.result} value {dropped.value!r} (v1 {v1!r})")
    assert dropped.result == "pass" and _rel(dropped.value, v1, 1e-3)


def _capped(
    t: float, monkeypatch: pytest.MonkeyPatch
) -> tuple[SearchResult, dict[str, CheckResult], str]:
    face, point, entry = _wh_single(t)
    limits = {IDEAL_VAPOUR: (5, 30, 1)}  # capped at its first evaluation
    found = _search(face, point, limits=limits)

    def seamed(*args: Any, **kwargs: Any) -> SearchResult:
        return tpd_search(*args, limits=limits, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(phase_check_module, "tpd_search", seamed)
        rows = _rows(face, point, entry)
    status, _ = grade(list(rows.values()), policy=CheckPolicy())
    return found, rows, status


def test_e_vs1_6_8_caps(monkeypatch: pytest.MonkeyPatch) -> None:
    found, rows, status = _capped(338.0, monkeypatch)
    job = next(e for e in found.ends if e.job == IDEAL_VAPOUR)
    print(f"\n6.8 WH-338: {found.result} {found.reason!r}; job {job.end} tm* {job.tm!r}; "
          f"rows status {status}")  # fmt: skip
    assert job.end == "capped" and job.evaluations == 1
    assert _rel(job.tm, _f(STAB1["states"]["WH-338"]["tm_star_at_exp_d_on_largest"]), 1e-9)
    assert found.result == "unsupported" and found.reason.startswith(
        "tpd_unconverged(ideal_vapour)"
    )
    assert rows["stability"].result == "unsupported"
    assert rows["stability"].reason.startswith("tpd_unconverged(ideal_vapour)")
    assert status == "UNVERIFIED"
    control, rows, status = _capped(340.0, monkeypatch)
    expected = _f(STAB1["states"]["WH-340"]["tm_star_at_exp_d_on_largest"])
    print(f"6.8 WH-340: {control.result} {rows['stability'].value!r} (start {expected!r})")
    assert rows["stability"].result == "fail" and status == "FAILED"
    assert rows["stability"].value is not None
    assert abs(rows["stability"].value - expected) <= 1e-10


# -- E-VS1-6.6: STAB1.A18 (b)'s retained witnesses on the verifier's search --------------------


@pytest.mark.parametrize(
    ("end", "face", "limits", "job"),
    [
        ("trivial", _Double(((ALPHA, ALPHA),), (1.0,), _first_scores(-0.01)), None, "near_pure[A]"),
        (
            "refused",
            _Double(((ALPHA, ALPHA),), (1.0,), _first_scores(-0.01),
                    refuse=lambda model, w: w not in (START_A, Z)),
            None,
            "near_pure[A]",
        ),
        ("superseded", _Double(THREE, VOLUMES, _at_w0(-0.01)), None, IDEAL_VAPOUR),
        ("capped", _Double(THREE, VOLUMES, _at_w0(-0.01)), {IDEAL_VAPOUR: (0, 1, 60)},
         IDEAL_VAPOUR),
    ],
    ids=["trivial", "refused", "superseded", "capped"],
)  # fmt: skip
def test_e_vs1_6_6_a_retained_witness_before_each_terminal(
    end: str, face: Any, limits: Any, job: str
) -> None:
    found = tpd_search(face, 300.0, 1e5, [ClaimedPhase("FLUID", "FLUID", 0, Z)], 0, limits=limits)
    terminal = next(e for e in found.ends if e.job == job)
    witness = found.witness
    print(f"\n6.6 {end}: {found.result}; {job} ends {terminal.end}; witness {witness}")
    assert terminal.end == end
    assert found.result == "fail" and witness is not None and witness.job == job
    assert witness.w == (START_A if job == "near_pure[A]" else W0)
    assert witness.evaluation == 0 and not witness.terminal
    assert witness.root == (0 if job == "near_pure[A]" else 1)
    assert abs(witness.tm - -0.01) <= 1e-12 and found.value == witness.tm


# -- E-VS1-6.7: the narrow basin ---------------------------------------------------------------


class _Narrow:
    """`[vs1: narrow_basin_double]`: a binary `single` face, one root, no K source;
    ln φ_1(w) = −A exp(−((u − u0)/σ)²), ln φ_2 = 0, u = ln(w_1/w_2)."""

    components = ("A", "B")
    fluid_model: Literal["single"] = "single"
    phase_models = ("FLUID",)

    def __init__(self, sigma: float) -> None:
        inputs = VS1["narrow_basin_double"]["inputs"]
        self.a, self.u0, self.sigma = _f(inputs["A"]), _f(inputs["u0"]), sigma

    def evaluate(self, phase: str, t: Any, p: Any, n: Any) -> PhaseModelValues:
        n = np.asarray(n, dtype=float)
        points = n.shape[0]
        u = np.log(n[:, 0] / n[:, 1])
        s = (u - self.u0) / self.sigma
        well = -self.a * np.exp(-(s**2))
        slope = -2.0 * s / self.sigma * well  # ∂ln φ_1/∂u
        ln_phi = np.zeros((1, points, 2))
        ln_phi[0, :, 0] = well
        d_n = np.zeros((1, points, 2, 2))
        d_n[0, :, 0, 0] = slope / n[:, 0]
        d_n[0, :, 0, 1] = -slope / n[:, 1]
        zero = np.zeros((1, points))

        def field(value: Any, d: Any = None) -> Field:
            shape = np.shape(value)
            return Field(value, np.zeros(shape), np.zeros(shape),
                         np.zeros((*shape, 2)) if d is None else d)  # fmt: skip

        return PhaseModelValues(
            phase, np.ones((1, points), dtype=bool), zero, field(ln_phi, d_n), field(zero),
            field(zero), field(zero + 1.0), field(zero),
        )  # fmt: skip


@pytest.mark.parametrize("sigma", ["0.3", "0.03"])
def test_e_vs1_6_7_the_narrow_basin(sigma: str) -> None:
    face = _Narrow(_f(sigma))
    ref = VS1["narrow_basin_double"]["by_sigma"][sigma]
    point, entry = _claim(face, "narrow", 300.0, 1e5, [("FLUID", 0, (0.5, 0.5))])
    rows = _rows(face, point, entry)
    found = _search(face, point)
    assert found.records == (WILSON_SKIPPED,)
    assert not any(job.startswith("wilson") for job in found.jobs)
    assert rows["stability"].result == "pass" and rows["stability"].reason == LOCAL_LIMITATION
    swept = scan(face, 300.0, 1e5, ClaimedPhase("FLUID", "FLUID", 0, (0.5, 0.5)))
    least, at_u, witnesses, _ = swept.by_model["FLUID"]
    print(f"\n6.7 sigma {sigma}: search {found.result} ends {[e.end for e in found.ends]}; "
          f"scan {swept.result} least {least!r} at u {at_u} ({witnesses} witnesses)")  # fmt: skip
    assert witnesses == ref["grid_witness_points"]
    if sigma == "0.3":
        assert swept.result == "fail" and _rel(least, _f(ref["grid_least_tm"]), 1e-6)
    else:
        assert swept.result == "pass" and least is not None and least > -1e-8


# -- D7 at a pure solid (STAB1 review should-fix 1) ---------------------------------------------


class _Ice(_Narrow):
    """A binary `single` face with one ideal fluid (ln φ = 0, one root) and the pure solid
    `SOLID(A)`, ln φ_A^S = `ln_phi_s` at every (T, P): at the fluid claim x = (0.5, 0.5),
    d_A = ln 0.5 and the solid's scalar tm* = ln_phi_s − ln 0.5."""

    phase_models = ("FLUID", "SOLID(A)")

    def __init__(self, ln_phi_s: float) -> None:
        super().__init__(1.0)
        self.a, self.ln_phi_s = 0.0, ln_phi_s

    def evaluate(self, phase: str, t: Any, p: Any, n: Any) -> PhaseModelValues:
        if phase == "FLUID":
            return super().evaluate(phase, t, p, n)
        # the fluid's arrays at a composition-free point, the solid's ln φ in place of its own
        found = super().evaluate("FLUID", t, p, np.ones_like(np.asarray(n, dtype=float)))
        ln_phi = np.zeros_like(found.ln_phi.value)
        ln_phi[0, :, 0] = self.ln_phi_s
        zero = np.zeros_like(ln_phi)
        field = type(found.ln_phi)(ln_phi, zero, zero, np.zeros((*ln_phi.shape, 2)))
        return replace(found, phase=phase, ln_phi=field)


@pytest.mark.parametrize(("ln_phi_s", "expected"), [(-2.0, "fail"), (0.0, "pass")])
def test_a_claim_missing_a_precipitating_solid_fails(ln_phi_s: float, expected: str) -> None:
    """ADR 0081 D7 (the search contains every job of the solver's final test): a fluid claim at
    x = (0.5, 0.5) on a face whose pure solid `SOLID(A)` has tm* = ln φ_A^S − ln 0.5 < 0 fails
    `stability` on the solid's scalar job; the same solid at tm* = ln 2 > 0 passes `local`."""
    face = _Ice(ln_phi_s)
    point, entry = _claim(face, "ice", 270.0, 1e5, [("FLUID", 0, (0.5, 0.5))])
    row = _rows(face, point, entry)["stability"]
    found = _search(face, point)
    tm = ln_phi_s - math.log(0.5)
    print(f"\nice ln phi_S {ln_phi_s}: {row.result} {row.value!r} {row.reason}; jobs {found.jobs}")
    assert found.jobs.count("pure_phase[A]") == 1
    assert row.result == expected
    if expected == "fail":
        assert found.witness is not None and found.witness.model == "SOLID(A)"
        assert found.witness.job == "pure_phase[A]" and found.witness.tm == row.value
        assert abs(tm - row.value) <= 1e-15
    else:
        assert row.reason == LOCAL_LIMITATION and row.value is not None
        assert abs(row.value - tm) <= 1e-15


@pytest.mark.parametrize(
    ("reason", "expected"), [("within_tau_beta", "unsupported"), ("stable", "fail")]
)
def test_vs1_wo1_q1_a_witness_against_within_tau_beta(reason: str, expected: str) -> None:
    """VS1-WO1-Q1 (STAB1 review): the solver's `stable` with reason `within_tau_beta` meets a
    retained witness (the face double's precipitating solid): the row is
    `unsupported(within_tau_beta)`, not `fail` and never a pass; a plain `stable` claim fails."""
    face = _Ice(-2.0)
    point, entry = _claim(face, "ice", 270.0, 1e5, [("FLUID", 0, (0.5, 0.5))])
    stated = replace(entry.phase_stability, reason=reason)
    row = _rows(face, point, replace(entry, phase_stability=stated))["stability"]
    print(f"\nwithin_tau_beta, reason {reason}: {row.result} {row.reason}")
    assert row.result == expected
    if expected == "unsupported":
        assert row.reason == "within_tau_beta"


# -- E-VS1-8: canonical claims -----------------------------------------------------------------


@pytest.mark.parametrize("fraction", ["3e-12", "3e-13"])
def test_e_vs1_8_1_an_incipient_slot(fraction: str) -> None:
    face = _wh()
    drum = VS1["drum"]
    t, f = _f(drum["T3"]), _f(fraction)
    vapour, l2 = drum["phases"]["V"], drum["phases"]["L2"]
    big_n, y, x2 = _f(vapour["n_total"]), _x(vapour["x_W"]), _x(l2["x_W"])
    incipient = tuple(f * big_n * xi for xi in x2)
    slots = [
        ("FLUID", _root(face, t, P, y, "vapour"),
         tuple(big_n * yi - a for yi, a in zip(y, incipient, strict=True))),
        ("FLUID.2", _root(face, t, P, x2, "liquid"), incipient),
    ]  # fmt: skip
    point, entry = _claim(face, "v-outlet", t, P, slots)
    rows = _rows(face, point, entry)
    expected = _f(VS1["canonical"][fraction]["equilibrium_row"])
    print(
        f"\n8.1 f = {fraction}: {[rows[r].result for r in ROWS]}; equilibrium "
        f"{rows['equilibrium'].value!r} (ref. {expected!r}); {rows['signature'].reason}"
    )
    assert rows["equilibrium"].value is not None and abs(rows["equilibrium"].value) < 1e-10
    assert _rel(abs(rows["equilibrium"].value), expected, 1e-2)
    others = [rows[r].result for r in ROWS if r != "signature"]
    assert others == ["pass", "pass", "pass", "not_applicable", "pass"]
    if fraction == "3e-12":
        assert rows["signature"].result == "pass"
    else:
        assert rows["signature"].result == "fail"
        assert rows["signature"].reason == "claim_not_canonical(below_tau_beta)"


def test_e_vs1_8_2_a_duplicated_slot() -> None:
    face = _wh()
    point, entry, _ = _drum(face, split_l1=True)
    rows = _rows(face, point, entry)
    print(f"\n8.2: {[rows[r].result for r in ROWS]}; {rows['signature'].reason}")
    assert rows["signature"].result == "fail"
    assert rows["signature"].reason == "claim_not_canonical(duplicate)"
    for row in ("equilibrium", "balance", "spec"):
        assert rows[row].result == "pass", rows[row]


# -- E-VS1-9.4: independence -------------------------------------------------------------------


def test_e_vs1_9_4_the_search_imports_nothing_of_phase() -> None:
    source = (ROOT / "src" / "openflowsheet" / "verify" / "tpd_search.py").read_text("utf-8")
    imported: list[str] = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            imported += [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            imported.append(node.module)
    assert imported and not any(
        name == "openflowsheet.phase" or name.startswith("openflowsheet.phase.")
        for name in imported
    ), imported
