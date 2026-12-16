"""Measurement harness for `docs/derivations/STAB1-trial-coverage.md` §6 (LINE07-STAB1): the cost
and the effect of the F5-trials-v2 additions on a real run, before they are implemented.

A pytest plugin. It wraps `openflowsheet.phase.stability.run_trials` (the name `tangent_plane`
calls) and, for every call on a `single` face with the registered generators, counts:

- `v1_evals`: face evaluations of the shipped v1 jobs (`trials.evaluate_point` calls);
- `ideal_evals`: evaluations of the v2 job `ideal_vapour` (W = exp(d), held on the largest present
  root), run through the production minimiser on a root-holding wrapper and **discarded** (the run
  under test is unchanged); `ideal_evals_noskip`: the same over the calls where the skip rule
  (an envelope job ended converged on root index 2, the largest of three) would not drop it;
  `skip`, and `skip_maxdx`, `skip_maxdtm`: the largest distance between the skipped job's end and
  the envelope job that triggered the skip;
- `twin_jobs`, `twin_evals`: the rejected liquid-held twins (wilson_liquid, near_pure jobs whose
  envelope path left the smallest root, re-run held on the smallest root);
- `v1_witness`: calls where v1 has a witness; `new_only`: calls where only the v2 additions find
  one (the first 12 recorded with T, P, z and the witness);
- `v1_unconverged`, `new_unconverged`: non-trivial ends without convergence.

Added by the fix round (LINE07-STAB1-FIX, 2026-12-16; STAB1 §6.1 (3), §6.5): every trial
evaluation is also scored as §6.3's retention scores it (tm* on the least-Gibbs root at W, from
the full face; triviality on that root), so the default skip rule (S) can be counted:

- `v1_retained_witness`: calls where some v1 evaluation is a retained witness (non-trivial on
  its least-Gibbs root, tm* < -tau_tm); `retention_only`: of those, calls without a v1 final-point
  witness (retention adds a `fail`); `retention_deeper`: calls with a v1 final-point witness where
  a job without one retains a lower score (the reported witness moves), `retention_deeper_max`
  the largest such drop in tm*;
- `skip_S`, `ideal_evals_S`: calls where (S) skips job 2 (a witness is already retained), and the
  job-2 evaluations spent where it does not; `S_skip_deeper`: skipped calls where job 2 run anyway
  retains a lower score than the v1 jobs (the reported witness would differ); `S_skip_new_minimum`:
  skipped calls where job 2 ends converged, non-trivial and least-Gibbs at a composition no v1
  non-trivial end shares within tau_comp (`minima` would gain it);
- `S0_trivial_trigger`: calls where the draft rule's trigger (a converged end on root index 2) is
  only a trivial end; `ideal_evals_S0x`: job-2 evaluations under the draft rule with trivial ends
  excluded from the trigger (the rejected-for-now alternative); `v1_refused`, `all_refused`:
  refused v1 jobs, and calls where every v1 job is refused; `v1_nonfinite`, `ideal_nonfinite`:
  answered ends with a non-finite tm* or gradient.

Run at the numerics head (wp/RR f7952f53 for the numbers quoted in the derivation):

    cd <worktree> && STAB1_COUNT_OUT=<file.json> \\
      PYTHONPATH=src:<main>/docs/derivations/scripts <main>/.venv/bin/python -m pytest -q \\
      -p stab1_f5_count "tests/x08/test_decanter.py::test_x08_a22_case_on_the_public_route"

It changes no result of the run: every extra job runs on a wrapper and its outcome is only counted.
"""

from __future__ import annotations

import atexit
import importlib
import json
import math
import os
from typing import Any

import numpy as np

tr = importlib.import_module("openflowsheet.phase.trials")
st = importlib.import_module("openflowsheet.phase.stability")
select_roots = importlib.import_module("openflowsheet.methods.phase_model").select_roots

TAU_TM = 1e-8
STATS: dict[str, Any] = {
    "calls": 0, "v1_evals": 0, "ideal_evals": 0, "ideal_evals_noskip": 0, "skip": 0,
    "skip_maxdx": 0.0, "skip_maxdtm": 0.0, "skip_mismatch": 0, "twin_jobs": 0, "twin_evals": 0,
    "v1_witness": 0, "new_only": 0, "new_only_cases": [], "v1_unconverged": 0,
    "new_unconverged": 0,
    "v1_retained_witness": 0, "retention_only": 0, "retention_deeper": 0, "skip_S": 0,
    "ideal_evals_S": 0, "S_skip_deeper": 0, "S_skip_new_minimum": 0, "S0_trivial_trigger": 0,
    "v1_refused": 0, "all_refused": 0, "v1_nonfinite": 0, "ideal_nonfinite": 0,
    "retention_deeper_max": 0.0, "ideal_evals_S0x": 0,
}  # fmt: skip
_ROOTS: list[int] = []
#: the retention context of the job being counted: (d, on, active, scores); `scores` gets one
#: least-Gibbs tm* per trial evaluation, +inf where the point is trivial on that root
_CTX: list[Any] = []
_evaluate_point = tr.evaluate_point
_run_trials = st.run_trials


