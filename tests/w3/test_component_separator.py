"""W3-WO3b (ADR 0065 Amendment 9, row 5): `std.component_separator` (W3 registration §2.2 as
amended by W3-S1).

The cases are small revisions on W3.1a's records and `cubic.pr-v1` (`test_w3_pr_states.revision`),
run through `run_v2_compiled` under F6-compiled-v1:

- T-100: feed 10 -> T-100 (`split_top` HCl 1, the rest 0; p_top = p_bottom = 1215900 Pa) -> 11
  (top), 12 (bottom) -> sinks;
- T-101: feed 13 -> T-101 (VC 1, the rest 0; 486360 Pa) -> 14, 15 -> sinks.

The outlet states are specifications `S_top` (`{derived: vapor_fraction}` 1) and `S_bottom` (0),
Q free; the duty variant specifies `Q` on `<U>~Q[duty]` and one outlet.

Acceptance (row 5): (1) the rows at the registered doubles: every `sep_top`, `sep_bot` and
`sep_p_*` residual exactly 0.0; (2) both unit solves VERIFIED, T11, T14, T15 within 1e-8 relative
of VCM.A6, T12 of VCM.A7, the duties within 1e-8 relative + τ_E of VCM.A12; Q-R5-2: x[β] bitwise
β* at every point evaluation of the four edge targets; Q-S1-2: the wall clock per unit solve and
the TP flashes per edge opening (printed); (3) zero flow: an inlet of EDC and VC only under
T-100's split (top dormant): `top_dormant` present, `S_top#xform` `not_applicable(zero_flow)`,
ĥ_T bitwise ĥ_I, VERIFIED; duty plus the top with the bottom dormant swaps `sep_energy`; (4)
`split_top` without VC refused `parameter_missing(<instance>, split_top[VC])`; (6) E-F6-9 block
sizes 17/17 (two outlet specifications) and 16/16 (duty and one) as
`benchmarks/w3/zero_flow_forms.json`, and E-F6-4's rows `built` on all five v2 methods. Item (5),
the heaters, is `test_w3_heaters.py`. Run with `-s` for the numbers.
"""

from __future__ import annotations

import json
import sys
import time
from collections.abc import Mapping
from decimal import Decimal
from pathlib import Path
from typing import Any, Final

import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests" / "f4"))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "scripts"))

import coverage_matrix as cm  # type: ignore[import-not-found]  # noqa: E402
import zero_flow_coverage as generator  # type: ignore[import-not-found]  # noqa: E402
from compose_support import stack  # type: ignore[import-not-found]  # noqa: E402
from s07_coolprop_support import require_coolprop  # noqa: E402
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
from openflowsheet.application.v2_compiled_run import (  # noqa: E402
    V2CompiledRun,
    V2RunRefusedError,
    run_v2_compiled,
)
from openflowsheet.material.model import MaterialModel  # noqa: E402
from openflowsheet.material.scales import energy_scales  # noqa: E402
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1  # noqa: E402
from openflowsheet.records.lock import data_lock_sha256  # noqa: E402
from openflowsheet.registry import Coded  # noqa: E402
from openflowsheet.revision_v2 import parse  # noqa: E402
from openflowsheet.std import component_separator  # noqa: E402
from openflowsheet.units_v2.binding import admit  # noqa: E402
from openflowsheet.units_v2.compile import PointOpening, compile_units  # noqa: E402

MODEL: Final = component_separator.MODEL_ID
#: VCM.A6, A7, A12: relative tolerances (A12 plus τ_E, the certificate's).
A6: Final = Decimal("1e-8")
#: The two cases: (inlet stream, top stream, bottom stream, the components to the top).
CASES: Final[dict[str, tuple[int, int, int, tuple[str, ...]]]] = {
    "T-100": (10, 11, 12, ("HCl",)),
    "T-101": (13, 14, 15, ("VC",)),
}
SPECS: Final = {"top": ("S_top", 1.0), "bottom": ("S_bottom", 0.0)}
#: VCM.A12's duties (W).
REF_DUTIES: Final = json.loads((ROOT / "benchmarks/w3/reference.json").read_text())["duties_W"]


