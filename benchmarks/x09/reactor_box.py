"""X09's reactor box runs (design note `docs/design/X09-reactor-start.md` §6; registration
`docs/derivations/X09-registration.md` §6, §8 X09.R1-R6, §9).

Opt-in evidence, never part of the default gate: it needs the pinned reactor environment. Its
record, ``benchmarks/x09/reactor-box.json``, is a measurement (``judged: false``); the assertions
are computed from its own entries, and ``tests/x09/test_x09_reactor_box_record.py`` judges them
again from the record.

**Inlets** (N_tubes = 1; each evaluated in a fresh store and backend, in a process pool): the 21
points of each candidate (``reference.json`` ``reactor_box``; y_NH3 = 0.03, Ar:CH4 = 3:4, built
as G11v3 builds a box point, nudged inward by at most 2^-40) and V5's 21 points as
``g11-coverage-v3.json`` records them; an inlet shared by two lists is one inlet with both labels.

**Runs.** Per full run (``--runs``, two): every inlet through the boundary under ``--variant-file``
(the provisional v4). Once: V5's 21 under v3 through the boundary (X09.R3's reference); every W
inlet with T_in outside V5 under v3 by the direct path (domain check bypassed) and under the
provisional with ``OFS_EVIDENCE_COLD_MARCH=1`` by the direct path (X09.DG1's two routes).

**Amendment R1** (design note §8): each entry records its round-2 trigger (``defect``: v3's;
``certificate``: §8's after C) and certificate₁'s summary; X09.DG3 compares every entry where
§8's trigger did not fire with WO5's record (``reactor-box-wo5.json``) bitwise, and X09.DG4
bounds certificate₂ and both independent routes where it fired.

**Selection** (registration §6): W1 if its 21 points end ``ok`` in every full run, else W2 by the
same rule, else ``none``. ``--smoke`` runs V5's centre under the provisional and under v3 only and
compares their outlets bitwise. ``--write-provisional`` writes the provisional document;
``--register`` writes v4 and its registry row from a finished record.

Usage (from a checkout, in the pinned environment)::

    PYTHONPATH=src:. python benchmarks/x09/reactor_box.py \\
        --variant-file benchmarks/x09/variant-v4-provisional.json --runs 2 --workers 12 \\
        --out benchmarks/x09/reactor-box.json
"""

from __future__ import annotations

import argparse
import json
import math
import multiprocessing
import os
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

from openflowsheet.adapters import variants
from openflowsheet.adapters.experiments.backends import OutOfProcessBackend
from openflowsheet.adapters.experiments.runner import ExperimentRunner
from openflowsheet.adapters.experiments.store import ExperimentStore, ListArtifactSink
from openflowsheet.adapters.external.launcher import LaunchProgress
from openflowsheet.canonical import document_sha256, file_sha256
from openflowsheet.compiled import EvaluationContext
from openflowsheet.models.c1 import COMPONENTS
from openflowsheet.models.c1.boundary import DEFECT_LIMIT, tube_inlet
from openflowsheet.thermo import StreamState
from openflowsheet.thermo.pr_c1 import PrC1Provider

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
from benchmarks.m02.g11_coverage import F_NOM, NUDGE, inlet_inside  # noqa: E402
from benchmarks.m02.g11_coverage_v3 import below_floor, box_domain  # noqa: E402

