"""E-F6-9 (ADR 0065 D7): the zero-flow coverage generator, run on given cases (F6-W4b1).

For each case (one unit instance in a flowsheet the case builds), every dormancy pattern of the
unit's material ports (all 2^k, k <= 6) x every specification set of the case: the case gives the
probe state at that pattern (dormant ports' amounts `+0.0`); a pattern whose unit mole rows do
not hold there is unreachable and counted `infeasible`, not judged. Each reachable pair is judged:

1. the forms are selected exactly: a port-triggered form is `present` iff its port is dormant;
2. the unit's block (rows: the unit's rows at the opening, the selected forms' label rows in place
   of the rows they swap, and the set's specification rows on block columns; columns: the unit's
   outlet variables and owned variables) is square, structurally regular (a maximum matching,
   `graph.matching`) and numerically regular at the probe state (full rank);
3. after a Newton solve of the block from the probe state, each label target is bitwise its label
   (the first inlet's field, or `+0.0`) after signed-zero normalisation.

4. (F6-W4b3d) when the case gives its `MaterialModel` (a unit with state points, its points opened
   at the probe state by the case), no point is evaluated with a label input: the label targets
   of the selected forms are marked (`mark_label_inputs`) and `LABEL_INPUTS.count` stays 0.

`check_sheet` compares each unit manifest's forms, reactivation kinds and `t_seed` with sheet
§4.10's rows (`SHEET_4_10`, the sheet's words; `sheet_row` renders a manifest in them).

A failure of 2 names `zero_flow_form_missing(<unit>, <row>)`: the unit rows that structurally read
a block column whose numerical entries are all `+0.0` (the column that lost rank), else those
reading the column of the smallest singular vector's largest component. The Jacobian is the
backend's on the declared rows with the label rows written here from `LabelRow` (independent of
`V2Problem`'s swap). Where no block row reads the column that lost rank (its row left for a
label), the rows reading a block column with a numerical `+0.0` are named instead: a sheet C3
X-form row `<S>#xform` left in place at dormancy is named so (F6-W5b2b). A routed unit's
rows (std.flash) take their residuals from the case (`Built.routed`, the route's per opening;
F6-W5b4a2): a routed port flowing where the opened point routes no phase to it is infeasible.
CI wiring (a
`--check` beside `coverage_matrix.py`) is W5b's, with sheet §4.10's table; here
`tests/f6/test_zero_flow_coverage.py` runs it on the probe units.
"""

from __future__ import annotations

import itertools
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Final

import numpy as np

from openflowsheet.compile.casadi_backend import compile_problem
from openflowsheet.compiled import EvaluationContext
from openflowsheet.graph.matching import maximum_matching
from openflowsheet.material.model import LABEL_INPUTS
from openflowsheet.units_v2 import forms as zero_flow
from openflowsheet.units_v2.compile import CompiledUnitsV2

#: D7: all patterns up to k ports; a larger k is sampled (not built here: no case has one).
MAX_PORTS = 6

