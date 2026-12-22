#!/usr/bin/env python3
"""E-F6-15 (ADR 0065, N9; LINE07 F6-WO8b): how compile time and time per Newton iteration grow
with the number of stages of a `std` flash-stage column.

The column is an adiabatic counter-current absorber: a gas feed below stage N, a liquid feed above
stage 1, ten components of the registered record profiles `l01` and `w3` on `cubic.pr-v1`
(k_ij = 0). Every stage is an instance of **one** template revision (`stage()`: `std.mixer` ->
`std.flash`, duty 0, the drum's pressure drop exposed). Each vapour between two stages is a
declared tear, its hint the gas feed's state.

    PYTHONPATH=src python scripts/f6_scaling.py --out scaling.json
    PYTHONPATH=src python scripts/f6_scaling.py --stages 5 10 --repeats 1 --out trial.json
    PYTHONPATH=src python scripts/f6_scaling.py --rank-check matching --out diagnostic.json

One process; the sizes are interleaved over the repeats. Each sample is one `run_v2_compiled` (the
certificate in the first repeat only), its functions timed in place (`_timed`), in CPU time of the
process and in wall time:

- `compile`: the run's begin to its start (`_start`): parse, `flatten`, admission, records,
  topology, `compile_units` and the backend. `flatten` is reported on its own too;
- `newton`: every `solve_newton` of the run; per iteration it is the criterion's time. Within it
  `residual` (the screened one: point solves, closure and rows), `jacobian` and `linear` (the
  structural-rank check, factorization and solve); `other` is what is left;
- `start` (upstream propagation), `solve` (the contract: `newton` and the phase work around it) and
  `certify` are outside the criterion.

The slopes are least squares of log(median CPU time) on log(stages); `compile` and `iteration`
against `LIMIT` are the verdict, every other part's slope is information.

**`--rank-check matching` is a diagnostic, not E-F6-15.** `numerics.linear.factorize` calls scipy's
`structural_rank`, whose time grows about 5.6-fold per stage of this column (0.018 s at N = 8, 0.53
at 10, 17 at 12), so with the code as it is (`--rank-check src`) N = 20 did not end in 30 min. The
diagnostic puts the same integer from `graph.matching` in its place, for this process only, to
measure everything else; its summary line says so.
"""

from __future__ import annotations

import argparse
import contextlib
import dataclasses
import json
import math
import os
import platform
import statistics
import subprocess
import sys
import time
from collections.abc import Callable, Iterator, Mapping, Sequence
from importlib.metadata import version
from pathlib import Path
from typing import Any, Final
from unittest import mock

from openflowsheet.application import v2_compiled_run as route
from openflowsheet.graph.matching import _match_indices
from openflowsheet.numerics import linear, newton
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1
from openflowsheet.phase import contract
from openflowsheet.records.importers.legacy import available_records
from openflowsheet.records.stack import LegacyStore, StoreStack
from openflowsheet.records.store import RecordStore
from openflowsheet.revision_v2 import content_hash
from openflowsheet.units import dimension_of

ROOT: Final = Path(__file__).resolve().parents[1]
INDEX: Final = ROOT / "src/openflowsheet/records/legacy_index.json"
STAGES: Final = (10, 20, 40, 70, 100)
LIMIT: Final = 1.3
#: The parts of a sample whose slope is fitted, the criterion's two first.
PARTS: Final = (
    "compile",
    "iteration",
    "flatten",
    "residual",
    "jacobian",
    "linear",
    "other",
    "start",
    "solve",
    "certify",
)

DEFINITION: Final = "column"
#: Component -> (record profile, gas feed, liquid feed), mol/s.
FEEDS: Final = {
    "N2": ("l01", 20.0, 0.01),
    "CH4": ("l01", 30.0, 0.01),
    "CO2": ("l01", 10.0, 0.01),
    "C2H6": ("l01", 5.0, 0.01),
    "C3H8": ("l01", 5.0, 0.01),
    "C2H4": ("w3", 10.0, 0.01),
    "HCl": ("w3", 10.0, 0.01),
    "Cl2": ("w3", 3.0, 0.01),
    "VC": ("w3", 5.0, 0.1),
    "EDC": ("w3", 2.0, 100.0),
}
T_GAS: Final = 310.0
T_LIQUID: Final = 290.0
P_TOP: Final = 5.0e5
STAGE_DROP: Final = 200.0
#: Instances, connections and specifications.
Parts = tuple[list[Any], list[Any], list[Any]]