def _logged_evaluate_point(evaluator: Any, model: str, t: float, p: float, n: Any,
                           root: int | None = None, *, answered: bool = False) -> Any:  # fmt: skip
    point = _evaluate_point(evaluator, model, t, p, n, root, answered=answered)
    _ROOTS.append(point.root)
    if _CTX and answered:
        d, on, active, scores = _CTX[-1]
        inner = getattr(evaluator, "inner", None)
        least = point if inner is None else _evaluate_point(inner, model, t, p, n, None)
        w = np.asarray(n, dtype=float)
        x = w / w.sum()
        trivial = any(
            m == model and float(np.max(np.abs(x - xa))) <= tr.TAU_COMP
            and abs(least.ln_v - lv) <= tr.TAU_COMP
            for m, xa, lv in active
        )  # fmt: skip
        scores.append(math.inf if trivial else tr.tm_star(w, least.ln_phi, d, on))
    return point


tr.evaluate_point = _logged_evaluate_point


class Held:
    """The face with one root per point: the smallest or the largest present one."""

    def __init__(self, inner: Any, which: str) -> None:
        self.inner, self.which = inner, which

    def __getattr__(self, name: str) -> Any:
        return getattr(self.inner, name)

    @property
    def fluid_model(self) -> Any:
        return self.inner.fluid_model

    @property
    def phase_models(self) -> Any:
        return self.inner.phase_models

    @property
    def components(self) -> Any:
        return self.inner.components

    def evaluate(self, phase: str, t: Any, p: Any, n: Any) -> Any:
        values = self.inner.evaluate(phase, t, p, n)
        count = values.present.sum(axis=0)
        index = np.zeros_like(count) if self.which == "smallest" else np.maximum(count - 1, 0)
        return select_roots(values, index)


def _finite(o: Any) -> bool:
    return math.isfinite(o.tm) and math.isfinite(o.gradient)


def _unconverged(outcomes: Any) -> int:
    return sum(1 for o in outcomes if o.tm != math.inf and not o.converged and o.reached is None)


