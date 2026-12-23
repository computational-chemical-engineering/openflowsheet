"""Two `std.pid` loops that act on each other (F6 review S1; LINE07 F6-FIX).

Two heaters in series on the sheet method (a vapour feed at 380 K, 300 W/K): `tic2` holds T(O2) at
400 K by E-102's duty, 0 to 7000 W, and `tic1` T(O1) at 375 K, below the feed, by E-101's, 0 to
1e4 W. The one rest point: E-101 off (`saturated_low`), E-102 at 6000 W (`tracking`). `tic2` is read
first and opens at 7500 W, so it saturates before `tic1` does and must return to `tracking` after.
"""

from __future__ import annotations

from collections import Counter
from random import Random
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest
import test_energy_connections as flat
from sheet_method import RUN_POLICY
from test_energy_connections import sheet_route  # noqa: F401
from test_route_c3 import TEMPERATURE, _instance, _quantity
from test_route_c3 import revision as _revision

from openflowsheet.application.v2_compiled_run import run_v2_compiled
from openflowsheet.phase import contract
from openflowsheet.units_v2 import controller

HEAT_RATE = [2, 1, -3, 0, 0, 0, 0]


def _loop(k: int, sp: float, out_max: float) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """`tic<k>`: T(O<k>) at `sp` by the duty specification `q<k>`."""
    parameters = {
        "sp": _quantity("temperature", "K", sp, TEMPERATURE),
        "out_min": _quantity("heat_rate", "W", 0.0, HEAT_RATE),
        "out_max": _quantity("heat_rate", "W", out_max, HEAT_RATE),
        "action": "reverse",
        "law": "pi",
        "gain": _quantity("dimensionless", "1", 1.0, [0] * 7),
    }
    instance = {**_instance(f"tic{k}", "std.pid", parameters), "semantic_role": "controller"}
    signal = {"kind": "signal", "definition": "signal-v1"}
    probe = {"derived": "T", "version": "1.0.0", "stream": f"O{k}"}
    return instance, [
        {
            **signal,
            "id": f"PV{k}",
            "from": {"probe": probe},
            "to": {"instance": f"tic{k}", "port": "pv"},
            "quantity_kind": "temperature",
        },
        {
            **signal,
            "id": f"OUT{k}",
            "from": {"instance": f"tic{k}", "port": "out"},
            "to": {"specification": f"q{k}"},
            "quantity_kind": "heat_rate",
        },
    ]


def _series() -> dict[str, Any]:
    """The module docstring's flowsheet: train 2's feed removed, O1 joined to E-102."""
    instances, connections, amounts = flat._train(1, 380.0)
    others, joined, _ = flat._train(2, 380.0)
    (sink,) = [c["to"]["instance"] for c in connections if c["id"] == "O1"]
    (feed,) = [c["from"]["instance"] for c in joined if c["id"] == "I2"]
    instances = [i for i in instances if i["id"] != sink]
    instances += [i for i in others if i["id"] != feed]
    (between,) = [c for c in connections if c["id"] == "O1"]
    between["to"] = {"instance": "E-102", "port": "inlet"}
    connections += [c for c in joined if c["id"] != "I2"]
    for k, sp, out_max in ((2, 400.0, 7.0e3), (1, 375.0, 1.0e4)):
        instance, signals = _loop(k, sp, out_max)
        instances.append(instance)
        # the start reads the probes in the connections' order: the upstream one first
        connections[:0] = signals
        duty = {"variable": f"E-10{k}~Q[duty]"}
        amounts.append(flat._spec(f"q{k}", duty, "heat_rate", "W", 0.0))
    return _revision(instances, connections, amounts)


def test_s1_two_loops_on_one_stream_reach_their_rest_point(
    sheet_route: dict[str, Any],  # noqa: F811
) -> None:
    run = run_v2_compiled(_series(), None, RUN_POLICY)  # type: ignore[arg-type]
    regimes = [
        {s: r for name, s, r in attempt.signature if name == "controller_regime"}
        for attempt in run.result.attempts
    ]
    state = run.state()
    duties = [state[f"E-10{k}~Q[duty]"] for k in (1, 2)]
    print(f"\n{run.result.outcome} {run.certificate.verification_status}: {duties} W, {regimes}")
    assert run.result.outcome == "CONVERGED"
    assert run.certificate.verification_status == "VERIFIED"
    assert regimes == [
        {"tic2": "tracking", "tic1": "tracking"},
        {"tic2": "saturated_high", "tic1": "tracking"},
        {"tic2": "saturated_high", "tic1": "saturated_low"},
        {"tic2": "tracking", "tic1": "saturated_low"},
    ]
    assert abs(duties[0]) <= 1e-6 and abs(duties[1] - 6000.0) <= 1e-5


def _closed(gain: np.ndarray, sp: list[float], run: Any) -> str:
    """The contract's search on pv = `gain` out, both limits [0, 1]: its closure and its opening
    bookkeeping on a problem that solves the two loops exactly; how it ends."""
    signature = tuple(contract.Slot("controller_regime", s, "tracking") for s in ("A", "B"))
    out = np.zeros(2)

    def reading(subject: str, _: Any) -> controller.Reading:
        i = "AB".index(subject)
        error = sp[i] - float(gain[i] @ out)
        return controller.Reading(1, error, float(out[i]), 0.0, 1.0, 1e-9, 1e-9)

    run.problem = SimpleNamespace(controller_reading=reading, open_regime=lambda *_: None)
    for attempt in range(1, 10):
        run.frozen = signature
        contract._open_regimes(run, signature)
        regimes = [str(slot.value) for slot in signature]
        rows = [gain[i] if r == "tracking" else np.eye(2)[i] for i, r in enumerate(regimes)]
        fixed = {"tracking": None, "saturated_high": 1.0, "saturated_low": 0.0}
        right = [sp[i] if fixed[r] is None else fixed[r] for i, r in enumerate(regimes)]
        out = np.linalg.solve(np.array(rows), np.array(right, dtype=float))
        found = contract._Run._controller_closure(run, out)
        if found is None:
            return f"closed in {attempt}" if attempt > 5 else "closed"
        if run.exhausted is not None:
            return "cycling"
        signature = found.signature
    return "unended"


@pytest.mark.parametrize("coupling", [0.2, 0.5, 0.8])
def test_s1_the_search_closes_for_each_interaction(coupling: float) -> None:
    """The review's simulation on the contract's own closure: 2000 set points per gain."""
    draw, ends = Random(1), Counter[str]()
    for _ in range(2000):
        gain = np.eye(2)
        gain[0, 1], gain[1, 0] = (coupling * draw.choice((-1, 1)) for _ in range(2))
        run = SimpleNamespace(
            visited={}, joint=set(), regimes={}, near_threshold={}, exhausted=None,
            remember=lambda signature: signature,
        )  # fmt: skip
        ends[_closed(gain, [draw.uniform(-1.0, 2.0), draw.uniform(-1.0, 2.0)], run)] += 1
    print(f"\ncoupling {coupling}: {dict(ends)}")
    assert ends == {"closed": 2000}
