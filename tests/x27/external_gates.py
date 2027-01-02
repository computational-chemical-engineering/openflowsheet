"""The gates of X27-WO5a that need many runs, each run on the public route with the default policy.

    PYTHONPATH=src:. python tests/x27/external_gates.py g2|g3|g3start|g16 <folder> <results.jsonl>

`g2` prints the three purges from several starts. `g3`: the prototype's recycle at a repeatability
error of 1e-6, 20 draws, three purges, exact derivatives and differences, either outlet first,
from a hint of 20 passes round the loop; `g3start` from the prototype's start, two passes.
`g16`: one product absent from an outlet, 40 feeds at errors of 0 and 1e-6. One line per run; the
last line of the output counts them. The folder is made and gets the packages.
"""

from __future__ import annotations

import json
import math
import sys
from collections.abc import Iterator, Mapping, Sequence
from functools import cache, partial
from pathlib import Path
from typing import Any, Final

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import external_flow as flow  # type: ignore[import-not-found]  # noqa: E402
import x13_support as support  # type: ignore[import-not-found]  # noqa: E402

import openflowsheet.registry as registry_module  # noqa: E402

ELEMENTS: Final = (  # C, H, O, N, Ar over `flow.GASES`
    (1, 0, 1, 0, 0, 0),
    (0, 2, 0, 2, 0, 0),
    (1, 1, 2, 0, 0, 0),
    (0, 0, 0, 0, 2, 0),
    (0, 0, 0, 0, 0, 1),
)
#: Three reactors: nothing of CO, H2O and Ar permeates (the permeate declared second and first), and
#: nothing at all permeates.
ABSENT: Final = ("CO", "H2O", "Ar")
G16: Final = (
    ("second", {"absent": ABSENT}),
    ("first", {"absent": ABSENT, "first": "permeate"}),
    ("empty", {"empty": True}),
)


@cache
def _method() -> Any:
    return support.face(flow.GASES)


def enthalpy_flow(n: Sequence[float], t: float, p: float) -> float:
    """H of a gas stream with the formation enthalpies, W: the kernel of `cubic.pr-v1` itself."""
    got = _method().evaluate("FLUID", np.array([t]), np.array([p]), np.array([n], dtype=float))
    (root,) = np.flatnonzero(got.present[:, 0])[-1:]  # the gas: the largest volume
    formed = sum(
        float(support.RECORDS[c]["formation_ig_h"]) * a for c, a in zip(flow.GASES, n, strict=True)
    )
    return float(got.h.value[root, 0]) * sum(n) + formed


def temperature(n: Sequence[float], p: float, h: float, start: float) -> float:
    """T of a gas stream from its enthalpy flow, by the secant rule."""
    low, high = start, start + 1.0
    below = enthalpy_flow(n, low, p) - h
    for _ in range(50):
        above = enthalpy_flow(n, high, p) - h
        if above == below or abs(high - low) < 1e-11:
            break
        low, below, high = high, above, high - above * (high - low) / (above - below)
    return high


@cache
def exact(purge: float) -> tuple[dict[str, tuple[float, ...]], float]:
    """The flows of each stream and the reactor's inlet temperature, by successive substitution
    with the closed form and the method's own mixing, until the recycle moves less than 1e-14 of
    the largest flow: with a factor of 0.995 per pass its error is below 1e-11."""
    back, t = [0.0] * len(flow.GASES), flow.T_FEED
    fresh = enthalpy_flow(flow.FEED, flow.T_FEED, flow.P_IN)
    for _ in range(100000):
        into = [n + r for n, r in zip(flow.FEED, back, strict=True)]
        if sum(back):
            h = fresh + enthalpy_flow(back, flow.T_FEED, flow.P_IN)
            t = temperature(into, flow.P_IN, h, t)
        out = flow.law(t, flow.P_IN, into)
        left = [out[f"retentate.n.{c}"] for c in flow.GASES]
        new = [(1.0 - purge) * k * n for k, n in zip(flow.KEEP, left, strict=True)]
        moved = max(abs(a - b) for a, b in zip(new, back, strict=True))
        back = new
        if moved < 1e-14 * max(into):
            break
    through = tuple(out[f"permeate.n.{c}"] for c in flow.GASES)
    return {"S": tuple(into), "RET": tuple(left), "PER": through, "REC": tuple(back)}, t


def defects(at: Mapping[str, float], feed: str) -> tuple[float, float]:
    """The largest element defect of the reactor, mol/s, and relative to the row's own inlet."""
    found = []
    for row in ELEMENTS:
        into = math.fsum(a * at[flow.amount(feed, c)] for a, c in zip(row, flow.GASES, strict=True))
        out = math.fsum(
            a * at[flow.amount(s, c)]
            for s in ("RET", "PER")
            for a, c in zip(row, flow.GASES, strict=True)
        )
        found.append((abs(out - into), abs(out - into) / into if into else 0.0))
    return max(d for d, _ in found), max(r for _, r in found)