def _counted_run_trials(evaluator: Any, temperature: float, pressure: float, reference: Any,
                        d: Any, models: Any, active: Any, *, root_rule: bool = True,
                        starts: Any = None, reverse: bool = False) -> Any:  # fmt: skip
    n0 = len(_ROOTS)
    tops: list[int] = []
    minimise = tr._minimise
    single = getattr(evaluator, "fluid_model", None) == "single" and starts is None
    v1_scores: list[float] = []

    spans: list[tuple[int, int]] = []

    def tracked(*args: Any, **kwargs: Any) -> Any:
        j0, s0 = len(_ROOTS), len(v1_scores)
        try:
            return minimise(*args, **kwargs)
        finally:
            tops.append(max(_ROOTS[j0:]) if len(_ROOTS) > j0 else 0)
            spans.append((s0, len(v1_scores)))

    tr._minimise = tracked
    z = np.asarray(reference, dtype=float)
    on = z > 0.0
    if single:
        _CTX.append((np.asarray(d, dtype=float), on, list(active), v1_scores))
    try:
        outs, records = _run_trials(
            evaluator, temperature, pressure, reference, d, models, active,
            root_rule=root_rule, starts=starts, reverse=reverse,
        )  # fmt: skip
    finally:
        tr._minimise = minimise
        if single:
            _CTX.pop()
    if not single:
        return outs, records
    STATS["calls"] += 1
    STATS["v1_evals"] += len(_ROOTS) - n0
    STATS["v1_unconverged"] += _unconverged(outs)
    v1_witness = any(o.reached is None and o.tm < -TAU_TM for o in outs)
    STATS["v1_witness"] += int(v1_witness)
    refused = sum(1 for o in outs if o.tm == math.inf)
    STATS["v1_refused"] += refused
    STATS["all_refused"] += int(bool(outs) and refused == len(outs))
    STATS["v1_nonfinite"] += sum(1 for o in outs if o.tm != math.inf and not _finite(o))
    # STAB1 sec 6.3: a job's witness is its final point if that is one, else its least retained
    # non-trivial score below -tau_tm; the test's witness is the least over the jobs
    final = min((o.tm for o in outs if o.reached is None and o.tm < -TAU_TM), default=math.inf)
    per_job = [
        o.tm if o.reached is None and o.tm < -TAU_TM else min(v1_scores[a:b], default=math.inf)
        for o, (a, b) in zip(outs, spans, strict=True)
    ]
    retained = min(per_job, default=math.inf)
    held_witness = retained < -TAU_TM
    STATS["v1_retained_witness"] += int(held_witness)
    STATS["retention_only"] += int(held_witness and not v1_witness)
    STATS["retention_deeper"] += int(v1_witness and retained < final)
    if v1_witness and retained < final:
        STATS["retention_deeper_max"] = max(STATS["retention_deeper_max"], final - retained)
    found: list[Any] = []
    w0 = np.where(on, np.exp(np.where(on, d, 0.0)), 0.0)
    for model in models:
        m0 = len(_ROOTS)
        o2_scores: list[float] = []
        _CTX.append((np.asarray(d, dtype=float), on, list(active), o2_scores))
        try:
            o2, _ = _run_trials(
                Held(evaluator, "largest"), temperature, pressure, reference, d, [model], active,
                root_rule=root_rule, starts=[("ideal_vapour", w0)],
            )  # fmt: skip
        finally:
            _CTX.pop()
        spent = len(_ROOTS) - m0
        STATS["ideal_evals"] += spent
        STATS["new_unconverged"] += _unconverged(o2)
        STATS["ideal_nonfinite"] += sum(1 for o in o2 if o.tm != math.inf and not _finite(o))
        found += [("ideal_vapour", o.tm, o.composition.tolist()) for o in o2
                  if o.reached is None and o.tm < -TAU_TM]  # fmt: skip
        if held_witness:
            STATS["skip_S"] += 1
            e2 = o2[0]
            own = min(o2_scores, default=math.inf)
            if e2.reached is None and e2.tm < -TAU_TM:
                own = e2.tm
            STATS["S_skip_deeper"] += int(own < retained)
            end = o2[0]
            w_end = np.asarray(end.w, dtype=float)
            face = evaluator.evaluate(model, np.array([temperature]), np.array([pressure]),
                                      w_end[None])  # fmt: skip
            largest = int(face.present[:, 0].sum()) - 1
            lg = _evaluate_point(evaluator, model, temperature, pressure, w_end, None)
            new_min = (end.converged and end.reached is None and lg.root == largest
                       and not any(o.reached is None and o.tm != math.inf and float(
                           np.max(np.abs(o.composition - end.composition))) <= tr.TAU_COMP
                           for o in outs))  # fmt: skip
            STATS["S_skip_new_minimum"] += int(new_min)
        else:
            STATS["ideal_evals_S"] += spent
        trig = [o for o in outs if o.model == model and o.converged and o.root == 2]
        STATS["S0_trivial_trigger"] += int(bool(trig) and all(o.reached is not None for o in trig))
        if not any(o.reached is None for o in trig):
            STATS["ideal_evals_S0x"] += spent
        vapour = trig
        if vapour:
            STATS["skip"] += 1
            end = o2[0].composition
            best = min(vapour, key=lambda o: float(np.max(np.abs(o.composition - end))))
            dx = float(np.max(np.abs(best.composition - end)))
            STATS["skip_maxdx"] = max(STATS["skip_maxdx"], dx)
            STATS["skip_maxdtm"] = max(STATS["skip_maxdtm"], abs(best.tm - o2[0].tm))
            STATS["skip_mismatch"] += int(dx > 1e-6)
        else:
            STATS["ideal_evals_noskip"] += spent
    k, _ = tr.k_values(evaluator, temperature, pressure, np.where(on, z, 0.0))
    v1_starts = tr._starts(evaluator.components, z / z.sum(), on, k)
    jobs = [(name, start, model) for name, start in v1_starts for model in models]
    eligible = [(name, start) for (name, start, _m), top in zip(jobs, tops, strict=False)
                if top != 0 and name != "wilson_vapour"]  # fmt: skip
    if eligible:
        m0 = len(_ROOTS)
        o3, _ = _run_trials(Held(evaluator, "smallest"), temperature, pressure, reference, d,
                            models, active, root_rule=root_rule, starts=eligible)  # fmt: skip
        STATS["twin_jobs"] += len(eligible)
        STATS["twin_evals"] += len(_ROOTS) - m0
        STATS["new_unconverged"] += _unconverged(o3)
        found += [("twin " + o.trial, o.tm, o.composition.tolist()) for o in o3
                  if o.reached is None and o.tm < -TAU_TM]  # fmt: skip
    if found and not v1_witness:
        STATS["new_only"] += 1
        if len(STATS["new_only_cases"]) < 12:
            STATS["new_only_cases"].append({
                "T": temperature, "P": pressure, "z": (z / z.sum()).tolist(),
                "active": len(active), "found": found,
                "v1_tm_min": min((o.tm for o in outs if o.reached is None), default=None),
            })  # fmt: skip
    return outs, records


st.run_trials = _counted_run_trials


@atexit.register
def _dump() -> None:
    out = os.environ.get("STAB1_COUNT_OUT")
    if out:
        with open(out, "w", encoding="utf-8") as handle:
            json.dump(STATS, handle, indent=1)