# -- the revisions ---------------------------------------------------------------------------


def _fraction(value: float, meaning: str) -> dict[str, Any]:
    return _quantity("dimensionless", "1", value, [0] * 7, meaning)


def _spec(ident: str, target: Mapping[str, Any], kind: str, unit: str, value: float) -> dict:
    return {
        "id": ident,
        "target": dict(target),
        "kind": kind,
        "unit": unit,
        "value": value,
        "tolerance": {"absolute": 1e-09},
        "role": "fixed",
        "provenance": "W3.1a §2 (W3-WO3b)",
    }


def _beta(port: str, connection: str) -> dict[str, Any]:
    ident, value = SPECS[port]
    target = {"derived": "vapor_fraction", "version": "1.0.0", "stream": connection}
    return _spec(ident, target, "dimensionless", "1", value)


def separator_revision(
    name: str,
    *,
    outlets: tuple[str, ...] = ("top", "bottom"),
    duty: float | None = None,
    amounts: Mapping[str, float] | None = None,
    split: Mapping[str, float] | None = None,
) -> dict[str, Any]:
    """The case `name` (module docstring): the outlets in `outlets` specified by their β (`S_top`,
    `S_bottom`), with `duty` the specification `Q` on `<U>~Q[duty]` as well; `amounts` replaces
    the feed's (mol/s by component), `split` the instance's `split_top` map."""
    inlet, top, bottom, lights = CASES[name]
    feed, feed_amounts = _feed(inlet)
    for amount in feed_amounts:
        if amounts is not None:
            amount["value"] = float(amounts[amount["target"]["variable"].split("[")[-1][:-1]])
    p = float(STREAMS[top]["P_Pa"])
    fractions = split if split is not None else {c: 1.0 if c in lights else 0.0 for c in IDS}
    parameters = {
        "split_top": {c: _fraction(v, f"split_top[{c}]") for c, v in fractions.items()},
        "p_top": _pressure(p, "top P (W3.1a §2)"),
        "p_bottom": _pressure(p, "bottom P (W3.1a §2)"),
    }
    unit = _instance(name, MODEL, "separator", parameters)
    connections = [
        _connection(f"S{inlet}", (f"f{inlet}", "outlet"), (name, "inlet")),
        _connection(f"S{top}", (name, "top"), (f"k{top}", "inlet")),
        _connection(f"S{bottom}", (name, "bottom"), (f"k{bottom}", "inlet")),
    ]
    streams = {"top": f"S{top}", "bottom": f"S{bottom}"}
    specs = [_beta(port, streams[port]) for port in outlets]
    if duty is not None:
        specs.append(_spec("Q", {"variable": f"{name}~Q[duty]"}, "heat_rate", "W", duty))
    return revision(
        f"w3-wo3b-{name}", [feed, unit, _sink(top), _sink(bottom)], connections,
        [*feed_amounts, *specs],
    )  # fmt: skip


def _run(document: Mapping[str, Any]) -> V2CompiledRun:
    return run_v2_compiled(document, stack(), F6_COMPILED_V1)


# -- (1) the rows at the registered doubles ----------------------------------------------------


def _registered_state(name: str) -> dict[str, float]:
    """Each connection's amounts and P at the registered doubles."""
    state = {}
    for s in CASES[name][:3]:
        row = STREAMS[s]
        state.update({f"S{s}@mixed~n[{c}]": float(row["n_mol_s"][c]) for c in IDS})
        state[f"S{s}~P"] = float(row["P_Pa"])
    return state


def _rows(name: str) -> tuple[dict[str, Any], dict[str, float]]:
    """The separator's rows (by id, the instance prefix removed) as the route builds them, and
    its parameter values."""
    parsed = parse(separator_revision(name))
    material = route._material(parsed, stack(), route.energy_scales(F6_COMPILED_V1.as_document()))
    topology = route._topology(parsed, material)
    (unit,) = [u for u in topology.units if u.binding.instance == name]
    decl = unit.model.declare(unit.binding)
    contribution = unit.model.contribute(decl, unit.wiring, None, "steady")
    rows = {r.equation.equation_id.removeprefix(f"{name}."): r for r in contribution.rows}
    return rows, dict(contribution.parameters)