#: Sheet §4.10 (`docs/derivations/F6-std-seed.md`) for the units E-F6-9 runs on, in the sheet's
#: words with the manifests' row ids: forms (`<trigger port> -> <swap> (label <label>)`), the
#: reactivation kind per outlet port, and `t_seed`.
SHEET_4_10: Final[Mapping[str, tuple[tuple[str, ...], Mapping[str, str], str]]] = {
    "std.feed": (("outlet -> feed_h (label zero)",), {"outlet": "feed_spec"}, "T_spec"),
    "std.sink": ((), {}, "-"),
    "std.turbine": (
        ("inlet -> mch_energy (label first_inlet)",),
        {"outlet": "unit_code"},
        "inlet T",
    ),
    "std.valve": ((), {"outlet": "copy_inlet"}, "-"),
    "std.splitter": ((), {"outlet": "copy_inlet"}, "-"),
    "std.mixer": (("inlet -> mix_energy (label first_inlet)",), {"outlet": "unit_code"}, "-"),
    "std.heater": (
        ("inlet -> htr_energy (label first_inlet)",),
        {"outlet": "unit_code"},
        "T_spec",
    ),
    "std.pump": (
        ("inlet -> mch_energy (label first_inlet)",),
        {"outlet": "unit_code"},
        "inlet T",
    ),
    "std.compressor": (
        ("inlet -> mch_energy (label first_inlet)",),
        {"outlet": "unit_code"},
        "inlet T",
    ),
    # the flash with one inlet (DECISION F6-W5b4a-1): the sheet's `inlet` (many) is one
    # connection, so its "inlet -> FLS-energy (ĥ_D)" is the one inlet's form
    "std.flash": (
        (
            "inlet -> fls_energy (label first_inlet)",
            "vapor -> fls_h_vapor (label first_inlet)",
            "liquid -> fls_h_liquid (label first_inlet)",
        ),
        {"vapor": "phase_outlet", "liquid": "phase_outlet"},
        "T_spec",
    ),
}
#: `t_seed` in the sheet's words.
_T_SEED: Final = {"first_flowing_inlet": "inlet T"}


@dataclass(frozen=True)
class Built:
    """What a case builds for one (pattern, specification set): the compile at the probe state,
    the state (by variable id), the unit's instance, its block columns and its port triggers."""

    compiled: CompiledUnitsV2
    state: Mapping[str, float]
    instance: str
    columns: tuple[str, ...]
    #: form id -> its trigger port's pattern name, or the names of the port's connections (a
    #: port of several connections is dormant when every one is: D7)
    triggers: Mapping[str, str | tuple[str, ...]]
    #: The case's material model, its points opened at the probe state (check 4); `None` for a
    #: unit without state points.
    model: Any = None
    #: The routed rows' residuals at the state (ADR 0065 D9), by compiled row id: the route
    #: writes them per opening (`V2Problem`), their declared forms are not their residuals
    #: (DECISIONs F6-W4b2b-3, F6-W5b4a-2); the case computes them from its opened point. Their
    #: Jacobian rows stay the declared ones, and they are held through the block solve.
    routed: Mapping[str, float] = field(default_factory=dict)


@dataclass(frozen=True)
class Case:
    """A unit under the generator: its material ports, its specification sets, and `build`
    (pattern: the dormant ports; set: one of `sets`) -> `Built`."""

    name: str
    ports: tuple[str, ...]
    sets: tuple[str, ...]
    build: Callable[[frozenset[str], str], Built]


@dataclass
class Report:
    judged: int = 0
    infeasible: int = 0
    failures: list[str] = field(default_factory=list)


def sheet_row(manifest: Mapping[str, Any]) -> tuple[tuple[str, ...], dict[str, str], str]:
    """A unit manifest's forms, reactivation kinds and `t_seed` in sheet §4.10's words (`t_seed`
    `-` for a unit with no material outlet, or whose every outlet is re-seeded `copy_inlet`: the
    schema requires the member, no seed reads it; a copy reads no T, DECISION F6-W5b1b-2; and for
    `first_flowing_inlet` on a unit without state points whose every outlet has a declared seed:
    that seed reads no point, so it is never refused and the fallback never taken, DECISION
    F6-W5b2-5; `{specification}` `T_spec`)."""
    forms = tuple(
        f"{form['trigger']['port']} -> {', '.join(form['swap'])} "
        f"(label {', '.join(label['label'] for label in form['labels'])})"
        for form in manifest.get("zero_flow_forms") or ()
        if "port" in form["trigger"]
    )
    kinds = {port: entry["kind"] for port, entry in (manifest.get("reactivation") or {}).items()}
    rule = manifest.get("t_seed")
    outlets = [
        port
        for port in manifest.get("ports") or ()
        if port.get("kind") == "material" and port.get("direction") == "outlet"
    ]
    if not outlets:  # nothing to re-seed: the required member is moot (DECISION F6-W4b3d-4)
        t_seed = "-"
    elif all(kinds.get(port["name"]) == "copy_inlet" for port in outlets):
        t_seed = "-"  # every outlet a bitwise copy: no seed reads a T (DECISION F6-W5b1b-2)
    elif isinstance(rule, Mapping) and "parameter" in rule:
        t_seed = rule["parameter"].replace("t_", "T_", 1)
    elif isinstance(rule, Mapping) and rule.get("specification") is True:
        t_seed = "T_spec"
    elif not manifest.get("state_points") and all(port["name"] in kinds for port in outlets):
        t_seed = "-"  # a declared seed that reads no point: no fallback (DECISION F6-W5b2-5)
    else:
        t_seed = _T_SEED.get(rule, "-") if isinstance(rule, str) else "-"
    return forms, kinds, t_seed


