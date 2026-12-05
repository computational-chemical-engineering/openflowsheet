"""ADR 0065 D8 (Q1.R6) and E-F6-7 = Q1.A9 (b) on `std.feed` -> `std.turbine` -> `std.sink`
(F6-W4b3b): water, T_spec 300 K, P 101 325 Pa, 0 -> 1 mol/s, warm from the dormant root.

The flowsheet is FB-04's revision with the feed at Q1.A9's state and the turbine to 75 kPa. The
root (n = 0) is solved first; the warm start is the root's state with the new specification
value written into its target (`S1@mixed~n[H2O]` = 1), the labelled set the forms present at the
root (`labelled_at`). Runs that carry a label row use the test policy `F6-W4b1-probe` (finding
F6-W4b1-F2). C4: the turbine without a reactivation entry refuses the opening typed.
"""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "f4"))

from compose_support import stack  # type: ignore[import-not-found]  # noqa: E402
from probe_forms import POLICY  # noqa: E402

from openflowsheet.application.v2_compiled_run import (  # noqa: E402
    V2Problem,
    V2RunRefusedError,
    _compile,
    _material,
    _start,
    _topology,
)
from openflowsheet.material.model import LABEL_INPUTS  # noqa: E402
from openflowsheet.material.scales import energy_scales  # noqa: E402
from openflowsheet.numerics.newton import Trace  # noqa: E402
from openflowsheet.phase.contract import ContractResult, solve  # noqa: E402
from openflowsheet.records.lock import data_lock_sha256  # noqa: E402
from openflowsheet.revision_v2 import parse  # noqa: E402
from openflowsheet.std.machines import Turbine  # noqa: E402
from openflowsheet.units_v2 import reactivation  # noqa: E402

ROOT: Final = Path(__file__).resolve().parents[2]
FB04: Final[dict[str, Any]] = json.loads(
    (ROOT / "benchmarks/f5/fb04/revision.json").read_text(encoding="utf-8")
)
N, H1, H2 = "S1@mixed~n[H2O]", "S1~h", "S2~h"
#: |Δf h°(H2O, g)|/M ≈ 1.342e7 J/kg (`benchmarks/s10/records.yaml`): Q1.A9 (b)'s floor.
FLOOR: Final = 1.3e7


def _revision(n: float) -> dict[str, Any]:
    document = copy.deepcopy(FB04)
    for instance in document["instances"]:
        parameters = instance["parameters"]
        if instance["id"] == "feed":
            parameters["t_spec"]["value"] = 300.0
            parameters["p_spec"]["value"] = 101325.0
        elif instance["id"] == "turbine":
            parameters["p_spec"]["value"] = 75000.0
    (spec,) = document["specifications"]
    spec["value"] = n
    return document


def _problem(n: float) -> V2Problem:
    """The route's problem for the revision at `n` (`run_v2_compiled`'s first steps)."""
    parsed = parse(_revision(n))
    store = stack()
    material = _material(parsed, store, energy_scales(POLICY.as_document()))
    topology = _topology(parsed, material)
    solver = material.fresh()
    compiled = _compile(parsed, topology, solver, data_lock_sha256(material.lock.document))
    return V2Problem(compiled, solver[0], topology, POLICY)


def _solve(problem: V2Problem, x0: np.ndarray) -> tuple[ContractResult, int]:
    LABEL_INPUTS.count = 0
    result = solve(problem, x0, POLICY, trace=Trace())
    return result, LABEL_INPUTS.count


def _at(problem: V2Problem, x: Any, vid: str) -> float:
    return float(x[problem.variable_ids.index(vid)])


@pytest.fixture(scope="module")
def root() -> tuple[V2Problem, np.ndarray]:
    problem = _problem(0.0)
    start = _start(problem)
    start = problem.reactivate(start, reactivation.labelled_at(problem, start))
    result, _ = _solve(problem, start)
    assert result.outcome == "CONVERGED", result.render()
    return problem, np.array(result.x, dtype=np.float64)


@pytest.fixture(scope="module")
def cold() -> tuple[V2Problem, ContractResult]:
    problem = _problem(1.0)
    start = _start(problem)
    start = problem.reactivate(start, reactivation.labelled_at(problem, start))
    result, _ = _solve(problem, start)
    assert result.outcome == "CONVERGED", result.render()
    return problem, result


