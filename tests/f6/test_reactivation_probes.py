"""ADR 0065 D8 (Q1.R6) on test-only probes (F6-W4b3d): Q1.A9 (a) on the probe splitter, the
restart refusal of an outlet no kind seeds (C4 of the W4b3b brief), the T_seed fallback
(Q1.R6 (2)).

Q1.A9 (a) (water; the inlet 1 mol/s at 2.9e6 J/kg, 2e5 Pa): the root is the splitter at fraction
0 (branch O1 dormant), the warm start its state for the problem at fraction 0.3. The splitter
declares no form (sheet §4.4: the copy row `SPL-h:1` keeps its rank at dormancy), so O1's ĥ is
never written by a label: nothing is re-seeded, and the claim is "ĥ at the opening bitwise the
inlet's, count 0". The probe has no state point, so the count is 0 at every call site by
construction; the sites are named for the record.
"""

from __future__ import annotations

import inspect
import struct
import sys
from collections import Counter
from pathlib import Path
from typing import Final

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from probe_forms import (  # noqa: E402
    POLICY,
    ProbeMixer,
    ids,
    mixer_flowsheet,
    problem_of,
    run,
    splitter_flowsheet,
)

from openflowsheet.application.v2_compiled_run import V2Problem, V2RunRefusedError  # noqa: E402
from openflowsheet.material.model import LABEL_INPUTS, MaterialModel  # noqa: E402
from openflowsheet.numerics.newton import Trace  # noqa: E402
from openflowsheet.phase.contract import solve  # noqa: E402

#: The call sites G1 breaks the count down by, innermost first (a frame's function name).
SITES: Final = {
    "reopen": "reopen",
    "screen": "screen",
    "_open": "opening",
    "_reopen": "opening",
    "converged": "closure",
    "kernel_signature": "closure",
    "residual": "residual",
    "jacobian": "residual",
}


def _bits(value: float) -> bytes:
    return struct.pack("<d", 0.0 if value == 0.0 else value)


def by_site(monkeypatch: pytest.MonkeyPatch) -> Counter[str]:
    """Each counted evaluation, by its call site and point (`LABEL_INPUTS`, G1)."""
    sites: Counter[str] = Counter()
    original = MaterialModel._count_label_input

    def spy(self: MaterialModel, point_id: str) -> None:
        before = LABEL_INPUTS.count
        original(self, point_id)
        if LABEL_INPUTS.count != before:
            names = (frame.function for frame in inspect.stack())
            site = next((SITES[n] for n in names if n in SITES), "other")
            sites[f"{site}:{point_id}"] += 1

    monkeypatch.setattr(MaterialModel, "_count_label_input", spy)
    return sites


def _splitter(fraction: float) -> V2Problem:
    return problem_of(*splitter_flowsheet(fraction))


def _cold(problem: V2Problem) -> dict[str, float]:
    i, one, two = (ids(problem.layouts[c]) for c in ("I", "O1", "O2"))
    return {
        i["n"]: 1.0, i["h"]: 2.9e6, i["P"]: 2.0e5,
        one["h"]: 1.0e6, one["P"]: 1.0e5, two["n"]: 1.0, two["h"]: 1.0e6, two["P"]: 1.0e5,
    }  # fmt: skip


def _value(problem: V2Problem, x: np.ndarray, connection: str, field: str) -> float:
    return problem.at(ids(problem.layouts[connection])[field], x)


def test_q1_a9_a_splitter_fraction_0_to_0_3_warm_from_the_dormant_root(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """C1: ĥ_O1 at the opening bitwise the inlet's; count 0 at every site; the warm root the cold
    start's (same signature, bitwise state)."""
    root = _splitter(0.0)
    found = run(root, _cold(root))
    assert found.outcome == "CONVERGED", found.message
    x_root = np.array(found.x, dtype=np.float64)
    assert _bits(_value(root, x_root, "O1", "n")) == _bits(0.0)  # the branch is dormant
    assert root.labelled == frozenset()  # no form: nothing written by a label

    warm = _splitter(0.3)
    sites = by_site(monkeypatch)
    hooked: list[object] = []
    monkeypatch.setattr(warm, "reopen", lambda x, present: hooked.append(present) or x)
    seeded = warm.reactivate(x_root, frozenset())
    assert seeded.tobytes() == x_root.tobytes()  # nothing labelled: the start bitwise
    h_in = _value(warm, x_root, "I", "h")
    assert _bits(_value(warm, x_root, "O1", "h")) == _bits(h_in)  # the opening's ĥ
    LABEL_INPUTS.count = 0
    warm._x = seeded  # the pattern's state (`probe_forms.run`): no probe point sets it
    result = solve(warm, seeded, POLICY, trace=Trace())
    assert result.outcome == "CONVERGED", result.render()
    assert LABEL_INPUTS.count == 0 and sites == Counter()
    assert hooked == []  # a form-less problem: the contract never calls `reopen`
    assert len(result.attempts) == 1  # the one opening is the start
    x_warm = np.array(result.x, dtype=np.float64)

    cold = _splitter(0.3)
    reference = run(cold, _cold(cold))
    assert reference.outcome == "CONVERGED", reference.message
    x_cold = np.array(reference.x, dtype=np.float64)
    assert result.attempts[-1].signature == reference.attempts[-1].signature
    worst = float(np.max(np.abs(x_warm - x_cold) / np.maximum(1.0, np.abs(x_cold))))
    assert worst <= 1e-9
    print(
        f"C1 (a): h_O1 at the opening {_value(warm, x_root, 'O1', 'h')!r} (inlet {h_in!r}); "
        f"attempts warm {len(result.attempts)} cold {len(reference.attempts)}; "
        f"n_O1 {_value(warm, x_warm, 'O1', 'n')!r}; worst scaled difference {worst!r}; "
        f"bitwise {x_warm.tobytes() == x_cold.tobytes()}"
    )


def test_c4_an_outlet_no_kind_seeds_refuses_the_restart_opening(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """C2: the probe mixer opened `present` (both inlets +0.0 at the start) with A pinned at
    1 mol/s restarts `absent` (`test_zero_flow_swap`'s first case); its outlet S, labelled at the
    first opening, is released at the restart. With no D8 kind and no `t_seed` the restart opening
    refuses `reactivation_seed_unavailable(S)`, raised through `solve` from `_reopen`."""
    monkeypatch.setattr(ProbeMixer, "reactivation", {})
    assert getattr(ProbeMixer, "t_seed", None) is None
    units, connections, specs = mixer_flowsheet(1.0, 0.0)
    problem = problem_of(units, connections, specs)
    a, s = ids(connections[0]), ids(connections[2])
    calls: list[frozenset[str]] = []
    reopen = problem.reopen

    def spy(x: np.ndarray, present: frozenset[str]) -> np.ndarray:
        calls.append(present)
        return reopen(x, present)

    monkeypatch.setattr(problem, "reopen", spy)
    with pytest.raises(V2RunRefusedError) as error:
        run(problem, {a["n"]: 0.0, a["h"]: 2.9e6, s["n"]: 0.0, s["h"]: 1.0e6})
    assert [(c.code, dict(c.params)) for c in error.value.refusals] == [
        ("reactivation_seed_unavailable", {"connection": "S"})
    ]
    frames = [frame.name for frame in __import__("traceback").extract_tb(error.tb)]
    assert "_reopen" in frames and "_open" not in frames
    assert calls == [frozenset({"M1:inlet_dormant"}), frozenset()]  # the second opening refuses
    print(f"C2: raised at opening {len(calls) - 1} (the restart), from {frames[-4:]}")
