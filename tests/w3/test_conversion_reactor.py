"""W3-WO2b (ADR 0065 Amendment 9, row 4): `std.conversion_reactor` (W3 registration §2.1 as amended
by W3-S1).

The cases are small revisions on W3.1a's records and `cubic.pr-v1` (`test_w3_pr_states.revision`),
each reactor referencing one reaction set `rs` with W3.1a's reaction, run through
`run_v2_compiled` under F6-compiled-v1:

- R-100: feeds 1 and 2 (pure C2H4, pure Cl2) -> R-100 (C2H4 + Cl2 -> EDC, key C2H4, X = 1,
  p_spec 151987.5 Pa, `{derived: T}` 363.15 K on 3, specification `S`) -> sink;
- F-100: feed 6 -> F-100 (EDC -> VC + HCl, key EDC, X = 0.6, p_spec 2634450 Pa, 773.15 K on 7)
  -> sink.

Acceptance (row 4): (1) the rows at the registered doubles (`benchmarks/w3/reference.json`): at
R-100 every `rx_extent` and `mole[<c>]` residual exactly 0.0, at F-100 |r| <= 1e-12 x the row's
largest |term| (sheet class R), `rx_p` exactly 0.0 at both; (2) both solves VERIFIED, streams 3
and 7 within VCM.A1's 2.016e-7 mol/s per cell and VCM.A5's 1e-8 relative in T (the zero cells'
bits printed, not asserted); (3) each run's notices exactly VCM.A14's three; (4) zero flow at
R-100 with both feeds at n = 0: T mode (`reactor_dormant`, `S#xform` `not_applicable(zero_flow)`,
ĥ_O bitwise ĥ_1, VERIFIED, Q = 0 within τ_E), duty 0 W (`rx_energy` swapped, VERIFIED), duty
1000 W (`zero_flow_conflict(rx_energy)`), and A9-Q2's repeat at ν_key = -3 (the bits of ξ and
n_O printed, not asserted); (5) E-F6-9 on a hand-built R-100 case (`zero_flow_coverage.run`,
every pattern of S1, S2, S3 x {T, duty}): block 10/10 (T) and 9/9 (duty), regular at both outlet
patterns, its rows equal to `benchmarks/w3/zero_flow_forms.json`'s adopted configurations;
(6) E-F6-4: the committed coverage matrix's reactor rows per X10G registration §5.4, the generated
case writing the bases reaction (Amendment 9-8), the mutation controls failing, and A9-Q5's
domain question measured. Run with `-s` for the numbers.
"""

from __future__ import annotations

import copy
import json
import sys
from collections.abc import Mapping
from decimal import Decimal
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests" / "f4"))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "scripts"))

import coverage_matrix as cm  # type: ignore[import-not-found]  # noqa: E402
import zero_flow_coverage as generator  # type: ignore[import-not-found]  # noqa: E402
from compose_support import stack  # type: ignore[import-not-found]  # noqa: E402
from test_w3_pr_states import (  # noqa: E402
    IDS,
    STREAMS,
    _connection,
    _feed,
    _instance,
    _pressure,
    _quantity,
    _sink,
    revision,
)

from openflowsheet.application import v2_compiled_run as route  # noqa: E402
from openflowsheet.application.v2_compiled_run import V2CompiledRun, run_v2_compiled  # noqa: E402
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1  # noqa: E402
from openflowsheet.registry import Coded, default_registry  # noqa: E402
from openflowsheet.revision_v2 import parse  # noqa: E402
from openflowsheet.std import conversion_reactor  # noqa: E402
from openflowsheet.units_v2.compile import PointOpening, compile_units  # noqa: E402