def _warm(problem: V2Problem, x_root: np.ndarray) -> np.ndarray:
    x0 = x_root.copy()
    x0[problem.variable_ids.index(N)] = 1.0
    return x0


@pytest.mark.xfail(
    strict=True,
    reason="F6-W4b3b-Q1: S2 does not flow at the warm opening (its amounts are the root's 0); it "
    "flows only at a restart opening inside the contract, which has no re-seed hook",
)
def test_c2_feed_reseeded_bitwise_its_causal_evaluation_counter_0_same_root(
    root: tuple[V2Problem, np.ndarray], cold: tuple[V2Problem, ContractResult]
) -> None:
    _, x_root = root
    assert _at(root[0], x_root, H1) == 0.0 and _at(root[0], x_root, H2) == 0.0  # the labels
    problem = _problem(1.0)
    labelled = reactivation.labelled_at(problem, x_root)
    assert labelled == {H1, H2}
    seeded: list[reactivation.Seeded] = []
    LABEL_INPUTS.count = 0
    x0 = problem.reactivate(_warm(problem, x_root), labelled, seeded)
    assert LABEL_INPUTS.count == 0
    print([(s.connection, s.kind, s.value) for s in seeded])
    assert [(s.connection, s.kind) for s in seeded] == [("S1", "feed_spec"), ("S2", "unit_code")]
    causal = _at(cold[0], _start(_problem(1.0)), H1)  # the start's causal evaluation at n = 1
    assert _at(problem, x0, H1) == causal  # bitwise
    assert abs(_at(problem, x0, H1) - 0.0) > FLOOR
    result, count = _solve(problem, x0)
    assert result.outcome == "CONVERGED", result.render()
    assert count == 0
    cold_x = np.array(cold[1].x, dtype=np.float64)
    warm_x = np.array(result.x, dtype=np.float64)
    worst = float(np.max(np.abs(warm_x - cold_x) / np.maximum(1.0, np.abs(cold_x))))
    print(f"C2 h_S1 {causal!r}; attempts {len(result.attempts)}; max rel diff to cold {worst:.3e}")
    assert result.attempts[-1].signature == cold[1].attempts[-1].signature
    assert worst <= 1e-9


def test_c2_mutation_keeping_the_label_counts_and_is_refused_out_of_domain(
    root: tuple[V2Problem, np.ndarray],
) -> None:
    problem = _problem(1.0)
    labelled = reactivation.labelled_at(problem, root[1])
    problem.mark_labelled(labelled)  # the label kept: no re-seed
    x0 = _warm(problem, root[1])
    assert _at(problem, x0, H1) == 0.0
    result, count = _solve(problem, x0)
    print(f"C2 mutation: outcome {result.outcome}, message {result.message}, count {count}")
    assert count >= 1
    assert result.outcome != "CONVERGED"


@pytest.mark.xfail(
    strict=True,
    reason="F6-W4b3b-Q1: S2 does not flow at the warm opening (its amounts are the root's 0); it "
    "flows only at a restart opening inside the contract, which has no re-seed hook",
)
def test_c4_an_outlet_no_kind_seeds_refuses_the_opening(
    root: tuple[V2Problem, np.ndarray], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(Turbine, "reactivation", {})
    problem = _problem(1.0)
    labelled = reactivation.labelled_at(problem, root[1])
    with pytest.raises(V2RunRefusedError) as error:
        problem.reactivate(_warm(problem, root[1]), labelled)
    assert [(c.code, dict(c.params)) for c in error.value.refusals] == [
        ("reactivation_seed_unavailable", {"connection": "S2"})
    ]


def test_a_cold_start_seeds_nothing_and_keeps_the_start_bitwise() -> None:
    problem = _problem(0.0)
    start = _start(problem)
    seeded: list[reactivation.Seeded] = []
    found = problem.reactivate(start, reactivation.labelled_at(problem, start), seeded)
    assert seeded == []
    assert found.tobytes() == start.tobytes()
    assert problem.labelled == {H1, H2}