@pytest.mark.parametrize("name", list(CASES))
def test_1_the_rows_at_the_registered_doubles(name: str) -> None:
    """Row 5 item (1): every `sep_top`, `sep_bot` and `sep_p_*` residual exactly 0.0 at the
    registered doubles (ξ ∈ {0, 1})."""
    rows, parameters = _rows(name)
    x = _registered_state(name)
    checked = [
        *(f"sep_top[{c}]" for c in IDS), *(f"sep_bot[{c}]" for c in IDS), "sep_p_top", "sep_p_bot",
    ]  # fmt: skip
    found = {row: float(rows[row].equation.build(x, {}, parameters, None)) for row in checked}
    print(f"\n{name} rows at the registered doubles: {found}")
    assert list(rows) == [*checked, "sep_energy"]
    assert all(v == 0.0 for v in found.values()), found


# -- (2) the unit solves VERIFIED (W3S2.A2 to A4) ---------------------------------------------

#: The edge rows' bound (X09's convergence, §19 A6) and the cases of item (2) (W3 rulings §20.7).
EDGE_TM: Final = 1e-12
DUTIES: Final = {name: Decimal(REF_DUTIES[name]) for name in CASES}
RUNS: Final[dict[str, dict[str, Any]]] = {
    "T-101": {},
    "T-100": {},
    "T-100-duty-bottom": {"outlets": ("bottom",), "duty": float(DUTIES["T-100"])},
    "T-100-duty-top": {"outlets": ("top",), "duty": float(DUTIES["T-100"])},
}


#: Q-R5-2: every x[β] the material layer is handed at an edge point (`<S>#xp`), by run and
#: point; x[β] is the point's first spec value, `inputs[-2]`.
BETAS: Final[dict[str, dict[str, list[float]]]] = {}
#: The entries that take a point's inputs.
ENTRIES: Final = ("evaluate", "open", "settle")


def _recording(key: str, entry: Any) -> Any:
    def wrapped(self: MaterialModel, point_id: str, inputs: Any, *args: Any, **kw: Any) -> Any:
        if point_id.endswith("#xp"):
            BETAS.setdefault(key, {}).setdefault(point_id, []).append(float(inputs[-2]))
        return entry(self, point_id, inputs, *args, **kw)

    return wrapped


@pytest.fixture(scope="module")
def runs() -> dict[str, tuple[V2CompiledRun, float]]:
    """Item (2)'s runs and the wall clock of each (Q-S1-2); x[β] at every point evaluation of
    the edge points recorded in `BETAS` (Q-R5-2)."""
    out = {}
    for key, options in RUNS.items():
        with pytest.MonkeyPatch.context() as patch:
            for entry in ENTRIES:
                patch.setattr(MaterialModel, entry, _recording(key, getattr(MaterialModel, entry)))
            start = time.perf_counter()
            run = _run(separator_revision(key[:5], **options))
            out[key] = (run, time.perf_counter() - start)
    return out


def _within(found: float, expected: Decimal, absolute: float = 0.0) -> bool:
    return abs(Decimal(found) - expected) <= A6 * abs(expected) + Decimal(absolute)


