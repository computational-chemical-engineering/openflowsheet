"""F6-SAT's probe (`docs/derivations/F6-SAT-rulings.md`): ruling 1 as a patch on the solver, the
registered flash-pump cases, and every claim the document makes on them.

    python docs/derivations/scripts/f6_sat_probe.py            # the base, then the rule
    python docs/derivations/scripts/f6_sat_probe.py --check    # exits 1 when a claim fails
    python docs/derivations/scripts/f6_sat_probe.py --without tie|witness|recur   # SAT.A7

Run with `PYTHONPATH=src:.:scripts` and one BLAS thread. The patch is the prototype the rulings
measured, not the implementation: once ruling 1 is in `src/`, `--check` runs without it
(`--no-patch`) and the claims stand as they are. The expected outcomes are not from the solver: a
drum's liquid at its own (T, P) is one liquid phase (vapour amount zero by the drum's rows), and
SAT.A6's slope is the closed form of the document's section 3.
"""

from __future__ import annotations

import copy
import importlib
import sys
from collections.abc import Callable, Mapping
from dataclasses import replace
from typing import Any, Final

import coverage_matrix as cm
import f6_equivalence as fe
import numpy as np

import openflowsheet.material.model as mm
import openflowsheet.phase.contract as ct

fl: Any = importlib.import_module("openflowsheet.phase.flash")
TAU_BETA: Final = 1e-12
TAU_TM: Final = 1e-8
THETA: Final = 0.1
#: W: below it the pump work of a method whose liquid enthalpy does not depend on P is round-off
#: (measured 2.7e-10 W once through, 1.5e-9 W with a recycle; FP0's real pump work is 4.2 W).
WORK_ZERO: Final = 1e-8
IAPWS, WILSON, HEOS = "composed.iapws95-v1", "composed.wilson-ig-v2", "composed.coolprop-heos-v1"
ALCOHOLS: Final = ["CH3OH", "C2H5OH", "H2O"]


def _case(method: str, convention: str, comps: list[str], z: list[float], *values: float) -> Any:
    t, high, drum, duty = values
    keys = ("method", "convention", "comps", "z", "T", "high", "drum", "Q")
    return dict(zip(keys, (method, convention, comps, z, t, high, drum, duty), strict=True))


#: The registered cases: TH-R1's streams, a binary, its narrow-boiling (near-azeotropic) feed, and
#: a near-critical pure fluid (3.9 MPa against R134a's critical 4.06 MPa).
CASES: Final[Mapping[str, Any]] = {
    "FP0": _case(IAPWS, "IAPWS95-ref-v1", ["H2O"], [1.0], 300.0, 5e5, 2e5, 25e3),
    "FP0e": _case(IAPWS, "ELEMENTAL-ref-v1", ["H2O"], [1.0], 300.0, 5e5, 2e5, 25e3),
    "FP1": _case(WILSON, "WILSON-IG-ref-v1", ALCOHOLS, [0.0, 0.3, 0.7], 320.0, 1.9e5, 1e5, 25e3),
    "FP2": _case(HEOS, "COOLPROP-DEF-ref-v1", ["R134a"], [1.0], 300.0, 3.98e6, 3.9e6, 14e3),
    "FP2e": _case(HEOS, "ELEMENTAL-ref-v1", ["R134a"], [1.0], 300.0, 3.98e6, 3.9e6, 14e3),
    "FP3": _case(WILSON, "WILSON-IG-ref-v1", ALCOHOLS, [0.0, 0.87, 0.13], 320.0, 1.9e5, 1e5, 25e3),
}
#: TH-R1's second start (the legacy route's first causal pass: n, T, P of S8); diagnostic.
START_2: Final = (0.2737866192326259, 393.41040436276745, 500000.0)


# -- the prototype of ruling 1 ---------------------------------------------------------------------


def patch(*, tie: bool = True, witness: bool = True, recur: bool = True) -> None:
    """Items 1 and 2 (`tie`), 3 (`witness`) and 4 (`recur`) of the rule."""
    if tie:
        _patch_tie()
    if witness:
        _patch_witness()
    if recur:
        _patch_recurrence()