REFERENCE = REPO / "benchmarks" / "x09" / "reference.json"
G11V3 = REPO / "benchmarks" / "m02" / "g11-coverage-v3.json"
#: X09-WO5's record (profile `M01-S123C-v1`), DG3's reference.
WO5_RECORD = REPO / "benchmarks" / "x09" / "reactor-box-wo5.json"
#: DG3's compared fields (never wall times; the certificate's `wall_s` is dropped).
DG3_FIELDS = (
    "outcome",
    "stage",
    "tube_outlet",
    "stages",
    "continuation",
    "certificate",
    "defect_round1",
    "element_defect_rel",
)
#: §8.1's probe (job `x09-r1-probe`): T_out after the trigger at WO5's three refusals.
PROBE_T_OUT = {"i10": 795.6860266427276, "i20": 794.4600668233126, "i35": 783.2220804146035}
#: X09.DG4's bound on certificate₂ where §8's trigger fired.
DG4_CERTIFICATE = 1e-5
VARIANT_DIR = REPO / "src" / "openflowsheet" / "adapters" / "variants"
CHILD_DIR = REPO / "src" / "openflowsheet" / "adapters" / "pymrm"
V3_ID = "pymrm-6089593-g2-nz800-s123-v3"
V4_ID = "pymrm-6089593-g2-nz800-s123-v4"
CONTEXT = EvaluationContext(model_version="x09-reactor-box", constants_sha256="0" * 64)
COLD_MARCH = {"OFS_EVIDENCE_COLD_MARCH": "1"}
V5_T = (653.15, 693.15)
#: X09.R2, R3 and DG1's relative bound (the variant's precision floor).
REL = 1e-6
#: §5.1's worst case in pseudo-steps (the timeout's last term).
WORST_STEPS = 6000
REGISTERED_STAGES = (
    "S1",
    "S2",
    "continuation",
    "S3",
    "certificate",
    "backflow",
    "nonpositive_flow",
    "model_exception",
)
_VARIANTS: dict[str, variants.Variant] = {}


# -- the inlets ------------------------------------------------------------------------------------


def _w_inlet(variant: variants.Variant, point: dict[str, Any], bounds: dict[str, Any]) -> Any:
    """A candidate point's inlet, built as G11v3 builds a box point (`build_inlet`)."""
    multiple = point["tube_flow_mol_s"] / F_NOM
    inert = point["y_inert"]
    for _ in range(4):
        inlet, nudged = inlet_inside(
            point["T_K"],
            point["P_Pa"],
            point["H2_N2"],
            inert,
            multiple,
            box_domain(variant, bounds),
        )
        if inert != point["y_inert"]:
            nudged = {**nudged, "inert_floor": inert}
        if not below_floor(inlet, bounds):
            return inlet, nudged
        inert *= 1.0 + NUDGE
    raise SystemExit(f"no construction above the floor at {point}")


def inlets(variant: variants.Variant) -> list[dict[str, Any]]:
    """Every distinct inlet once, in a fixed order: W1's, W2's, then V5's points."""
    box = json.loads(REFERENCE.read_text(encoding="utf-8"))["reactor_box"]
    wide = box["candidates"][box["order"][0]]["bounds"]
    found: dict[tuple[Any, ...], dict[str, Any]] = {}

    def add(
        label: str, member: str, inlet: StreamState, nudged: dict[str, Any], tubes: float = 1.0
    ) -> None:
        key = (*inlet.n, inlet.temperature, inlet.pressure, tubes)
        entry = found.setdefault(key, {"key": f"i{len(found):02d}", "labels": [], "boxes": []})
        entry["labels"].append(label)
        entry["boxes"].append(member)
        entry.update(n=list(inlet.n), T_K=inlet.temperature, P_Pa=inlet.pressure, nudged=nudged)
        entry["n_tubes"] = tubes

    for name in box["order"]:
        for index, point in enumerate(box["candidates"][name]["points"]):
            inlet, nudged = _w_inlet(variant, point, wide)
            add(f"{name}-{index:02d}-{point['kind']}", name, inlet, nudged)
    g11 = json.loads(G11V3.read_text(encoding="utf-8"))
    for point in g11["points"]:
        if "V5" in (point.get("boxes") or []):
            inlet = StreamState(tuple(point["inlet_n_mol_s"]), point["T_in_K"], point["P_in_Pa"])
            nudged = point.get("nudged") or {}
            add(f"V5-{point['label']}", "V5", inlet, nudged, point["n_tubes"])
    ordered = list(found.values())
    for entry in ordered:
        entry["outside_V5"] = not V5_T[0] <= entry["T_K"] <= V5_T[1]
    return ordered


# -- one evaluation --------------------------------------------------------------------------------


def _initialise(path: str) -> None:
    _VARIANTS["v4p"] = variants.variant_from_document(json.loads(Path(path).read_text("utf-8")))
    _VARIANTS["v3"] = variants.registered_variant(V3_ID)