def check_sheet(manifests: Mapping[str, Mapping[str, Any]]) -> list[str]:
    """Each manifest (by model id) against its `SHEET_4_10` row; one failure per differing
    member, naming the unit and the member."""
    failures = []
    for model_id, manifest in manifests.items():
        found = sheet_row(manifest)
        for member, got, want in zip(
            ("forms", "reactivation", "t_seed"), found, SHEET_4_10[model_id], strict=True
        ):
            if got != want:
                failures.append(f"{model_id}: {member} {got!r}, sheet §4.10 {want!r}")
    return failures


def _mark(built: Built) -> None:
    """Check 4: the selected forms' label targets are label inputs of the points reading them."""
    targets = {
        label.target
        for key, value in built.compiled.forms.items()
        if value == zero_flow.PRESENT
        for label in built.compiled.labels.get(key, ())
    }
    built.model.mark_label_inputs(
        {
            pid: frozenset(
                k for k, v in enumerate((*bound.amounts, *bound.spec_inputs)) if v in targets
            )
            for pid, bound in built.compiled.points.items()
        }
    )


def _jacobian(built: Built) -> tuple[dict[str, dict[str, float]], dict[str, float]]:
    """The opened rows' Jacobian entries (structural, with values) and residuals at the state."""
    compiled = built.compiled
    backend = compile_problem(compiled.spec)
    meta = backend.metadata
    context = EvaluationContext(meta.model_version, meta.constants_sha256)
    x = np.array([built.state.get(v, 0.0) for v in compiled.spec.variable_ids], dtype=np.float64)
    found = backend.jacobian(x, context)
    values = backend.residual(x, context)
    if found.status != "ok" or values.status != "ok" or values.values is None:
        raise ValueError(f"{built.instance}: the backend refused the probe state")
    rows: dict[str, dict[str, float]] = {r: {} for r in found.row_ids}
    for col, name in enumerate(found.col_ids):
        for at in range(found.indptr[col], found.indptr[col + 1]):
            rows[found.row_ids[found.indices[at]]][name] = float(found.data[at])
    residual = dict(zip(compiled.spec.equation_ids, (float(v) for v in values.values), strict=True))
    residual.update(built.routed)
    for key, value in compiled.forms.items():
        if value != zero_flow.PRESENT:
            continue
        for label in compiled.labels.get(key, ()):
            del rows[label.swapped], residual[label.swapped]
            rows[label.row] = {label.target: 1.0}
            if label.source is not None:
                rows[label.row][label.source] = -1.0
            residual[label.row] = label.value(built.state)
    return rows, residual


def _block_rows(built: Built, rows: Mapping[str, Mapping[str, float]]) -> list[str]:
    """The unit's rows and the specification rows (`<S>#spec`, sheet C3's `<S>#xform`) reading a
    block column."""
    columns = set(built.columns)
    return [
        r
        for r in built.compiled.row_ids
        if r.startswith(f"{built.instance}.")
        or (r.endswith(("#spec", "#xform")) and set(rows[r]) & columns)
    ]


