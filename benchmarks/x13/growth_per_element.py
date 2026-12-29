"""A measurement for FINDING X13-V7-BALANCE: how far a departure from the reactor's own profile
grows in one element of V7's marches. No verdict reads it.

Along the reactor dxi/dz = V r(xi, T), with T from the energy balance at z. A small departure grows
with the eigenvalues of V dr/dx at fixed z; here the growth of an element is its length times the
largest real part of an eigenvalue at its three stages. The scheme multiplies a departure by
(1 + 2w/5 + w^2/20)/(1 - 3w/5 + 3w^2/20 - w^3/60), which changes its sign at w = 3.64.

For each case: V7's verdict on the check's own march with N elements, and for the marches with N, 2N
and 4N elements the largest growth of an element that does not jump, and where that element begins;
from the 4N march also the sum of the positive growth over the reactor, by the scheme's weights.

`python -m benchmarks.x13.growth_per_element [group ...]` writes `growth_per_element.json`."""

from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
from collections.abc import Callable, Iterator
from dataclasses import replace
from pathlib import Path
from typing import Any, Final
from unittest import mock

import numpy as np

from benchmarks.x13 import jump_rule_check, resolved_march
from benchmarks.x13 import two_outlets as scan
from openflowsheet.verify import plug_flow_check as v7
from openflowsheet.verify import v2_certificate
from openflowsheet.verify.plug_flow_check import MarchError

NODES, MATRIX = v7._collocation()
POLE: Final = 3.64
EXAMPLE: Final = Path(__file__).resolve().parents[2] / "examples/plug-flow-reactor.changeset.json"

type Case = tuple[dict[str, Any], tuple[Any, ...], int]


class Grown(v7._March):
    """The check's march that notes the growth of each of its elements."""

    def element(self, start: Any, z: Any, step: float) -> Any:
        y = super().element(start, z, step)
        rates = [self.growth(row) * self.one.volume for row in y]
        jumps = self._jumps(y, start) > v7._SMOOTH
        self.noted.append((float(z[0]), step / self.one.volume, rates, jumps))
        return y

    def growth(self, row: Any) -> float:
        """The largest real part of an eigenvalue of dr/dxi along the energy balance."""
        rates, h = self.stage(row)
        moved = [self._shifted(row, m, rates, h) for m in range(len(row))]
        of_rates = np.array([change / size for size, change, _ in moved]).T
        of_flow = np.array([change / size for size, _, change in moved])
        slope = of_rates[:, :-1]
        if self.one.temperature is None:
            slope = slope - np.outer(of_rates[:, -1], of_flow[:-1] / of_flow[-1])
        return float(np.linalg.eigvals(slope).real.max())

    def grid(self, elements: int) -> tuple[dict[str, Any], float]:
        """The largest growth of an element that does not jump, and the sum."""
        self.noted: list[tuple[float, float, list[float], bool]] = []
        self.outlet(elements)
        kept = [(h * max(rates), z, h) for z, h, rates, jumps in self.noted if not jumps]
        total = sum(
            h * float(MATRIX[-1] @ np.maximum(rates, 0.0))
            for _, h, rates, jumps in self.noted
            if not jumps
        )
        if not kept:
            return {"largest": None, "jumps": elements}, total
        largest, z, h = max(kept)
        begins = round((z - NODES[0] * h) * elements) / elements
        found = {"largest": float(f"{largest:.4g}"), "at": begins, "jumps": elements - len(kept)}
        return found, total


def measured(given: tuple[Any, ...], elements: int) -> dict[str, Any]:
    one, method, records = given
    try:
        (own,) = v7.outlets(one, method, records, "FLUID", "x", (elements,))
        at = replace(one, elements=elements, outlet=tuple(map(float, own)))
        row = v7.discretisation_check(at, method, records, "FLUID", "x")
        march = Grown(one, method, records, "FLUID", "x")
        grids = {str(m * elements): march.grid(m * elements) for m in (1, 2, 4)}
    except MarchError as error:
        return {"elements": elements, "V7": f"no march: {error}"}
    largest = [found["largest"] for found, _ in grids.values() if found["largest"] is not None]
    return {
        "elements": elements,
        "V7": row.result,
        "largest": max(largest, default=None),
        "sum": float(f"{grids[str(4 * elements)][1]:.4g}"),
        "grids": {name: found for name, (found, _) in grids.items()},
    }


# -- the cases -----------------------------------------------------------------------------------


def controls() -> Iterator[Case]:
    """PF1 to PF7, PF6 as two reactions of half its rate, and the served example."""
    for keys, given, n in resolved_march.controls():
        if keys["case"].startswith("PF"):
            yield keys, given, n
        if keys["case"] == "PF6":
            one = given[0]
            half = replace(one.rates[0], k_ref=0.5 * one.rates[0].k_ref)
            twice = replace(one, rates=(half, half), outlet=(0.0, 0.0))
            yield {"case": "PF6, two halves"}, (twice, *given[1:]), n
    yield example()