def _stages(diagnostics: dict[str, Any]) -> dict[str, Any]:
    """Each stage's acceptance and step count (C as a list, M as None when not run)."""
    compact: dict[str, Any] = {}
    for name, stage in (diagnostics.get("stages") or {}).items():
        if isinstance(stage, list):
            compact[name] = [
                {"T_K": s["T_K"], "accepted": s["accepted"], "steps": s["steps"]} for s in stage
            ]
        elif stage is not None:
            compact[name] = {"accepted": stage["accepted"], "steps": stage["steps"]}
            if name == "S3" and stage.get("round2"):
                compact[name]["round2_steps"] = stage["round2"]["steps"]
        else:
            compact[name] = None
    return compact


def _seconds_per_step(diagnostics: dict[str, Any]) -> float | None:
    rates = []
    for stage in (diagnostics.get("stages") or {}).values():
        for one in stage if isinstance(stage, list) else [stage]:
            if one and one.get("steps"):
                rates.append(one["wall_s"] / one["steps"])
            round2 = (one or {}).get("round2") if isinstance(one, dict) else None
            if round2 and round2.get("steps"):
                rates.append(round2["wall_s"] / round2["steps"])
    return max(rates, default=None)


def _round2(diagnostics: dict[str, Any]) -> tuple[str | None, Any]:
    """The round-2 trigger (None, `defect`: v3's, `certificate`: §8's) and certificate₁."""
    s3 = (diagnostics.get("stages") or {}).get("S3") or {}
    round2 = s3.get("round2")
    if round2 is None:
        return None, diagnostics.get("certificate")
    return round2.get("trigger", "defect"), round2.get("certificate_round1")


def _fields(document: dict[str, Any], timing: dict[str, Any]) -> dict[str, Any]:
    diagnostics = document.get("diagnostics") or {}
    trigger, certificate_round1 = _round2(diagnostics)
    return {
        "execution_status": document.get("status"),
        "stage": document.get("stage"),
        "tube_outlet": document.get("tube_outlet"),
        "stages": _stages(diagnostics),
        "continuation": diagnostics.get("continuation"),
        "element_defect_rel": diagnostics.get("element_defect_rel"),
        "nonfinite_paths": diagnostics.get("nonfinite_paths"),
        "evidence": diagnostics.get("evidence"),
        "wall_s": timing.get("wall_s"),
        "solve_s": timing.get("solve_s"),
        "certificate_wall_s": (diagnostics.get("certificate") or {}).get("wall_s"),
        "certificate": diagnostics.get("certificate"),
        "defect_round1": ((diagnostics.get("stages") or {}).get("S3") or {}).get("defect_round1"),
        "round2_trigger": trigger,
        "certificate_round1": certificate_round1,
        "seconds_per_step": _seconds_per_step(diagnostics),
    }


def _boundary(variant: variants.Variant, inlet: StreamState, tubes: float, work: Path) -> Any:
    runner = ExperimentRunner(
        ExperimentStore(work / "records", ListArtifactSink()),
        PrC1Provider(),
        CONTEXT,
        job_id="x09-box",
    )
    outcome = runner.run(variant, inlet, COMPONENTS, tubes)
    entry: dict[str, Any] = {"envelope": dict(outcome.envelope), "attempts": len(outcome.attempts)}
    entry["outcome"] = outcome.envelope["status"]
    execution = dict(outcome.attempts[-1]["execution"]) if outcome.attempts else {}
    entry.update(_fields(execution, execution.get("timing") or {}))
    return entry


def _direct(
    variant: variants.Variant, inlet: StreamState, tubes: float, work: Path, cold: bool
) -> Any:
    backend = OutOfProcessBackend(variant, test_environment=COLD_MARCH if cold else None)
    environment = backend.environment(work / "handshake")
    if environment.failure is not None:
        return {"outcome": "error", "execution_status": environment.failure.status}
    tube = tube_inlet(inlet, tubes, variant.sweep_ratio)
    direct = backend.evaluate(tube, work / "evaluation", LaunchProgress(), None)
    document = {
        "status": direct.status,
        "stage": direct.stage,
        "tube_outlet": direct.tube_outlet,
        "diagnostics": direct.diagnostics,
    }
    entry = _fields(document, dict(direct.timing))
    completed = direct.status == "completed"
    entry["outcome"] = ("ok" if direct.stage is None else "not_accepted") if completed else "error"
    return entry


