"""W3-WO6b step 1: the new units' start rules (W3-cycle-start W4-F3; DECISION W3-WO6b-2).

On the registered VCM case (`benchmarks/w3/revision.json`) the start (`v2_compiled_run._start`
only, no solve) gives every `std.conversion_reactor`, `std.component_separator` and
`std.heater` material row at x0 within 4 ulp of its largest term, R-100's outlet C2H4 and Cl2
exactly `+0.0` (complete conversion; a unit whose outlet is the declared tear is exempt from the
row gate, its outlet being the seed), and the T-mode heaters and reactors their outlets'
specified T (ĥ from the XP point, not the inlet's). The WO4 identity harness
(`scripts/w3/start_digests.py`) leaves every admitted case without one of the three units bitwise
equal to `evidence/W3/wo4/start-digests-head.json`.
"""

from __future__ import annotations

import json
import math
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Any, Final

import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "w3"))

import coverage_matrix as cm  # type: ignore[import-not-found]  # noqa: E402
import start_digests  # type: ignore[import-not-found]  # noqa: E402
from s07_coolprop_support import require_coolprop  # noqa: E402

from benchmarks.t06 import ensemble  # noqa: E402
from openflowsheet.application import v2_compiled_run as route  # noqa: E402
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1  # noqa: E402

CASE: Final = ROOT / "benchmarks" / "w3" / "revision.json"
HEAD: Final = ROOT / "evidence" / "W3" / "wo4" / "start-digests-head.json"
#: The units whose start W4-F3 sets; a harness case of any other unit keeps its bytes.
NEW: Final = ("std.conversion_reactor", "std.component_separator", "std.heater")
ULPS: Final = 4


class _StopError(Exception):
    """Raised after `_start`: the gates read x0 without a solve."""


@pytest.fixture(scope="module")
def started() -> tuple[Any, dict[str, float]]:
    """The VCM case's problem and its x0 by variable id."""
    original, seen = route._start, []  # noqa: SLF001

    def stopped(problem: Any) -> Any:
        seen.append((problem, original(problem)))
        raise _StopError

    route._start = stopped  # noqa: SLF001
    try:
        route.run_v2_compiled(json.loads(CASE.read_text("utf-8")), cm._store(), F6_COMPILED_V1)  # noqa: SLF001
    except _StopError:
        pass
    finally:
        route._start = original  # noqa: SLF001
    ((problem, x0),) = seen
    return problem, dict(zip(problem.variable_ids, (float(v) for v in x0), strict=True))


class _Reads(dict[str, float]):
    """x with the ids a row reads recorded."""

    def __init__(self, values: Mapping[str, float]) -> None:
        super().__init__(values)
        self.read: list[str] = []

    def __getitem__(self, key: str) -> float:
        self.read.append(key)
        return super().__getitem__(key)


def _material_rows(problem: Any) -> list[tuple[str, Any, dict[str, float]]]:
    """(instance:row, build, parameters) of every molar-flow row of the three units, but those of
    a unit with a declared tear outlet: the tear keeps its seed (W4-D1; stream 16 at 1.5 x the
    reference against the 1.2 x that propagation gives), so its source's rows cannot hold at x0."""
    found = []
    tears = frozenset(problem.topology.seeds)
    for unit, decl, terms in zip(
        problem.topology.units, problem.compiled.declarations, problem.topology.terms, strict=True
    ):
        if unit.model.model_id not in NEW or tears & set(terms.outlets):
            continue
        contribution = unit.model.contribute(decl, unit.wiring, None, "steady")
        parameters = dict(contribution.parameters)
        for row in contribution.rows:
            if row.quantity_kind == "molar_flow":
                found.append(
                    (f"{decl.instance}:{row.equation.equation_id}", row.equation.build, parameters)
                )
    return found