MODEL: Final = conversion_reactor.MODEL_ID
#: VCM.A1 (registration §6): every component molar flow, mol/s.
A1: Final = 2.016e-7
#: VCM.A5: T of a specified stream, relative.
A5: Final = 1e-8
#: Sheet class R: a row's residual against its largest |term|.
CLASS_R: Final = 1e-12
#: ξ at R-100 and F-100 (W3.1a: 1600 lbmol/h of EDC formed, of VC and HCl formed).
XI: Final = 201.59660888888889
CHLORINATION: Final = {"C2H4": [-1, 1], "Cl2": [-1, 1], "EDC": [1, 1]}
PYROLYSIS: Final = {"EDC": [-1, 1], "VC": [1, 1], "HCl": [1, 1]}
#: A9-Q2's test reaction: ν_key = -3 (not a power of two).
TRIPLE: Final = {"C2H4": [-3, 1], "Cl2": [-1, 1], "EDC": [1, 1]}
#: The two cases: (instance, key, X, p_spec Pa, reaction, inlet streams, outlet stream, T_out K).
CASES: Final[
    dict[str, tuple[str, float, float, dict[str, list[int]], tuple[int, ...], int, float]]
] = {
    "R-100": ("C2H4", 1.0, 151987.5, CHLORINATION, (1, 2), 3, 363.15),
    "F-100": ("EDC", 0.6, 2634450.0, PYROLYSIS, (6,), 7, 773.15),
}
#: VCM.A14's notices by instance.
A14: Final = {
    "R-100": ("C2H4", "Cl2", "EDC"),
    "F-100": ("EDC", "HCl", "VC"),
}
BENCHMARK: Final[dict[str, Any]] = json.loads(
    (ROOT / "benchmarks/w3/zero_flow_forms.json").read_text(encoding="utf-8")
)


# -- the revisions ---------------------------------------------------------------------------


def _fraction(value: float) -> dict[str, Any]:
    return _quantity("dimensionless", "1", value, [0] * 7, "conversion")


def _spec(ident: str, target: Mapping[str, Any], kind: str, unit: str, value: float) -> dict:
    return {
        "id": ident,
        "target": dict(target),
        "kind": kind,
        "unit": unit,
        "value": value,
        "tolerance": {"absolute": 1e-09},
        "role": "fixed",
        "provenance": "W3.1a §2 (W3-WO2b)",
    }


def reactor_revision(
    name: str,
    *,
    duty: float | None = None,
    dormant: bool = False,
    reaction: Mapping[str, list[int]] | None = None,
) -> dict[str, Any]:
    """The case `name` (module docstring): its outlet T as the specification `S` (`{derived: T}`),
    or with `duty` the specification `Q` on `<U>~Q[duty]` instead; `dormant` sets every feed
    amount to 0; `reaction` replaces the case's."""
    key, conversion, p_spec, stoichiometry, inlets, outlet, t_out = CASES[name]
    feeds = [_feed(s) for s in inlets]
    parameters = {
        "key": key,
        "conversion": _fraction(conversion),
        "p_spec": _pressure(p_spec, "outlet P (W3.1a §2)"),
    }
    reactor = _instance(name, MODEL, "reactor", parameters)
    reactor["references"] = ["rs"]
    connections = [_connection(f"S{s}", (f"f{s}", "outlet"), (name, "inlet")) for s in inlets]
    connections.append(_connection(f"S{outlet}", (name, "outlet"), (f"k{outlet}", "inlet")))
    amounts = [a for _, found in feeds for a in found]
    if dormant:
        for amount in amounts:
            amount["value"] = 0.0
    if duty is None:
        thermal = _spec(
            "S", {"derived": "T", "version": "1.0.0", "stream": f"S{outlet}"}, "temperature", "K",
            t_out,
        )  # fmt: skip
    else:
        thermal = _spec("Q", {"variable": f"{name}~Q[duty]"}, "heat_rate", "W", duty)
    document = revision(
        f"w3-wo2b-{name}", [*(f for f, _ in feeds), reactor, _sink(outlet)], connections,
        [*amounts, thermal],
    )  # fmt: skip
    rs = {"id": "r", "stoichiometry": dict(reaction or stoichiometry), "scope": ["mixed"]}
    document["reaction_sets"] = [{"id": "rs", "reactions": [rs]}]
    return document


def _run(document: Mapping[str, Any]) -> V2CompiledRun:
    return run_v2_compiled(document, stack(), F6_COMPILED_V1)


@pytest.fixture(scope="module")
def solved() -> dict[str, V2CompiledRun]:
    return {name: _run(reactor_revision(name)) for name in CASES}


def _bits(value: float) -> str:
    return float(value).hex()


# -- (1) the rows at the registered doubles ----------------------------------------------------


def _registered_state(name: str) -> dict[str, float]:
    """Each connection's amounts and P at the registered doubles, and ξ."""
    _, _, _, _, inlets, outlet, _ = CASES[name]
    state = {f"{name}~xi[r]": XI}
    for s in (*inlets, outlet):
        row = STREAMS[s]
        state.update({f"S{s}@mixed~n[{c}]": float(row["n_mol_s"][c]) for c in IDS})
        state[f"S{s}~P"] = float(row["P_Pa"])
    return state