def run_task(task: dict[str, Any]) -> dict[str, Any]:
    """One evaluation in a fresh store and backend (a worker of the pool)."""
    variant = _VARIANTS[task["variant"]]
    inlet = StreamState(tuple(task["n"]), task["T_K"], task["P_Pa"])
    started = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix=f"x09-box-{task['run']}-{task['key']}-") as scratch:
        work = Path(scratch)
        if task["path"] == "boundary":
            entry = _boundary(variant, inlet, task["n_tubes"], work)
        else:
            cold = task["run"] == "cold_march"
            entry = _direct(variant, inlet, task["n_tubes"], work, cold)
    entry["elapsed_s"] = time.perf_counter() - started
    return {"run": task["run"], "key": task["key"], **entry}


def tasks(points: list[dict[str, Any]], runs: int) -> list[dict[str, Any]]:
    """Every evaluation, the slowest first (cold W faces, then the marches)."""
    work = []
    base = {"variant": "v4p", "path": "boundary"}
    for run in range(1, runs + 1):
        work += [{**base, **point, "run": f"run{run}"} for point in points]
    work += [
        {**point, "variant": "v3", "path": "boundary", "run": "v3_boundary"}
        for point in points
        if "V5" in point["boxes"]
    ]
    outside = [point for point in points if point["outside_V5"]]
    work += [{**point, "variant": "v3", "path": "direct", "run": "v3_direct"} for point in outside]
    work += [
        {**point, "variant": "v4p", "path": "direct", "run": "cold_march"} for point in outside
    ]

    def cost(task: dict[str, Any]) -> float:
        cold = task["T_K"] < 643.0
        return (3.0 if cold and task["run"].startswith("run") else 0.0) + (
            2.0 if task["run"] == "cold_march" else 0.0
        )

    return sorted(work, key=cost, reverse=True)


# -- judging ---------------------------------------------------------------------------------------


def outlet_values(outlet: dict[str, Any] | None) -> list[float] | None:
    """The five flows and T_out (X09.R3 and DG1's comparison)."""
    return None if outlet is None else [*outlet["flows"], outlet["temperature"]]


def relative(first: dict[str, Any] | None, second: dict[str, Any] | None) -> float | None:
    """max |a - b| / max(|a|, |b|) over the five flows and T_out; None if either is missing."""
    a, b = outlet_values(first), outlet_values(second)
    if a is None or b is None:
        return None
    return max(
        abs(x - y) / max(abs(x), abs(y)) if x != y else 0.0 for x, y in zip(a, b, strict=True)
    )


def _bitwise(first: dict[str, Any], second: dict[str, Any]) -> bool:
    names = ("outcome", "stage", "tube_outlet", "envelope")
    return all(json.dumps(first.get(n)) == json.dumps(second.get(n)) for n in names)


def conservation(point: dict[str, Any], entry: dict[str, Any]) -> dict[str, Any]:
    """X09.R2 at an `ok` entry: the boundary's defect and Ar, CH4 against the inlet."""
    flows = entry["tube_outlet"]["flows"]
    inert = [abs(point["n_tubes"] * flows[i] / point["n"][i] - 1.0) for i in (3, 4)]
    return {"defect_rel": entry["envelope"].get("defect_rel"), "ar_ch4_rel": max(inert)}


def _dg3_view(entry: dict[str, Any]) -> str:
    view = {name: entry.get(name) for name in DG3_FIELDS}
    if view["certificate"]:
        view["certificate"] = {k: v for k, v in view["certificate"].items() if k != "wall_s"}
    return json.dumps(view, sort_keys=True)


