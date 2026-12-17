"""F6-W5b1 task 2 (C2): F6S.A1 on `std.feed` with the sheet method (sheet §4.1, §3's classes).

- FEED-1: (1, 1, 1) mol/s, 300 K, P_r (liquid): the rows at the closed form (R); solved, the
  run `VERIFIED` and ĥ within τ_E/ṁ of −298 149.999 999 999 96 J/kg, the derived T within
  τ_E/(ṁ ĉ_p) of 300 K (S).
- The `h_mass` variant (`thermal_spec: h_mass`, sheet §4.1: FEED-h is ĥ − ĥ_spec = 0, no point,
  no form): not built in `std/feed.py` (F6-WO5's), so a test-only `FeedH` states it (DECISION
  F6-W5b1-2); with ĥ_spec FEED-1's ĥ as a double it gives the same state, ĥ bitwise (B).
- FEED-Z: n_spec = 0: ĥ `+0.0` (B), the stream point `dormant` (T null), the point `feed` never
  evaluated (an instrumented count of the material model's evaluations, 0).
- Mutations (R): a molar ĥ (J/mol, the closed form × M: ÷10) and a dropped L_c (ĥ = +1 850
  J/kg) each fail exactly the row `feed.feed_h`.

- D-S6 (5) at C = 3 (F6-W5b1c, finding F6-W5b1-F1): FEED-1 `VERIFIED`; a two-phase FEED (350 K,
  P_r) `VERIFIED` with `equilibrium` passing, and its negative controls (a per-phase composition
  shifted in the verifier's opening) failing the named rows.

Run with `-s` for the numbers.
"""

from __future__ import annotations

import dataclasses
import json
import struct
from collections import Counter
from collections.abc import Mapping
from decimal import Decimal
from typing import Any, Final

import numpy as np
import pytest
from sheet_method import (
    ROOT,
    SUBSTREAM,
    Sheet,
    certified,
    closed_state,
    ids,
    material,
    pins,
    solve_from,
    start,
    tau_e,
)

from openflowsheet.application.v2_compiled_run import V2Problem
from openflowsheet.material.model import MaterialModel
from openflowsheet.std import common_manifest, declaration, material_port, row_entry, stream
from openflowsheet.std.feed import Feed
from openflowsheet.std.sink import Sink
from openflowsheet.units_v2.types import (
    ContributionV2,
    UnitBinding,
    UnitDeclaration,
    WiringV2,
    algebraic_row,
)
from openflowsheet.verify import v2_certificate
from openflowsheet.verify.stream_point import StreamPointInput, stream_point_checks

REFERENCE: Final = json.loads(
    (ROOT / "docs/derivations/scripts/f6_std_seed_reference.json").read_text(encoding="utf-8")
)["cases"]
H_FEED1: Final = Decimal(REFERENCE["FEED-1"]["h"])
N: Final = (1.0, 1.0, 1.0)
T, P = 300.0, 1e5
SPECIFIC_ENTHALPY: Final = (2, 0, -2, 0, 0, 0, 0)


def _bits(value: float) -> bytes:
    return struct.pack("<d", value)