def _rows(name: str) -> tuple[dict[str, Any], dict[str, float]]:
    """The reactor's rows (by id) as the route builds them, and its parameter values."""
    document = reactor_revision(name)
    parsed = parse(document)
    topology = route._topology(parsed, _material(parsed))
    (unit,) = [u for u in topology.units if u.binding.instance == name]
    decl = unit.model.declare(unit.binding)
    contribution = unit.model.contribute(decl, unit.wiring, None, "steady")
    return {r.equation.equation_id: r for r in contribution.rows}, dict(contribution.parameters)


def _material(parsed: Any) -> Any:
    return route._material(parsed, stack(), route.energy_scales(F6_COMPILED_V1.as_document()))


def _terms(name: str, row: str, x: Mapping[str, float], p: Mapping[str, float]) -> list[float]:
    """The row's terms at `x` (registration §2.1), for sheet class R's denominator."""
    key, conversion, p_spec, stoichiometry, inlets, outlet, _ = CASES[name]
    nu = {c: q[0] / q[1] for c, q in stoichiometry.items()}
    xi = x[f"{name}~xi[r]"]

    def n_in(c: str) -> float:
        return sum(x[f"S{s}@mixed~n[{c}]"] for s in inlets)

    if row == "rx_extent":
        return [-nu[key] * xi, conversion * n_in(key)]
    if row == "rx_p":
        return [x[f"S{outlet}~P"], p_spec]
    c = row[len("mole[") : -1]
    return [x[f"S{outlet}@mixed~n[{c}]"], n_in(c), nu.get(c, 0.0) * xi]


@pytest.mark.parametrize("name", list(CASES))
def test_1_the_rows_at_the_registered_doubles(name: str) -> None:
    rows, parameters = _rows(name)
    x = _registered_state(name)
    checked = ["rx_extent", *(f"mole[{c}]" for c in IDS), "rx_p"]
    assert [r.removeprefix(f"{name}.") for r in rows] == [*checked, "rx_energy"]
    found = {}
    for row in checked:
        value = float(rows[row].equation.build(x, {}, parameters, None))
        largest = max(abs(t) for t in _terms(name, row, x, parameters))
        found[row] = (value, largest)
    print(f"\n{name} rows at the registered doubles (residual, largest |term|): {found}")
    assert found["rx_p"][0] == 0.0
    for row, (value, largest) in found.items():
        if name == "R-100":
            assert value == 0.0, (row, value)
        else:
            assert abs(value) <= CLASS_R * largest, (row, value, largest)


# -- (2), (3) the unit solves ------------------------------------------------------------------


@pytest.mark.parametrize("name", list(CASES))
def test_2_the_unit_solves_are_verified(solved: dict[str, V2CompiledRun], name: str) -> None:
    run = solved[name]
    _, _, _, _, _, outlet, t_out = CASES[name]
    certificate = run.certificate
    failing = sorted(c.id for c in certificate.checks if c.result == "fail")
    state = run.state()
    cells = {c: state[f"S{outlet}@mixed~n[{c}]"] for c in IDS}
    deviations = {c: v - float(STREAMS[outlet]["n_mol_s"][c]) for c, v in cells.items()}
    zeros = {c: _bits(v) for c, v in cells.items() if float(STREAMS[outlet]["n_mol_s"][c]) == 0}
    (point,) = [p for p in run.certified.stream_points if p.connection == f"S{outlet}"]
    expected = Decimal(STREAMS[outlet]["T_K"])
    relative = abs(Decimal(point.temperature) - expected) / expected
    print(
        f"\n{name}: {run.result.outcome} {certificate.verification_status} in "
        f"{len(run.result.attempts)} attempt(s); stream {outlet} deviations {deviations}; zero "
        f"cells {zeros}; T {point.temperature!r} K (ref {expected}, rel {relative:.2e}); ξ "
        f"{state[f'{name}~xi[r]']!r}, Q {state[f'{name}~Q[duty]']!r} W"
    )
    assert (run.result.outcome, certificate.verification_status) == ("CONVERGED", "VERIFIED"), (
        failing
    )
    assert max(abs(d) for d in deviations.values()) <= A1
    assert t_out == float(expected)
    assert relative <= Decimal(str(A5))


@pytest.mark.parametrize("name", list(CASES))
def test_3_the_notices_are_vcm_a14s(solved: dict[str, V2CompiledRun], name: str) -> None:
    found = solved[name].notices
    print(f"\n{name} notices: {[dict(n.params) for n in found]}")
    assert sorted(found, key=lambda n: n.params["component"]) == [
        Coded("reaction_heat_datum", {"instance": name, "component": c}) for c in A14[name]
    ]
    assert not any(
        "reaction_heat_datum" in (c.reason or "") for c in solved[name].certificate.checks
    )