def _patch_tie() -> None:
    discover = fl.discover

    def canonical(
        method: Any, inputs: Any, spec: Any, candidates: Any, basis: Any, ctx: Any
    ) -> Any:
        active, records = discover(method, inputs, spec, candidates, basis, ctx)
        form = fl.spec_form(spec)
        if len(active) != 2 or form not in ("PH", "PS"):
            return active, records
        count = len(basis.molar_masses)
        n, name = inputs[:count], "h" if form == "PH" else "s"
        values = dict(zip((key for key, _ in spec), inputs[count:], strict=True))
        mass = sum(m * a for m, a in zip(basis.molar_masses, n, strict=True))
        target, _ = fl.spec_target(dict(spec)[name], values[name], n, basis.molar_masses, mass)
        lever = fl.lever_rule(method, active, n, name, target, values["P"], ctx)
        for other, amount in zip(reversed(active), lever.amounts, strict=True):
            if amount < TAU_BETA * sum(n):
                return (other,), (*records, f"lever amount below tau_beta: {other.render()} alone")
        return active, records

    fl.discover = canonical
    evaluate = mm.MaterialModel._evaluate_two_phase

    def fixed(self: Any, point: Any, signature: Any, inputs: Any) -> Any:
        found = evaluate(self, point, signature, inputs)
        total = sum(inputs[: len(point.masses)])
        gone = [
            (f, a) for f, a in zip(signature, found.amounts, strict=True) if a < TAU_BETA * total
        ]
        if gone and point.form in ("PH", "PS"):
            raise mm.SetChangedError(f"{point.point_id}: removed {gone[0][0]}", tuple(gone))
        return found

    mm.MaterialModel._evaluate_two_phase = fixed  # type: ignore[method-assign]


def _patch_witness() -> None:
    scalar = mm.stability

    def stability(*args: Any) -> Any:
        report = scalar(*args)
        if report.witness is None or report.tm_min is None or report.tm_min < -TAU_TM:
            return report
        return replace(report, witness=None, reason="stable")

    mm.stability = fl.stability = stability


def _patch_recurrence() -> None:
    opened_at: dict[Any, float] = {}
    newton, decide, reopen = ct.solve_newton, ct.decide, ct._restart_opening

    def norm(problem: Any, x: Any) -> float:
        found = problem.residual(np.array(x, dtype=float))
        if found.status != "ok":
            return float("inf")
        scale = np.array([problem.scaling.row[row] for row in problem.row_ids])
        return float(np.max(np.abs(np.array(found.values)) / scale))

    def solve_newton(problem: Any, x: Any, policy: Any, **keys: Any) -> Any:
        if keys["attempt"] == 0:
            opened_at.clear()
        opened_at[keys["signature"]] = norm(problem, x)
        return newton(problem, x, policy, **keys)

    def gate(result: Any, *, used: Any, **keys: Any) -> Any:
        decision = decide(result, used=used, **keys)
        if decision.outcome != "ACTIVE_SET_CYCLING" or decision.conversion is None:
            return decision
        return decide(result, used=(), **keys)

    def restart(run: Any, decision: Any) -> Any:
        conversion, frozen = decision.conversion, run.frozen
        if conversion.signature not in opened_at or conversion.signature == run.exhausted:
            return reopen(run, decision)
        saved = ct._saved(run)
        opened, decided = reopen(run, decision)
        if opened is None:
            return opened, decided
        run.frozen, x = opened
        try:
            reached = norm(run.attempt_problem(x), x)
        finally:
            run.frozen = frozen
        if reached <= THETA * opened_at[conversion.signature]:
            return opened, decided
        ct._restore(run, saved)
        return None, ct._cycling(conversion)

    ct.solve_newton, ct.decide, ct._restart_opening = solve_newton, gate, restart  # type: ignore[assignment]


# -- the documents ---------------------------------------------------------------------------------


def th_r1(convention: str | None = None, start: tuple[float, float, float] | None = None) -> Any:
    (case,) = fe.compared_cases(fe.load_corpus(), ["S11-TH-R1"])
    document, _ = fe.std_document(
        case, fe.legacy_document(case), fe.load_map(), convention=convention
    )
    if start is not None:
        hint = next(c for c in document["connections"] if c["id"] == "S8")["initialization_hint"]
        for key, value in zip(("S8@mixed~n[H2O]", "S8~T", "S8~P"), start, strict=True):
            hint[key]["value"] = value
    return document