@pytest.mark.parametrize("key", list(RUNS))
def test_2_the_unit_solves_are_verified(
    runs: dict[str, tuple[V2CompiledRun, float]], key: str
) -> None:
    """Row 5 item (2), W3S2.A2 to A4: VERIFIED, regularity `NO_RANK_LOSS_DETECTED`, no
    `state_point` row failing; at each edge point `stability` bitwise `saturation`, |tm*| within
    1e-12; the outlet T within 1e-8 relative of VCM.A6 (11, 14, 15) or A7 (12); the duty within
    1e-8 relative + τ_E of VCM.A12."""
    run, seconds = runs[key]
    name = key[:5]
    _, top, bottom, _ = CASES[name]
    certificate = run.certificate
    checks = {c.id: c for c in certificate.checks}
    points = {p.connection: p for p in run.certified.stream_points}
    duty = run.state()[f"{name}~Q[duty]"]
    tau_e = float(checks[f"energy_balance.{name}"].tolerance)
    outlets = [port for port in ("top", "bottom") if port in RUNS[key].get("outlets", SPECS)]
    status, regularity = certificate.verification_status, certificate.regularity.status
    print(f"\n{key}: {status}, regularity {regularity}, {seconds:.2f} s; Q {duty!r} W "
          f"(VCM.A12 {DUTIES[name]}, tau_E {tau_e!r})")  # fmt: skip
    assert certificate.verification_status == "VERIFIED"
    assert certificate.regularity.status == "NO_RANK_LOSS_DETECTED"
    assert not [
        c.id for c in certificate.checks if c.id.startswith("state_point.") and c.result == "fail"
    ]
    assert _within(duty, DUTIES[name], tau_e)
    for port in outlets:
        stream = top if port == "top" else bottom
        point = f"{SPECS[port][0]}#xp"
        stability = checks[f"phase_admissibility.{point}.stability"]
        saturation = checks[f"phase_admissibility.{point}.saturation"]
        t = points[f"S{stream}"].temperature
        t_ref = Decimal(STREAMS[stream]["T_K"])
        print(f"   {point}: stability {stability.value!r}, saturation {saturation.value!r}; "
              f"T{stream} {t!r} (rel {abs(Decimal(t) - t_ref) / t_ref:.2e})")  # fmt: skip
        betas = BETAS[key][point]
        print(f"   {point}: {len(betas)} evaluations, x[beta] {sorted(set(betas))}")
        assert betas and all(b.hex() == SPECS[port][1].hex() for b in betas), set(betas)
        assert stability.result == saturation.result == "pass"
        assert float(stability.value).hex() == float(saturation.value).hex()
        assert abs(float(stability.value)) <= EDGE_TM
        assert _within(t, t_ref)


# -- (3) zero flow -------------------------------------------------------------------------------

#: T-100's feed 10 of EDC and VC only (the top dormant under T-100's split), and of HCl only (the
#: bottom dormant).
HEAVIES: Final = {c: float(STREAMS[10]["n_mol_s"][c]) if c in ("EDC", "VC") else 0.0 for c in IDS}
LIGHTS: Final = {c: float(STREAMS[10]["n_mol_s"][c]) if c == "HCl" else 0.0 for c in IDS}


def _bits(value: float) -> str:
    return float(value).hex()


def _label(run: V2CompiledRun, form: str) -> tuple[str, tuple[str, str]]:
    (label,) = run.problem.compiled.labels[("T-100", form)]
    return label.swapped, label.report


def test_3_top_dormant() -> None:
    """Row 5 item (3): an inlet of EDC and VC only under T-100's split, both outlets specified:
    `top_dormant` present, `S_top#xform` swapped (`not_applicable(zero_flow)`), ĥ_T bitwise ĥ_I,
    `sep_energy` kept, VERIFIED."""
    run = _run(separator_revision("T-100", amounts=HEAVIES))
    state = run.state()
    print(
        f"\nT-100 top dormant: {run.result.outcome} {run.certificate.verification_status}; "
        f"{_label(run, 'top_dormant')}; h_T {_bits(state['S11~h'])}, h_I {_bits(state['S10~h'])}; "
        f"Q {state['T-100~Q[duty]']!r} W"
    )
    assert run.problem.zero_flow_form("T-100:top_dormant", run.result.x) == "present"
    assert run.problem.zero_flow_form("T-100:bottom_dormant", run.result.x) == "absent"
    assert _label(run, "top_dormant") == ("S_top#xform", ("not_applicable", "zero_flow"))
    assert "T-100.sep_energy" in run.problem.row_ids
    assert _bits(state["S11~h"]) == _bits(state["S10~h"])
    assert run.certificate.verification_status == "VERIFIED"