def dg3(by_run: dict[str, dict[str, Any]], wo5: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """§8.4: every entry at an inlet where §8's trigger did not fire equals WO5's bitwise; the
    trigger fires exactly where WO5's certificate₁ refused without round 2."""
    fired = sorted(
        {
            k
            for n, run in by_run.items()
            for k, e in run.items()
            if e["round2_trigger"] == "certificate"
        }
    )
    expected = sorted(
        {
            k
            for n, run in wo5.items()
            if n.startswith("run")
            for k, e in run.items()
            if e["stage"] == "certificate" and "round2_steps" not in e["stages"]["S3"]
        }
    )
    compared = [
        (name, key)
        for name, run in by_run.items()
        for key in run
        if not (name.startswith("run") and key in fired)
    ]
    differ = [f"{n}:{k}" for n, k in compared if _dg3_view(by_run[n][k]) != _dg3_view(wo5[n][k])]
    probe = {
        f"{n}:{k}": by_run[n][k]["tube_outlet"] is not None
        and by_run[n][k]["tube_outlet"]["temperature"] == PROBE_T_OUT.get(k)
        for n, run in by_run.items()
        if n.startswith("run")
        for k in fired
    }
    single = sum(not n.startswith("run") for n, _ in compared)
    return {
        "fired": fired,
        "expected_fired": expected,
        "single_run_entries": single,
        "full_run_inlets": len({k for n, k in compared if n.startswith("run")}),
        "compared": len(compared),
        "differ": differ,
        "fired_T_out_equals_probe": probe,
        "pass": fired == expected and not differ,
    }


def dg4(by_run: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """§8.5: where §8's trigger fired, certificate₂ <= 1e-5 and the outlet within REL of both
    independent routes (v3-direct and the cold march), both accepted."""
    per: dict[str, Any] = {}
    for name, run in by_run.items():
        for key, entry in run.items():
            if not name.startswith("run") or entry["round2_trigger"] != "certificate":
                continue
            routes = [by_run[route][key] for route in ("v3_direct", "cold_march")]
            per[f"{name}:{key}"] = {
                "outcome": entry["outcome"],
                "certificate_round1": (entry["certificate_round1"] or {}).get("kpi_drift_rel_max"),
                "certificate": (entry["certificate"] or {}).get("kpi_drift_rel_max"),
                "rel": [
                    relative(entry["tube_outlet"], r["tube_outlet"])
                    if r["outcome"] == "ok"
                    else None
                    for r in routes
                ],
            }
    passed = all(
        e["certificate"] is not None
        and e["certificate"] <= DG4_CERTIFICATE
        and all(r is not None and r <= REL for r in e["rel"])
        for e in per.values()
    )
    return {"per": per, "pass": passed}


def select(points: list[dict[str, Any]], runs: dict[str, dict[str, Any]], count: int) -> Any:
    """Registration §6: the first candidate whose points all end `ok` in every full run."""
    box = json.loads(REFERENCE.read_text(encoding="utf-8"))["reactor_box"]
    verdicts: dict[str, dict[str, Any]] = {}
    for name in box["order"]:
        members = [point["key"] for point in points if name in point["boxes"]]
        verdicts[name] = {
            "points": len(members),
            "ok": [
                sum(runs[f"run{r}"][key]["outcome"] == "ok" for key in members)
                for r in range(1, count + 1)
            ],
        }
        verdicts[name]["selected_by_rule"] = all(
            ok == len(members) == 21 for ok in verdicts[name]["ok"]
        )
    selected = next((name for name in box["order"] if verdicts[name]["selected_by_rule"]), "none")
    return selected, verdicts


def summarise(
    points: list[dict[str, Any]],
    by_run: dict[str, dict[str, Any]],
    count: int,
    wo5: dict[str, dict[str, Any]],
) -> Any:
    runs = {name: by_run[name] for name in by_run if name.startswith("run")}
    first = runs["run1"]
    selected, verdicts = select(points, runs, count)
    r2 = [
        conservation(point, run[point["key"]])
        for run in runs.values()
        for point in points
        if run[point["key"]]["outcome"] == "ok"
    ]
    v5 = [point for point in points if "V5" in point["boxes"]]
    r3 = [
        relative(first[p["key"]]["tube_outlet"], by_run["v3_boundary"][p["key"]]["tube_outlet"])
        for p in v5
    ]
    dg0 = [
        first[p["key"]]["tube_outlet"] is not None
        and json.dumps(first[p["key"]]["tube_outlet"])
        == json.dumps(by_run["v3_boundary"][p["key"]]["tube_outlet"])
        for p in v5
    ]
    dg1: dict[str, dict[str, Any]] = {}
    for point in (p for p in points if p["outside_V5"]):
        routes = {
            "v4": first[point["key"]],
            "v3_direct": by_run["v3_direct"][point["key"]],
            "cold_march": by_run["cold_march"][point["key"]],
        }
        ok = {name: e["tube_outlet"] for name, e in routes.items() if e["outcome"] == "ok"}
        names = sorted(ok)
        pairs = {
            f"{a}|{b}": relative(ok[a], ok[b]) for i, a in enumerate(names) for b in names[i + 1 :]
        }
        dg1[point["key"]] = {"accepted_routes": names, "pairs": pairs}
    dg1_max = max((v for d in dg1.values() for v in d["pairs"].values()), default=0.0)
    every = [entry for run in by_run.values() for entry in run.values()]
    r6_bad = [
        f"{e['run']}:{e['key']}"
        for e in every
        if e["execution_status"] != "completed"
        or (e.get("stage") is not None and e["stage"] not in REGISTERED_STAGES)
    ]
    w_keys = [p["key"] for p in points if set(p["boxes"]) & {"W1", "W2"}]
    dg2 = [k for run in runs.values() for k in w_keys if run[k].get("stage") in ("S1", "S2")]
    c_steps = [
        s["steps"]
        for run in runs.values()
        for e in run.values()
        for s in (e["stages"].get("C") or [])
        if s["accepted"]
    ]
    m_steps = [
        e["stages"]["M"]["steps"]
        for run in runs.values()
        for e in run.values()
        if e["stages"].get("M") and e["stages"]["M"]["accepted"]
    ]
    return {
        "selected_box": selected,
        "candidates": verdicts,
        "R2": {
            "ok_entries": len(r2),
            "max_defect_rel": max((c["defect_rel"] for c in r2), default=None),
            "max_ar_ch4_rel": max((c["ar_ch4_rel"] for c in r2), default=None),
            "pass": all(c["defect_rel"] <= DEFECT_LIMIT and c["ar_ch4_rel"] <= REL for c in r2),
        },
        "R3": {
            "within": sum(v is not None and v <= REL for v in r3),
            "of": len(r3),
            "max_rel": max((v for v in r3 if v is not None), default=None),
        },
        "DG0": {"bitwise": sum(dg0), "of": len(dg0)},
        "R4": {
            "bitwise": sum(all(_bitwise(first[k], run[k]) for run in runs.values()) for k in first),
            "of": len(first),
        },
        "R6": {"violations": r6_bad},
        "DG1": {"inlets": len(dg1), "max_rel": dg1_max, "pass": dg1_max <= REL, "per": dg1},
        "DG2": {"W_entries_at_S1_or_S2": dg2},
        "DG3": dg3(by_run, wo5),
        "DG4": dg4(by_run),
        "margins": {
            "max_C_steps": max(c_steps, default=None),
            "C_count": 100,
            "max_M_steps": max(m_steps, default=None),
            "M_count": 4000,
        },
    }


def timeout_s(points: list[dict[str, Any]], by_run: dict[str, Any], selected: str) -> Any:
    """§5.3's `execution.timeout_s` for the selected box from the v4 entries inside it."""
    box = json.loads(REFERENCE.read_text(encoding="utf-8"))["reactor_box"]
    low, high = box["candidates"][selected]["bounds"]["T"]
    inside = {p["key"] for p in points if low <= p["T_K"] <= high}
    v4 = [e for n, run in by_run.items() if n.startswith("run") for k, e in run.items()]
    slowest = max(e["wall_s"] for e in v4 if e["key"] in inside and e["wall_s"] is not None)
    rate = max(e["seconds_per_step"] for e in v4 if e["seconds_per_step"] is not None)
    certificate = max(e["certificate_wall_s"] for e in v4 if e["certificate_wall_s"] is not None)
    terms = [120.0, 3.0 * slowest, 1.5 * (WORST_STEPS * rate + 2.0 * certificate)]
    return {
        "terms": terms,
        "slowest_wall_s": slowest,
        "seconds_per_step": rate,
        "slowest_certificate_s": certificate,
        "timeout_s": int(math.ceil(max(terms) / 10.0) * 10),
    }


def round_up(value: float, digits: int = 3) -> float:
    """`value` rounded up to `digits` significant digits."""
    exponent = math.floor(math.log10(value)) - digits + 1
    return float(f"{math.ceil(value / 10.0**exponent - 1e-9)}e{exponent}")


# -- the documents ---------------------------------------------------------------------------------


def load_runner() -> Any:
    """`child_cont.py` by path (it loads `child.py` under its hash check)."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("x09_child_cont", CHILD_DIR / "child_cont.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def v4_document(
    variant_id: str, t_bounds: list[float], timeout: int, path_rel: float | None = None
) -> dict[str, Any]:
    """§5.3: v3's document with exactly its six members changed."""
    v3 = json.loads((VARIANT_DIR / f"{V3_ID}.json").read_text(encoding="utf-8"))
    child_cont = load_runner()
    document: dict[str, Any] = json.loads(json.dumps(v3))
    document["variant_id"] = variant_id
    document["boundary"]["hard_domain"]["T_K"] = list(t_bounds)
    document["evaluation"]["runner_sha256"] = file_sha256(CHILD_DIR / "child_cont.py")
    document["evaluation"]["profile"] = json.loads(json.dumps(child_cont.PROFILE_C))
    document["execution"]["timeout_s"] = timeout
    if path_rel is not None:
        document["accuracy"]["measured_path_independence_rel"] = path_rel
    return document


def dump(document: dict[str, Any]) -> str:
    """The registered documents' bytes (v3's: sorted keys, indent 2, ASCII)."""
    return json.dumps(document, indent=2, sort_keys=True) + "\n"


def register(record_path: Path) -> None:
    """Write v4 and its registry row from a finished record (the hash must be the record's)."""
    record = json.loads(record_path.read_text(encoding="utf-8"))
    v4 = record["v4"]
    if v4 is None:
        raise SystemExit("the record selected no box: no v4")
    document = v4_document(V4_ID, v4["T_K"], v4["timeout_s"], v4["path_independence_rel"])
    if document_sha256(document) != v4["document_sha256"]:
        raise SystemExit("v4's document does not hash to the record's")
    (VARIANT_DIR / f"{V4_ID}.json").write_text(dump(document), encoding="utf-8")
    registry_path = VARIANT_DIR / variants.REGISTRY_FILE
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    registry[V4_ID] = v4["document_sha256"]
    registry_path.write_text(json.dumps(registry, indent=2, sort_keys=True) + "\n", "utf-8")
    print(f"SUMMARY registered {V4_ID} {v4['document_sha256']}")


# -- main ------------------------------------------------------------------------------------------


def _pool(path: Path, work: list[dict[str, Any]], workers: int) -> list[dict[str, Any]]:
    context = multiprocessing.get_context("spawn")
    with ProcessPoolExecutor(workers, context, _initialise, (str(path),)) as pool:
        return list(pool.map(run_task, work, chunksize=1))


def smoke(path: Path, points: list[dict[str, Any]]) -> int:
    centre = next(p for p in points if "V5-B3-centre" in p["labels"])
    work = [
        {**centre, "variant": name, "path": "boundary", "run": f"smoke-{name}"}
        for name in ("v4p", "v3")
    ]
    v4, v3 = _pool(path, work, 2)
    same = json.dumps(v4["tube_outlet"]) == json.dumps(v3["tube_outlet"])
    verdict = "PASS" if same and v4["outcome"] == "ok" else "FAIL"
    print(json.dumps({"v4": v4, "v3": v3}, indent=1))
    print(
        f"SUMMARY {verdict} smoke {centre['labels']}: {v4['outcome']}/{v3['outcome']} "
        f"bitwise {same}"
    )
    return 0 if verdict == "PASS" else 1


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--variant-file", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--runs", type=int, default=2)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--write-provisional", type=Path)
    parser.add_argument("--register", type=Path)
    arguments = parser.parse_args()
    if arguments.write_provisional:
        bounds = json.loads(REFERENCE.read_text("utf-8"))["reactor_box"]["candidates"]["W1"]
        document = v4_document(f"{V4_ID}-provisional", bounds["bounds"]["T"], 3600)
        arguments.write_provisional.write_text(dump(document), encoding="utf-8")
        return 0
    if arguments.register:
        register(arguments.register)
        return 0
    provisional = variants.variant_from_document(
        json.loads(arguments.variant_file.read_text(encoding="utf-8"))
    )
    points = inlets(provisional)
    if arguments.smoke:
        return smoke(arguments.variant_file, points)
    started = time.time()
    results = _pool(arguments.variant_file, tasks(points, arguments.runs), arguments.workers)
    by_run: dict[str, dict[str, Any]] = {}
    for entry in results:
        by_run.setdefault(entry["run"], {})[entry["key"]] = entry
    by_run = {name: dict(sorted(run.items())) for name, run in sorted(by_run.items())}
    wo5 = json.loads(WO5_RECORD.read_text(encoding="utf-8"))["results"]
    summary = summarise(points, by_run, arguments.runs, wo5)
    v4 = None
    if summary["selected_box"] != "none":
        selected = summary["selected_box"]
        bounds = json.loads(REFERENCE.read_text("utf-8"))["reactor_box"]["candidates"][selected]
        timeout = timeout_s(points, by_run, selected)
        path_rel = round_up(max(1.56e-8, summary["DG1"]["max_rel"]))
        document = v4_document(V4_ID, bounds["bounds"]["T"], timeout["timeout_s"], path_rel)
        v4 = {
            "T_K": bounds["bounds"]["T"],
            "timeout": timeout,
            "timeout_s": timeout["timeout_s"],
            "path_independence_rel": path_rel,
            "document_sha256": document_sha256(document),
        }
    record = {
        "record": "x09-reactor-box",
        "version": 1,
        "judged": False,
        "specification": "docs/design/X09-reactor-start.md §6; X09-registration §6, §8, §9",
        "hashes": {
            "child_py": file_sha256(CHILD_DIR / "child.py"),
            "child_cont_py": file_sha256(CHILD_DIR / "child_cont.py"),
            "provisional_document_sha256": provisional.sha256,
            "v3_document_sha256": variants.registry()[V3_ID],
            "reference_json": file_sha256(REFERENCE),
            "g11_coverage_v3_json": file_sha256(G11V3),
            "wo5_record": file_sha256(WO5_RECORD),
        },
        "environment": provisional.evaluation["environment"],
        "concurrency": {"workers": arguments.workers, "cpu_count": os.cpu_count()},
        "inlets": points,
        "results": by_run,
        "summary": summary,
        "v4": v4,
        "elapsed_s": time.time() - started,
    }
    arguments.out.write_text(json.dumps(record, indent=1, sort_keys=True) + "\n", "utf-8")
    s = summary
    walls = {name: sum(e["elapsed_s"] for e in run.values()) for name, run in by_run.items()}
    print(
        f"SUMMARY box {s['selected_box']} | inlets {len(points)} | "
        f"R1 {json.dumps({k: v['ok'] for k, v in s['candidates'].items()})} | "
        f"R2 {s['R2']['pass']} | R3 {s['R3']['within']}/{s['R3']['of']} "
        f"max {s['R3']['max_rel']} | DG0 {s['DG0']['bitwise']}/{s['DG0']['of']} | "
        f"R4 {s['R4']['bitwise']}/{s['R4']['of']} | R6 {len(s['R6']['violations'])} | "
        f"DG1 {s['DG1']['max_rel']:.3g} over {s['DG1']['inlets']} | "
        f"DG2 {len(s['DG2']['W_entries_at_S1_or_S2'])} | "
        f"DG3 {s['DG3']['pass']} fired {s['DG3']['fired']} differ {len(s['DG3']['differ'])} | "
        f"DG4 {s['DG4']['pass']} | margins {s['margins']} | "
        f"worker-s {json.dumps({k: round(v) for k, v in walls.items()})} | "
        f"elapsed {record['elapsed_s']:.0f} s"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