# -- (4) zero flow -----------------------------------------------------------------------------


def _label(run: V2CompiledRun, name: str = "R-100") -> tuple[str, tuple[str, str]]:
    (label,) = run.problem.compiled.labels[(name, "reactor_dormant")]
    return label.swapped, label.report


def test_4_dormant_t_mode() -> None:
    """Both feeds at n = 0, T mode: `reactor_dormant` present, the X-form row swapped
    (`not_applicable(zero_flow)`), ĥ_O bitwise ĥ_1, VERIFIED, Q = 0 within τ_E."""
    run = _run(reactor_revision("R-100", dormant=True))
    state = run.state()
    checks = {c.id: c for c in run.certificate.checks}
    energy = checks["energy_balance.R-100"]
    q = state["R-100~Q[duty]"]
    print(
        f"\nR-100 dormant T: {run.result.outcome} {run.certificate.verification_status}; "
        f"{_label(run)}; ĥ_O {_bits(state['S3~h'])}, ĥ_1 {_bits(state['S1~h'])}; Q {q!r} W "
        f"(τ_E {energy.tolerance!r}); labelled {sorted(run.problem.labelled)}"
    )
    assert run.problem.zero_flow_form("R-100:reactor_dormant", run.result.x) == "present"
    assert _label(run) == ("S#xform", ("not_applicable", "zero_flow"))
    assert "R-100.rx_energy" in run.problem.row_ids
    assert _bits(state["S3~h"]) == _bits(state["S1~h"])
    assert run.certificate.verification_status == "VERIFIED"
    assert abs(q) <= energy.tolerance


def test_4_dormant_duty_mode() -> None:
    """Duty 0 W at a dormant inlet: `rx_energy` swapped, VERIFIED; 1000 W: the swapped row fails
    at closure, `zero_flow_conflict(rx_energy)`."""
    idle = _run(reactor_revision("R-100", duty=0.0, dormant=True))
    conflict = _run(reactor_revision("R-100", duty=1000.0, dormant=True))
    print(
        f"\nR-100 dormant duty 0: {idle.result.outcome} {idle.certificate.verification_status} "
        f"{_label(idle)}; 1000 W: {conflict.result.outcome}: {conflict.result.message}"
    )
    assert _label(idle) == ("R-100.rx_energy", ("tested", "zero_flow_conflict"))
    assert idle.certificate.verification_status == "VERIFIED"
    assert conflict.result.outcome == "SPECIFICATION_CONFLICT"
    assert "zero_flow_conflict(R-100.rx_energy)" in (conflict.result.message or "")


def test_4_a9_q2_dormant_at_nu_key_minus_three() -> None:
    """A9-Q2 (a fact, not an assertion): the dormant T-mode solve with ν_key = -3; the bits of ξ
    and n_O are printed (a miss is a finding, not a failure)."""
    run = _run(reactor_revision("R-100", dormant=True, reaction=TRIPLE))
    state = run.state()
    xi = _bits(state["R-100~xi[r]"])
    n_out = {c: _bits(state[f"S3@mixed~n[{c}]"]) for c in IDS}
    print(
        f"\nA9-Q2 (ν_key = -3, dormant): {run.result.outcome} "
        f"{run.certificate.verification_status}; ξ {xi}; n_O {n_out}; iterations "
        f"{[a.iterations for a in run.result.attempts]}"
    )
    assert run.result.outcome == "CONVERGED"


# -- (5) E-F6-9 with the reactor ---------------------------------------------------------------


#: The case's two specification sets: the outlet T (`S`) and the duty (`Q`, 0 W).
SETS: Final = ("T", "Q")


def _flowing_state(spec_set: str) -> dict[str, float]:
    run = _run(reactor_revision("R-100", duty=0.0 if spec_set == "Q" else None))
    assert run.certificate.verification_status == "VERIFIED"
    return run.state()