def _missing(built: Built, block: np.ndarray, rows: Sequence[str], entries: Mapping) -> list[str]:
    dead = [c for j, c in enumerate(built.columns) if not np.any(block[:, j] != 0.0)]
    if not dead:
        _, _, vh = np.linalg.svd(block)
        dead = [built.columns[int(np.argmax(np.abs(vh[-1])))]]
    prefix = f"{built.instance}."
    named = [r for r in rows if r.startswith(prefix) and any(c in entries[r] for c in dead)]
    if not named:
        # no row reads the dead column (the row that did left for a label): name the rows that
        # read a block column with a numerical +0.0, the coefficient dormancy zeroed (F6-W5b2b)
        named = [r for r in rows if any(entries[r].get(c) == 0.0 for c in built.columns)]
    return [f"zero_flow_form_missing({built.instance}, {r.removeprefix(prefix)})" for r in named]


def judge(case: Case, pattern: frozenset[str], spec_set: str, report: Report) -> None:
    built = case.build(pattern, spec_set)
    if built.model is not None:
        _mark(built)
        LABEL_INPUTS.count = 0
    where = f"{case.name} {sorted(pattern)} {spec_set}"
    entries, residual = _jacobian(built)
    unit_rows = [r for r in built.compiled.spec.equation_ids if r.startswith(f"{built.instance}.")]
    kinds = built.compiled.rows
    if any(
        residual.get(r, 0.0) != 0.0 for r in unit_rows if kinds[r].quantity_kind == "molar_flow"
    ):
        report.infeasible += 1
        return
    report.judged += 1
    for form, port in built.triggers.items():
        names = (port,) if isinstance(port, str) else port
        expected = zero_flow.PRESENT if pattern.issuperset(names) else zero_flow.ABSENT
        if built.compiled.forms[(built.instance, form)] != expected:
            report.failures.append(f"{where}: form {form} not selected exactly")
    rows = _block_rows(built, entries)
    columns = list(built.columns)
    incidence = {r: frozenset(c for c in entries[r] if c in built.columns) for r in rows}
    block = np.array([[entries[r].get(c, 0.0) for c in columns] for r in rows])
    square = len(rows) == len(columns)
    structural = square and len(maximum_matching(rows, columns, incidence)) == len(rows)
    numerical = square and (not rows or int(np.linalg.matrix_rank(block)) == len(rows))
    if not (structural and numerical):
        named = _missing(built, block, rows, entries) if square else []
        report.failures.append(f"{where}: " + (", ".join(named) or "block not square"))
        return
    x = dict(built.state)
    for _ in range(20):
        values = np.array([residual[r] for r in rows])
        if not np.any(values != 0.0):
            break
        step = np.linalg.solve(block, values)
        for c, d in zip(columns, step, strict=True):
            x[c] = x.get(c, 0.0) - float(d)
        entries, residual = _jacobian(
            Built(built.compiled, x, *_rest(built), built.model, built.routed)
        )
        block = np.array([[entries[r].get(c, 0.0) for c in columns] for r in rows])
    for key, value in built.compiled.forms.items():
        if value != zero_flow.PRESENT:
            continue
        for label in built.compiled.labels.get(key, ()):
            want = 0.0 if label.source is None else x.get(label.source, 0.0)
            if (x.get(label.target, 0.0) + 0.0).hex() != (want + 0.0).hex():
                report.failures.append(f"{where}: {label.row} not bitwise its label")
    if built.model is not None and LABEL_INPUTS.count:
        report.failures.append(f"{where}: {LABEL_INPUTS.count} evaluations with a label input")


def _rest(built: Built) -> tuple[str, tuple[str, ...], Mapping[str, str | tuple[str, ...]]]:
    return built.instance, built.columns, built.triggers


def run(cases: Sequence[Case]) -> Report:
    """Every pattern x specification set of every case (module docstring)."""
    report = Report()
    for case in cases:
        if len(case.ports) > MAX_PORTS:
            raise ValueError(f"{case.name}: {len(case.ports)} ports; sampling is not built")
        for size in range(len(case.ports) + 1):
            for dormant in itertools.combinations(case.ports, size):
                for spec_set in case.sets:
                    judge(case, frozenset(dormant), spec_set, report)
    return report
