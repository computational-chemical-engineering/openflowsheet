"""LINE07 F6-WO7c, L07-SPEC1 S1.3 to S1.10: energy connections on the compiled route (ADR 0065
D10; `units_v2.energy`).

The cases are L07-SPEC1 §1.6's registered states: the sheet method (`h_mass`, P = P_r, (1, 1, 1)
mol/s per side, heaters without a pressure drop) through `run_v2_compiled`, from the route's own
start. Expected values: `docs/derivations/scripts/l07_spec1_reference.json` and
`f6_std_seed_reference.json` (HD-a). Run with `-s` for the measured numbers.
"""

from __future__ import annotations

import copy
import dataclasses
import json
import math
import struct
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest
import scipy.sparse as sp
from sheet_method import RUN_POLICY
from test_route_c3 import PRESSURE, TEMPERATURE, _amounts, _connection, _instance, _quantity
from test_route_c3 import revision as _revision
from test_route_c3 import sheet_route as _sheet_route

from openflowsheet.application import v2_compiled_run as route
from openflowsheet.application.v2_compiled_run import V2RunRefusedError, run_v2_compiled
from openflowsheet.application.validation import v2_admission
from openflowsheet.compiled import EvaluationContext
from openflowsheet.revision_v2 import parse
from openflowsheet.units_v2 import energy
from openflowsheet.units_v2.types import ContributionV2

ROOT: Final = Path(__file__).resolve().parents[2]
REFERENCE: Final = json.loads(
    (ROOT / "docs/derivations/scripts/l07_spec1_reference.json").read_text()
)["cases"]
#: The registered method of S1.3 (`test_cycle_start.py`).
METHOD: Final = "composed.wilson-ig-v2"
N: Final = (1.0, 1.0, 1.0)
P_R: Final = 1.0e5
#: L07-SPEC1 §1.7's registered tolerances.
T_BOUND: Final = 3.4e-6
Q_BOUND: Final = 1.31e-3
BALANCE_BOUND: Final = 2.002e-3
H_BOUND: Final = 3.34e-3
#: HD-a (`f6_std_seed_reference.json`): Q (W) and both outlets' T (K).
HD_Q: Final = 6000.0
HD_T: Final = 320.0