def flash_pump(name: str, *, duty: float | None = None, drum: bool = True, ulp: int = 0) -> Any:
    """Feed, heater, valve, drum, pump, sinks: TH-R1 without its recycle. `drum=False` feeds the
    pump with the valve's outlet (the control: a vapour fraction set by the duty)."""
    case, document = CASES[name], copy.deepcopy(th_r1())
    bases = cm.load_bases()[case["method"]]
    records = {c["id"]: c["record"] for c in bases["components"]}
    document.update(revision_id=f"f6-sat-{name}", convention=case["convention"])
    document["property_methods"] = {"default": case["method"], "overrides": []}
    document["component_set"] = {
        "components": [{"id": c, "record": records[c]} for c in case["comps"]],
        "parameter_sets": list(bases["parameter_sets"]),
    }
    document["materials"]["definitions"][0]["substreams"][0]["components"] = list(case["comps"])
    dropped = {"M", "SP"} | (set() if drum else {"D", "KV"})
    document["instances"] = [i for i in document["instances"] if i["id"] not in dropped]
    given = {i["id"]: i["parameters"] for i in document["instances"]}
    given["F"]["t_spec"]["value"], given["F"]["p_spec"]["value"] = case["T"], case["high"]
    given["V"]["p_spec"]["value"], given["P"]["p_spec"]["value"] = case["drum"], case["high"]
    target = {"S1": ("H", "inlet"), "S7": ("KP", "inlet")} | (
        {} if drum else {"S4": ("P", "inlet")}
    )
    without = {"S2", "S8", "S9"} | (set() if drum else {"S5", "S6"})
    kept = [c for c in document["connections"] if c["id"] not in without]
    for connection in kept:
        if connection["id"] in target:
            instance, port = target[connection["id"]]
            connection["to"] = {"instance": instance, "port": port}
    document["connections"] = kept
    feed, *rest = document["specifications"]
    specs = []
    for component, fraction in zip(case["comps"], case["z"], strict=True):
        own = copy.deepcopy(feed)
        own["id"], own["value"] = f"SPEC-S1-n-{component}", fraction
        own["target"]["variable"] = f"S1@mixed~n[{component}]"
        specs.append(own)
    for spec in rest:
        if spec["target"]["variable"].startswith("H~Q"):
            spec["value"] = (case["Q"] if duty is None else duty) * (1.0 + ulp * 1e-13)
        if drum or not spec["target"]["variable"].startswith("D~"):
            specs.append(spec)
    document["specifications"] = specs
    return document


# -- the claims ------------------------------------------------------------------------------------


def solved(document: Any) -> dict[str, Any]:
    """What the claims read of a run: outcomes, P#in's set by attempt, the failing rows."""
    run = fe.run_std(document)
    checks = run.certificate.as_document()
    rows = {c["id"]: c for c in checks["checks"]}
    return {
        "outcome": run.result.outcome,
        "status": checks["verification_status"],
        "sets": [v for a in run.result.attempts for _, s, v in a.signature if s == "P#in"],
        "iterations": [a.iterations for a in run.result.attempts],
        "failing": [k for k, c in rows.items() if c["result"] == "fail"],
        "stability": rows.get("phase_admissibility.P#in.stability", {}).get("value"),
        "x": {k: float(v) for k, v in run.state().items()},
    }


def line(name: str, found: Mapping[str, Any]) -> str:
    sets = " > ".join(found["sets"])
    return f"{name:14s} {found['outcome']:20s} {found['status']:10s} {found['iterations']} {sets}"


def th_r1_legs() -> dict[str, Any]:
    return {
        "TH-R1 n1": th_r1(),
        "TH-R1 e1": th_r1(fe.SHIFTED),
        "TH-R1 n2": th_r1(start=START_2),
        "TH-R1 e2": th_r1(fe.SHIFTED, START_2),
    }


def slope() -> tuple[float, float, float]:
    """The closed form λ²/(R T² c_p,L) of water at 2 bar, the liquid's ĥ there and λ/M, from the
    method's own saturation values (section 3)."""
    provider = _provider()
    context = mm.EvaluationContext(IAPWS, provider.describe().data_sha256)

    def at(family: str, t: float, items: tuple[str, ...]) -> Any:
        found = mm.evaluate_state(provider, family, (1.0,), t, 2e5, items, context)
        assert not isinstance(found, str), found
        return found

    t_sat = float(at("LIQUID", 300.0, ("Tsat",)).values["Tsat"])
    liquid, vapour = at("LIQUID", t_sat, ("h",)), at("VAPOR", t_sat, ("h",))
    latent = float(vapour.values["h"]) - float(liquid.values["h"])
    c_p = float(liquid.derivatives["h"]["T"])
    return latent**2 / (8.314462618 * t_sat**2 * c_p), float(liquid.values["h"]), latent