def test_3_duty_and_top_with_the_bottom_dormant() -> None:
    """Row 5 item (3): an inlet of HCl only, Q and the top specified, the bottom dormant:
    `bottom_dormant` swaps `sep_energy` (`tested`, `zero_flow_conflict`), ĥ_B bitwise ĥ_I,
    VERIFIED. Q is the one of the two-specification solve on the same inlet (its bottom
    dormant too, there `S_bottom#xform` leaves), so the swapped row holds at closure."""
    both = _run(separator_revision("T-100", amounts=LIGHTS))
    assert both.certificate.verification_status == "VERIFIED"
    assert _label(both, "bottom_dormant") == ("S_bottom#xform", ("not_applicable", "zero_flow"))
    q = both.state()["T-100~Q[duty]"]
    run = _run(separator_revision("T-100", outlets=("top",), duty=q, amounts=LIGHTS))
    state = run.state()
    print(
        f"\nT-100 duty + top, bottom dormant: {run.result.outcome} "
        f"{run.certificate.verification_status}; {_label(run, 'bottom_dormant')}; "
        f"h_B {_bits(state['S12~h'])}, h_I {_bits(state['S10~h'])}; Q {q!r} W"
    )
    assert run.problem.zero_flow_form("T-100:bottom_dormant", run.result.x) == "present"
    assert _label(run, "bottom_dormant") == ("T-100.sep_energy", ("tested", "zero_flow_conflict"))
    assert "T-100.sep_energy" not in run.problem.row_ids
    assert _bits(state["S12~h"]) == _bits(state["S10~h"])
    assert run.certificate.verification_status == "VERIFIED"


# -- (4) a split without a member ----------------------------------------------------------------


def test_4_split_top_without_vc_is_refused() -> None:
    """Amendment 9-3: every carried amount needs its member; `split_top` without VC is refused
    `parameter_missing(<instance>, split_top[VC])` before the compile."""
    split = {c: 1.0 if c == "HCl" else 0.0 for c in IDS if c != "VC"}
    with pytest.raises(V2RunRefusedError) as refused:
        _run(separator_revision("T-100", split=split))
    found = refused.value.refusals
    print(f"\nsplit_top without VC: {found}")
    assert Coded("parameter_missing", {"instance": "T-100", "parameter": "split_top[VC]"}) in found


# -- (6) E-F6-9 on T-100 (DECISION W3-WO3b-5) ---------------------------------------------------

#: The square specification sets (W3 registration §2.2) and the item (2) run each is solved by.
SETS: Final = {"top+bottom": "T-100", "Q+top": "T-100-duty-top", "Q+bottom": "T-100-duty-bottom"}
#: W3-S1's adopted configurations (`docs/derivations/scripts/w3_s1_zero_flow.py`).
BENCHMARK: Final[dict[str, Any]] = json.loads(
    (ROOT / "benchmarks/w3/zero_flow_forms.json").read_text(encoding="utf-8")
)