class FeedH(Feed):
    """Sheet §4.1's `h_mass` variant, test-only: rows `feed_p` (P − p_spec) and `feed_h`
    (ĥ − ĥ_spec, kind `specific_enthalpy`); no point, no form; D8 `feed_spec`."""

    MANIFEST: Final = common_manifest(
        ports=[material_port("outlet", "outlet")],
        parameters=[
            {"name": "h_spec", "quantity_kind": "specific_enthalpy", "structural": False,
             "domain": {"integer": False}, "manipulable": True},
            {"name": "p_spec", "quantity_kind": "pressure", "structural": False,
             "domain": {"min": 0, "integer": False}, "manipulable": True},
        ],
        rows=[
            row_entry("feed_p", "pressure", "P - p_spec = 0"),
            {"id": "feed_h", "accumulation": {"kind": "algebraic"},
             "quantity_kind": "specific_enthalpy", "dimension": list(SPECIFIC_ENTHALPY),
             "statement": "h - h_spec = 0"},
        ],
        reactivation={"outlet": {"kind": "feed_spec"}},
        t_seed=None,
    )  # fmt: skip

    def __init__(self, h_spec: float, p_spec: float) -> None:
        self.h_spec = h_spec
        self.p_spec = p_spec

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        return declaration(self, binding, self.MANIFEST, ("feed_p", "feed_h"))

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: str
    ) -> ContributionV2:
        (outlet,) = wiring.material["outlet"]
        out = stream(outlet)
        h_spec, p_spec = decl.parameters

        def feed_p(x: Mapping[str, Any], o: Any, p: Any, a: Any) -> Any:
            return x[out.pressure] - p[p_spec]

        def feed_h(x: Mapping[str, Any], o: Any, p: Any, a: Any) -> Any:
            return x[out.h] - p[h_spec]

        return ContributionV2(
            rows=(
                algebraic_row("feed_p", feed_p, "pressure", (-1, 1, -2, 0, 0, 0, 0)),
                algebraic_row("feed_h", feed_h, "specific_enthalpy", SPECIFIC_ENTHALPY),
            ),
            parameters=((h_spec, self.h_spec), (p_spec, self.p_spec)),
        )

    def initialize(self, decl: Any, inlets: Any, material: Any) -> Mapping[str, float]:
        return {}


def feed_sheet(feed: Any, n: tuple[float, ...] = N) -> Sheet:
    sheet = Sheet()
    sheet.add(feed, "feed", {"outlet": ["S1"]}, {"t_spec": T, "p_spec": P})
    sheet.add(Sink(), "sink", {"inlet": ["S1"]})
    sheet.specifications.extend(pins(sheet.connections["S1"], n))
    return sheet


def _state(problem: V2Problem, h: float, n: tuple[float, ...] = N) -> dict[str, float]:
    s1 = ids(problem.topology.layouts["S1"])
    values = dict(zip(s1["n"], n, strict=True))
    values.update({s1["h"]: h, s1["P"]: P, "feed~x[feed_t]": T})
    return values


def _rows(problem: V2Problem, h: float) -> dict[str, float]:
    """Each row's |r| / max|term| at FEED-1's state with ĥ = `h` (class R's ratio)."""
    x = np.array([_state(problem, h).get(v, 0.0) for v in problem.variable_ids])
    for point in problem.compiled.points:
        problem.model.open(point, problem.point_inputs(point, x))
    terms = {"feed.feed_p": P, "feed.feed_h": 0.3 * abs(float(H_FEED1)), "feed.tie_feed_t": T}
    return {
        row: abs(r) / terms.get(row, 1.0)
        for row, r in zip(problem.row_ids, problem.residual(x), strict=True)
    }


def test_f6s_a1_feed1_rows_at_the_closed_form() -> None:
    problem = feed_sheet(Feed(T, P)).problem()
    assert abs(closed_state(N, T, P).h - H_FEED1) <= Decimal("1e-20") * abs(H_FEED1)
    found = _rows(problem, float(H_FEED1))
    print(f"\nFEED-1 rows |r|/max|term|: {found}")
    assert max(found.values()) <= 1e-12


def _solved(feed: Any, h0: float, n: tuple[float, ...] = N) -> tuple[Sheet, V2Problem, Any]:
    sheet = feed_sheet(feed, n)
    problem = sheet.problem()
    result = solve_from(problem, start(problem, _state(problem, h0, n)))
    return sheet, problem, result


def _feed1() -> tuple[V2Problem, Any, Any]:
    sheet, problem, result = _solved(Feed(T, P), 0.0)
    assert result.outcome == "CONVERGED", result.message
    return problem, result, certified(sheet, problem, result)