def _e_f6_9_case() -> generator.Case:
    """R-100 with every pattern of S1, S2, S3: the route's topology on W3.1a's records, compiled
    at the solved state of the set with the dormant connections' amounts at +0.0; columns the
    outlet's (n, ĥ, P), ξ, Q and, in T mode, the specification's X input."""
    flowing = {s: _flowing_state(s) for s in SETS}

    def build(dormant: frozenset[str], spec_set: str) -> generator.Built:
        parsed = parse(reactor_revision("R-100", duty=0.0 if spec_set == "Q" else None))
        material = _material(parsed)
        topology = route._topology(parsed, material)
        model, provider = material.fresh()
        x = dict(flowing[spec_set])
        for connection in dormant:
            for c in IDS:
                x[f"{connection}@mixed~n[{c}]"] = 0.0
            if connection != "S3":
                x[f"{connection}~h"] = 0.0  # a dormant feed's ĥ is its form's label `zero`
        if dormant == {"S1", "S2", "S3"}:
            x["R-100~xi[r]"] = 0.0  # the mole rows hold, so check 3 (labels bitwise) runs
        # the route's openings (`v2_compiled_run._compile`), compiled at the pattern's state
        candidates = tuple(phase.phase for phase in provider.describe_method().phase_models)
        opening = PointOpening(candidates, frozenset(candidates), "equilibrium")
        points = {
            f"{u.binding.instance}#{p[0]}": opening
            for u in topology.units
            for p in u.model.declare(u.binding).state_points
        }
        compiled = compile_units(
            topology.units, list(topology.layouts.values()), model, points,
            configuration_sha256="c" * 64, data_lock_sha256="a" * 64, state=x,
            specifications=topology.specifications,
        )  # fmt: skip
        for pid, bound in compiled.points.items():
            model.open(pid, tuple(x.get(v, 0.0) for v in (*bound.amounts, *bound.spec_inputs)))
        columns = (
            *(f"S3@mixed~n[{c}]" for c in IDS),
            "S3~h",
            "S3~P",
            "R-100~xi[r]",
            "R-100~Q[duty]",
            *(("S~x[T]",) if spec_set == "T" else ()),
        )
        return generator.Built(compiled, x, "R-100", columns, {"reactor_dormant": "S3"}, model)

    return generator.Case("R-100 (std.conversion_reactor)", ("S1", "S2", "S3"), SETS, build)


def _block(built: generator.Built) -> list[str]:
    entries, _ = generator._jacobian(built)
    return [r.removeprefix("R-100.") for r in generator._block_rows(built, entries)]


def test_5_e_f6_9_with_the_reactor() -> None:
    case = _e_f6_9_case()
    report = generator.run([case])
    print(
        f"\nE-F6-9 {case.name}: judged {report.judged} ({report.unbalanced} with failing mole "
        f"rows), infeasible {report.infeasible}, failures {report.failures}"
    )
    assert report.failures == []
    assert (report.judged, report.unbalanced, report.infeasible) == (16, 12, 0)
    registered = {
        (c["mode"], c["pattern"]["outlet"]): c
        for c in BENCHMARK["configurations"]
        if (c["unit"], c["case"], c["variant"]) == (MODEL, "R-100", "adopted")
    }
    for (mode, outlet), entry in sorted(registered.items()):
        pattern = frozenset({"S1", "S2", "S3"} if outlet == "dormant" else ())
        built = case.build(pattern, mode)
        rows = _block(built)
        print(f"  {mode} outlet {outlet}: {len(rows)} x {len(built.columns)}: {rows}")
        assert entry["regular"] and entry["square"]
        assert (len(rows), len(built.columns)) == (entry["rows"], entry["columns"])
        assert sorted(rows) == sorted(entry["row_ids"])
    assert {(m, registered[(m, "flowing")]["rows"]) for m in SETS} == {("T", 10), ("Q", 9)}


# -- (6) E-F6-4: the coverage matrix's reactor rows ---------------------------------------------


#: X10G registration §5.4: the reactor's projected classes on the v2 methods.
BUILT: Final = ("composed.pr-c1-v1", "composed.wilson-ig-v2", "cubic.pr-v1")
NOT_MEANINGFUL: Final = ("composed.coolprop-heos-v1", "composed.iapws95-v1")


def _matrix_rows() -> dict[str, dict[str, Any]]:
    table = json.loads(cm.TABLE.read_text(encoding="utf-8"))
    return {
        r["method"]: r for r in table["rows"] if r["unit"] == MODEL and r["definition"] == "mat-v1"
    }


def test_6_the_reactor_rows_of_the_matrix() -> None:
    rows = _matrix_rows()
    found = {m: (r["class"], (r["case"] or {}).get("status")) for m, r in sorted(rows.items())}
    print(f"\nE-F6-4 {MODEL}: {found}")
    for method in BUILT:
        assert found[method] == ("built", "VERIFIED"), method
    for method in NOT_MEANINGFUL:
        assert found[method][0] == "not_meaningful", method