def _provider() -> Any:
    run = fe.run_std(flash_pump("FP0", duty=1000.0, drum=False))
    (composition,) = run.problem.model._compositions.values()
    return composition.provider


def control(beta: float) -> Any:
    """The control's document at vapour fraction `beta` (FP0's method, no drum)."""
    _, liquid, latent = slope()
    cold = solved(flash_pump("FP0", duty=1000.0, drum=False))
    x = cold["x"]
    mass = 1000.0 / (x["S3~h"] - x["S1~h"])  # kg/s of 1 mol/s, from the heater's row
    return flash_pump("FP0", duty=liquid + beta * latent - mass * x["S1~h"], drum=False)


def check() -> list[str]:
    """Every claim of section 5 that fails, as text."""
    failed: list[str] = []

    def claim(name: str, holds: bool, found: object) -> None:
        print(f"{'ok  ' if holds else 'FAIL'} {name}: {found}")
        if not holds:
            failed.append(name)

    path = ["LIQUID", "VAPOR+LIQUID", "LIQUID"]
    documents: dict[str, Callable[[], Any]] = {
        **{name: (lambda d=d: d) for name, d in th_r1_legs().items()},
        **{name: (lambda n=name: flash_pump(n)) for name in CASES},
    }
    for name, document in documents.items():
        found = solved(document())
        failing = set(found["failing"])
        work = abs(found["x"].get("P~W[work]", 0.0))
        if name in ("FP1", "FP3") and failing == {"bounds_and_domain.P.work"} and work <= WORK_ZERO:
            failing = set()  # finding F6-SAT-F2: the sign of a work that is zero by the method
        good = found["outcome"] == "CONVERGED" and not failing and found["sets"] == path
        good = good and (found["status"] == "VERIFIED" or name in ("FP1", "FP3"))
        claim(f"SAT.A1/A3 {name}", good, f"{line(name, found)} W={work:.2e}")
    for name in ("FP0", "FP0e", "FP2", "FP2e"):
        ends = {
            (f["status"], f["sets"][-1])
            for f in (solved(flash_pump(name, ulp=k)) for k in range(-4, 5))
        }
        claim(f"SAT.A4 {name}", ends == {("VERIFIED", "LIQUID")}, ends)
    expected, _, _ = slope()
    for beta, held in (
        (0.0, "LIQUID"),
        (1e-13, "LIQUID"),
        (1e-11, "VAPOR+LIQUID"),
        (1e-6, "VAPOR+LIQUID"),
    ):
        found = solved(control(beta))
        good = found["sets"][-1] == held and (found["status"] == "VERIFIED") == (held == "LIQUID")
        if held != "LIQUID":
            good = good and found["failing"] == ["phase_admissibility.P.inlet"]
        claim(f"SAT.A5 beta={beta}", good, line("control", found))
        if beta == 1e-13:
            ratio = found["stability"] / (-expected * beta)
            claim("SAT.A6", abs(ratio - 1.0) <= 0.05, (found["stability"], expected, ratio))
    return failed


def ablation(item: str) -> int:
    """SAT.A7: with one item of the rule left out its registered run is no longer `VERIFIED`."""
    patch(**{name: name != item for name in ("tie", "witness", "recur")})
    documents = {
        "tie": lambda: th_r1(start=START_2),
        "witness": lambda: control(1e-13),
        "recur": th_r1,
    }
    found = solved(documents[item]())
    caught = found["status"] != "VERIFIED"
    print(
        f"{'PASS' if caught else 'FAIL'} without {item}: {line('', found)} {found['failing'][:2]}"
    )
    return 0 if caught else 1


def main(argv: list[str]) -> int:
    if "--without" in argv:
        return ablation(argv[argv.index("--without") + 1])
    if "--check" in argv:
        if "--no-patch" not in argv:
            patch()
        failed = check()
        print(f"{'FAIL' if failed else 'PASS'} f6_sat_probe: {len(failed)} claims failed")
        return 1 if failed else 0
    for label in ("base", "rule"):
        if label == "rule":
            patch()
        for name, document in {**th_r1_legs(), **{n: flash_pump(n) for n in CASES}}.items():
            print(label, line(name, solved(document)), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
