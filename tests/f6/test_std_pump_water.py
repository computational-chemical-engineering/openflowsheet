"""F6-W5b3 task 3: F6S.A8 PMP-W, `std.pump` on `composed.iapws95-v1` through `run_v2_compiled`.

FB-04's revision (`benchmarks/f5/fb04/revision.json`) with its turbine replaced by a pump: water,
1 kg/s (n = 1/M_H2O), 300 K, 1e5 -> 1e7 Pa, η = 1, under FB-04's policy F6-compiled-v1. The pump's
structural `work_model` is a string, which the route's numeric parameters (`_si`) do not carry
(finding F6-W5b3-F1), so the route's `_builder` is patched for `std.pump` alone to build
`Pump(p_spec, η, <work_model>)`; everything else is the route's own.

Expectations (`f6_std_seed_reference.json` `cases.PMP-W`, `s05_reference.py`'s 50-digit IAPWS-95):
`incompressible` W = 9 934.210 037 875 670 W, `isentropic` W = 9 912.552 011 108 970 W with T_s =
300.200 294 923 402 K, each within 1e-9 relative. The two differ by 21.66 W: a pump reading the
other `work_model` fails (the mutation test). Run with `-s` for the numbers.
"""

from __future__ import annotations

import copy
import json
import sys
from decimal import Decimal
from pathlib import Path
from typing import Any, Final

import pytest
from probe_units import M_H2O

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "f4"))

from compose_support import stack  # type: ignore[import-not-found]  # noqa: E402

from openflowsheet.application import v2_compiled_run as route  # noqa: E402
from openflowsheet.application.v2_compiled_run import V2CompiledRun, run_v2_compiled  # noqa: E402
from openflowsheet.material.model import OutputRequest, PhasePolicy, StateInputs  # noqa: E402
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1  # noqa: E402
from openflowsheet.std.machines import Pump  # noqa: E402

ROOT: Final = Path(__file__).resolve().parents[2]
FB04: Final[dict[str, Any]] = json.loads(
    (ROOT / "benchmarks/f5/fb04/revision.json").read_text(encoding="utf-8")
)
REF: Final[dict[str, Any]] = json.loads(
    (ROOT / "docs/derivations/scripts/f6_std_seed_reference.json").read_text(encoding="utf-8")
)
EXPECT: Final = {
    "incompressible": Decimal(REF["cases"]["PMP-W"]["w_incompressible"]),
    "isentropic": Decimal(REF["cases"]["PMP-W"]["w_isentropic"]),
}
T_S: Final = Decimal(REF["cases"]["PMP-W"]["T_s"])
WORK: Final = "pump~W[work]"
RELATIVE: Final = Decimal("1e-9")


def pmp_w() -> dict[str, Any]:
    """FB-04's revision as PMP-W: the feed at 300 K, 1e5 Pa, 1 kg/s; the turbine a pump to
    1e7 Pa at η = 1."""
    document = copy.deepcopy(FB04)
    document["revision_id"] = "pmp-w"
    feed, turbine, _ = document["instances"]
    feed["parameters"]["t_spec"]["value"] = 300.0
    feed["parameters"]["p_spec"]["value"] = 1.0e5
    turbine["id"] = "pump"
    turbine["model"]["id"] = "std.pump"
    turbine["semantic_role"] = "pump"
    turbine["parameters"]["p_spec"]["value"] = 1.0e7
    turbine["parameters"]["eta"]["value"] = 1.0
    for connection in document["connections"]:
        for end in ("from", "to"):
            if connection[end]["instance"] == "turbine":
                connection[end]["instance"] = "pump"
    (n_feed,) = document["specifications"]
    n_feed["value"] = 1.0 / M_H2O
    return document


def run(monkeypatch: pytest.MonkeyPatch, work_model: str) -> V2CompiledRun:
    builder = route._builder

    def build(registry: Any, model_id: str, version: str) -> Any:
        if model_id == "std.pump":
            return lambda p: Pump(p["p_spec"], p["eta"], work_model)
        return builder(registry, model_id, version)

    monkeypatch.setattr(route, "_builder", build)
    return run_v2_compiled(pmp_w(), stack(), F6_COMPILED_V1)


def _isen_t(found: V2CompiledRun) -> float:
    """T of the solved `pump#isen` (PS at (n, x[isen_s], P_O)) on a detached model."""
    spec, inputs = found.evidence.points["pump#isen"]
    values = tuple(found.problem.at(v, found.result.x) for v in inputs)
    model = found.problem.model.detached()
    model.state_point(
        "ts",
        StateInputs(("ts.n",), ("ts.a", "ts.b")),
        spec,
        found.evidence.streams[0].substream,
        PhasePolicy("method", "equilibrium"),
        OutputRequest(mixture=("T",)),
    )
    model.open("ts", values)
    return float(model.evaluate("ts", values).values[0])


@pytest.mark.parametrize("work_model", ["incompressible", "isentropic"])
def test_f6s_a8_pmp_w(monkeypatch: pytest.MonkeyPatch, work_model: str) -> None:
    """VERIFIED; W within 1e-9 relative of the reference; the isentropic T_s too."""
    found = run(monkeypatch, work_model)
    w = found.problem.at(WORK, found.result.x)
    rel = abs(Decimal(w) - EXPECT[work_model]) / EXPECT[work_model]
    status = found.certificate.verification_status
    line = f"\nPMP-W {work_model}: {found.result.outcome}, {status}; W {w!r} (rel {rel:.2e})"
    if work_model == "isentropic":
        t_s = _isen_t(found)
        rel_t = abs(Decimal(t_s) - T_S) / T_S
        line += f"; T_s {t_s!r} (rel {rel_t:.2e})"
        assert rel_t <= RELATIVE
    print(line)
    failing = sorted(c.id for c in found.certificate.checks if c.result != "pass")
    assert status == "VERIFIED", failing
    assert rel <= RELATIVE


@pytest.mark.parametrize("work_model", ["incompressible", "isentropic"])
def test_f6s_a8_wrong_work_model_mutation(monkeypatch: pytest.MonkeyPatch, work_model: str) -> None:
    """The pump read with the other `work_model`: W misses the expectation by 21.66 W, about
    2e6 tolerances, so `test_f6s_a8_pmp_w` would fail on it."""
    other = {"incompressible": "isentropic", "isentropic": "incompressible"}[work_model]
    found = run(monkeypatch, other)
    w = found.problem.at(WORK, found.result.x)
    miss = abs(Decimal(w) - EXPECT[work_model])
    print(f"\nPMP-W {work_model} read as {other}: W {w!r}, |d| {miss:.2f} W")
    assert abs(miss - Decimal("21.66")) <= Decimal("0.01")
    assert miss > RELATIVE * EXPECT[work_model]