def _phase_checks(certificate: Any) -> dict[str, tuple[str, Any, str]]:
    """D-S6 (5)'s checks at `feed#feed`: id suffix -> (result, value, reason)."""
    head = "phase_admissibility.feed#feed."
    return {
        c.id.removeprefix(head): (c.result, getattr(c, "value", None), c.reason)
        for c in certificate.certificate.checks
        if c.id.startswith(head)
    }


def test_f6s_a1_feed1_solves_to_the_closed_form() -> None:
    """(S) on ĥ and T; every D-S6 check passes or is `not_applicable`, the phase check at
    `feed#feed` on the opening's per-phase compositions (finding F6-W5b1-F1, closed by
    F6-W5b1c)."""
    problem, result, certificate = _feed1()
    h = problem.at(ids(problem.topology.layouts["S1"])["h"], result.x)
    mdot = 0.1 * sum(N)
    tau = tau_e(N)
    (s1,) = certificate.stream_points
    other = [
        c for c in certificate.certificate.checks if c.result not in ("pass", "not_applicable")
    ]
    phase = _phase_checks(certificate)
    print(
        f"\nFEED-1: {result.outcome} in {len(result.attempts)} attempt(s); "
        f"{certificate.certificate.verification_status}; h {h!r} J/kg (|d| "
        f"{abs(Decimal(h) - H_FEED1):.3e}, tau_E/mdot {tau / mdot:.3e}); T {s1.temperature!r} K "
        f"{s1.signature}; phase checks {phase}"
    )
    assert abs(Decimal(h) - H_FEED1) <= Decimal(tau / mdot)
    assert abs(s1.temperature - T) <= tau / (mdot * 1000.0)
    assert s1.signature == ("LIQUID",)
    assert other == []
    assert {k: r for k, (r, _, _) in phase.items()} == {
        "signature": "pass",
        "amounts": "pass",
        "balance": "pass",
        "equilibrium": "not_applicable",
        "spec": "not_applicable",
        "stability": "pass",
    }


def test_f6s_a1_feed1_is_verified() -> None:
    _, _, certificate = _feed1()
    assert certificate.certificate.verification_status == "VERIFIED"


#: A two-phase FEED (sheet §2's TP point at 350 K, P_r: β 0.101 368 723 426 728 7, F6-W5b1 C1).
T_2PH: Final = 350.0


def _feed_2ph() -> tuple[Sheet, V2Problem, Any]:
    sheet = Sheet()
    sheet.add(Feed(T_2PH, P), "feed", {"outlet": ["S1"]}, {"t_spec": T_2PH, "p_spec": P})
    sheet.add(Sink(), "sink", {"inlet": ["S1"]})
    sheet.specifications.extend(pins(sheet.connections["S1"], N))
    problem = sheet.problem()
    values = {**_state(problem, 0.0), "feed~x[feed_t]": T_2PH}
    result = solve_from(problem, start(problem, values))
    assert result.outcome == "CONVERGED", result.message
    return sheet, problem, result


#: Negative controls on the verifier's per-phase compositions (VAPOR, LIQUID), δ = 1e-3 mol/s:
#: `swap` moves δ of W to the vapour and δ of HO to the liquid (each phase's total and each
#: component's total kept: only `equilibrium` can see it); `drop` removes δ of W from the liquid.
DELTA: Final = 1e-3
SHIFTS: Final = {
    "swap": (((DELTA, 0.0, -DELTA), (-DELTA, 0.0, DELTA)), {"equilibrium"}),
    "drop": (((0.0, 0.0, 0.0), (-DELTA, 0.0, 0.0)), {"balance", "equilibrium"}),
}