def example() -> Case:
    """The reactor of the served example, as the certificate gives it to V7."""
    from openflowsheet.application.cli import main

    given: list[Any] = []

    def seen(one: Any, method: Any, records: Any, *rest: Any) -> Any:
        given.append((one, method, records))
        return v7.discretisation_check(one, method, records, *rest)

    solve = {
        "revision_id": json.loads(EXAMPLE.read_text("utf-8"))["new_revision_id"],
        "policy_id": "default",
    }
    with tempfile.TemporaryDirectory() as folder:
        plant = f"{folder}/plant"
        for args in (
            ["project", "init", plant],
            ["api", "--project", plant, "commit_change", "--json-file", str(EXAMPLE)],
            ["api", "--project", plant, "solve", "--json", json.dumps(solve)],
        ):
            with (
                mock.patch.object(sys, "argv", ["openflowsheet", *args]),
                mock.patch.object(v2_certificate, "discretisation_check", seen),
                contextlib.redirect_stdout(io.StringIO()),
                contextlib.suppress(SystemExit),
            ):
                main()
    return {"case": "served example"}, given[0], given[0][0].elements


def balance() -> Iterator[Case]:
    """The three wrong outlets of docs/reviews/LINE08-X13-check3.md, claim 5."""
    for n, k_ref, duty in jump_rule_check.CASES:
        yield {"k_ref": k_ref, "duty_W": duty}, jump_rule_check.cooled(k_ref, duty), n


def consecutive() -> Iterator[Case]:
    """The scan of ruling 16, N = 8, and the shift at 1.3 of its ignition."""
    for keys, given in resolved_march.SCANS["consecutive"]():
        yield keys, given, 8
    for keys, given, n in resolved_march.controls():
        if keys["case"].startswith("two"):
            yield {"part": 1.3, "k_ref_2": keys["k_ref_2"]}, given, n


def cooled() -> Iterator[Case]:
    """20 cooled reactors away from the balance. Methanation as in `balance`, N = 8, k_ref such that
    a departure at the inlet grows by a factor e over the reactor, with a part of the duty that
    takes away the heat of the rate at the inlet; and the shift of ruling 16 with -300 W, N = 16."""
    for e_a in (80e3, 120e3, 300e3):
        one, method, records = jump_rule_check.cooled(1.0, 0.0)
        rate = replace(one.rates[0], e_a=e_a)
        march = Grown(replace(one, rates=(rate,)), method, records, "FLUID", "x")
        state = march.beginning()
        k_ref = 1.0 / (one.volume * march.growth(state))
        rates, h = march.stage(state)
        size, _, change = march._shifted(state, 0, rates, h)
        balanced = one.volume * k_ref * float(rates[0]) * change / size
        for part in (0.25, 0.5, 0.75, 1.5, 2.0):
            at = replace(one, rates=(replace(rate, k_ref=k_ref),), duty=part * balanced)
            keys = {"E_a_kJ_mol": e_a / 1e3, "k_ref": k_ref, "part_of_the_balance": part}
            yield keys | {"duty_W": round(at.duty, 2)}, (at, method, records), 8
    for keys, given in resolved_march.cooled():
        yield keys, given, 16


GROUPS: Final[dict[str, Callable[[], Iterator[Case]]]] = {
    "controls": controls,
    "balance": balance,
    "consecutive": consecutive,
    "cooled": cooled,
}


def summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """The range of the largest growth and of the sum: over the outlets that V7 passes, and over
    all that have marches."""
    passed = [r for r in rows if r["V7"] == "pass"]
    ranges: dict[str, Any] = {"cases": len(rows), "V7_passes": len(passed)}
    for of, chosen in (("passed", passed), ("all", rows)):
        for name in ("largest", "sum"):
            values = [r[name] for r in chosen if r.get(name) is not None]
            ranges[f"{name}_{of}"] = [min(values), max(values)] if values else None
    return ranges


def main() -> None:
    out = Path(__file__).with_suffix(".json")
    found = json.loads(out.read_text("utf-8")) if out.exists() else {}
    for name in sys.argv[1:] or GROUPS:
        rows = []
        for keys, given, n in GROUPS[name]():
            rows.append(keys | measured(given, n))
            print(name, json.dumps(rows[-1]), flush=True)
        found[name] = summary(rows) | {"rows": rows}
        print(name, summary(rows), flush=True)
    ordered = {name: found[name] for name in GROUPS if name in found}
    out.write_text(scan._text(ordered) + "\n", "utf-8")


if __name__ == "__main__":
    main()