def _unit_method(method_id: str) -> tuple[Any, Any]:
    registry = default_registry()
    return (
        registry.resolve("unit_model", MODEL),
        registry.resolve("property_method", method_id),
    )


def test_6_the_case_writes_the_bases_reaction() -> None:
    """Amendment 9-8: the sub-entry's `reaction` is the revision's set `coverage`, one reaction
    `r` scoped to the definition's substream, and the instance references it."""
    bases = cm.load_bases()
    for method_id in BUILT:
        unit, method = _unit_method(method_id)
        document = cm.case_revision(unit, method, bases[method_id])
        sub = bases[method_id]["units"][MODEL]
        (instance,) = [i for i in document["instances"] if i["id"] == cm.UNIT]
        assert instance["references"] == ["coverage"]
        assert instance["parameters"]["key"] == sub["parameters"]["key"]
        assert document["reaction_sets"] == [
            {
                "id": "coverage",
                "reactions": [
                    {"id": "r", "stoichiometry": sub["reaction"], "scope": [cm.SUBSTREAM]}
                ],
            }
        ]


def _mutated(edit: Any) -> dict[str, Any]:
    bases = copy.deepcopy(cm.load_bases())
    edit(bases)
    return bases


@pytest.mark.parametrize(
    ("control", "edit", "reason"),
    [
        ("deleted bases entry", lambda b: b.pop("cubic.pr-v1"), "no bases entry"),
        (
            "removed named state",
            lambda b: b["cubic.pr-v1"]["units"][MODEL]["states"].pop("vapour"),
            "bases entry lacks state vapour",
        ),
    ],
)
def test_6_mutation_controls_fail(control: str, edit: Any, reason: str) -> None:
    """E-F6-4's two controls on the reactor's `cubic.pr-v1` row: each case is `missing` (a
    failure of `--check`: an admitted case not VERIFIED), naming its reason."""
    unit, method = _unit_method("cubic.pr-v1")
    outcome, _ = cm.run_case(unit, method, _mutated(edit))
    print(f"\nE-F6-4 control ({control}): {outcome}")
    assert outcome == {"status": "missing", "reason": reason}


def _outlet_state(run: V2CompiledRun) -> tuple[float, float]:
    (point,) = [p for p in run.certified.stream_points if p.connection == "O1"]
    return point.temperature, run.state()["O1~P"]


@pytest.mark.parametrize("method_id", BUILT)
def test_6_a9_q5_the_coverage_states_stay_in_the_domain(method_id: str) -> None:
    """A9-Q5 (a fact): the generated case's every stream (the two feeds and the outlet, after the
    adiabatic reaction at X = 0.05 and p ratio 1) inside the method's `describe().domain` T and P
    (bounds inclusive)."""
    bases = cm.load_bases()
    unit, method = _unit_method(method_id)
    entry = bases[method_id]
    run = _run(cm.case_revision(unit, method, entry))
    domain = cm._material_of(method, cm.unit_entry(entry, MODEL)).fresh()[1].describe().domain
    states = {p.connection: (p.temperature, run.state()[f"{p.connection}~P"]) for p in
              run.certified.stream_points}  # fmt: skip
    inside = {
        c: domain["T"][0] <= t <= domain["T"][1] and domain["P"][0] <= p <= domain["P"][1]
        for c, (t, p) in states.items()
    }
    feed_t = float(cm.unit_entry(entry, MODEL)["states"]["vapour"]["T"])
    print(
        f"\nA9-Q5 {method_id}: {run.certificate.verification_status}; streams (T K, P Pa) "
        f"{states}; outlet - feed T {states['O1'][0] - feed_t:+.6f} K; domain T {domain['T']}, "
        f"P {domain['P']}; inside {inside}"
    )
    assert run.certificate.verification_status == "VERIFIED"
    assert all(inside.values()), inside


def test_the_manifest_and_the_registry_entry() -> None:
    """The registered entry is the module's descriptor; `key` is a structural parameter, not a
    parameter id; the extent's id is the reaction's."""
    registry = default_registry()
    entry = registry.resolve("unit_model", MODEL)
    assert entry.document == json.loads(json.dumps(conversion_reactor.DESCRIPTOR))
    rows, parameters = _rows("R-100")
    assert sorted(parameters) == ["R-100~p[conversion]", "R-100~p[p_spec]"]
    assert np.isclose(parameters["R-100~p[conversion]"], 1.0)