@pytest.fixture
def sheet_route(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """`test_route_c3`'s route on the sheet method."""
    found: dict[str, Any] = _sheet_route.__wrapped__(monkeypatch)
    return found


def _t(sid: str, stream: str, value: float) -> dict[str, Any]:
    target = {"derived": "T", "version": "1.0.0", "stream": stream}
    return _spec(sid, target, "temperature", "K", value)


def _spec(
    sid: str, target: Mapping[str, Any], kind: str, unit: str, value: float
) -> dict[str, Any]:
    return {
        "id": sid,
        "target": dict(target),
        "kind": kind,
        "unit": unit,
        "value": value,
        "tolerance": {"absolute": 1e-6},
        "role": "fixed",
        "provenance": "L07-SPEC1 1.6",
    }


def _energy(ident: str, source: str, target: str, definition: str = "heat-v1") -> dict[str, Any]:
    ends = [dict(zip(("instance", "port"), e.split("."), strict=True)) for e in (source, target)]
    return {
        "id": ident, "kind": "energy", "from": ends[0], "to": ends[1], "definition": definition,
    }  # fmt: skip


def _train(k: int, t_feed: float, n: Sequence[float] = N) -> tuple[list[Any], list[Any], list[Any]]:
    """`F<k>` (n, t_feed, P_r) -> `E-10<k>` -> `K<k>` on `I<k>`, `O<k>`: the instances, the
    connections and the feed's specifications."""
    feed = {
        "t_spec": _quantity("temperature", "K", t_feed, TEMPERATURE),
        "p_spec": _quantity("pressure", "Pa", P_R, PRESSURE),
    }
    heater = {"pressure_drop": _quantity("pressure", "Pa", 0.0, PRESSURE)}
    instances = [
        {**_instance(f"F{k}", "std.feed", feed), "semantic_role": "feed"},
        {**_instance(f"E-10{k}", "std.heater", heater), "semantic_role": "heater"},
        {**_instance(f"K{k}", "std.sink", {}), "semantic_role": "product_sink"},
    ]
    connections = [
        _connection(f"I{k}", (f"F{k}", "outlet"), (f"E-10{k}", "inlet")),
        _connection(f"O{k}", (f"E-10{k}", "outlet"), (f"K{k}", "inlet")),
    ]
    amounts = [{**a, "id": f"{a['id']}_{k}"} for a in _amounts(f"I{k}", tuple(n))]
    return instances, connections, amounts


FORWARD: Final = ("E-101.duty", "E-102.duty")


def _document(
    feeds: Sequence[float],
    specifications: Sequence[dict[str, Any]],
    ends: tuple[str, str] | None = FORWARD,
    amounts: Mapping[int, Sequence[float]] | None = None,
) -> dict[str, Any]:
    """One train per feed T in `feeds`, `Q1` joining `ends`, and the trains' amounts (default N)."""
    parts = [_train(k, t, (amounts or {}).get(k, N)) for k, t in enumerate(feeds, start=1)]
    instances, connections, pinned = ([x for part in parts for x in part[i]] for i in range(3))
    joined = [] if ends is None else [_energy("Q1", *ends)]
    return _revision(instances, connections + joined, [*pinned, *specifications])


def _hd_a(ends: tuple[str, str] | None = FORWARD) -> dict[str, Any]:
    """HD-a: the donor 340 -> 320 K, the receiver fed at 300 K."""
    return _document((340.0, 300.0), [_t("T_1", "O1", HD_T)], ends)


def _cr_1(ends: tuple[str, str] = FORWARD) -> dict[str, Any]:
    """CR-1: E-101 condenses 430 K vapour to 330 K liquid, E-102 boils 300 K liquid."""
    return _document((430.0, 300.0), [_t("T_1", "O1", 330.0)], ends)


REVERSED: Final = FORWARD[::-1]


#: The sheet's run policy with `power` at `heat_rate`'s entries (it carries none: S1.4's shaft).
POLICY: Final = dataclasses.replace(
    RUN_POLICY,
    scales={**RUN_POLICY.scales, "power": RUN_POLICY.scales["heat_rate"]},
    residual_tolerances={
        **RUN_POLICY.residual_tolerances,
        "power": RUN_POLICY.residual_tolerances["heat_rate"],
    },
)


def _run(document: dict[str, Any], policy: Any = RUN_POLICY) -> Any:
    return run_v2_compiled(document, None, policy)  # type: ignore[arg-type]


def _spelled(coded: Any) -> str:
    return f"{coded.code}({', '.join(str(v) for v in coded.params.values())})"


class Solved:
    """A run's `Q1~Q`, each stream's T and ĥ, the verifier's D4.1 heats by heater and the sum of
    product minus feed enthalpy flows."""

    def __init__(self, document: dict[str, Any], label: str) -> None:
        self.run = run = _run(document)
        self.state = state = run.state()
        self.status = run.certificate.verification_status
        self.t = {p.connection: p.temperature for p in run.certified.stream_points}
        self.h = {c: state[f"{c}~h"] for c in run.problem.topology.layouts}
        self.q = state["Q1~Q"]
        self.checks = {c.id: c for c in run.certificate.checks}
        verifier = _verifier(run)
        units = {u.unit: u for u in verifier.energy_units()}
        self.heats = {name: u.duties for name, u in units.items()}
        self.balance = math.fsum(
            sign * s.enthalpy_flow
            for u in units.values()
            for sign, streams in ((1.0, u.outlets), (-1.0, u.inlets))
            for s in streams
        )
        print(
            f"\n{label}: {run.result.outcome} {self.status} in {len(run.result.attempts)} attempts;"
            f" Q1~Q {self.q!r} W, T {self.t}, heats {self.heats}, balance {self.balance!r} W"
        )


def _verifier(run: Any) -> Any:
    from openflowsheet.verify.v2_certificate import _Verifier

    return _Verifier(run.evidence)


def _bits(value: float) -> bytes:
    return struct.pack(">d", value)


# -- S1.3, S1.4: admission, structure and Jacobian --


def _registered_pair(ends: tuple[str, str] | None, specification: dict[str, Any]) -> dict[str, Any]:
    """HD-a's topology on a registered method: the coverage matrix's `std.heater` case twice
    (the copy's ids with `2`), the heaters' duties joined, `specification` in place of theirs."""
    import coverage_matrix as cm

    from openflowsheet.registry import default_registry

    registry = default_registry()
    method = registry.resolve("property_method", METHOD)
    unit = registry.resolve("unit_model", "std.heater")
    document = cm.case_revision(unit, method, cm.load_bases()[METHOD])
    document["specifications"] = [s for s in document["specifications"] if s["id"] != "q_unit"]
    names = {x["id"]: f"{x['id']}2" for x in (*document["instances"], *document["connections"])}
    for member in ("instances", "connections", "specifications"):
        copied = copy.deepcopy(document[member])
        for entry in copied:
            entry["id"] = f"{entry['id']}2"
            for end in ("from", "to"):
                if end in entry:
                    entry[end]["instance"] = names[entry[end]["instance"]]
            if "target" in entry:
                stream, _, rest = entry["target"]["variable"].partition("@")
                entry["target"]["variable"] = f"{names[stream]}@{rest}"
        document[member] += copied
    if ends is not None:
        document["connections"].append(_energy("Q1", *ends))
    document["specifications"].append(specification)
    return document


@pytest.mark.parametrize("ends", [("unit.duty", "unit2.duty"), ("unit2.duty", "unit.duty")])
def test_s1_3_the_public_route_admits_two_joined_heaters(ends: tuple[str, str]) -> None:
    """Two registered `std.heater`s joined on their inlet ports are admitted, with HD-a's T
    specification and with `Q1` specified."""
    specified = _registered_pair(ends, _spec("q", {"energy": "Q1"}, "heat_rate", "W", 1000.0))
    t = _t("T_1", _outlet_of(specified, "unit"), 320.0)
    for document in (specified, _registered_pair(ends, t)):
        admission = v2_admission(parse(document))
        assert ([_spelled(r) for r in admission.refusals], admission.outcome) == ([], "compiled")


def _outlet_of(document: dict[str, Any], unit: str) -> str:
    (found,) = (
        c["id"]
        for c in document["connections"]
        if c["kind"] == "material" and c["from"]["instance"] == unit
    )
    return str(found)


def _jacobian(problem: Any, values: Mapping[str, float]) -> dict[tuple[str, str], float]:
    """The unscaled residual Jacobian at `values` by (row, column), structural entries only."""
    x = np.array([values[v] for v in problem.variable_ids], dtype=np.float64)
    meta = problem.backend.metadata
    found = problem.backend.jacobian(
        x, EvaluationContext(meta.model_version, meta.constants_sha256)
    )
    assert found.status == "ok"
    matrix = sp.coo_matrix(
        sp.csc_matrix(
            (found.data, found.indices, found.indptr),
            shape=(len(found.row_ids), len(found.col_ids)),
        )
    )
    return {
        (found.row_ids[i], found.col_ids[j]): float(v)
        for i, j, v in zip(matrix.row, matrix.col, matrix.data, strict=True)
    }


def _unit_entries(
    jacobian: Mapping[tuple[str, str], float], unit: str, column: str
) -> dict[str, bytes]:
    return {r: _bits(v) for (r, c), v in jacobian.items() if c == column and r.startswith(unit)}


@pytest.mark.parametrize(
    ("ends", "signs"),
    [(FORWARD, {"E-101": -1.0, "E-102": 1.0}), (REVERSED, {"E-101": 1.0, "E-102": -1.0})],
    ids=["forward", "reversed"],
)
def test_s1_4_the_units_rows_read_sigma_times_the_connection(
    sheet_route: dict[str, Any], ends: tuple[str, str], signs: dict[str, float]
) -> None:
    joined = _run(_hd_a(ends))
    apart = _hd_a(None)
    apart["specifications"].append(
        _spec("Q_2", {"variable": "E-102~Q[duty]"}, "heat_rate", "W", 6000.0)
    )
    compared = _run(apart)
    ports = {unit: f"{unit}~Q[duty]" for unit in signs}
    ids = joined.problem.variable_ids
    assert ids.count("Q1~Q") == 1
    assert not set(ports.values()) & set(ids)
    assert set(ports.values()) <= set(compared.problem.variable_ids)
    state = joined.state()
    at = {**state, **{ports[u]: s * state["Q1~Q"] for u, s in signs.items()}}
    ours, theirs = _jacobian(joined.problem, state), _jacobian(compared.problem, at)
    for unit, sign in signs.items():
        expected = _unit_entries(theirs, unit, ports[unit])
        scaled = {r: _bits(sign * struct.unpack(">d", v)[0]) for r, v in expected.items()}
        assert scaled == {f"{unit}.htr_energy": _bits(sign)}
        assert _unit_entries(ours, unit, "Q1~Q") == scaled
    # every other entry of the units' rows is the unconnected problem's
    rest = {k: _bits(v) for k, v in ours.items() if k[1] != "Q1~Q" and k[0].startswith("E-")}
    same = {k: _bits(v) for k, v in theirs.items() if k[1] not in ports.values()}
    assert rest == {k: v for k, v in same.items() if k[0].startswith("E-")}


class _StopError(Exception):
    """Ends a run at its start: the problem is compiled, nothing is solved."""


def _shaft(joined: bool) -> dict[str, Any]:
    """`std.turbine` T-1 (5e5 -> 1e5 Pa) and `std.compressor` C-1 (1e5 -> 2e5 Pa) on 450 K vapour,
    `W1` from the turbine's `work` to the compressor's; apart, C-1's work is specified."""
    instances, connections, amounts = [], [], []
    for k, model, p_in, p_out in ((1, "turbine", 5.0e5, 1.0e5), (2, "compressor", 1.0e5, 2.0e5)):
        found, wired, pinned = _train(k, 450.0)
        found[0]["parameters"]["p_spec"]["value"] = p_in
        found[1].update(
            model={"id": f"std.{model}", "version": "1.0.0", "artifact_ref": None},
            semantic_role=model,
            parameters={
                "p_spec": _quantity("pressure", "Pa", p_out, PRESSURE),
                "eta": _quantity("dimensionless", "1", 0.8, [0] * 7),
            },
        )
        instances += found
        connections += wired
        amounts += pinned
    if joined:
        connections.append(_energy("W1", "E-101.work", "E-102.work", "work-v1"))
    else:
        amounts.append(_spec("W_2", {"variable": "E-102~W[work]"}, "power", "W", 1.0))
    return _revision(instances, connections, amounts)


def test_s1_4_work_v1_on_a_turbine_and_a_compressor(
    sheet_route: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Compile only: both machines' `mch_energy` and `mch_work` rows read sigma times `W1~W`; so
    does their re-seed (D8 `unit_code`), which writes the shaft's variable."""
    problems: list[Any] = []

    def stopped(problem: Any) -> Any:
        problems.append(problem)
        raise _StopError

    monkeypatch.setattr(route, "_start", stopped)
    for joined in (True, False):
        with pytest.raises(_StopError):
            _run(_shaft(joined), POLICY)
    shaft, apart = problems
    signs = {"E-101": -1.0, "E-102": 1.0}
    assert "W1~W" in shaft.variable_ids
    assert not [v for v in shaft.variable_ids if v.endswith("~W[work]")]
    work = -8000.0
    values: dict[str, float] = {}
    for vid in {*shaft.variable_ids, *apart.variable_ids}:
        stream, _, field = vid.partition("~")
        # vapour near 450 K everywhere; the isentropic entropy is the re-seed's
        high = stream == "I1"
        pressure = 5.0e5 if high else 1.0e5
        values[vid] = {"P": pressure, "h": 1.5e5, "x[feed_t]": 450.0}.get(field, 1.0)
    values.update({"W1~W": work, "E-101~W[work]": -work, "E-102~W[work]": work})
    seeded = []
    for problem in problems:
        x = np.array([values[v] for v in problem.variable_ids], dtype=np.float64)
        problem._x = x
        x = problem.reactivate(x, frozenset({"O1~h", "O2~h"}))
        seeded.append(dict(zip(problem.variable_ids, map(float, x), strict=True)))
    ours, theirs = seeded
    # the compressor's re-seed is the last to write the shaft
    assert _bits(ours["W1~W"]) == _bits(theirs["E-102~W[work]"])
    assert {v: ours[v] for v in ("O1~h", "O2~h")} == {v: theirs[v] for v in ("O1~h", "O2~h")}
    at = {**theirs, **{f"{u}~W[work]": s * ours["W1~W"] for u, s in signs.items()}}
    for problem, state in ((shaft, ours), (apart, at)):
        for pid, bound in problem.compiled.points.items():
            inputs = tuple(state[v] for v in (*bound.amounts, *bound.spec_inputs))
            problem.model.open(pid, inputs)
    jacobians = _jacobian(shaft, ours), _jacobian(apart, at)
    for unit, sign in signs.items():
        expected = _unit_entries(jacobians[1], unit, f"{unit}~W[work]")
        assert set(expected) == {f"{unit}.mch_energy", f"{unit}.mch_work"}
        scaled = {r: _bits(sign * struct.unpack(">d", v)[0]) for r, v in expected.items()}
        assert _unit_entries(jacobians[0], unit, "W1~W") == scaled


# -- S1.5 to S1.7: HD-a, HD-a-rev, CR-1 --


def _hd_a_holds(found: Solved, q: float) -> None:
    assert (found.run.result.outcome, found.status) == ("CONVERGED", "VERIFIED")
    assert abs(found.q - q) <= Q_BOUND
    assert abs(found.t["O1"] - HD_T) <= T_BOUND
    assert abs(found.t["O2"] - HD_T) <= T_BOUND
    ((donor,), (receiver,)) = found.heats["E-101"], found.heats["E-102"]
    assert _bits(donor) == _bits(-receiver)
    assert donor < 0.0
    assert abs(found.balance) <= BALANCE_BOUND


def test_s1_5_hd_a(sheet_route: dict[str, Any]) -> None:
    _hd_a_holds(Solved(_hd_a(), "HD-a"), HD_Q)


def test_s1_6_hd_a_reversed(sheet_route: dict[str, Any]) -> None:
    _hd_a_holds(Solved(_hd_a(REVERSED), "HD-a-rev"), -HD_Q)


@pytest.mark.parametrize("ends", [FORWARD, REVERSED], ids=["forward", "reversed"])
def test_the_start_does_not_depend_on_the_instances_order(
    sheet_route: dict[str, Any], ends: tuple[str, str]
) -> None:
    """The receiver written first waits for the donor's duty (DECISION F6-WO7c-3): the start is
    already the solution, as with the donor first."""
    document = _hd_a(ends)
    document["instances"].reverse()
    found = Solved(document, "HD-a, instances reversed")
    _hd_a_holds(found, HD_Q if ends == FORWARD else -HD_Q)


def test_item_2_a_by_port_reading_in_the_solver_is_not_verified(
    sheet_route: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    """The silent error HD-a is registered for: both inlet ports reading +`~Q` solves to a
    receiver at 280 K; the verifier's own reading fails the donor's balance by 12000 W."""
    rejected = {k: float(v) for k, v in REFERENCE["HD-a-by-port"].items()}
    monkeypatch.setattr(energy, "sigma", lambda _, port: 1.0 if port == "inlet" else -1.0)
    found = Solved(_hd_a(), "HD-a by port")
    assert found.run.result.outcome == "CONVERGED"
    assert abs(found.q - rejected["Q_connection"]) <= Q_BOUND
    assert abs(found.t["O2"] - rejected["receiver_out"]) <= T_BOUND
    assert abs(found.balance - rejected["sum_D41_inputs"]) <= BALANCE_BOUND
    assert found.status != "VERIFIED"
    failed = {i: c for i, c in found.checks.items() if c.result == "fail"}
    assert abs(abs(failed["energy_balance.E-101"].value) - 12000.0) <= BALANCE_BOUND
    # the solver's own rows hold: only the verifier's reading sees it
    assert not [i for i in failed if i.startswith("residual.")]


@pytest.mark.parametrize("ends", [FORWARD, REVERSED], ids=["forward", "reversed"])
def test_s1_7_cr_1(sheet_route: dict[str, Any], ends: tuple[str, str]) -> None:
    expected = {k: float(v) for k, v in REFERENCE["CR-1"].items()}
    found = Solved(_cr_1(ends), "CR-1")
    key = "Q_connection" if ends == FORWARD else "Q_connection_reversed"
    assert (found.run.result.outcome, found.status) == ("CONVERGED", "VERIFIED")
    assert abs(found.q - expected[key]) <= Q_BOUND
    assert abs(found.t["O2"] - expected["reboiler_T_out"]) <= T_BOUND
    for stream, h in (("I1", "condenser_h_in"), ("O1", "condenser_h_out"),
                      ("I2", "reboiler_h_in"), ("O2", "reboiler_h_out")):  # fmt: skip
        assert abs(found.h[stream] - expected[h]) <= H_BOUND, stream
    assert abs(found.heats["E-101"][0] - expected["duty_condenser"]) <= Q_BOUND
    assert abs(found.heats["E-102"][0] - expected["duty_reboiler"]) <= Q_BOUND
    assert abs(found.balance) <= BALANCE_BOUND


# -- S1.8 to S1.10: the boundary, targets and probes --


def _refusals(document: dict[str, Any]) -> list[str]:
    with pytest.raises(V2RunRefusedError) as refused:
        _run(document)
    return [_spelled(r) for r in refused.value.refusals]


def test_s1_8_a_an_unconnected_port_is_the_unit_s_own_variable(
    sheet_route: dict[str, Any],
) -> None:
    """HD-a without `Q1`: each heater owns `<unit>~Q[duty]`, its declaration and contribution are
    the unit's own objects (nothing is rewritten), and Q is the closed form's. That HTR-* and the
    coverage matrix's heater rows are bitwise what they were before F6-WO7c is measured in
    `docs/F6_DECISIONS.md` (F6-WO7c, S1.8 (a))."""
    document = _hd_a(None)
    target = {"variable": "E-102~Q[duty]"}
    document["specifications"].append(_spec("Q_2", target, "heat_rate", "W", HD_Q))
    run = _run(document)
    assert run.certificate.verification_status == "VERIFIED"
    compiled, state = run.problem.compiled, run.state()
    assert compiled.energies == ()
    for given, decl in zip(compiled.contributed, compiled.declarations, strict=True):
        assert given is decl
        assert [v for v in decl.owned_variables if v not in state] == []
    assert abs(state["E-101~Q[duty]"] + HD_Q) <= Q_BOUND
    assert abs(state["E-102~Q[duty]"] - HD_Q) <= Q_BOUND
    contribution = ContributionV2()
    assert energy.connected(contribution, {}) is contribution


def test_s1_8_b_a_connected_port_has_no_variable_to_specify(sheet_route: dict[str, Any]) -> None:
    target = {"variable": "E-101~Q[duty]"}
    document = _document((340.0, 300.0), [_spec("q_1", target, "heat_rate", "W", -6000.0)])
    expected = "specification_target_unknown(q_1)"
    assert _refusals(document) == [expected]
    registered = _registered_pair(
        ("unit.duty", "unit2.duty"),
        _spec("q_1", {"variable": "unit~Q[duty]"}, "heat_rate", "W", 1.0),
    )
    assert expected in {_spelled(r) for r in v2_admission(parse(registered)).refusals}


def _q1(value: float) -> dict[str, Any]:
    return _spec("Q_1", {"energy": "Q1"}, "heat_rate", "W", value)


def _sp_1(ends: tuple[str, str], value: float) -> dict[str, Any]:
    """SP-1: HD-a with the donor's T specification replaced by `{energy: Q1}`."""
    return _document((340.0, 300.0), [_q1(value)], ends)


def _sp_1_holds(found: Solved) -> bool:
    return (
        found.status == "VERIFIED"
        and abs(found.t["O1"] - HD_T) <= T_BOUND
        and abs(found.t["O2"] - HD_T) <= T_BOUND
    )


SP_1: Final = [(FORWARD, "spec_value"), (REVERSED, "spec_value_reversed")]


@pytest.mark.parametrize(("ends", "key"), SP_1, ids=["forward", "reversed"])
def test_s1_9_sp_1(sheet_route: dict[str, Any], ends: tuple[str, str], key: str) -> None:
    value = float(REFERENCE["SP-1"][key])
    found = Solved(_sp_1(ends, value), "SP-1")
    assert _sp_1_holds(found)
    assert abs(found.q - value) <= Q_BOUND
    assert found.checks["specification.Q_1"].result == "pass"
    assert found.checks["specification.Q_1"].subject == "Q1~Q"


def test_s1_9_mutation_a_target_reading_a_port_quantity_fails_one_spelling(
    sheet_route: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    """The mutant target pins E-102's port quantity: the one spelling's sigma there is -1."""
    from openflowsheet.units_v2 import compile as compiler

    def mutant(row: Any) -> Any:
        found = original(row)
        if row.target != "Q1~Q":
            return found
        build = found.equation.build

        def pinned(x: Any, o: Any, p: Any, a: Any) -> Any:
            return build({"Q1~Q": sign * x["Q1~Q"]}, o, p, a)

        return dataclasses.replace(
            found, equation=dataclasses.replace(found.equation, build=pinned)
        )

    original = compiler._specification_row
    monkeypatch.setattr(compiler, "_specification_row", mutant)
    held = []
    for ends, key in SP_1:
        sign = 1.0 if ends == FORWARD else -1.0
        held.append(_sp_1_holds(Solved(_sp_1(ends, float(REFERENCE["SP-1"][key])), "SP-1 mutant")))
    assert held == [True, False]


def _pr_1() -> dict[str, Any]:
    """PR-1: SP-1 plus E-103 (300 K feed), its unconnected duty specified by a probe of `Q1`."""
    duty = _spec("q_3", {"variable": "E-103~Q[duty]"}, "heat_rate", "W", 0.0)
    document = _document((340.0, 300.0, 300.0), [_q1(HD_Q), duty])
    document["connections"].append(
        {
            "id": "C1",
            "kind": "signal",
            "from": {"probe": {"energy": "Q1"}},
            "to": {"specification": "q_3"},
            "definition": "signal-v1",
            "quantity_kind": "heat_rate",
        }
    )
    return document


def test_s1_10_pr_1(sheet_route: dict[str, Any]) -> None:
    expected = float(REFERENCE["PR-1"]["E-103_out"])
    found = Solved(_pr_1(), "PR-1")
    print(f"C1~s {found.state['C1~s']!r} W")
    assert _sp_1_holds(found)
    assert abs(found.state["C1~s"] - found.q) <= Q_BOUND
    assert abs(found.state["C1~s"] - float(REFERENCE["PR-1"]["signal"])) <= Q_BOUND
    assert abs(found.t["O3"] - expected) <= T_BOUND
    assert len(found.heats["E-103"]) == 1  # S1-R6: the boundary port keeps its variable
    assert "E-103~Q[duty]" in found.state


def test_s1_10_mutation_a_negated_probe_gives_280_k(
    sheet_route: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    from openflowsheet.units_v2 import compile as compiler

    original = compiler._probe_row

    def negated(signal: Any) -> Any:
        found, target = original(signal), signal.probed.target
        row = found.equation

        def probe(x: Any, o: Any, p: Any, a: Any) -> Any:
            return x[signal.variable] + x[target]

        return dataclasses.replace(found, equation=dataclasses.replace(row, build=probe))

    monkeypatch.setattr(compiler, "_probe_row", negated)
    found = Solved(_pr_1(), "PR-1 negated")
    assert abs(found.t["O3"] - float(REFERENCE["PR-1"]["E-103_out_negated_probe"])) <= T_BOUND
    # F6-WO7e: the verifier's own reading of the probe, `verify/v2_signal.py`
    assert found.run.certificate.verification_status == "FAILED"
    assert _failed(found) == {"signal.C1"}


def test_a_controller_sets_the_connection(sheet_route: dict[str, Any]) -> None:
    """`std.pid` holds O1 at 320 K through `{energy: Q1}`: HD-a's states, and the start is
    already there (both heaters start at the setpoint's duty, not the declared 0 W)."""
    document = _document((340.0, 300.0), [_q1(0.0)])
    heat_rate = [2, 1, -3, 0, 0, 0, 0]
    controller = {
        "sp": _quantity("temperature", "K", HD_T, TEMPERATURE),
        "out_min": _quantity("heat_rate", "W", 0.0, heat_rate),
        "out_max": _quantity("heat_rate", "W", 1.0e4, heat_rate),
        "action": "direct",
        "law": "pi",
        "gain": _quantity("dimensionless", "1", 1.0, [0] * 7),
    }
    document["instances"].append(
        {**_instance("P-1", "std.pid", controller), "semantic_role": "controller"}
    )
    signal = {"kind": "signal", "definition": "signal-v1"}
    document["connections"] += [
        {
            **signal,
            "id": "C1",
            "from": {"probe": {"derived": "T", "version": "1.0.0", "stream": "O1"}},
            "to": {"instance": "P-1", "port": "pv"},
            "quantity_kind": "temperature",
        },
        {
            **signal,
            "id": "C2",
            "from": {"instance": "P-1", "port": "out"},
            "to": {"specification": "Q_1"},
            "quantity_kind": "heat_rate",
        },
    ]
    found = Solved(document, "HD-a under a controller")
    _hd_a_holds(found, HD_Q)
    start = dict(zip(found.run.problem.variable_ids, route._start(found.run.problem), strict=True))
    assert abs(start["Q1~Q"] - HD_Q) <= Q_BOUND
    assert abs(start["O2~h"] - found.h["O2"]) <= H_BOUND


# -- a dormant side, a port taken twice, replay --


#: A dormant feed.
OFF: Final = (0.0, 0.0, 0.0)


def _failed(found: Solved) -> set[str]:
    return {i for i, c in found.checks.items() if c.result == "fail"}


def test_item_4_heat_into_a_dormant_receiver_is_a_typed_conflict(
    sheet_route: dict[str, Any],
) -> None:
    """The donor gives 6000 W to a heater without flow: `zero_flow_conflict(E-102.htr_energy)`,
    as a unit-owned duty into a dormant heater, and no VERIFIED certificate."""
    document = _document((340.0, 300.0), [_t("T_1", "O1", HD_T)], amounts={2: OFF})
    found = Solved(document, "dormant receiver")
    assert found.run.result.outcome == "SPECIFICATION_CONFLICT"
    assert "zero_flow_conflict(E-102.htr_energy)" in found.run.result.message
    assert found.status == "FAILED"
    assert {"residual.E-102.htr_energy", "energy_balance.E-102"} <= _failed(found)


def test_item_4_a_dormant_receiver_without_heat_solves(sheet_route: dict[str, Any]) -> None:
    document = _document((340.0, 300.0), [_q1(0.0)], amounts={2: OFF})
    found = Solved(document, "dormant receiver, Q1 = 0")
    assert (found.status, found.q, found.h["O2"]) == ("VERIFIED", 0.0, 0.0)
    assert abs(found.t["O1"] - 340.0) <= T_BOUND


def test_item_4_a_dormant_donor_gives_nothing(sheet_route: dict[str, Any]) -> None:
    """The donor's T specification does not apply without flow (sheet C5), so its energy row
    leaves `Q1~Q` = 0 and the receiver passes its feed."""
    document = _document((340.0, 300.0), [_t("T_1", "O1", HD_T)], amounts={1: OFF})
    found = Solved(document, "dormant donor")
    assert (found.status, found.q) == ("VERIFIED", 0.0)
    assert found.h["O2"] == found.h["I2"]


def test_an_energy_port_taken_twice_is_refused() -> None:
    document = _registered_pair(
        ("unit.duty", "unit2.duty"), _spec("q", {"energy": "Q1"}, "heat_rate", "W", 1000.0)
    )
    document["connections"].append(_energy("Q2", "unit.duty", "unit2.duty"))
    found = {_spelled(r) for r in v2_admission(parse(document)).refusals}
    assert {
        "port_multiplicity_unsupported(Q2, unit.duty)",
        "port_multiplicity_unsupported(Q2, unit2.duty)",
    } <= found


def test_item_4_hd_a_is_reproduced_bitwise(sheet_route: dict[str, Any]) -> None:
    """The sheet method is no registered method, so no bundle of HD-a itself can be served
    (DECISION F6-WO7c-6): its rerun's artifacts are equal bytes."""
    first, second = (_run(_hd_a()).artifacts for _ in range(2))
    assert json.dumps(first) == json.dumps(second)


def test_item_4_joined_heaters_replay_match(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """HD-a's topology and T specification on a registered method, through the served path."""
    monkeypatch.syspath_prepend(str(ROOT / "tests" / "f4"))
    from compose_support import stack

    from openflowsheet.application.revision_replay import reproduce_bundle
    from openflowsheet.application.revision_run import run_v2_compiled_session
    from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1
    from openflowsheet.verify.verdict import CheckPolicy

    ends = ("unit.duty", "unit2.duty")
    probe = _registered_pair(ends, _q1(0.0))
    feed = next(i for i in probe["instances"] if i["model"]["id"] == "std.feed")
    t_feed = float(feed["parameters"]["t_spec"]["value"])
    document = _registered_pair(ends, _t("T_1", _outlet_of(probe, "unit"), t_feed + 5.0))
    recorded = run_v2_compiled_session(
        document,
        tmp_path / "run",
        run_id="hd-a",
        store=stack(),
        policy=F6_COMPILED_V1,
        check_policy=CheckPolicy(),
        policy_requested=F6_COMPILED_V1.policy_id,
    )
    assert recorded.verification_status == "VERIFIED"
    result = reproduce_bundle(
        tmp_path / "run",
        rerun=True,
        rerun_directory=tmp_path / "rerun",
        run_id="hd-a-rerun",
        store=stack(),
    )
    assert result.report.verdict == "MATCH", result.report
    for name in ("solution-certificate.json", "solution-state.json"):
        first, second = ((tmp_path / r / "artifacts" / name).read_bytes() for r in ("run", "rerun"))
        assert first == second