# -- the column ------------------------------------------------------------------------------------


def _quantity(kind: str, unit: str, value: float, role: str = "fixed") -> dict[str, Any]:
    return {
        "kind": kind,
        "unit": unit,
        "value": value,
        "dimension": list(dimension_of(kind)),
        "meaning": "E-F6-15 column",
        "role": role,
    }


def _instance(ident: str, model: str, role: str, parameters: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "id": ident,
        "model": {"id": model, "version": "1.0.0", "artifact_ref": None},
        "semantic_role": role,
        "parameters": dict(parameters),
        "policy": {"fidelity": "nominal", "validity": "declared"},
    }


def _connection(ident: str, source: tuple[str, str], target: tuple[str, str]) -> dict[str, Any]:
    return {
        "id": ident,
        "kind": "material",
        "from": {"instance": source[0], "port": source[1]},
        "to": {"instance": target[0], "port": target[1]},
        "definition": DEFINITION,
    }


def _specification(ident: str, variable: str, kind: str, unit: str, value: float) -> dict[str, Any]:
    return {
        "id": ident,
        "target": {"variable": variable},
        "kind": kind,
        "unit": unit,
        "value": value,
        "tolerance": {"absolute": 1e-9},
        "role": "fixed",
        "provenance": "E-F6-15 column",
    }


def _records() -> dict[str, str]:
    """The record hash of each component of `FEEDS`."""
    files = json.loads(INDEX.read_text(encoding="utf-8"))["files"]
    found = {(f["profile"], r["id"]): r["sha256"] for f in files for r in f["records"]}
    return {c: found[profile, c] for c, (profile, _, _) in FEEDS.items()}