def judged(run: Any, purge: float) -> dict[str, Any]:
    at, result = run.state(), run.result
    star, t_in = exact(purge)
    error = max(
        abs(at[flow.amount(stream, c)] - n) / max(n, 1e-300)
        if n
        else abs(at[flow.amount(stream, c)])
        for stream, flows in star.items()
        for c, n in zip(flow.GASES, flows, strict=True)
    )
    element, relative = defects(at, "S")
    return {
        "outcome": result.outcome,
        "status": run.certificate.as_document()["verification_status"],
        "iterations": sum(a.iterations for a in result.attempts),
        "attempts": len(result.attempts),
        "calls": result.counters.residual_calls,
        "flow_error": error,
        "element": element,
        "element_relative": relative,
        "t_error": abs(at[f"{flow.UNIT}~x[t_in_feed]"] - t_in),
    }


def feeds(number: int) -> list[list[float]]:
    """Feeds of the closed-form reactor: CO 0.3 to 1 times the prototype's, water 1 to 2 times, so
    that it is never the one that runs out (the law has no limit there) and the outlets stay below
    1000 K, where the property records end; every other component 0.3 to 3 times."""
    draw = np.random.default_rng(27)
    low, high = np.log10([0.3, 1, 0.3, 0.3, 0.3, 0.3]), np.log10([1, 2, 3, 3, 3, 3])
    factors = 10.0 ** draw.uniform(low, high, (number, len(flow.GASES)))
    return [[float(a * n) for a, n in zip(row, flow.FEED, strict=True)] for row in factors]


def absent(run: Any, empty: bool) -> dict[str, Any]:
    at = run.state()
    gone = flow.GASES if empty else ABSENT
    dormant = f"{flow.UNIT}:permeate_dormant" in _open(run)
    return {
        "outcome": run.result.outcome,
        "status": run.certificate.as_document()["verification_status"],
        "zero": all(at[flow.amount("PER", c)] == 0.0 for c in gone),
        "form": dormant == empty,
    }


def _open(run: Any) -> set[str]:
    """The forms that are open at the end."""
    signature = run.result.attempts[-1].signature
    return {
        name for kind, name, state in signature if kind == "zero_flow_form" and state != "absent"
    }


def _register(root: Path, places: Sequence[Path]) -> None:
    registry_module._process_registry = flow.registry(root, places)


def g2(root: Path) -> Iterator[dict[str, Any]]:
    _register(root, [flow.package(root, "shift")])
    for purge in (0.5, 0.05, 0.005):
        for passes in (1, 2, 3, 5, 10, 20, 50):
            given = flow.passes(purge, passes)
            run = flow.x13.run(flow.recycle(flow.reactor("example.shift"), purge, given=given))
            yield {"purge": purge, "passes": passes, **judged(run, purge)}


def g3(root: Path, passes: int = 20) -> Iterator[dict[str, Any]]:
    variants = [(exact, first) for exact in (True, False) for first in ("retentate", "permeate")]
    names = [f"v{i}" for i in range(len(variants))]
    places = [
        flow.package(root, n, eps=1e-6, exact=e, first=f)
        for n, (e, f) in zip(names, variants, strict=True)
    ]
    _register(root, places)
    for name, (slopes, first) in zip(names, variants, strict=True):
        for purge in (0.5, 0.05, 0.005):
            given = flow.passes(purge, passes)
            for seed in range(20):
                unit = flow.reactor(f"example.{name}", seed=seed)
                found = judged(flow.x13.run(flow.recycle(unit, purge, given=given)), purge)
                yield {"purge": purge, "exact": slopes, "first": first, "seed": seed, **found}


def g16(root: Path) -> Iterator[dict[str, Any]]:
    cases = [(f"{name}{k}", eps, o) for name, o in G16 for k, eps in enumerate((0.0, 1e-6))]
    _register(root, [flow.package(root, n, eps=eps, **o) for n, eps, o in cases])
    for name, eps, options in cases:
        for index, feed in enumerate(feeds(40)):
            unit = flow.reactor(f"example.{name}", seed=index)
            run = flow.x13.run(flow.alone(unit, feed))
            yield {"case": name, "eps": eps, "feed": index, **absent(run, "empty" in options)}


def passed(line: Mapping[str, Any]) -> bool:
    return (
        (line["outcome"], line["status"]) == ("CONVERGED", "VERIFIED")
        and line.get("element", 0.0) <= 3.1e-8
        and line.get("element_relative", 0.0) <= 1e-10
        and line.get("zero", True)
        and line.get("form", True)
    )


def main(gate: str, folder: str, results: str) -> None:
    root = Path(folder)
    root.mkdir(parents=True)
    lines = []
    with open(results, "w", encoding="utf-8") as out:
        for line in {"g2": g2, "g3": g3, "g3start": partial(g3, passes=2), "g16": g16}[gate](root):
            lines.append(line)
            out.write(json.dumps(line) + "\n")
            out.flush()
    good = sum(map(passed, lines))
    worst = {
        k: max(line[k] for line in lines)
        for k in ("iterations", "flow_error", "element", "element_relative")
        if k in lines[0]
    }
    print(f"{gate}: {good} of {len(lines)}; largest {worst}")


if __name__ == "__main__":
    main(*sys.argv[1:])