def _e_f6_9_case(runs: dict[str, tuple[V2CompiledRun, float]]) -> generator.Case:
    """T-100 with every pattern of S10, S11, S12: the route's topology on W3.1a's records,
    compiled at the solved state of the set with the dormant connections' amounts at +0.0;
    columns the outlets' (n, ĥ, P), Q and each specified outlet's X input."""

    def build(dormant: frozenset[str], spec_set: str) -> generator.Built:
        run = runs[SETS[spec_set]][0]
        parsed = parse(separator_revision("T-100", **RUNS[SETS[spec_set]]))
        material = route._material(
            parsed, stack(), route.energy_scales(F6_COMPILED_V1.as_document())
        )
        topology = route._topology(parsed, material)
        model, provider = material.fresh()
        x = dict(run.state())
        for connection in dormant:
            for c in IDS:
                x[f"{connection}@mixed~n[{c}]"] = 0.0
            if connection == "S10":
                x["S10~h"] = 0.0  # a dormant feed's ĥ is its form's label `zero`
        if dormant == {"S10", "S11", "S12"} and spec_set == "top+bottom":
            # every row but `sep_energy` and the labels holds; start at their solution (Q 0, ĥ
            # the labels' +0.0), as the reactor's ξ (DECISION W3-WO3b-5): a Newton step from the
            # flowing Q leaves 1e-13 roundoff on the dormant amounts (FINDING W3-WO3b-F1)
            x.update({"T-100~Q[duty]": 0.0, "S11~h": 0.0, "S12~h": 0.0})
        # the route's openings (`v2_compiled_run._compile`) of the units' own points (the feed's;
        # the separator has none), compiled at the pattern's state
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
        outlets = RUNS[SETS[spec_set]].get("outlets", ("top", "bottom"))
        columns = (
            *(f"S{s}@mixed~n[{c}]" for s in (11, 12) for c in IDS),
            *(f"S{s}~{f}" for s in (11, 12) for f in ("h", "P")),
            "T-100~Q[duty]",
            *(f"{SPECS[port][0]}~x[vapor_fraction]" for port in outlets),
        )
        triggers = {"top_dormant": "S11", "bottom_dormant": "S12"}
        return generator.Built(compiled, x, "T-100", columns, triggers, model)

    return generator.Case(
        "T-100 (std.component_separator)", ("S10", "S11", "S12"), tuple(SETS), build
    )


def _block(built: generator.Built) -> list[str]:
    entries, _ = generator._jacobian(built)
    return [r.removeprefix("T-100.") for r in generator._block_rows(built, entries)]


def test_6_e_f6_9_on_t_100(runs: dict[str, tuple[V2CompiledRun, float]]) -> None:
    """Row 5 item (6): every pattern of the three square sets judged without a failure; at the
    registered (adopted) configurations the block is square and regular, 17 x 17 with both
    outlets specified and 16 x 16 with the duty and one, its rows the JSON's."""
    case = _e_f6_9_case(runs)
    report = generator.run([case])
    print(
        f"\nE-F6-9 {case.name}: judged {report.judged} ({report.unbalanced} with failing mole "
        f"rows), infeasible {report.infeasible}, failures {report.failures}"
    )
    assert report.failures == []
    registered = {
        (c["mode"], c["pattern"]["top"], c["pattern"]["bottom"]): c
        for c in BENCHMARK["configurations"]
        if (c["unit"], c["case"], c["variant"]) == (MODEL, "T-100", "adopted") and c["mode"] in SETS
    }
    assert len(registered) == 12
    for (mode, top, bottom), entry in sorted(registered.items()):
        pattern = frozenset(s for s, state in (("S11", top), ("S12", bottom)) if state == "dormant")
        built = case.build(pattern, mode)
        rows = _block(built)
        print(f"  {mode} top {top} bottom {bottom}: {len(rows)} x {len(built.columns)}: {rows}")
        assert entry["regular"] and entry["square"]
        assert (len(rows), len(built.columns)) == (entry["rows"], entry["columns"])
        assert sorted(rows) == sorted(entry["row_ids"])
    assert {(m, registered[(m, "flowing", "flowing")]["rows"]) for m in SETS} == {
        ("top+bottom", 17), ("Q+top", 16), ("Q+bottom", 16),
    }  # fmt: skip


# -- (6) E-F6-4: the coverage matrix's separator rows --------------------------------------------

#: The five v2 methods: the separator `built` on `cubic.pr-v1`, `limitation` on the four others
#: (X10G registration §5.4 projected `built`; W3 rulings §21).
V2_METHODS: Final = (
    "composed.coolprop-heos-v1", "composed.iapws95-v1", "composed.pr-c1-v1",
    "composed.wilson-ig-v2", "cubic.pr-v1",
)  # fmt: skip


def _matrix_rows() -> dict[str, dict[str, Any]]:
    table = json.loads(cm.TABLE.read_text(encoding="utf-8"))
    return {
        r["method"]: r for r in table["rows"] if r["unit"] == MODEL and r["definition"] == "mat-v1"
    }