@pytest.mark.parametrize("shift", [None, *SHIFTS])
def test_f6s_a1_two_phase_feed_phase_check(
    shift: str | None, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The two-phase FEED `VERIFIED` with every phase check passing; a shifted per-phase
    composition handed to the verifier fails the rows `SHIFTS` names, the run `FAILED`."""
    sheet, problem, result = _feed_2ph()
    if shift is not None:
        moved, _ = SHIFTS[shift]
        # ADR 0081 D1: the verifier judges the captured claim, so the shift moves the claim
        # (it moved the verifier's own `verify:` point's amounts before WO-VS1-2)
        capture = v2_certificate._Verifier.capture

        def shifted(verifier: Any) -> Any:
            claims = capture(verifier)
            return {
                point: claim
                if isinstance(claim, str)
                else dataclasses.replace(
                    claim,
                    slots=tuple(
                        dataclasses.replace(
                            slot, n=tuple(a + d for a, d in zip(slot.n, dx, strict=True))
                        )
                        for slot, dx in zip(claim.slots, moved, strict=True)
                    ),
                )
                for point, claim in claims.items()
            }

        monkeypatch.setattr(v2_certificate._Verifier, "capture", shifted)
    certificate = certified(sheet, problem, result)
    phase = _phase_checks(certificate)
    print(f"\nFEED 350 K ({shift}): {certificate.certificate.verification_status}; {phase}")
    failing = {k for k, (r, _, _) in phase.items() if r == "fail"}
    if shift is None:
        assert certificate.certificate.verification_status == "VERIFIED"
        assert phase["equilibrium"][0] == "pass"
        assert failing == set()
    else:
        assert certificate.certificate.verification_status == "FAILED"
        assert failing == SHIFTS[shift][1]
    assert phase["signature"][0] == "pass"


def test_f6s_a1_the_h_mass_variant_gives_the_same_state_bitwise() -> None:
    _, tp, by_t = _solved(Feed(T, P), 0.0)
    sheet, problem, by_h = _solved(FeedH(float(H_FEED1), P), 0.0)
    assert by_h.outcome == "CONVERGED", by_h.message
    h_t = tp.at(ids(tp.topology.layouts["S1"])["h"], by_t.x)
    h_h = problem.at(ids(problem.topology.layouts["S1"])["h"], by_h.x)
    certificate = certified(sheet, problem, by_h)
    print(
        f"\nh_mass variant: h {h_h!r} (T variant {h_t!r}); "
        f"{certificate.certificate.verification_status}"
    )
    assert _bits(h_h) == _bits(float(H_FEED1))
    assert certificate.certificate.verification_status == "VERIFIED"


@pytest.fixture
def evaluations(monkeypatch: pytest.MonkeyPatch) -> Counter[str]:
    """Every evaluation a material model runs past its dormant shortcut, by point id."""
    found: Counter[str] = Counter()
    for name in ("_evaluate", "_evaluate_open"):
        original = getattr(MaterialModel, name)

        def spy(self: MaterialModel, point: Any, *args: Any, _o: Any = original) -> Any:
            found[getattr(point, "point_id", None) or str(point)] += 1
            return _o(self, point, *args)

        monkeypatch.setattr(MaterialModel, name, spy)
    return found


def test_f6s_a1_feed_z_dormant(evaluations: Counter[str]) -> None:
    """ĥ `+0.0`; D-S6 (6) on S1 `not_applicable` (`ZERO_FLOW`: T null); `feed#feed` never
    evaluated by the solve nor by the stream check."""
    zero = (0.0, 0.0, 0.0)
    _, problem, result = _solved(Feed(T, P), -3.0e5, zero)
    assert result.outcome == "CONVERGED", result.message
    s1 = ids(problem.topology.layouts["S1"])
    h = problem.at(s1["h"], result.x)
    at = {v: problem.at(v, result.x) for v in problem.variable_ids}
    checks, points = stream_point_checks(
        material(),
        [StreamPointInput("S1", tuple(at[v] for v in s1["n"]), h, at[s1["P"]], SUBSTREAM)],
    )
    (check,) = checks
    print(
        f"\nFEED-Z: {result.outcome} in {len(result.attempts)} attempt(s); h {h!r}; "
        f"stream_point.S1 {check.result} {check.reason}; evaluations {dict(evaluations)}; "
        f"signature {problem.model.signature('feed#feed')}, "
        f"opened dormant {problem.model.opened_dormant('feed#feed')}"
    )
    assert _bits(h) == _bits(0.0)
    assert (check.result, check.reason) == ("not_applicable", "ZERO_FLOW")
    assert points == ()
    assert evaluations["feed#feed"] == 0
    assert problem.model.opened_dormant("feed#feed")


def _feed_z_certificate(evaluations: Counter[str]) -> Any:
    sheet, problem, result = _solved(Feed(T, P), -3.0e5, (0.0, 0.0, 0.0))
    assert result.outcome == "CONVERGED", result.message
    certificate = certified(sheet, problem, result)
    print(
        f"\nFEED-Z certificate: {certificate.certificate.verification_status}; "
        f"{[(c.id, c.result, c.reason) for c in certificate.certificate.checks]}; "
        f"evaluations {dict(evaluations)}"
    )
    return certificate


def test_f6s_a1_feed_z_dormant_row(evaluations: Counter[str]) -> None:
    """F6S.A1 FEED-Z: the dormant point has no phase-report entry (D6: null in reports), the
    certificate reads the declared rows (DECISION F6-W5b1c-4) and records the dormant point's
    D-S6 (5) row `not_applicable(ZERO_FLOW)` without opening it (ruling LINE07-W5b1c-F1); no
    point is evaluated (solve and certificate). Every check passes or is `not_applicable`, and
    check (8) screens the opened system (ruling LINE07-F6-cert R6) with no limitation."""
    certificate = _feed_z_certificate(evaluations)
    checks = {c.id: c for c in certificate.certificate.checks}
    row = checks["phase_admissibility.feed#feed"]
    assert (row.result, row.reason) == ("not_applicable", "ZERO_FLOW")
    other = {
        (c.id, c.result, c.reason)
        for c in certificate.certificate.checks
        if c.result not in ("pass", "not_applicable")
    }
    assert other == set()
    assert certificate.certificate.limitations == ()
    assert sum(evaluations.values()) == 0


def test_f6s_a1_feed_z_certifies(evaluations: Counter[str]) -> None:
    certificate = _feed_z_certificate(evaluations)
    assert certificate.certificate.verification_status == "VERIFIED"


def test_f6s_a1_feed_z_negative_control_takes_no_dormant_path() -> None:
    """Ruling LINE07-W5b1c-F1's control: FEED-Z's solved state with one amount 1e-300 (not
    0.0) in the verifier's `x`. The point is not dormant, so its D-S6 (5) row is not the
    dormant `not_applicable(ZERO_FLOW)`: the verifier opens it and, the solve having found
    it dormant, finds no phase-report entry (`unsupported`)."""
    sheet, problem, result = _solved(Feed(T, P), -3.0e5, (0.0, 0.0, 0.0))
    assert result.outcome == "CONVERGED", result.message
    x = np.array(result.x, dtype=float)
    x[problem.variable_ids.index(ids(sheet.connections["S1"])["n"][0])] = 1e-300
    certificate = certified(sheet, problem, dataclasses.replace(result, x=x))
    row = {c.id: c for c in certificate.certificate.checks}["phase_admissibility.feed#feed"]
    print(f"\n1e-300 control: phase_admissibility.feed#feed {row.result} {row.reason!r}")
    assert (row.result, row.reason) == ("unsupported", "no phase_report entry")
    assert certificate.certificate.verification_status != "VERIFIED"


@pytest.mark.parametrize(
    ("mutation", "h"),
    [("molar", float(H_FEED1) * 0.1), ("dropped_latent", 1850.0)],
)
def test_f6s_a1_mutations_fail_their_row(mutation: str, h: float) -> None:
    problem = feed_sheet(Feed(T, P)).problem()
    found = _rows(problem, h)
    failing = sorted(row for row, ratio in found.items() if ratio > 1e-12)
    print(f"\n{mutation}: h {h!r}: failing {failing} ({found['feed.feed_h']:.3e})")
    assert failing == ["feed.feed_h"]
