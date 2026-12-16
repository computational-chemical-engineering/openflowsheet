"""Measurement probe for `docs/derivations/STAB1-trial-coverage.md` §8 (LINE07-STAB1-FIX): the
shipped jobs at the ten panel states, with §6.3's retention scoring, before F5-trials-v2 exists.

At each state of `stab1_reference.py`'s `INPUTS["states"]` (`cubic.pr-v1` on the X08 PR records,
or on the synthetic records of `INPUTS["synthetic"]`, as `tests/f5/test_stability_cgt1.py` `_pr`
builds the method), it runs, through the production minimiser (`phase.trials.run_trials`):

- each v1 job alone, on the envelope (`root=None`), recording its end (x1, tm*, root, converged,
  trivial, gradient) and its least retained score: the least tm* over its evaluations on the
  least-Gibbs root at W, trivial points excluded (`stab1_f5_count`'s scoring wrapper);
- job 2, W = exp(d) held on the largest present root (`stab1_f5_count.Held`), recording its end
  on the held root and rescored on the least-Gibbs root, the root count there and its retained
  score;
- `tangent_plane` with the shipped set (v1's report).

It writes JSON (floats as `repr`) to the path given. The numbers the generator cross-checks are
copied into `stab1_reference.py` `INPUTS["measured"]["fix_round_probe"]` verbatim.

    cd <worktree at the numerics head> && \\
      PYTHONPATH=src:<main>/docs/derivations/scripts <main>/.venv/bin/python \\
      <main>/docs/derivations/scripts/stab1_panel_probe.py <out.json>
"""

from __future__ import annotations

import importlib.util
import json
import math
import sys
from pathlib import Path
from typing import Any

import numpy as np

HERE = Path(__file__).resolve().parent


def _module(name: str) -> Any:
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(argv: list[str]) -> int:
    from openflowsheet.methods.cubic_pr import CubicParameters, CubicPR
    from openflowsheet.phase import trials as tr
    from openflowsheet.phase.stability import ActivePhase, reference_plane, tangent_plane

    count = _module("stab1_f5_count")  # installs the scoring wrapper on trials.evaluate_point
    ref = _module("stab1_reference").INPUTS
    records = json.loads(Path("benchmarks/x08/reference.json").read_text("utf-8"))["inputs"]["PR"]

    def method(spec: dict[str, Any]) -> Any:
        comps = tuple(spec["face"])
        if "system" in spec:
            syn = ref["synthetic"][spec["system"]]
            col = {k: {c: syn[k] for c in comps} for k in ("T_c", "P_c", "omega", "M", "cp_ig_b0")}
            kij = {frozenset(comps): float(syn["k_ij"])}
        else:
            col = {k: records[k] for k in ("T_c", "P_c", "omega", "M", "cp_ig_b0")}
            kij = {frozenset(k.split("|")): float(v) for k, v in records["k_ij"].items()}
        return CubicPR(
            CubicParameters(
                components=comps,
                critical_temperature=tuple(float(col["T_c"][c]) for c in comps),
                critical_pressure=tuple(float(col["P_c"][c]) for c in comps),
                acentric_factor=tuple(float(col["omega"][c]) for c in comps),
                molar_mass=tuple(float(col["M"][c]) for c in comps),
                cp_coefficients=tuple(
                    (float(col["cp_ig_b0"][c]), 0.0, 0.0, 0.0, 0.0) for c in comps
                ),
                kij=tuple(
                    tuple(0.0 if i == j else kij.get(frozenset((i, j)), 0.0) for j in comps)
                    for i in comps
                ),
            )
        )

    def scored(evaluator: Any, t: float, p: float, plane: Any, starts: list) -> tuple[Any, list]:
        scores: list[float] = []
        count._CTX.append((plane.d, plane.on, list(plane.phases), scores))
        try:
            outs, _ = tr.run_trials(
                evaluator, t, p, plane.z, plane.d, ["FLUID"], plane.phases, starts=starts
            )
        finally:
            count._CTX.pop()
        return outs[0], scores

    out: dict[str, Any] = {}
    for name, spec in ref["states"].items():
        m = method(spec)
        t, p = float(spec["T"]), float(spec.get("P", ref["P"]))
        n = [float(v) for v in spec["n_mol"]]
        active = [ActivePhase("FLUID", tuple(v / sum(n) for v in n))]
        rep = tangent_plane(m, t, p, active, ("FLUID",))
        plane = reference_plane(m, t, p, active)
        k, _ = tr.k_values(m, t, p, plane.z)
        jobs = []
        for trial, start in tr._starts(m.components, plane.z, plane.on, k):
            o, sc = scored(m, t, p, plane, [(trial, start)])
            jobs.append({
                "trial": trial, "x1": repr(float(o.composition[0])), "tm": repr(o.tm),
                "root": o.root, "converged": o.converged, "trivial": o.reached is not None,
                "gradient": repr(o.gradient), "retained_min": repr(min(sc, default=math.inf)),
            })  # fmt: skip
        w0 = np.where(plane.on, np.exp(plane.d), 0.0)
        e, sc = scored(count.Held(m, "largest"), t, p, plane, [("ideal_vapour", w0)])
        w = np.asarray(e.w, dtype=float)
        face = m.evaluate("FLUID", np.array([t]), np.array([p]), w[None])
        roots = int(face.present[:, 0].sum())
        least = tr.evaluate_point(m, "FLUID", t, p, w, None)
        out[name] = {
            "v1_report": {
                "result": rep.result,
                "tm_min": None if rep.tm_min is None else repr(rep.tm_min),
                "witness": None
                if rep.witness is None
                else [rep.witness.trial, repr(rep.witness.tm)],
            },
            "reference_root": plane.root,
            "v1_jobs": jobs,
            "job2": {
                "x1": repr(float(e.composition[0])), "tm_held": repr(e.tm),
                "tm_least_gibbs": repr(tr.tm_star(w, least.ln_phi, plane.d, plane.on)),
                "root_count": roots, "least_gibbs_is_largest": least.root == roots - 1,
                "converged": e.converged, "trivial_on_held_root": e.reached is not None,
                "gradient": repr(e.gradient), "retained_min": repr(min(sc, default=math.inf)),
            },
        }  # fmt: skip
    Path(argv[0]).write_text(json.dumps(out, indent=1) + "\n", "utf-8")
    print(f"stab1_panel_probe wrote {argv[0]} ({len(out)} states)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