def _revision(
    ident: str,
    instances: Sequence[Mapping[str, Any]],
    connections: Sequence[Mapping[str, Any]],
    specifications: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    substream = {
        "id": "mixed",
        "kind": "mixed",
        "components": list(FEEDS),
        "conserved_basis": {"preset": "true"},
        "grids": [],
        "attributes": [],
    }
    material = {
        "id": DEFINITION,
        "template": "mat-v1",
        "thermal_coordinate": "h_mass",
        "substreams": [substream],
    }
    return {
        "schema_version": 2,
        "revision_id": ident,
        "parent_revision": None,
        "convention": "ELEMENTAL-ref-v1",
        "component_set": {
            "components": [{"id": c, "record": sha} for c, sha in _records().items()],
            "parameter_sets": [],
        },
        "materials": {"thermal_coordinate": "h_mass", "definitions": [material]},
        "reaction_sets": [],
        "property_methods": {"default": "cubic.pr-v1", "overrides": []},
        "instances": list(instances),
        "connections": list(connections),
        "specifications": list(specifications),
        "sections": {},
        "provenance": {
            "actor": "F6-WO8b",
            "operation": "create",
            "timestamp": "2026-12-22T00:00:00Z",
        },
    }


def _stage_parts(prefix: str, drop: float) -> Parts:
    """One stage's instances, connections and specifications, their ids prefixed."""
    mix, drum = f"{prefix}mix", f"{prefix}drum"
    parameters = {"pressure_drop": _quantity("pressure", "Pa", drop)}
    return (
        [
            _instance(mix, "std.mixer", "mixer", {}),
            _instance(drum, "std.flash", "flash", parameters),
        ],
        [_connection(f"{prefix}feed", (mix, "outlet"), (drum, "inlet"))],
        [_specification(f"{prefix}adiabatic", f"{drum}~Q[duty]", "heat_rate", "W", 0.0)],
    )


def stage() -> dict[str, Any]:
    """The template revision: `std.mixer` `mix` -> `std.flash` `drum`, adiabatic."""
    return _revision("f6-scaling-stage", *_stage_parts("", 0.0))


def _stage_instance(ident: str, revision: str) -> dict[str, Any]:
    drop = {"pressure_drop": _quantity("pressure", "Pa", STAGE_DROP)}
    return {
        **_instance(ident, "template", "other", drop),
        "template": {
            "revision": revision,
            "ports": {"inlet": "mix.inlet", "vapor": "drum.vapor", "liquid": "drum.liquid"},
            "parameters": {"pressure_drop": "drum.pressure_drop"},
        },
    }


def _hint(connection: str, pressure: float) -> dict[str, Any]:
    """The gas feed's amounts and temperature at `pressure`, as `connection`'s start."""
    amounts = {
        f"{connection}@mixed~n[{c}]": _quantity("molar_flow", "mol/s", gas, "free")
        for c, (_, gas, _) in FEEDS.items()
    }
    return {
        **amounts,
        f"{connection}~T": _quantity("temperature", "K", T_GAS, "free"),
        f"{connection}~P": _quantity("pressure", "Pa", pressure, "free"),
    }


def _feed(
    ident: str, connection: str, t: float, p: float, n: Mapping[str, float]
) -> tuple[Any, list[Any]]:
    parameters = {
        "t_spec": _quantity("temperature", "K", t),
        "p_spec": _quantity("pressure", "Pa", p),
    }
    amounts = [
        _specification(f"n_{ident}_{c}", f"{connection}@mixed~n[{c}]", "molar_flow", "mol/s", value)
        for c, value in n.items()
    ]
    return _instance(ident, "std.feed", "feed", parameters), amounts


def _column(stages: int, ends: Callable[[int, str], tuple[str, str]], own: Parts) -> dict[str, Any]:
    """The column round stages whose port `port` of stage k is `ends(k, port)`; `own` holds the
    stages' instances and what they bring of their own."""
    instances, connections, specifications = own
    p_gas = P_TOP + stages * STAGE_DROP
    gas, n_gas = _feed("gas", "v_feed", T_GAS, p_gas, {c: row[1] for c, row in FEEDS.items()})
    liquid, n_liquid = _feed(
        "liquid", "l_feed", T_LIQUID, P_TOP, {c: row[2] for c, row in FEEDS.items()}
    )
    # a stage's outlet pressure is its first inlet's less the drop: the vapour's, listed first
    links = [_connection("v_feed", ("gas", "outlet"), ends(stages, "inlet"))]
    for k in range(stages, 1, -1):
        link = _connection(f"v{k}", ends(k, "vapor"), ends(k - 1, "inlet"))
        pressure = P_TOP + (k - 1) * STAGE_DROP
        links.append({**link, "initialization_hint": _hint(f"v{k}", pressure)})
    links.append(_connection("v1", ends(1, "vapor"), ("lean", "inlet")))
    links.append(_connection("l_feed", ("liquid", "outlet"), ends(1, "inlet")))
    links.extend(
        _connection(f"l{k}", ends(k, "liquid"), ends(k + 1, "inlet")) for k in range(1, stages)
    )
    links.append(_connection(f"l{stages}", ends(stages, "liquid"), ("rich", "inlet")))
    sinks = [_instance(s, "std.sink", "product_sink", {}) for s in ("lean", "rich")]
    return _revision(
        f"f6-scaling-{stages}",
        [gas, liquid, *instances, *sinks],
        [*links, *connections],
        [*n_gas, *n_liquid, *specifications],
    )


def column(stages: int) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    """The column of `stages` template instances, and the template library by `content_hash`."""
    template = stage()
    sha = content_hash(template)
    own: Parts = ([_stage_instance(f"s{k}", sha) for k in range(1, stages + 1)], [], [])
    return _column(stages, lambda k, port: (f"s{k}", port), own), {sha: template}


def flat_column(stages: int) -> dict[str, Any]:
    """`column` written flat, without templates, with the flattened ids."""
    own: Parts = ([], [], [])
    for k in range(1, stages + 1):
        for held, part in zip(own, _stage_parts(f"s{k}/", STAGE_DROP), strict=True):
            held.extend(part)
    units = {"inlet": "mix", "vapor": "drum", "liquid": "drum"}
    return _column(stages, lambda k, port: (f"s{k}/{units[port]}", port), own)


def stack(library: Mapping[str, dict[str, Any]]) -> StoreStack:
    return StoreStack(RecordStore.in_memory(), LegacyStore(available_records), library.get)


# -- one sample ------------------------------------------------------------------------------------

#: Accumulated (CPU s, wall s, calls) by part.
Clock = dict[str, list[float]]
#: What is timed: part, owner, name.
TIMED: Final[tuple[tuple[str, Any, str], ...]] = (
    ("flatten", route, "flattened"),
    ("start", route, "_start"),
    ("solve", route, "solve"),
    ("certify", route, "certify"),
    ("newton", contract, "solve_newton"),
    ("linear", newton, "solve_linear"),
    ("linear", newton, "solve_linear_kept"),
)


def _timed(clock: Clock, part: str, function: Callable[..., Any]) -> Callable[..., Any]:
    def call(*args: Any, **kwargs: Any) -> Any:
        cpu, wall = time.process_time(), time.perf_counter()
        clock.setdefault(f"{part}@", [cpu, wall])  # the first call's begin
        try:
            return function(*args, **kwargs)
        finally:
            spent = clock.setdefault(part, [0.0, 0.0, 0])
            spent[0] += time.process_time() - cpu
            spent[1] += time.perf_counter() - wall
            spent[2] += 1

    return call


class _UncertifiedError(Exception):
    """Ends a run whose certificate is not wanted, its solve done."""


def _uncertified(*_: Any) -> Any:
    raise _UncertifiedError


@contextlib.contextmanager
def _timing(clock: Clock, certify: bool, solved: dict[str, Any]) -> Iterator[None]:
    """The run's functions timed into `clock`; the solved problem and its result into `solved`."""
    solve, solve_newton = vars(route)["solve"], newton.solve_newton

    def kept(problem: Any, *args: Any, **kwargs: Any) -> Any:
        solved["problem"], solved["result"] = problem, solve(problem, *args, **kwargs)
        return solved["result"]

    def parted(problem: newton.Problem, *args: Any, **kwargs: Any) -> Any:
        timed = dataclasses.replace(
            problem,
            residual=_timed(clock, "residual", problem.residual),
            jacobian=_timed(clock, "jacobian", problem.jacobian),
        )
        return solve_newton(timed, *args, **kwargs)

    with contextlib.ExitStack() as patches:
        patches.enter_context(mock.patch.object(route, "solve", kept))
        patches.enter_context(mock.patch.object(contract, "solve_newton", parted))
        if not certify:
            patches.enter_context(mock.patch.object(route, "certify", _uncertified))
        for part, owner, name in TIMED:
            timed = _timed(clock, part, getattr(owner, name))
            patches.enter_context(mock.patch.object(owner, name, timed))
        yield


def matching_rank(csc: Any) -> int:
    """The structural rank of the stored pattern, by augmenting paths (`--rank-check matching`)."""
    columns = [
        frozenset(csc.indices[csc.indptr[j] : csc.indptr[j + 1]].tolist())
        for j in range(csc.shape[1])
    ]
    return len(_match_indices(columns, csc.shape[0], range(csc.shape[1])))


def _parts(clock: Clock, at: int, begin: float, iterations: int) -> dict[str, float]:
    """`PARTS` of one sample in CPU (`at` 0) or wall time (1)."""
    total = {part: spent[at] for part, spent in clock.items() if len(spent) == 3}
    each = max(iterations, 1)
    inner = {p: total.get(p, 0.0) / each for p in ("residual", "jacobian", "linear")}
    iteration = total["newton"] / each
    return {
        "compile": clock["start@"][at] - begin,
        "iteration": iteration,
        **inner,
        "other": iteration - sum(inner.values()),
        **{p: total[p] for p in ("flatten", "start", "solve", "certify", "newton")},
    }


def sample(stages: int, certify: bool = True) -> dict[str, Any]:
    """One run of the column: its size, outcome and times (module docstring)."""
    document, library = column(stages)
    store = stack(library)
    clock: Clock = {}
    solved: dict[str, Any] = {}
    load, status = os.getloadavg()[0], None
    with _timing(clock, certify, solved):
        begin = (time.process_time(), time.perf_counter())
        with contextlib.suppress(_UncertifiedError):
            run = route.run_v2_compiled(document, store, F6_COMPILED_V1)
            status = run.certificate.verification_status
    problem, result = solved["problem"], solved["result"]
    iterations = sum(a.iterations for a in result.attempts)
    return {
        "stages": stages,
        "variables": len(problem.variable_ids),
        "equations": len(problem.row_ids),
        "nonzeros": len(problem.pattern()),
        "outcome": result.outcome,
        "message": result.message,
        "certificate": status,
        "attempts": len(result.attempts),
        "iterations": iterations,
        "calls": {p: int(s[2]) for p, s in clock.items() if len(s) == 3},
        "load_1min": load,
        "cpu_s": _parts(clock, 0, begin[0], iterations),
        "wall_s": _parts(clock, 1, begin[1], iterations),
    }


# -- the series ------------------------------------------------------------------------------------


def slope(sizes: Sequence[int], times: Sequence[float]) -> float | None:
    """The least-squares slope of log(time) on log(size); `None` without two sizes and positive
    times."""
    if len(sizes) < 2 or min(times) <= 0.0:
        return None
    fit = statistics.linear_regression([math.log(n) for n in sizes], [math.log(t) for t in times])
    return fit.slope


def _medians(samples: Sequence[Mapping[str, Any]]) -> dict[int, dict[str, float]]:
    """The median CPU time of each part by number of stages (`certify`: where it ran)."""

    def median(stages: int, part: str) -> float:
        held = [s for s in samples if s["stages"] == stages]
        times = [s["cpu_s"][part] for s in held if part != "certify" or s["certificate"]]
        return float(statistics.median(times))

    return {n: {p: median(n, p) for p in PARTS} for n in sorted({s["stages"] for s in samples})}


def _provenance() -> dict[str, Any]:
    sha = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True
    )
    return {
        "commit": sha.stdout.strip(),
        "machine": platform.machine(),
        "cores": os.cpu_count(),
        "platform": platform.platform(),
        "python": platform.python_version(),
        "versions": {p: version(p) for p in ("numpy", "scipy", "casadi")},
        "threads": {k: os.environ.get(k) for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS")},
    }


def _summary(document: Mapping[str, Any]) -> str:
    slopes, last = document["slopes"], document["samples"][-1]
    verdict = {
        p: "n/a" if slopes[p] is None else f"{slopes[p]:.3f}" for p in ("compile", "iteration")
    }
    met = all(slopes[p] is not None and slopes[p] <= LIMIT for p in verdict)
    certificates = [s["certificate"] for s in document["samples"] if s["certificate"]]
    name = "E-F6-15" if document["rank_check"] == "src" else "DIAGNOSTIC(rank-check=matching)"
    return (
        f"SUMMARY {name} slope compile={verdict['compile']} iteration={verdict['iteration']} "
        f"limit={LIMIT} {'MET' if met else 'MISS'} "
        f"verified={certificates.count('VERIFIED')}/{len(certificates)} "
        f"last N={last['stages']} vars={last['variables']} {last['outcome']}"
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n", 1)[0])
    parser.add_argument("--stages", type=int, nargs="+", default=list(STAGES))
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--rank-check", choices=("src", "matching"), default="src")
    options = parser.parse_args(argv)
    if options.rank_check == "matching":
        sys.setrecursionlimit(100_000)  # an augmenting path may pass every column
        with mock.patch.object(linear, "structural_rank", matching_rank):
            return _series(options)
    return _series(options)


def _series(options: argparse.Namespace) -> int:
    samples: list[dict[str, Any]] = []
    sample(2)  # imports, caches and the interpreter warm; not counted
    for repeat in range(options.repeats):
        for stages in options.stages:
            found = sample(stages, certify=repeat == 0)
            samples.append({"repeat": repeat, **found})
            cpu = found["cpu_s"]
            print(
                f"N={stages} n={found['variables']} {found['outcome']} {found['certificate']} "
                f"iterations={found['iterations']} attempts={found['attempts']} "
                + " ".join(f"{p}={cpu[p]:.4g}" for p in PARTS)
                + f" load={found['load_1min']:.1f}",
                flush=True,
            )
    medians = _medians(samples)
    document = {
        "criterion": "E-F6-15",
        "rank_check": options.rank_check,
        "provenance": _provenance(),
        "samples": samples,
        "median_cpu_s": {str(n): row for n, row in medians.items()},
        "slopes": {p: slope(list(medians), [row[p] for row in medians.values()]) for p in PARTS},
    }
    options.out.write_text(json.dumps(document, indent=1) + "\n", encoding="utf-8")
    print(" ".join(f"slope_{p}={s:.3f}" for p, s in document["slopes"].items() if s is not None))
    print(_summary(document))
    return 0


if __name__ == "__main__":
    sys.exit(main())
