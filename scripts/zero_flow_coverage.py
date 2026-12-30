"""E-F6-9 (ADR 0065 D7): the zero-flow coverage generator, run on given cases (F6-W4b1).

For each case (one unit instance in a flowsheet the case builds), every dormancy pattern of the
unit's material ports (all 2^k, k <= 6) x every specification set of the case: the case gives the
probe state at that pattern (dormant ports' amounts `+0.0`). Every pair is judged, whether or not
the unit's mole rows hold there (ADR 0065 D7 edit 7-2, LINE07-X08 ruling 1: an opening may
present such a pattern, a warm start writing a feed's amounts while the outlets keep the root's);
a pair whose mole rows fail is counted `unbalanced` and skips check 3 only. The probe units of
`tests/f6/probe_units.py` (model ids `test.probe_*`) keep the earlier rule set, by name: their
swap rows carry no ṁ, and a pattern whose mole rows fail is counted `infeasible`, not judged.

1. the forms are selected exactly: a port-triggered form is `present` iff its port is dormant (a
   form the case triggers that the unit does not contribute is a failure, F6-W5b6c);
1′. (ruling 1, amendment A3) the field of each connection whose producer declares a form on its
   port (a port of one connection) is labelled iff the connection is dormant at the state: a
   connection field that a form triggered on a one-connection port labels is the target of a
   `present` label exactly when every carried amount of the connection is `+0.0` (D7's test); a
   `copy_inlet` outlet and an `h_mass` feed declare no such form and keep their own row. Not for
   the probe units;
2. the unit's block (rows: the unit's rows at the opening, the selected forms' label rows in place
   of the rows they swap, and the set's specification rows on block columns; columns: the unit's
   outlet variables and owned variables) is square, structurally regular (a maximum matching,
   `graph.matching`) and numerically regular at the probe state (full rank);
3. where the unit's mole rows hold: after a Newton solve of the block from the probe state, each
   label target is bitwise its label (the first inlet's field, or `+0.0`) after signed-zero
   normalisation.

4. (F6-W4b3d) when the case gives its `MaterialModel` (a unit with state points, its points opened
   at the probe state by the case), no point is evaluated with a label input: the label targets
   of the selected forms are marked (`mark_label_inputs`) and `LABEL_INPUTS.count` stays 0.

A failure may stand only as a registered exception (ADR 0065 note 14-2,
`REGISTERED_EXCEPTIONS`): the pair it names must fail exactly its clause and nothing else, and is
then counted `excepted`; any other outcome of that pair is a failure.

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
`tests/f6/test_zero_flow_coverage.py` runs it on hand-built cases of the probe and `std.*` units.

    python scripts/zero_flow_coverage.py --check   # E-F6-9 [gen] (F6-W5b6c)

`--check` generates the cases (`generated_cases`): every registered v2 `std.*` unit of the
built-in registry, its instance `unit` built by its descriptor's factory from its manifest's
`coverage` (parameters; the feed state `coverage.feed` names in `benchmarks/f6/coverage-bases.yaml`
under `METHOD`, the probe material every hand-built case runs on; a feed's `t_spec`, `p_spec` from
that state), its inlets pinned at the state, its outlets at the inlets' flow (a splitter's at its
fractions, a routed unit's at its opened point's phases), and its one specification set: the
whole `coverage.specifications` list (D2: a list of Specification v2 rows, one set; DECISION
F6-W5b6c-2). A structural string parameter the `coverage` cannot carry (the pump's `work_model`,
F6-W5b3-F1) gives one case per value of its domain (DECISION F6-W5b6c-3). Then `run` over them
and `check_sheet` on the registered manifests; §4.10's `pid` row is checked by `check_sheet` only:
a unit without a material port has no feed and no material case (`NO_FEED`, DECISION F6-WO7b-5).
One summary line, every case's counts and failures in the log (`--log`).
"""

from __future__ import annotations