def test_6_the_separator_rows_of_the_matrix() -> None:
    """Row 5 item (6), E-F6-4 (W3 rulings §21.2; F6GAP rulings §2.5, G1.11): the committed
    table's separator row `built` (case VERIFIED) on `cubic.pr-v1` and on the two delegating
    pure-fluid methods GAP-1 serves, `limitation` on the two mixture methods."""
    rows = _matrix_rows()
    found = {m: (rows[m]["class"], (rows[m]["case"] or {}).get("status")) for m in V2_METHODS}
    print(f"\nE-F6-4 {MODEL}: {found}")
    built = ("composed.coolprop-heos-v1", "composed.iapws95-v1", "cubic.pr-v1")
    assert {m: found[m] for m in built} == dict.fromkeys(built, ("built", "VERIFIED"))
    assert {m: c for m, (c, _) in found.items() if m not in built} == dict.fromkeys(
        ("composed.pr-c1-v1", "composed.wilson-ig-v2"), "limitation"
    )


def _registered_v2_methods(registry: Any) -> list[Any]:
    """Every registered v2 property method: `conn:mat-v1` provided, no `legacy:` token."""
    return sorted(
        (
            m
            for m in registry.descriptors(("property_method",))
            if "conn:mat-v1" in m.document["provides"]
            and not any(t.startswith("legacy:") for t in m.document["provides"])
        ),
        key=lambda m: m.id,
    )


def _methods_under_test() -> list[str]:
    return [m.id for m in _registered_v2_methods(cm._builtin_registry())]  # noqa: SLF001


@pytest.mark.parametrize("method", _methods_under_test())
def test_6_the_delegating_rows_are_refused_typed(method: str) -> None:
    """W3S3.A4 (W3 rulings §21.7): on every registered v2 property method the separator's
    admission is empty iff `flash:PBETA` is provided, else one `capability_missing`; and the
    case compiled with admission bypassed (rc10's route) compiles iff the token is provided,
    else the material layer refuses `construct_unavailable(state_point_spec:beta/P,
    design-lane)`: the token and the registration agree, neither can move alone."""
    registry = cm._builtin_registry()  # noqa: SLF001
    (unit,) = [u for u in registry.descriptors(("unit_model",)) if u.id == MODEL]
    (found,) = [m for m in _registered_v2_methods(registry) if m.id == method]
    provided = "flash:PBETA" in found.document["provides"]
    document = cm.case_revision(unit, found, cm.load_bases()[method])
    parsed = parse(document)
    refusals = admit(parsed)
    print(f"\nA4 {method}: provided {provided}, admission {refusals}")
    if provided:
        assert refusals == ()
    else:
        (refusal,) = refusals
        assert refusal.code == "capability_missing"
        assert refusal.params["capability"] == "flash:PBETA"

    def compile_points() -> tuple[str, ...]:
        material = route._material(  # noqa: SLF001
            parsed,
            cm._store(),
            energy_scales(F6_COMPILED_V1.as_document()),  # noqa: SLF001
        )
        topology = route._topology(parsed, material)  # noqa: SLF001
        compiled = route._compile(  # noqa: SLF001
            parsed, topology, material.fresh(), data_lock_sha256(material.lock.document)
        )
        return tuple(compiled.points)

    if method == "composed.coolprop-heos-v1":
        # The material layer anchors the method before it compiles (W3-CI1 F: macOS and Windows
        # legs carry no coolprop extra, X07a); the admission above is judged everywhere. Since
        # GAP-1 (F6GAP) coolprop provides flash:PBETA, so the guard precedes both branches.
        require_coolprop()
    if provided:
        assert len(compile_points()) == 3
        return
    with pytest.raises(V2RunRefusedError) as refused:
        compile_points()
    (coded,) = refused.value.refusals
    assert coded.code == "construct_unavailable"
    assert coded.params["construct"] == "state_point_spec:beta/P"
    assert coded.params["foundation"] == "design-lane"