def test_every_material_row_holds_at_x0_within_4_ulp(
    started: tuple[Any, dict[str, float]],
) -> None:
    """Each row is linear in single variables, so a term is the row at x with only that variable
    kept (the others 0); the residual at x0 is at most 4 ulp of the largest such term."""
    problem, x0 = started
    rows = _material_rows(problem)
    # T-100, T-101 (2C), R-100, F-100 (C + 1), E-101, V-100, E-103 (C); E-108 sources the tear
    assert len(rows) == 2 * 10 + 2 * 6 + 3 * 5
    worst = []
    for name, build, parameters in rows:
        reads = _Reads(x0)
        residual = float(build(reads, {}, parameters, None))
        terms = []
        for vid in set(reads.read):
            alone = dict.fromkeys(x0, 0.0)
            alone[vid] = x0[vid]
            terms.append(abs(float(build(alone, {}, parameters, None))))
        largest = max(terms)
        worst.append((abs(residual) / math.ulp(largest) if largest else abs(residual), name))
        assert abs(residual) <= ULPS * math.ulp(largest), (name, residual, largest)
    assert max(worst)[0] <= ULPS


def test_r100_outlet_has_exactly_positive_zero_c2h4_and_cl2(
    started: tuple[Any, dict[str, float]],
) -> None:
    problem, x0 = started
    (terms,) = (t for t in problem.topology.terms if t.instance == "R-100")
    (outlet,) = terms.outlets
    for component in ("C2H4", "Cl2"):
        value = x0[f"{outlet}@mixed~n[{component}]"]
        assert value == 0.0 and math.copysign(1.0, value) == 1.0, (component, value)


def test_t_mode_outlets_start_at_their_specified_t(
    started: tuple[Any, dict[str, float]],
) -> None:
    """W4-F3's thermal rule: a T-specified outlet of a reactor or heater is seeded at its X*
    (DECISION W3-WO6b-2), so its ĥ differs from its inlet's (the P1 failure seeded ĥ_O = ĥ_I)."""
    problem, x0 = started
    seeded = 0
    for terms in problem.topology.terms:
        if terms.model_id not in ("std.conversion_reactor", "std.heater"):
            continue
        (outlet,) = terms.outlets
        if route._outlet_target(problem, outlet) is None:  # noqa: SLF001
            continue
        inlet = terms.inlets[0]
        h = route._h_id(problem.topology.layouts[outlet])  # noqa: SLF001
        h_in = route._h_id(problem.topology.layouts[inlet])  # noqa: SLF001
        assert x0[h] != x0[h_in], terms.instance
        seeded += 1
    assert seeded >= 4


def test_cases_without_the_new_units_keep_their_start_digests() -> None:
    """The WO4 identity harness (gate C1's): x0, x, status and refusals bitwise as recorded.

    The head file was recorded on `ref-x86-64`; x0 and x are BLAS-kernel bits (W3-CI1 D: OpenBLAS
    core Sandybridge, Nehalem or Prescott instead of Haswell moves 3, 2, 5 of the 45 cases' x,
    most with x0, every status equal), so as F0 does they are judged only on the reference
    platform; status and refusals on every host."""
    require_coolprop()  # the admitted cases include composed.coolprop-heos-v1 (S07 §17.4)
    head = json.loads(HEAD.read_text("utf-8"))
    bitwise = ensemble.machine_class() == ensemble.REFERENCE_CLASS
    registry = cm._builtin_registry()  # noqa: SLF001
    bases = cm.load_bases()
    units = {(u.id, u.version): u for u in registry.descriptors(("unit_model",))}
    methods = {(m.id, m.version): m for m in registry.descriptors(("property_method",))}
    checked = 0
    for row in cm.verdict_rows(registry):
        if not row["admitted"] or row["unit"] in NEW:
            continue
        case = (
            f"{row['unit']}@{row['unit_version']}|{row['method']}@{row['method_version']}"
            f"|{row['definition']}"
        )
        unit = units[(row["unit"], row["unit_version"])]
        method = methods[(row["method"], row["method_version"])]
        found, recorded = start_digests.case_digest(unit, method, bases), head[case]
        if not bitwise:
            found, recorded = found[2:], recorded[2:]
        assert found == recorded, case
        checked += 1
    assert checked == len([c for c in head if c.split("@", 1)[0] not in NEW])