import argparse
import importlib
import itertools
import sys
import tempfile
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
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
#: reactivation kind per outlet port, and `t_seed`. The mixer, heater and machine forms trigger on
#: the outlet (sheet edit S-1, LINE07-X08 ruling 1); the flash's ĥ_D form stays on the inlet.
SHEET_4_10: Final[Mapping[str, tuple[tuple[str, ...], Mapping[str, str], str]]] = {
    "std.feed": (("outlet -> feed_h (label zero)",), {"outlet": "feed_spec"}, "T_spec"),
    "std.sink": ((), {}, "-"),
    "std.turbine": (
        ("outlet -> mch_energy (label first_inlet)",),
        {"outlet": "unit_code"},
        "inlet T",
    ),
    "std.valve": ((), {"outlet": "copy_inlet"}, "-"),
    "std.splitter": ((), {"outlet": "copy_inlet"}, "-"),
    "std.mixer": (("outlet -> mix_energy (label first_inlet)",), {"outlet": "unit_code"}, "-"),
    "std.heater": (
        ("outlet -> htr_energy (label first_inlet)",),
        {"outlet": "unit_code"},
        "T_spec",
    ),
    "std.pump": (
        ("outlet -> mch_energy (label first_inlet)",),
        {"outlet": "unit_code"},
        "inlet T",
    ),
    "std.compressor": (
        ("outlet -> mch_energy (label first_inlet)",),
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
    # no material port: "—" in every column ("dormant pv refused" is the route's, F6-WO7b)
    "std.pid": ((), {}, "-"),
}
#: The row of every reactor: W3 registration §2.1's of `std.conversion_reactor`, and X13-spec
#: section 2.1, which takes that unit's form, reactivation and T seed for the equilibrium reactors.
_REACTOR_ROW: Final = (
    ("outlet -> rx_energy (label first_inlet)",),
    {"outlet": "unit_code"},
    "T_spec",
)
#: Rows E-F6-9 adds beside §4.10's, which stays byte-unchanged: X08 registration §4's decanter
#: row (`docs/derivations/X08-decanter-registration.md` §4, `DEC-*` with the routed ports {vapor,
#: light, heavy}; one inlet connection, as the flash's, DECISION F6-W5b4a-1), and W3
#: registration §2.1's reactor row (`docs/derivations/W3-seider-vcm-registration.md`, as amended
#: by W3-S1), and its §2.2 separator row, in the same words. The dynamic units' rows have no case.
REGISTRATION_ROWS: Final[Mapping[str, tuple[tuple[str, ...], Mapping[str, str], str]]] = {
    "std.decanter": (
        (
            "inlet -> dec_energy (label first_inlet)",
            "vapor -> dec_h_vapor (label first_inlet)",
            "light -> dec_h_light (label first_inlet)",
            "heavy -> dec_h_heavy (label first_inlet)",
        ),
        {"vapor": "phase_outlet", "light": "phase_outlet", "heavy": "phase_outlet"},
        "T_spec",
    ),
    "std.conversion_reactor": _REACTOR_ROW,
    "std.gibbs_reactor": _REACTOR_ROW,
    "std.equilibrium_reactor": _REACTOR_ROW,
    # X13-spec section 3.2: also every rate, for a zero extent
    "std.cstr": (("outlet -> rate, rx_energy (label zero, first_inlet)",), *_REACTOR_ROW[1:]),
    # ADR 0082 Amendment 1-2: at a dormant inlet every collocation row, with `isothermal` also `iso`
    "std.pfr": (
        (
            "inlet -> colloc, iso (label zero, zero)",
            "outlet -> rx_energy (label first_inlet)",
        ),
        *_REACTOR_ROW[1:],
    ),
    "std.component_separator": (
        ("top -> sep_energy (label first_inlet)", "bottom -> sep_energy (label first_inlet)"),
        {"top": "unit_code", "bottom": "unit_code"},
        "T_spec",
    ),
    # F7-refresh 3.7 and 3.3: no form and no reactivation. The route writes the rows of an outlet
    # without a phase, and a run in time re-seeds nothing.
    "std.flash.dynamic": ((), {}, "inlet T"),
    "std.pid.dynamic": ((), {}, "-"),
}
#: Every row the check holds a registered manifest to: the sheet's and the registrations'.
ROWS: Final = {**SHEET_4_10, **REGISTRATION_ROWS}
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


@dataclass(frozen=True)
class Registered:
    """An exception of ADR 0065 note 14-2: the model ids, the form whose trigger port is dormant
    while another port flows, the specification sets, and the clause the pair fails."""

    units: tuple[str, ...]
    form: str
    sets: tuple[str, ...]
    clause: str

    def names(self, model_id: str, built: Built, case: Case, pattern: frozenset[str],
              spec_set: str) -> bool:  # fmt: skip
        if model_id not in self.units or spec_set not in self.sets:
            return False
        port = built.triggers[self.form]
        own = frozenset((port,) if isinstance(port, str) else port)
        return pattern >= own and not pattern >= frozenset(case.ports) - own


#: ADR 0065 note 14-2. The equilibrium units' points are at the inlets' amounts and at the
#: outlet's ĥ, which the outlet's form labels (X13-rulings 5).
REGISTERED_EXCEPTIONS: tuple[Registered, ...] = (
    Registered(
        ("std.gibbs_reactor", "std.equilibrium_reactor"),
        "reactor_dormant",
        ("Q", "T"),
        "evaluations with a label input",
    ),
)


@dataclass
class Report:
    judged: int = 0
    #: probe units only: patterns whose mole rows fail, not judged (module docstring)
    infeasible: int = 0
    #: judged patterns whose mole rows fail (check 3 skipped)
    unbalanced: int = 0
    failures: list[str] = field(default_factory=list)
    #: the failures a registered exception names (note 14-2)
    excepted: list[str] = field(default_factory=list)


#: The probe units (`tests/f6/probe_units.py`): exempt by name from ruling 1's rule set.
PROBE_PREFIX: Final = "test.probe_"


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
    """Each manifest (by model id) against its `ROWS` row (the sheet's §4.10, or a
    registration's); one failure per differing member, naming the unit and the member."""
    failures = []
    for model_id, manifest in manifests.items():
        found = sheet_row(manifest)
        where = "sheet §4.10" if model_id in SHEET_4_10 else "registration row"
        for member, got, want in zip(
            ("forms", "reactivation", "t_seed"), found, ROWS[model_id], strict=True
        ):
            if got != want:
                failures.append(f"{model_id}: {member} {got!r}, {where} {want!r}")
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
    (model_id,) = {d.model[0] for d in built.compiled.declarations if d.instance == built.instance}
    before = len(report.failures)
    _judge(case, pattern, spec_set, report, built, model_id)
    for entry in REGISTERED_EXCEPTIONS:
        if not entry.names(model_id, built, case, pattern, spec_set):
            continue
        found = report.failures[before:]
        if len(found) == 1 and entry.clause in found[0]:
            report.excepted.append(report.failures.pop())
        else:
            report.failures.append(
                f"{case.name} {sorted(pattern)} {spec_set}: registered exception "
                f"{entry.clause!r} not reproduced, found {found}"
            )


def _judge(
    case: Case,
    pattern: frozenset[str],
    spec_set: str,
    report: Report,
    built: Built,
    model_id: str,
) -> None:
    if built.model is not None:
        _mark(built)
        LABEL_INPUTS.count = 0
    where = f"{case.name} {sorted(pattern)} {spec_set}"
    entries, residual = _jacobian(built)
    unit_rows = [r for r in built.compiled.spec.equation_ids if r.startswith(f"{built.instance}.")]
    kinds = built.compiled.rows
    balanced = not any(
        residual.get(r, 0.0) != 0.0 for r in unit_rows if kinds[r].quantity_kind == "molar_flow"
    )
    probe = model_id.startswith(PROBE_PREFIX)
    if not balanced and probe:
        report.infeasible += 1
        return
    report.judged += 1
    report.unbalanced += not balanced
    for form, port in built.triggers.items():
        names = (port,) if isinstance(port, str) else port
        expected = zero_flow.PRESENT if pattern.issuperset(names) else zero_flow.ABSENT
        if (built.instance, form) not in built.compiled.forms:  # declared, not contributed
            report.failures.append(f"{where}: form {form} declared, not compiled")
        elif built.compiled.forms[(built.instance, form)] != expected:
            report.failures.append(f"{where}: form {form} not selected exactly")
    if not probe:
        report.failures.extend(f"{where}: {item}" for item in _labelled_iff_dormant(built))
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
    if balanced:
        _label_bitwise(built, rows, block, residual, where, report)
    if built.model is not None and LABEL_INPUTS.count:
        report.failures.append(f"{where}: {LABEL_INPUTS.count} evaluations with a label input")


def _labelled_iff_dormant(built: Built) -> list[str]:
    """Check 1′ (module docstring): one failure per connection, naming the forms labelling it."""
    present = {
        label.target
        for key, value in built.compiled.forms.items()
        if value == zero_flow.PRESENT
        for label in built.compiled.labels.get(key, ())
    }
    forms: dict[str, list[str]] = {}
    for form, port in built.triggers.items():
        if isinstance(port, str):  # a port of one connection
            for label in built.compiled.labels.get((built.instance, form), ()):
                forms.setdefault(label.target, []).append(form)
    variables = built.compiled.spec.variable_ids
    found = []
    for target, named in forms.items():
        connection = target.rsplit("~", 1)[0]
        amounts = [v for v in variables if v.startswith(f"{connection}@") and "~n[" in v]
        if not amounts:
            continue  # a unit-owned field (std.flash's ĥ_D), not a connection's
        dormant = zero_flow.port_dormant(built.state.get(v, 0.0) for v in amounts)
        if dormant != (target in present):
            found.append(
                f"{target} labelled {target in present}, connection {connection} dormant "
                f"{dormant} (form {', '.join(named)})"
            )
    return found


def _label_bitwise(
    built: Built,
    rows: Sequence[str],
    block: np.ndarray,
    residual: Mapping[str, float],
    where: str,
    report: Report,
) -> None:
    """Check 3: a Newton solve of the block from the probe state, then each label bitwise."""
    columns = list(built.columns)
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


# -- E-F6-9 [gen]: the cases generated from the manifests' `coverage` (F6-W5b6c) --

ROOT: Final = Path(__file__).resolve().parent.parent
BASES: Final = ROOT / "benchmarks" / "f6" / "coverage-bases.yaml"
#: The generated cases' method: the probe material (`tests/f6/probe_units.material`, water on
#: `composed.iapws95-v1`, `ELEMENTAL-ref-v1`), the one every hand-built E-F6-9 case runs on; the
#: units VERIFIED on it in the coverage matrix are the compressor, feed, flash, heater, mixer,
#: sink and turbine; the pump, splitter and valve are not (F6-W5b3-F1, F6-W4b1-F2), and run on
#: it as their hand-built cases do (DECISION F6-W5b6c-1).
METHOD: Final = "composed.iapws95-v1"
INSTANCE: Final = "unit"
#: A unit without a material port (std.pid; `coverage_matrix.no_material_case`): no material case
#: is generated, its sheet row is still checked (DECISION F6-WO7b-5).
NO_FEED: Final = "no material port, no feed"
#: A unit without a steady mode (std.flash.dynamic): a case is one steady solve, so none is
#: generated; its row is still checked.
RUNS_IN_TIME: Final = "no steady mode"
#: Units whose `coverage.min_components` exceeds the components of `METHOD`'s bases entry are not
#: meaningful on the probe material (ADR 0065 Amendment 8, MP-2): no case is generated for them
#: here; their E-F6-9 case is hand-built on their own registration's components (DECISION
#: W3-WO2b-4: `std.conversion_reactor` on W3.1a's R-100, `tests/w3/test_conversion_reactor.py`).
NOT_GENERATED: Final = "min_components above the probe material's components"
#: Units whose `coverage.specifications` target a derived quantity (an X-form row on a connection,
#: sheet C3) are not generated either: this generator pins variables only. Their E-F6-9 case is
#: hand-built on their registration's case (DECISION W3-WO3b-5: `std.component_separator` on
#: W3.1a's T-100, `tests/w3/test_component_separator.py`).
DERIVED_TARGETS: Final = "coverage specifications on derived targets"


def _probe() -> tuple[Any, Any]:
    """The probe helpers (`tests/f6`): the flowsheet builders and the water material."""
    sys.path.insert(0, str(ROOT / "tests" / "f6"))
    import probe_forms  # type: ignore[import-not-found]
    import probe_units  # type: ignore[import-not-found]

    return probe_forms, probe_units


def _factory(unit: Any) -> Callable[[Mapping[str, Any]], Any]:
    found = unit.document["implementation"]["factory"]
    return getattr(importlib.import_module(found["module"]), found["attribute"])[found["key"]]


def _parameter_sets(unit: Any, state: Mapping[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    """(label, parameters) per case: the `coverage` values; `t_spec`, `p_spec` from the feed
    state where `coverage` omits them; a string parameter with a `values` domain, one case per
    value (DECISION F6-W5b6c-3), whether or not `coverage` names one of them (a choice parameter's
    string, LINE07-X08 ruling 6)."""
    given = {
        k: q
        if isinstance(q, str)
        else q["value"] * float(state["P"])  # r x P_feed (X08-R11b)
        if "of" in q
        else q["value"]
        for k, q in unit.payload["coverage"]["parameters"].items()
    }
    names = {p["name"]: p for p in unit.payload.get("parameters") or ()}
    for name, value in (("t_spec", state["T"]), ("p_spec", state["P"])):
        if name in names and name not in given:
            given[name] = float(value)
    sets = [("", given)]
    for name, declared in names.items():
        values = (declared.get("domain") or {}).get("values")
        choice = name not in given or isinstance(given[name], str)
        if choice and values and all(isinstance(v, str) for v in values):
            sets = [
                (f"{label} {name}={v}".strip(), {**p, name: v}) for label, p in sets for v in values
            ]
    return sets


def _connections(ports: Sequence[Mapping[str, Any]], direction: str) -> list[tuple[str, str]]:
    """(port, connection name) per connection: a port of multiplicity `many` takes two (as the
    coverage matrix's cases, DECISION F6-W5b6a-3), named `<port>1`, `<port>2`."""
    found = []
    for port in ports:
        if port["kind"] == "material" and port["direction"] == direction:
            count = 2 if port["multiplicity"] == "many" else int(port["multiplicity"])
            names = (
                [port["name"]] if count == 1 else [f"{port['name']}{k + 1}" for k in range(count)]
            )
            found.extend((port["name"], name) for name in names)
    return found


def _generated(
    unit: Any, label: str, parameters: Mapping[str, Any], state: Mapping[str, Any]
) -> Case:
    """The case of `unit` at `parameters`, its inlets at the feed `state` (module docstring)."""
    from openflowsheet.material.model import OutputRequest, PhasePolicy, StateInputs
    from openflowsheet.units_v2.compile import PointOpening, compile_units
    from openflowsheet.units_v2.types import SpecificationRow

    forms_module, units_module = _probe()
    make = _factory(unit)
    payload = unit.payload
    inlets, outlets = (
        _connections(payload["ports"], "inlet"),
        _connections(payload["ports"], "outlet"),
    )
    by_port: dict[str, list[str]] = {}
    for port, name in (*inlets, *outlets):
        by_port.setdefault(port, []).append(name)
    triggers: dict[str, str | tuple[str, ...]] = {
        form["id"]: (
            names[0] if len(names := by_port[form["trigger"]["port"]]) == 1 else tuple(names)
        )
        for form in payload.get("zero_flow_forms") or ()
        if "port" in form["trigger"]
    }
    specifications = payload["coverage"]["specifications"]
    for spec in specifications:
        if set(spec["target"]) != {"variable"}:
            raise ValueError(f"{unit.id}: coverage target {spec['target']} is not built here")
    routing = payload.get("phase_routing") or ()
    t_feed, p_feed = float(state["T"]), float(state["P"])
    p_out = parameters.get("p_spec", p_feed - parameters.get("pressure_drop", 0.0))
    opening = PointOpening(("VAPOR", "LIQUID"), frozenset({"VAPOR", "LIQUID"}), "equilibrium")

    def build(dormant: frozenset[str], spec_set: str) -> Built:
        made = make(parameters)
        manifest = made._manifest() if hasattr(made, "_manifest") else payload
        layouts = {name: forms_module.connection(name) for _, name in (*inlets, *outlets)}
        var = {name: units_module.ids(layout) for name, layout in layouts.items()}
        model = units_module.material()
        sibling = model.detached()  # the feed's h from its (T, P): no point of the case
        probe = units_module.ids(forms_module.connection("PROBE"))
        sibling.state_point(
            "probe#tp", StateInputs(((probe["n"],),), ("T", probe["P"])),
            (("T", "temperature"), ("P", "pressure")), units_module.SUBSTREAM,
            PhasePolicy("method", "equilibrium"), OutputRequest(mixture=("enthalpy_flow",)),
        )  # fmt: skip
        sibling.open("probe#tp", (1.0, t_feed, p_feed))
        h_feed = float(sibling.evaluate("probe#tp", (1.0, t_feed, p_feed)).values[0])
        h_feed /= units_module.M_H2O
        x: dict[str, float] = {}
        specs = []
        for _, name in inlets:
            n = 0.0 if name in dormant else 1.0
            x.update({var[name]["n"]: n, var[name]["h"]: h_feed, var[name]["P"]: p_feed})
            specs += [
                forms_module.pin(var[name]["n"], "molar_flow", n),
                forms_module.pin(var[name]["h"], "specific_enthalpy", h_feed),
                forms_module.pin(var[name]["P"], "pressure", p_feed),
            ]
        total = sum(x[var[name]["n"]] for _, name in inlets) if inlets else 1.0
        fraction = parameters.get("split_fraction")
        for k, (_, name) in enumerate(outlets):
            share = 1.0 if fraction is None else (fraction, 1.0 - fraction)[k]
            # a flowing outlet carries its share, or 0.5 where that is 0 (the pattern is then
            # unreachable by the mole row, as it is physically)
            n = 0.0 if name in dormant else (share * total or 0.5)
            x.update({var[name]["n"]: n, var[name]["h"]: h_feed, var[name]["P"]: p_out})
            if not inlets:  # a source: its flow is a specification
                specs.append(forms_module.pin(var[name]["n"], "molar_flow", n))
        for spec in specifications:
            target, kind = spec["target"]["variable"], spec["kind"]
            x[target] = float(spec["value"])
            specs.append(
                SpecificationRow(spec["id"], target, kind, x[target], forms_module.DIMENSIONS[kind])
            )
        prefix = f"{INSTANCE}~"
        x[f"{prefix}x[feed_t]"] = parameters.get("t_spec", 0.0)
        flowing = total if inlets and any(x[var[n]["n"]] for _, n in inlets) else 0.0
        duty = x.get(f"{prefix}Q[duty]", 0.0)
        h_drum = h_feed + duty / (units_module.M_H2O * flowing) if flowing else h_feed
        x[f"{prefix}x[h]"] = h_drum
        ports = {port: [layouts[n] for n in names] for port, names in by_port.items()}
        made_unit = forms_module.unit(
            made, INSTANCE, ports, [n for _, n in inlets], [n for _, n in outlets]
        )
        points = [f"{INSTANCE}#{p['id']}" for p in manifest.get("state_points") or ()]
        compiled = compile_units(
            [made_unit], list(layouts.values()), model, dict.fromkeys(points, opening),
            configuration_sha256=forms_module.CONFIGURATION,
            data_lock_sha256=forms_module.DATA_LOCK, state=x, specifications=specs,
        )  # fmt: skip
        owned = tuple(v for v in compiled.spec.variable_ids if v.startswith(prefix))
        for pid in points:
            bound = compiled.points[pid]
            inputs = tuple(x.get(v, 0.0) for v in (*bound.amounts, *bound.spec_inputs))
            model.open(pid, inputs)
            if pid == f"{INSTANCE}#in" and f"{prefix}x[isen_s]" in owned:
                # the tie row `tie_isen_s`: x[isen_s] is the inlet point's first output
                x[f"{prefix}x[isen_s]"] = float(model.evaluate(pid, inputs).values[0])
        routed: dict[str, float] = {}
        for route in routing:
            # a routed outlet carries its phase's amount at the opened point (D9 at a VLE point:
            # VAPOR -> the vapour port, LIQUID -> the light-to-heavy port; 1.0 where the point has
            # no such phase, so its routed row does not hold), a dormant one +0.0
            pid = f"{INSTANCE}#{route['point']}"
            bound = compiled.points[pid]
            inputs = tuple(x.get(v, 0.0) for v in (*bound.amounts, *bound.spec_inputs))
            phases = {"VAPOR": 0.0, "LIQUID": 0.0}
            if flowing:
                found = model.evaluate(pid, inputs)
                signature = model.signature(pid)
                phases.update(
                    (p, a[0]) for p, a in zip(signature, found.phase_amounts, strict=True)
                )
            for port, phase in (
                (route["vapor"], "VAPOR"),
                *((p, "LIQUID") for p in route["light_to_heavy"]),
            ):
                (name,) = by_port[port]
                live = name not in dormant
                x[var[name]["n"]] = (phases[phase] or 1.0) if live else 0.0
                x[var[name]["h"]] = h_drum if live else h_feed
                routed[f"{INSTANCE}.route_{port}_0"] = x[var[name]["n"]] - phases[phase]
                routed[f"{INSTANCE}.fls_h_{port}"] = 0.0  # ĥ_port the start's phase_outlet
        columns = tuple(var[n][f] for _, n in outlets for f in ("n", "h", "P")) + owned
        return Built(compiled, x, INSTANCE, columns, triggers, model, routed)

    name = f"{unit.id}" + (f" ({label})" if label else "")
    return Case(name, tuple(n for _, n in (*inlets, *outlets)), ("coverage",), build)


def _too_few(coverage: Mapping[str, Any], entry: Mapping[str, Any]) -> bool:
    """`NOT_GENERATED`: the unit needs more components than the probe material's entry has."""
    return int(coverage.get("min_components", 1)) > len(entry["components"])


def _derived(coverage: Mapping[str, Any]) -> bool:
    """`DERIVED_TARGETS`: a coverage specification targets something other than a variable."""
    return any(set(spec["target"]) != {"variable"} for spec in coverage["specifications"])


def derived_targets(registry: Any) -> list[str]:
    """The registered v2 `std.*` units `generated_cases` leaves out (`DERIVED_TARGETS`)."""
    return sorted(
        unit.id
        for unit in registry.descriptors(("unit_model",))
        if unit.id.startswith("std.")
        and unit.payload.get("coverage") is not None
        and _derived(unit.payload["coverage"])
    )


def no_feed(registry: Any) -> list[str]:
    """The registered v2 `std.*` units `generated_cases` leaves out (`NO_FEED`)."""
    from coverage_matrix import no_material_case, no_steady_mode

    return sorted(
        unit.id
        for unit in registry.descriptors(("unit_model",))
        if unit.id.startswith("std.")
        and unit.payload.get("coverage") is not None
        and no_material_case(unit)
        and not no_steady_mode(unit)
    )


def runs_in_time(registry: Any) -> list[str]:
    """The registered v2 `std.*` units `generated_cases` leaves out (`RUNS_IN_TIME`)."""
    from coverage_matrix import no_steady_mode

    units = (u for u in registry.descriptors(("unit_model",)) if u.id.startswith("std."))
    return sorted(unit.id for unit in units if no_steady_mode(unit))


def not_generated(registry: Any, bases: Mapping[str, Any]) -> list[str]:
    """The registered v2 `std.*` units `generated_cases` leaves out (`NOT_GENERATED`)."""
    entry = bases.get(METHOD)
    return sorted(
        unit.id
        for unit in registry.descriptors(("unit_model",))
        if unit.id.startswith("std.")
        and entry is not None
        and unit.payload.get("coverage") is not None
        and _too_few(unit.payload["coverage"], entry)
    )


def generated_cases(registry: Any, bases: Mapping[str, Any]) -> tuple[list[Case], list[str]]:
    """Every registered v2 `std.*` unit's generated cases, and the problems found building them
    (no `coverage`, no feed named, no `METHOD` bases entry or no such state: failures, never
    skips)."""
    from coverage_matrix import no_material_case, no_steady_mode

    from openflowsheet.units_v2.manifest import MANIFEST_FORMAT

    cases, problems = [], []
    entry = bases.get(METHOD)
    for unit in sorted(registry.descriptors(("unit_model",)), key=lambda u: u.id):
        if not unit.id.startswith("std.") or unit.payload.get("manifest_format") != MANIFEST_FORMAT:
            continue
        coverage = unit.payload.get("coverage")
        if coverage is None:
            problems.append(f"{unit.id}: no coverage block")
        elif no_steady_mode(unit):
            continue  # RUNS_IN_TIME: no steady case; `check_sheet` judges its row
        elif no_material_case(unit):
            continue  # NO_FEED: no material case; `check_sheet` judges its row
        elif "feed" not in coverage:
            problems.append(f"{unit.id}: coverage names no feed")
        elif entry is None:
            problems.append(f"{unit.id}: no bases entry {METHOD}")
        elif coverage["feed"] not in entry["states"]:
            problems.append(f"{unit.id}: bases entry {METHOD} lacks state {coverage['feed']}")
        elif _too_few(coverage, entry):
            continue  # NOT_GENERATED: not meaningful on the probe material
        elif _derived(coverage):
            continue  # DERIVED_TARGETS: hand-built (DECISION W3-WO3b-5)
        else:
            state = entry["states"][coverage["feed"]]
            cases.extend(
                _generated(unit, label, parameters, state)
                for label, parameters in _parameter_sets(unit, state)
            )
    return cases, problems


def check(log: Path) -> int:
    """E-F6-9 [gen] on the built-in registry: one summary line, the log at `log`."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import coverage_matrix

    registry = coverage_matrix._builtin_registry()
    bases = coverage_matrix.load_bases(BASES)
    cases, problems = generated_cases(registry, bases)
    skipped = not_generated(registry, bases)
    derived = derived_targets(registry)
    unfed = no_feed(registry)
    in_time = runs_in_time(registry)
    lines, judged, unbalanced, infeasible, failed = [], 0, 0, 0, 0
    for case in cases:
        report = run([case])
        judged, unbalanced = judged + report.judged, unbalanced + report.unbalanced
        infeasible += report.infeasible
        failed += len(report.failures)
        lines.append(
            f"{case.name}: judged {report.judged} ({report.unbalanced} with failing mole rows), "
            f"infeasible {report.infeasible}"
        )
        problems.extend(report.failures)
    manifests = {
        u.id: u.payload
        for u in registry.descriptors(("unit_model",))
        if u.id.startswith("std.") and "zero_flow_forms" in u.payload
    }
    rowed = sorted(set(manifests) & set(ROWS))
    differing = check_sheet({m: manifests[m] for m in rowed})
    problems.extend(differing)
    problems.extend(f"{m}: no sheet §4.10 row" for m in sorted(set(manifests) - set(ROWS)))
    problems.extend(
        f"{m}: sheet §4.10 row, no registered unit" for m in sorted(set(ROWS) - set(manifests))
    )
    unmatched = {item.split(":", 1)[0] for item in differing}
    matched = len(set(rowed) & set(SHEET_4_10) - unmatched)
    registered = len(set(rowed) & set(REGISTRATION_ROWS) - unmatched)
    lines.extend(f"§4.10 {m}: {sheet_row(manifests[m])}" for m in sorted(manifests))
    log.write_text("\n".join([*lines, *problems]) + "\n", encoding="utf-8")
    verdict = "FAIL" if problems else "PASS"
    scope = "".join(
        f"; not generated ({why}): {', '.join(units)}"
        for why, units in (
            (NOT_GENERATED, skipped),
            (DERIVED_TARGETS, derived),
            (NO_FEED, unfed),
            (RUNS_IN_TIME, in_time),
        )
        if units
    )
    detail = f"; {len(problems)} problems: {' | '.join(problems)}" if problems else ""
    print(
        f"zero_flow_coverage --check: {verdict}, {len(cases)} cases of {len(manifests)} std units, "
        f"every pattern x 1 specification set: judged {judged} ({unbalanced} with failing mole "
        f"rows), infeasible {infeasible}, failed "
        f"{failed}; sheet §4.10 {matched} of {len(SHEET_4_10)} rows matched; registration rows "
        f"{registered} of {len(REGISTRATION_ROWS)} matched{scope}{detail}; "
        f"log {log}"
    )
    return 1 if problems else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--check", action="store_true", required=True)
    parser.add_argument(
        "--log", type=Path, default=Path(tempfile.gettempdir()) / "zero-flow-coverage.log"
    )
    return check(parser.parse_args(argv).log)


if __name__ == "__main__":
    sys.exit(main())
