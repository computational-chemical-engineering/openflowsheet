"""W3-WO6c and W3-WO6d: the Seider VCM case's grader
(`docs/derivations/W3-seider-vcm-registration.md` §5 to §10).

    from vcm_grade import observe, grade_a, book_cells, check_a13, grade, grade_refusal, ledger_row

`observe` reads what the (a) assertions need from one public-route run (the route's
`V2CompiledRun`, the bundle's `run-evidence.json`, the solve's wall time, the policy it ran under
and the committed revision); `grade_a` evaluates VCM.A1 to A12, A14, A15 and A16 against
`benchmarks/w3/reference.json` with §6's tolerances, one `Check` each (its worst value against its
tolerance). `book_cells` gives VCM.A13's 160 Table 2.7 cells in the book's units against §6 (b)'s
tolerances, and `check_a13` their §9 `b_mismatch` rows. `grade` turns the checks, A13's rows and
A18's replay verdict into §8's outcome (`refused | failed | mismatch | verified`), the reason code
and §9's `a_failed` and `b_mismatch`; `grade_refusal` grades a typed refusal (no comparison is
made); `ledger_row` is §9's JSON row. A18 (the wheel replay) is
`scripts/slice_e2e.py --case w3-seider-vcm`'s S-5 verdict (W3-WO7; `A18_NOT_BUILT` stands for
"not run"). No outcome is `verified` or `mismatch` while A13 or A18 is missing
(`IncompleteGradeError`), and an (a) assertion that was not evaluated counts as missed (§10:
never a pass).
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any, Final, Literal

import yaml

ROOT: Final = Path(__file__).resolve().parents[2]
W3: Final = ROOT / "benchmarks" / "w3"
CASE: Final = "w3-seider-vcm"
IDS: Final = ("C2H4", "Cl2", "EDC", "VC", "HCl")
SUBSTREAM: Final = "mixed"
STREAMS: Final = tuple(range(1, 17))
#: §6's (a) tolerances (§7's column): component flows (1e-9 n_F), totals and mass, P, T, β (and
#: stream 13's x, y), duties (relative, plus the unit's τ_E); §8's solve wall budget.
FLOW_ABS: Final = 2.016e-7
TOTAL_REL: Final = 1e-9
P_REL: Final = 1e-9
T_REL: Final = 1e-8
BETA_ABS: Final = 1e-8
DUTY_REL: Final = 1e-8
WALL_S: Final = 300.0
#: The single-phase amount against Σ n (summation roundoff only) and n·ĥ against the reference's
#: n·h, which tells a liquid root from a vapour one (DECISION W3-WO5-4).
AMOUNT_REL: Final = 1e-12
ROOT_REL: Final = 1e-8
SPECIFIED_T: Final = (1, 2, 3, 6, 7, 8, 9, 16)
PURE_SATURATED: Final = (11, 14, 15)
DUTIES: Final = ("E-101", "V-100", "E-103", "E-108", "T-100", "T-101")
HEAT_DATUM: Final = frozenset(
    {
        ("R-100", "C2H4"),
        ("R-100", "Cl2"),
        ("R-100", "EDC"),
        ("F-100", "EDC"),
        ("F-100", "HCl"),
        ("F-100", "VC"),
    }
)
#: §8's start: the tear seed at stream 16 (pure EDC at n_F, 90 C, 4.8 atm).
START: Final = {"S16@mixed~n[EDC]": 201.59660888888889, "S16~T": 363.15, "S16~P": 486360.0}
#: §8's grade: every (a) assertion (A13 is (b); A17 grades the harness, not a run).
A_IDS: Final = tuple(f"VCM.A{k}" for k in (*range(1, 13), 14, 15, 16, 18))
#: §8 and §10's typed refusal codes (the code's head, before any parenthesis).
REFUSALS: Final = frozenset(
    {
        "unsupported",
        "construct_unavailable",
        "out_of_domain",
        "missing_parameter",
        "references_invalid",
        "specification_missing",
    }
)
B_ROW: Final = ("stream", "quantity", "book", "ours", "tol")
#: A18's input until W3-WO7 builds the wheel replay (DECISION W3-WO6c-1: no outcome without it).
A18_NOT_BUILT: Final = "not_yet_built(W3-WO7)"
#: §2's exact conversions to Table 2.7's units: 1 atm, 0 C, 1 lbmol/h and 1 lb/h in SI.
ATM_PA: Final = Decimal(101325)
ZERO_C_K: Final = Decimal("273.15")
LBMOL_H: Final = Decimal("453.59237") / 3600
LB_H: Final = Decimal("0.45359237") / 3600
#: §6 (b)'s tolerances for the computed temperatures (4, 5, 10 to 15) live in `tolerances_b`;
#: the specified T and every P are the book's own inputs, compared at (a)'s relative tolerance
#: (DECISION W3-WO6d-1).
COMPUTED_T: Final = (4, 5, 10, 11, 12, 13, 14, 15)


class IncompleteGradeError(ValueError):
    """The (a) half passed but A13 or A18 was not supplied: no outcome can be given yet."""


@dataclass(frozen=True)
class Observed:
    """What the (a) assertions read of one run: the state, each connection's derived (T,
    signature, amounts) by the verifier, stream 13's (β, x_VC, y_VC) from its re-flash, each
    unit's τ_E, the failing stream points, the run-evidence notices, the certificate's text, the
    solve's outcome, attempts' iterations and wall, the policy check and the start seed."""

    state: Mapping[str, float]
    points: Mapping[str, Any]
    stream13: Mapping[str, float]
    tau: Mapping[str, float]
    unevaluated: tuple[str, ...]
    notices: tuple[Mapping[str, Any], ...]
    certificate_text: str
    outcome: str
    iterations: tuple[int, ...]
    wall_s: float
    policy_capped: bool
    start: Mapping[str, float]


@dataclass(frozen=True)
class Check:
    """One (a) assertion: its id, the worst value, the tolerance, the verdict and the cell."""

    id: str
    worst: float
    tolerance: float
    passed: bool
    detail: str


@dataclass(frozen=True)
class Grade:
    """§8's outcome of one run, its reason code and §9's `a_failed` and `b_mismatch`."""

    outcome: Literal["refused", "failed", "mismatch", "verified"]
    reason: str | None
    a_failed: tuple[str, ...]
    b_mismatch: tuple[Mapping[str, Any], ...]


def load_reference() -> dict[str, Any]:
    return json.loads((W3 / "reference.json").read_text(encoding="utf-8"))


def _rows(reference: Mapping[str, Any]) -> dict[int, Mapping[str, Any]]:
    return {int(s["stream"]): s for s in reference["streams"]}


# -- observing a run --------------------------------------------------------------------------


def _amounts(state: Mapping[str, float], stream: int) -> tuple[float, ...]:
    return tuple(state[f"S{stream}@{SUBSTREAM}~n[{c}]"] for c in IDS)


def stream13(model: Any, state: Mapping[str, float]) -> dict[str, float]:
    """Stream 13's (β, x_VC, y_VC): the verifier's re-flash (ADR 0081 D5 (c)) at the run's (n, ĥ,
    P) of S13, its two slots' amounts; the vapour is the VC-richer slot (VC is the lighter of the
    two components present). The verifier is imported here, not at the top: the grader is loaded
    by `scripts/slice_e2e.py --case w3-seider-vcm` outside the tree under test, and only the
    worker that observes a run imports `openflowsheet` (the wheel's)."""
    from openflowsheet.verify.stream_point import StreamPointInput, reflash

    inputs = StreamPointInput("S13", _amounts(state, 13), state["S13~h"], state["S13~P"], SUBSTREAM)
    _, evaluation, _ = reflash(model, inputs)
    slots = [tuple(n) for n in evaluation.phase_amounts]
    if len(slots) != 2:
        return {"beta": float(len(slots) == 1), "x_VC": float("nan"), "y_VC": float("nan")}
    vc = IDS.index("VC")
    liquid, vapour = sorted(slots, key=lambda n: n[vc] / sum(n))
    total = sum(liquid) + sum(vapour)
    return {
        "beta": sum(vapour) / total,
        "x_VC": liquid[vc] / sum(liquid),
        "y_VC": vapour[vc] / sum(vapour),
    }


def observe(
    run: Any,
    evidence: Mapping[str, Any],
    wall_s: float,
    policy_capped: bool,
    revision: Mapping[str, Any],
) -> Observed:
    """The `Observed` of one converged public-route run (`run` is the route's `V2CompiledRun`;
    `policy_capped`: it ran under the registered policy's caps, no case override)."""
    certificate = run.certificate.as_document()
    state = run.state()
    (hint,) = (c["initialization_hint"] for c in revision["connections"] if c["id"] == "S16")
    return Observed(
        state=state,
        points={p.connection: p for p in run.certified.stream_points},
        stream13=stream13(run.problem.model, state),
        tau={
            c["subject"]: float(c["tolerance"])
            for c in certificate["checks"]
            if c["category"] == "energy_balance"
        },
        unevaluated=tuple(
            c["subject"]
            for c in certificate["checks"]
            if c["id"].startswith("stream_point.") and c["result"] != "pass"
        ),
        notices=tuple(evidence["notices"]),
        certificate_text=json.dumps(certificate),
        outcome=run.result.outcome,
        iterations=tuple(a.iterations for a in run.result.attempts),
        wall_s=wall_s,
        policy_capped=policy_capped,
        start={name: float(q["value"]) for name, q in hint.items()},
    )


# -- the (a) assertions -----------------------------------------------------------------------


def _relative(value: float, reference: str) -> float:
    expected = Decimal(reference)
    return float(abs(Decimal(value) - expected) / abs(expected))


def _absolute(value: float, reference: str) -> float:
    return float(abs(Decimal(value) - Decimal(reference)))


def _worst(identifier: str, errors: Mapping[str, float], tolerance: float) -> Check:
    """The check over `errors` (cell -> error): the largest error against `tolerance`; a NaN or a
    missing cell fails."""
    if not errors:
        return Check(identifier, float("nan"), tolerance, False, "no cell evaluated")
    cell = max(errors, key=lambda k: (errors[k] != errors[k], errors[k]))
    worst = errors[cell]
    return Check(identifier, worst, tolerance, worst <= tolerance, cell)


def _temperatures(
    identifier: str, observed: Observed, rows: Mapping[int, Any], streams: Sequence[int]
) -> Check:
    errors = {}
    for stream in streams:
        point = observed.points.get(f"S{stream}")
        errors[f"T{stream}"] = (
            float("nan") if point is None else _relative(point.temperature, rows[stream]["T_K"])
        )
    return _worst(identifier, errors, T_REL)


def check_a1(observed: Observed, reference: Mapping[str, Any]) -> Check:
    """VCM.A1: the 80 component flows, each within 2.016e-7 mol/s (zeros included)."""
    errors = {
        f"S{s}.{c}": _absolute(observed.state[f"S{s}@{SUBSTREAM}~n[{c}]"], row["n_mol_s"][c])
        for s, row in _rows(reference).items()
        for c in IDS
    }
    return _worst("VCM.A1", errors, FLOW_ABS)


def check_a2(observed: Observed, reference: Mapping[str, Any]) -> Check:
    """VCM.A2: n_EDC at 7, 15 and 16 (the recycle) within 2.016e-7 mol/s of the closed form; one
    EO solve, no tear residual (the tear is a seed only)."""
    expected = _rows(reference)[16]["n_mol_s"]["EDC"]
    errors = {
        f"S{s}.EDC": _absolute(observed.state[f"S{s}@{SUBSTREAM}~n[EDC]"], expected)
        for s in (7, 15, 16)
    }
    return _worst("VCM.A2", errors, FLOW_ABS)


def check_a3(observed: Observed, reference: Mapping[str, Any]) -> Check:
    """VCM.A3: Σ n and Σ n M (the registered M) of each stream, within 1e-9 relative."""
    masses = {c: float(reference["inputs"]["registered"][c]["M"]) for c in IDS}
    errors = {}
    for s, row in _rows(reference).items():
        n = _amounts(observed.state, s)
        errors[f"S{s}.n_tot"] = _relative(sum(n), row["n_tot_mol_s"])
        mass = sum(amount * masses[c] for amount, c in zip(n, IDS, strict=True))
        errors[f"S{s}.mass"] = _relative(mass, row["mass_kg_s"])
    return _worst("VCM.A3", errors, TOTAL_REL)


def check_a4(observed: Observed, reference: Mapping[str, Any]) -> Check:
    """VCM.A4: P of each stream within 1e-9 relative (stream 4 the mixer's first inlet's)."""
    errors = {
        f"P{s}": _relative(observed.state[f"S{s}~P"], row["P_Pa"])
        for s, row in _rows(reference).items()
    }
    return _worst("VCM.A4", errors, P_REL)


def check_a5(observed: Observed, reference: Mapping[str, Any]) -> Check:
    """VCM.A5: T of the 8 specified streams within 1e-8 relative."""
    return _temperatures("VCM.A5", observed, _rows(reference), SPECIFIED_T)


def check_a6(observed: Observed, reference: Mapping[str, Any]) -> Check:
    """VCM.A6: T11, T14, T15 (pure dew and bubble points) within 1e-8 relative."""
    return _temperatures("VCM.A6", observed, _rows(reference), PURE_SATURATED)


def check_a7(observed: Observed, reference: Mapping[str, Any]) -> Check:
    """VCM.A7: T12 (the VC/EDC bubble point at 12 atm) within 1e-8 relative."""
    return _temperatures("VCM.A7", observed, _rows(reference), (12,))


def check_a8(observed: Observed, reference: Mapping[str, Any]) -> Check:
    """VCM.A8: stream 13's T (1e-8 relative) and β, x_VC, y_VC (1e-8 absolute); the check holds
    the worst of the four, each over its own tolerance (so its tolerance is 1)."""
    row = _rows(reference)[13]
    temperature = _temperatures("T", observed, {13: row}, (13,)).worst
    found = observed.stream13
    errors = {
        "T13": temperature / T_REL,
        "beta13": _absolute(found["beta"], row["beta"]) / BETA_ABS,
        "x_VC13": _absolute(found["x_VC"], reference["stream13"]["x_VC"]) / BETA_ABS,
        "y_VC13": _absolute(found["y_VC"], reference["stream13"]["y_VC"]) / BETA_ABS,
    }
    return _worst("VCM.A8", errors, 1.0)


def check_a9(observed: Observed, reference: Mapping[str, Any]) -> Check:
    """VCM.A9: T4 and T10 within 1e-8 relative."""
    return _temperatures("VCM.A9", observed, _rows(reference), (4, 10))


def _duty_error(observed: Observed, unit: str, variable: str, reference: str) -> float:
    """|Q − Q_ref| over its bound 1e-8 |Q_ref| + τ_E(unit)."""
    bound = DUTY_REL * abs(float(reference)) + observed.tau.get(unit, float("nan"))
    return _absolute(observed.state[f"{unit}~{variable}"], reference) / bound


def check_a10(observed: Observed, reference: Mapping[str, Any]) -> Check:
    """VCM.A10: T5 (1e-8 relative) and P-100's work (1e-8 relative + τ_E), each over its bound."""
    temperature = _temperatures("T", observed, _rows(reference), (5,)).worst
    errors = {
        "T5": temperature / T_REL,
        "P-100_work": _duty_error(
            observed, "P-100", "W[work]", reference["duties_W"]["P-100_work"]
        ),
    }
    return _worst("VCM.A10", errors, 1.0)


def _single_phase_error(observed: Observed, row: Mapping[str, Any], masses: Any) -> float:
    """n·ĥ's relative error against the reference's n·h (which tells the root, DECISION
    W3-WO5-4) when the stream point opens one labelled phase holding Σ n; +inf otherwise."""
    stream = int(row["stream"])
    point = observed.points.get(f"S{stream}")
    if point is None or row["beta"] not in ("0", "1") or len(point.signature) != 1:
        return float("inf")
    n = _amounts(observed.state, stream)
    ((_, amount),) = point.amounts
    if abs(amount - sum(n)) > AMOUNT_REL * sum(n):
        return float("inf")
    mass = sum(a * masses[c] for a, c in zip(n, IDS, strict=True))
    flow = Decimal(row["h_J_mol"]) * Decimal(row["n_tot_mol_s"])
    return _relative(observed.state[f"S{stream}~h"] * mass, str(flow))


def check_a11(observed: Observed, reference: Mapping[str, Any]) -> Check:
    """VCM.A11: the 15 single-phase streams: one labelled phase holding the whole amount (β exact
    0 or 1) on the reference's root (n·ĥ within 1e-8 relative); streams 8 and 10 are among them
    although within 14.3 K and 1.2 atm of a boundary (`margins`; their loss is a miss)."""
    masses = {c: float(reference["inputs"]["registered"][c]["M"]) for c in IDS}
    rows = _rows(reference)
    errors = {f"S{s}": _single_phase_error(observed, rows[s], masses) for s in STREAMS if s != 13}
    margins = reference["margins"]
    near = float(margins["s8_superheat_K"]) < 14.4 and (
        float(rows[10]["P_Pa"]) / float(reference["inputs"]["atm_Pa"])
        - float(margins["s10_bubble_P_atm_at_liquid_T"])
        < 1.25
    )
    if not near:
        errors["margins"] = float("inf")
    return _worst("VCM.A11", errors, ROOT_REL)


def check_a12(observed: Observed, reference: Mapping[str, Any]) -> Check:
    """VCM.A12: the six duties, each within 1e-8 relative + τ_E (each error over its bound)."""
    duties = reference["duties_W"]
    errors = {u: _duty_error(observed, u, "Q[duty]", duties[u]) for u in DUTIES}
    return _worst("VCM.A12", errors, 1.0)


def check_a14(observed: Observed, reference: Mapping[str, Any]) -> Check:
    """VCM.A14: exactly the six `reaction_heat_datum` notices, none in the certificate, and no
    R-100 or F-100 duty in `duties_W`. The worst is the number of faults."""
    found = [
        (n["params"]["instance"], n["params"]["component"])
        for n in observed.notices
        if n["code"] == "reaction_heat_datum"
    ]
    faults = [
        len(found) != len(HEAT_DATUM) or set(found) != HEAT_DATUM,
        "reaction_heat_datum" in observed.certificate_text,
        any(k.startswith(("R-100", "F-100")) for k in reference["duties_W"]),
    ]
    return Check("VCM.A14", float(sum(faults)), 0.0, not any(faults), f"notices {sorted(found)}")


def check_a15(observed: Observed, reference: Mapping[str, Any]) -> Check:
    """VCM.A15: `benchmarks/w3/components.yaml` equals `inputs` (float equality), every parameter
    flagged `derived` (`tests/w3/test_w3_records.py` holds the full check)."""
    del observed
    document = yaml.safe_load((W3 / "components.yaml").read_text(encoding="utf-8"))
    inputs = reference["inputs"]
    names = {"M": None, "Tc": "critical_temperature", "Pc": "critical_pressure"}
    names["w"] = "acentric_factor"
    faults = []
    for record in document["components"]:
        ident, parameters = record["id"], record["parameters"]
        registered = inputs["registered"][ident]
        for key, name in names.items():
            value = record["molecular_weight"] if name is None else parameters[name]
            faults += [f"{ident}.{key}"] * (value["value"] != float(registered[key]))
        cp = [parameters[f"ideal_gas_cp_b{k}"]["value"] for k in range(5)]
        faults += [f"{ident}.cp"] * (cp != [float(b) for b in inputs["cp_b0_b4"][ident]])
        faults += [
            f"{ident}.{name}"
            for name, p in parameters.items()
            if not p["provenance"].startswith("derived")
        ]
    return Check("VCM.A15", float(len(faults)), 0.0, not faults, f"faults {faults}")


def check_a16(observed: Observed, reference: Mapping[str, Any]) -> Check:
    """VCM.A16: converged from §8's start under the registered policy's caps inside 300 s; the
    worst is the solve's wall (s)."""
    del reference
    faults = [
        observed.outcome != "CONVERGED",
        observed.start != START,
        not observed.policy_capped,
        bool(observed.unevaluated),
    ]
    detail = f"iterations {list(observed.iterations)}, wall {observed.wall_s:.1f} s"
    passed = not any(faults) and observed.wall_s <= WALL_S
    return Check("VCM.A16", observed.wall_s, WALL_S, passed, detail)


CHECKS: Final = (
    check_a1,
    check_a2,
    check_a3,
    check_a4,
    check_a5,
    check_a6,
    check_a7,
    check_a8,
    check_a9,
    check_a10,
    check_a11,
    check_a12,
    check_a14,
    check_a15,
    check_a16,
)


def grade_a(observed: Observed, reference: Mapping[str, Any]) -> tuple[Check, ...]:
    """VCM.A1 to A12, A14, A15, A16 on `observed` (A18 is the replay's, `grade`'s input)."""
    return tuple(check(observed, reference) for check in CHECKS)


# -- VCM.A13: Table 2.7 (the (b) half) ---------------------------------------------------------


@dataclass(frozen=True)
class Cell:
    """One Table 2.7 cell in the book's units (C, atm, lbmol/h, lb/h; vf the molar β): the
    printed value, ours converted exactly (§2), the §6 (b) tolerance; `ours` is NaN where the run
    gives no value (a stream point that failed, a single phase off the reference's root)."""

    stream: int
    quantity: str
    book: float
    ours: float
    tol: float

    @property
    def inside(self) -> bool:
        return abs(self.ours - self.book) <= self.tol

    def row(self) -> dict[str, Any]:
        """§9's `b_mismatch` row (a NaN `ours` is null)."""
        ours = None if self.ours != self.ours else self.ours
        values = (self.stream, self.quantity, self.book, ours, self.tol)
        return dict(zip(B_ROW, values, strict=True))


def _temperature_cell(observed: Observed, stream: int, book: float, band: float) -> Cell:
    point = observed.points.get(f"S{stream}")
    if point is None:
        return Cell(stream, "T", book, float("nan"), band)
    ours = Decimal(point.temperature) - ZERO_C_K
    tol = band if stream in COMPUTED_T else T_REL * float(Decimal(book) + ZERO_C_K)
    return Cell(stream, "T", book, float(ours), tol)


def _vf_cell(
    observed: Observed, row: Mapping[str, Any], masses: Any, book: float, band: float
) -> Cell:
    """Stream 13: the re-flash's β within `band`; the others: the phase identity, ours being the
    reference's β (0 or 1) when the run is on its root (A11's identification), else NaN."""
    stream = int(row["stream"])
    if stream == 13:
        return Cell(stream, "vf", book, observed.stream13["beta"], band)
    on_root = _single_phase_error(observed, row, masses) <= ROOT_REL
    return Cell(stream, "vf", book, float(row["beta"]) if on_root else float("nan"), 0.0)


def book_cells(observed: Observed, reference: Mapping[str, Any]) -> tuple[Cell, ...]:
    """VCM.A13's 160 cells, stream by stream: T, P, vf, molar total, mass, the five component
    flows (§5's classes), each against §6 (b)'s tolerance (`tolerances_b`)."""
    book, bands = reference["book"], reference["tolerances_b"]
    masses = {c: float(reference["inputs"]["registered"][c]["M"]) for c in IDS}
    cells: list[Cell] = []
    for stream, row in _rows(reference).items():
        k = stream - 1
        n = _amounts(observed.state, stream)
        mass = sum(a * masses[c] for a, c in zip(n, IDS, strict=True))
        pressure = float(book["P_atm"][k])
        cells += [
            _temperature_cell(observed, stream, float(book["T_C"][k]), float(bands["T_K"])),
            Cell(
                stream,
                "P",
                pressure,
                float(Decimal(observed.state[f"S{stream}~P"]) / ATM_PA),
                P_REL * pressure,
            ),
            _vf_cell(observed, row, masses, float(book["vf"][k]), float(bands["vf_two_phase"])),
        ]
        molar = float(bands["molar_lbmol_h"])
        flows = [("n_tot", float(book["molar_lbmol_h"][k]), sum(n), molar)]
        flows.append(("mass", float(book["mass_lb_h"][k]), mass, float(bands["mass_lb_h"])))
        flows += [
            (f"n[{c}]", float(book["comp_lbmol_h"][c][k]), a, molar)
            for a, c in zip(n, IDS, strict=True)
        ]
        for quantity, printed, si, tol in flows:
            unit = LB_H if quantity == "mass" else LBMOL_H
            cells.append(Cell(stream, quantity, printed, float(Decimal(si) / unit), tol))
    return tuple(cells)


def check_a13(cells: Sequence[Cell]) -> list[dict[str, Any]]:
    """VCM.A13: §9's `b_mismatch`, one row per cell outside its tolerance (empty: all inside)."""
    return [c.row() for c in cells if not c.inside]


# -- the outcome ------------------------------------------------------------------------------


def grade_refusal(code: str) -> Grade:
    """§8 `refused`: a typed refusal before or during the solve; no comparison is made."""
    if code.split("(", 1)[0] not in REFUSALS:
        raise ValueError(f"not a typed refusal: {code!r}")
    return Grade("refused", code, (), ())


def grade(
    checks: Sequence[Check],
    *,
    b_mismatch: Sequence[Mapping[str, Any]] | None,
    replay: Literal["identical", "differs", "not_yet_built(W3-WO7)"] | None,
) -> Grade:
    """§8's outcome from the (a) checks, A13's rows (`None`: not run) and A18's verdict (`None`
    or `A18_NOT_BUILT`: not run). An (a) id with no check, or A18 differing, is a miss (§10: never
    a pass); with every (a) assertion met, a missing A13 or A18 raises `IncompleteGradeError`."""
    if replay not in (None, A18_NOT_BUILT, "identical", "differs"):
        raise ValueError(f"not an A18 verdict: {replay!r}")
    passed = {c.id for c in checks if c.passed}
    missed = [a for a in A_IDS if a != "VCM.A18" and a not in passed]
    if replay == "differs":
        missed.append("VCM.A18")
    if missed:
        return Grade("failed", "a_failed", tuple(missed), ())
    if b_mismatch is None or replay in (None, A18_NOT_BUILT):
        absent = {"A13": b_mismatch is None, "A18": replay in (None, A18_NOT_BUILT)}
        missing = ", ".join(f"{a} {replay if a == 'A18' else None}" for a in absent if absent[a])
        raise IncompleteGradeError(f"the (a) half passed; not supplied: {missing}")
    rows = tuple(dict(r) for r in b_mismatch)
    for row in rows:
        if tuple(row) != B_ROW:
            raise ValueError(f"not a §9 b_mismatch row: {row!r}")
    if rows:
        return Grade("mismatch", "b_mismatch", (), rows)
    return Grade("verified", None, (), ())


def ledger_row(
    found: Grade,
    *,
    commit: str,
    iterations: int,
    wall_s: float,
    notices: Sequence[Mapping[str, Any]],
    bundle_sha256: str,
    replay: str,
) -> dict[str, Any]:
    """§9's ledger row of one run (JSON lines in `evidence/W3/<commit>/ledger.jsonl`)."""
    return {
        "case": CASE,
        "commit": commit,
        "outcome": found.outcome,
        "reason": found.reason,
        "iterations": iterations,
        "wall_s": wall_s,
        "a_failed": list(found.a_failed),
        "b_mismatch": [dict(r) for r in found.b_mismatch],
        "notices": [dict(n) for n in notices],
        "bundle_sha256": bundle_sha256,
        "replay": replay,
    }
