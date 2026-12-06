"""The certificate of a v2-compiled run (LINE07-slice D-S6; ADR 0063 D8, ADR 0064 D7, ADR 0065 D11).

The existing `SolutionCertificate` and `grade()` carry D-S6's eight checks, each required; a check
that cannot run is `unsupported` in a required category, so the run grades `UNVERIFIED`. No notice
enters the certificate (ADR 0067 D6). The verifier is handed the run's state `x`, the solver's
material model (only to read the solver-side point values check (2) compares against) and the
solver's `phase_report`; everything it judges it rebuilds itself through `fresh_material` (a fresh
composition from the data lock, ADR 0063 D8) and `fresh_compile` (a fresh compile on it):

1. `residual.<row>`: every compiled row of the fresh compile at `x`, within the policy's row
   tolerance a + r·s of its kind (K04's rule |e| <= a + r s, the policy's `residual_tolerances`);
2. `state_point.<point>`: every state point opened and evaluated on the fresh compile's model at
   the solver-side inputs, its signature equal and its values bitwise equal to the solver's
   (E-F4-8); the value is the number of differing floats;
3. `material_balance.<unit>.<component>`: per balanced unit (one with material inlets and
   outlets), Σ_out n_c − Σ_in n_c from the slots, within K04's flow tolerance;
4. `energy_balance.<unit>` and `.overall` (`verify/energy_check.py`), Ḣ = ṁ ĥ from the slots;
   `unsupported` when the policy carries no `energy_check`;
5. `phase_admissibility.<point>.*` (`verify/phase_check.py`) on points the verifier registers on
   a second fresh model, outputs T, Ḣ, Ṡ and every phase's n; a PH point's spec tolerance is τ_E of
   its unit, a PS point's τ_E / T (ADR 0064 Amendment 1 D7); without τ_E the row is `unsupported`;
   a dormant point (its amounts in `x` all exactly 0.0) is `not_applicable(ZERO_FLOW)`, unopened;
6. `stream_point.<connection>` (`verify/stream_point.py`) for every material connection;
7. the units' one-sided checks (`std.turbine`: `bounds_and_domain.<unit>.p_out` P_spec <= P_I,
   `bounds_and_domain.<unit>.work` W <= 0, `bounds_and_domain.<unit>.efficiency` 0 < eta <= 1
   judged exactly as v1's (review F6F8-slice F-3), `phase_admissibility.<unit>.inlet` closed
   `inadmissible_phase(inlet, LIQUID)` when the verifier's `<unit>#in` holds LIQUID);
8. the v1 regularity screen (`verify/regularity.screen`) of the fresh Jacobian at `x`, scaled by
   the run's row and column nominals.

Zero-flow forms (ruling LINE07-F6-cert, R1, R2, R4 to R7, R9). Checks (1) and (8) judge the
system `S(x)` of the forms the verifier selects from `x` itself: a port-triggered form is present
iff every amount on its port is `_dormant`; a `phase_inactive` form iff the fresh signature of its
point (opened by check (2)) lacks its slot. A selected form's swapped row keeps its check at its
place (judged as declared when the unit's own row, reason `zero_flow_conflict(<row>)` on failure;
`not_applicable(ZERO_FLOW)` when a specification's row, sheet C5), and its label row
`x[target] - x[source]` (or `- 0.0`) follows it, judged at the run's `label_tolerance`; check (8)
screens the Jacobian with each swapped row replaced in place by its label row's entries, scaled by
`label_nominal`. After check (2), `phase_admissibility.<instance>.zero_flow_form.<form>` compares
the run's claim (`V2Evidence.claimed`; an unclaimed form is `absent`) with the selection; it is
written when either side is `present`, and a mismatch fails it. The verifier never reads the run's
problem object or the compile's form values; it shares `units_v2.forms.LabelRow` (the declared
label row) with the run.
"""

from __future__ import annotations

import math
import struct
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, Final

import numpy as np
import scipy.sparse as sp

from openflowsheet.compile.spec import DomainError
from openflowsheet.compiled import EvaluationContext
from openflowsheet.material.model import (
    MaterialModel,
    OutputRequest,
    PhasePolicy,
    StateInputs,
    StatePointRefusedError,
)
from openflowsheet.material.scales import EnergyScales, energy_tolerance
from openflowsheet.units_v2 import forms as zero_flow
from openflowsheet.verify import (
    STATEMENTS,
    CheckResult,
    dormant,
    evaluated,
    unsupported,
)
from openflowsheet.verify.energy_check import StreamEnergy, UnitEnergy, energy_checks
from openflowsheet.verify.kind_tolerance import KIND_TOLERANCE
from openflowsheet.verify.phase_check import PhasePoint, phase_check
from openflowsheet.verify.phase_report import PhaseReport
from openflowsheet.verify.regularity import RegularityEvidence, screen
from openflowsheet.verify.stream_point import StreamPoint, StreamPointInput, stream_point_checks
from openflowsheet.verify.verdict import CheckPolicy, SolutionCertificate, grade

if TYPE_CHECKING:
    from openflowsheet.methods.compose import ComposedProvider
    from openflowsheet.methods.native import NativeProvider
    from openflowsheet.units_v2.compile import CompiledUnitsV2

__all__ = ["FreshCompile", "StreamSlots", "UnitTerms", "V2Evidence", "certify"]

#: The verifier's point outputs for D-S6 (5).
_PHASE_OUTPUTS: Final = OutputRequest(
    per_phase=("n",), mixture=("T", "enthalpy_flow", "entropy_flow")
)
_TURBINE: Final = "std.turbine"


@dataclass(frozen=True)
class StreamSlots:
    """One material connection's variables: carried amounts (component order), ĥ and P, its
    components' molar masses (kg/mol) and its producer side's substream."""

    connection: str
    components: tuple[str, ...]
    amounts: tuple[str, ...]
    h: str
    pressure: str
    molar_masses: tuple[float, ...]
    substream: str


@dataclass(frozen=True)
class UnitTerms:
    """One instance as the balances read it: inlet and outlet connections, the owned variables
    that are work and heat into the fluid, its numeric parameters (SI) by name."""

    instance: str
    model_id: str
    inlets: tuple[str, ...]
    outlets: tuple[str, ...]
    works: tuple[str, ...] = ()
    duties: tuple[str, ...] = ()
    parameters: Mapping[str, float] | None = None

    @property
    def balanced(self) -> bool:
        return bool(self.inlets) and bool(self.outlets)


@dataclass(frozen=True)
class FreshCompile:
    """A fresh compile on a fresh material model: the compiled problem, its backend and each
    zero-flow form's declared trigger by (instance, form) (ruling LINE07-F6-cert §5)."""

    compiled: CompiledUnitsV2
    backend: Any
    triggers: Mapping[tuple[str, str], tuple[str, ...]]


@dataclass(frozen=True)
class V2Evidence:
    """What the verifier is handed (module docstring)."""

    variable_ids: tuple[str, ...]
    x: tuple[float, ...]
    row_tolerance: Mapping[str, float]
    row_nominal: Mapping[str, float]
    column_nominal: Mapping[str, float]
    solver_model: MaterialModel
    #: Per compiled point: its D2 spec as the material model's, its inputs' variable ids.
    points: Mapping[str, tuple[tuple[tuple[str, str], tuple[str, str]], tuple[str, ...]]]
    units: tuple[UnitTerms, ...]
    streams: tuple[StreamSlots, ...]
    energy: EnergyScales | None
    phase_report: PhaseReport | None
    fresh_material: Callable[[], tuple[MaterialModel, ComposedProvider | NativeProvider]]
    fresh_compile: Callable[[tuple[MaterialModel, ComposedProvider | NativeProvider]], FreshCompile]
    model_version: str
    constants_sha256: str
    policy_id: str
    outcome: str
    #: The composed method's id (the evaluation context of the phase check's calls).
    method_id: str
    #: The run's last-attempt `zero_flow_form` and `phase_routing` signature entries
    #: `(coordinate, subject, rendering)`; `()` for a state no contract solved (R7).
    claimed: tuple[tuple[str, str, str], ...]
    #: Each label row's residual tolerance and nominal, by label row id, for the kinds the policy
    #: carries (R5; a missing kind is left out).
    label_tolerance: Mapping[str, float]
    label_nominal: Mapping[str, float]


def _bits(value: float) -> bytes:
    return struct.pack("<d", value)


def _dormant(values: Sequence[float]) -> bool:
    """ADR 0065 D6/D7's exact dormancy of the amounts `values`: non-empty and every value `==
    0.0` (so `-0.0` is dormant and NaN never is)."""
    return bool(values) and all(value == 0.0 for value in values)


def _label_entries(swaps: Mapping[int, zero_flow.LabelRow]) -> list[tuple[int, str, float]]:
    """R6: the label rows' Jacobian entries `(row index, variable, value)`, in row order."""
    entries = []
    for at, label in sorted(swaps.items()):
        entries.append((at, label.target, 1.0))
        if label.source is not None:
            entries.append((at, label.source, -1.0))
    return entries


def _opened(
    matrix: sp.csc_matrix, swaps: Mapping[int, zero_flow.LabelRow], columns: Sequence[str]
) -> sp.csc_matrix:
    """R6: `matrix` (the declared Jacobian) with each swapped row replaced in place by its label
    row's entries."""
    coo = matrix.tocoo()
    kept = np.array([row not in swaps for row in coo.row], dtype=bool)
    column = {v: i for i, v in enumerate(columns)}
    labels = _label_entries(swaps)
    rows = np.concatenate([coo.row[kept], [r for r, _, _ in labels]]).astype(np.int64)
    cols = np.concatenate([coo.col[kept], [column[v] for _, v, _ in labels]]).astype(np.int64)
    data = np.concatenate([coo.data[kept], [d for _, _, d in labels]])
    return sp.csc_matrix((data, (rows, cols)), shape=matrix.shape)


def _swapped_check(label: zero_flow.LabelRow, declared: CheckResult) -> CheckResult:
    """R4: a selected form's swapped row's check (`declared` is its check as declared)."""
    if not label.tested:
        return dormant(id=declared.id, category="residual", subject=declared.subject)
    if declared.result == "fail":
        return replace(declared, reason=f"zero_flow_conflict({label.swapped})")
    return declared


class _Verifier:
    def __init__(self, evidence: V2Evidence) -> None:
        self.e = evidence
        self.at = dict(zip(evidence.variable_ids, evidence.x, strict=True))
        self.streams = {s.connection: s for s in evidence.streams}
        #: The verifier's own opened labels per point (check 5), read by check 7.
        self.labels: dict[str, tuple[str, ...]] = {}
        #: Check (2)'s count of floats compared bitwise; check (6)'s derived states; the fresh
        #: residual's state hash (the certificate's `target_state_sha256`).
        self.recomposed_floats = 0
        self.stream_points: tuple[StreamPoint, ...] = ()
        self.state_sha256 = ""
        #: R2's selection per (instance, form); the opened system at `x` (CF-7).
        self.selection: dict[tuple[str, str], str | None] = {}
        self.opened: tuple[tuple[float, ...], sp.csc_matrix] | None = None

    def inputs(self, point: str) -> tuple[float, ...]:
        return tuple(self.at[v] for v in self.e.points[point][1])

    def mass_flow(self, stream: StreamSlots) -> float:
        total = 0.0
        for mass, amount in zip(stream.molar_masses, stream.amounts, strict=True):
            total += mass * self.at[amount]
        return total

    # -- (1), (2), (8): the fresh compile --

    def compiled_checks(self) -> tuple[list[CheckResult], list[CheckResult], RegularityEvidence]:
        built = self.e.fresh_material()
        model = built[0]
        fresh = self.e.fresh_compile(built)
        points: list[CheckResult] = []
        refused: set[str] = set()
        floats = 0
        for point in fresh.compiled.points:
            values = self.inputs(point)
            subject = f"state_point.{point}"
            try:
                model.open(point, values)
                found = model.evaluate(point, values).values
            except (DomainError, StatePointRefusedError) as error:
                points.append(
                    _failed(subject, "residual", point, f"fresh evaluation refused: {error}")
                )
                refused.add(point)
                continue
            solver = self.e.solver_model.evaluate(point, values).values
            if model.signature(point) != self.e.solver_model.signature(point):
                reason = (
                    f"signature {model.signature(point)} != {self.e.solver_model.signature(point)}"
                )
                points.append(_failed(subject, "residual", point, reason))
                continue
            differing = sum(_bits(a) != _bits(b) for a, b in zip(found, solver, strict=True)) + abs(
                len(found) - len(solver)
            )
            floats += len(found)
            points.append(
                evaluated(
                    id=subject,
                    category="residual",
                    subject=point,
                    value=float(differing),
                    tolerance=0.0,
                )
            )
        self.recomposed_floats = floats
        self.selection = self.select(fresh, model, refused)
        points.extend(self.form_checks(fresh))
        x = np.array(self.e.x, dtype=np.float64)
        meta = fresh.backend.metadata
        context = EvaluationContext(meta.model_version, meta.constants_sha256)
        residual = fresh.backend.residual(x, context)
        if residual.status != "ok" or residual.values is None:
            reason = f"fresh residual: {residual.status}"
            return (
                [
                    unsupported(
                        id="residual.all", category="residual", subject="flowsheet", reason=reason
                    )
                ],
                points,
                _unscreened("fresh_residual_unavailable"),
            )
        # R1, R4, R5: each selected form's swapped rows by index, replaced by their label rows
        index = {row: at for at, row in enumerate(residual.equation_ids)}
        swaps = {
            index[label.swapped]: label
            for key, labels in fresh.compiled.labels.items()
            if self.selection.get(key) == zero_flow.PRESENT
            for label in labels
        }
        rows: list[CheckResult] = []
        opened: list[float] = []
        nominal: list[float] = []
        unscaled = False
        for at, (row, value) in enumerate(zip(residual.equation_ids, residual.values, strict=True)):
            check = evaluated(
                id=f"residual.{row}",
                category="residual",
                subject=row,
                value=float(value),
                tolerance=self.e.row_tolerance[row],
                reference=self.e.row_nominal[row],
            )
            label = swaps.get(at)
            if label is None:
                rows.append(check)
                opened.append(float(value))
                nominal.append(self.e.row_nominal[row])
                continue
            rows.append(_swapped_check(label, check))
            labelled = label.value(self.at)
            tolerance = self.e.label_tolerance.get(label.row)
            reference = self.e.label_nominal.get(label.row)
            opened.append(labelled)
            if tolerance is None or reference is None:
                rows.append(
                    unsupported(
                        id=f"residual.{label.row}",
                        category="residual",
                        subject=label.row,
                        reason=f"label_tolerance_missing({label.kind})",
                    )
                )
                unscaled = True
                nominal.append(1.0)
                continue
            rows.append(
                evaluated(
                    id=f"residual.{label.row}",
                    category="residual",
                    subject=label.row,
                    value=labelled,
                    tolerance=tolerance,
                    reference=reference,
                )
            )
            nominal.append(reference)
        self.state_sha256 = residual.state_sha256
        jac = fresh.backend.jacobian(x, context)
        shape = (len(jac.row_ids), len(jac.col_ids))
        matrix = sp.csc_matrix((jac.data, jac.indices, jac.indptr), shape=shape)
        if swaps:
            matrix = _opened(matrix, swaps, jac.col_ids)
        #: The verifier's opened system at `x` (CF-7): residual values and Jacobian.
        self.opened = (tuple(opened), matrix)
        if None in self.selection.values():
            return rows, points, _unscreened("selection_undetermined")
        if unscaled:
            return rows, points, _unscreened("label_row_unscaled")
        if swaps:
            rscale = sp.diags([1.0 / n for n in nominal])
            scaled_residual = np.array([v / n for v, n in zip(opened, nominal, strict=True)])
        else:
            rscale = sp.diags([1.0 / self.e.row_nominal[r] for r in jac.row_ids])
            scaled_residual = np.array(
                [
                    v / self.e.row_nominal[r]
                    for r, v in zip(residual.equation_ids, residual.values, strict=True)
                ]
            )
        cscale = sp.diags([self.e.column_nominal[c] for c in jac.col_ids])
        scaled = sp.csc_matrix(rscale @ matrix @ cscale)
        regularity = screen(
            scaled,
            scales_provenance="SolvePolicy.scales kind nominals",
            scaled_residual=scaled_residual,
        )
        return rows, points, regularity

    # -- R2, R7: the zero-flow forms --

    def select(
        self, fresh: FreshCompile, model: MaterialModel, refused: set[str]
    ) -> dict[tuple[str, str], str | None]:
        """R2: each declared form's selection at `x` (`present`, `absent`, or `None` when its
        point's fresh opening was refused), in the declaration's order."""
        ports = {
            d.instance: {
                port: tuple(
                    v for c in connections if c in self.streams for v in self.streams[c].amounts
                )
                for port, connections, _ in d.ports
            }
            for d in fresh.compiled.declarations
        }
        found: dict[tuple[str, str], str | None] = {}
        for key in fresh.compiled.forms:
            trigger = fresh.triggers[key]
            if trigger[0] == "port":
                present = _dormant([self.at[v] for v in ports[key[0]][trigger[1]]])
            elif trigger[0] == "phase_inactive":
                point = f"{key[0]}#{trigger[1]}"
                if point in refused:
                    found[key] = None
                    continue
                signature = model.signature(point)
                present = signature is not None and trigger[2] not in signature
            else:
                raise ValueError(f"form {key}: trigger {trigger!r} is not one of D7's")
            found[key] = zero_flow.PRESENT if present else zero_flow.ABSENT
        return found

    def form_checks(self, fresh: FreshCompile) -> list[CheckResult]:
        """R7: the run's claimed forms against the selection (O4: a mismatch fails; O5: no check
        when both sides are `absent`); then each claimed form the compile does not declare."""
        claimed = {
            subject: value
            for coordinate, subject, value in self.e.claimed
            if coordinate == zero_flow.COORDINATE
        }
        found: list[CheckResult] = []
        for (instance, form), state in self.selection.items():
            subject = f"{instance}:{form}"
            check_id = f"phase_admissibility.{instance}.{zero_flow.COORDINATE}.{form}"
            run = claimed.get(subject)
            if state is None:
                found.append(
                    unsupported(
                        id=check_id,
                        category="phase_admissibility",
                        subject=subject,
                        reason="selection_undetermined",
                    )
                )
                continue
            if zero_flow.PRESENT not in (state, run):
                continue
            check = evaluated(
                id=check_id,
                category="phase_admissibility",
                subject=subject,
                value=0.0 if (run or zero_flow.ABSENT) == state else 1.0,
                tolerance=0.0,
            )
            if check.result == "fail":
                reason = f"selection_mismatch(run={run or 'unclaimed'}, state={state})"
                check = replace(check, reason=reason)
            found.append(check)
        declared = {f"{instance}:{form}" for instance, form in self.selection}
        for subject in claimed:
            if subject not in declared:
                instance, _, form = subject.partition(":")
                check = evaluated(
                    id=f"phase_admissibility.{instance}.{zero_flow.COORDINATE}.{form}",
                    category="phase_admissibility",
                    subject=subject,
                    value=1.0,
                    tolerance=0.0,
                )
                found.append(replace(check, reason="undeclared_coordinate"))
        return found

    # -- (3), (4): balances from the slots --

    def material_checks(self) -> list[CheckResult]:
        found = []
        for unit in self.e.units:
            if not unit.balanced:
                continue
            inlets = [self.streams[c] for c in unit.inlets]
            outlets = [self.streams[c] for c in unit.outlets]
            for index, component in enumerate(inlets[0].components):
                terms = [self.at[s.amounts[index]] for s in outlets] + [
                    -self.at[s.amounts[index]] for s in inlets
                ]
                found.append(
                    evaluated(
                        id=f"material_balance.{unit.instance}.{component}",
                        category="material_balance",
                        subject=unit.instance,
                        value=math.fsum(terms),
                        tolerance=KIND_TOLERANCE["molar_flow"],
                    )
                )
        return found

    def energy_units(self) -> list[UnitEnergy]:
        def energy(connection: str) -> StreamEnergy:
            stream = self.streams[connection]
            mdot = self.mass_flow(stream)
            return StreamEnergy(connection, mdot, mdot * self.at[stream.h])

        return [
            UnitEnergy(
                u.instance,
                tuple(energy(c) for c in u.inlets),
                tuple(energy(c) for c in u.outlets),
                tuple(self.at[v] for v in u.duties),
                tuple(self.at[v] for v in u.works),
            )
            for u in self.e.units
            if u.balanced
        ]

    def energy_checks(self) -> list[CheckResult]:
        if self.e.energy is None:
            reason = "the policy carries no energy_check (ADR 0063 D6)"
            return [
                unsupported(
                    id="energy_balance.all",
                    category="energy_balance",
                    subject="flowsheet",
                    reason=reason,
                )
            ]
        return list(energy_checks(self.e.energy, self.energy_units()))

    def unit_tolerance(self, instance: str) -> float | None:
        if self.e.energy is None:
            return None
        for unit in self.energy_units():
            if unit.unit == instance:
                return energy_tolerance(
                    self.e.energy,
                    unit.duties,
                    unit.works,
                    [s.mass_flow for s in (*unit.inlets, *unit.outlets)],
                )
        return None

    # -- (5), (6): the verifier's own points --

    def point_checks(self) -> tuple[list[CheckResult], list[CheckResult]]:
        model, provider = self.e.fresh_material()
        entries = {
            p.point_id: p for p in (self.e.phase_report.points if self.e.phase_report else ())
        }
        context = EvaluationContext(self.e.method_id, provider.describe().data_sha256)
        found: list[CheckResult] = []
        for point, (spec, variables) in self.e.points.items():
            values = self.inputs(point)
            count = len(values) - 2
            entry = entries.get(point)
            if _dormant(values[:count]):
                # ADR 0065 D6 (sheet C4): a point whose amounts read from the state are all
                # exactly 0.0 (signed zero normalised) is dormant: not evaluated, null in
                # reports, its row `not_applicable(ZERO_FLOW)`; nothing is opened (ruling
                # LINE07-W5b1c-F1). It holds no phase, so check (7) reads no label.
                found.append(
                    dormant(
                        id=f"phase_admissibility.{point}",
                        category="phase_admissibility",
                        subject=point,
                    )
                )
                self.labels[point] = ()
                continue
            own = f"verify:{point}"
            try:
                symbols = model.state_point(
                    own,
                    StateInputs(
                        tuple(f"{own}.n{i}" for i in range(count)), (f"{own}.a", f"{own}.b")
                    ),
                    spec,
                    _substream(self.e.streams),
                    PhasePolicy("method", "equilibrium"),
                    _PHASE_OUTPUTS,
                )
                model.open(own, values)
                evaluation = model.evaluate(own, values)
            except (DomainError, StatePointRefusedError) as error:
                found.append(
                    unsupported(
                        id=f"phase_admissibility.{point}",
                        category="phase_admissibility",
                        subject=point,
                        reason=f"verifier point refused: {error}",
                    )
                )
                continue
            out = dict(zip(symbols.outputs, evaluation.values, strict=True))
            labels = model.signature(own) or ()
            self.labels[point] = labels
            if entry is None:
                found.append(
                    unsupported(
                        id=f"phase_admissibility.{point}",
                        category="phase_admissibility",
                        subject=point,
                        reason="no phase_report entry",
                    )
                )
                continue
            temperature = float(out["T"])
            quantity, kind = spec[0]
            flow, tolerance = None, None
            if quantity in ("h", "s"):
                masses = self._masses(variables[:count])
                factor = {
                    "specific": math.fsum(
                        m * n for m, n in zip(masses, values[:count], strict=True)
                    ),
                    "molar": math.fsum(values[:count]),
                }.get(kind.split("_")[0], 1.0)
                flow = (quantity, values[count] * factor)
                unit_tau = self.unit_tolerance(point.split("#")[0])
                if unit_tau is not None:
                    tolerance = unit_tau if quantity == "h" else unit_tau / temperature
            state = PhasePoint(
                point,
                values[:count],
                temperature,
                values[-1],
                # the active phases' amounts in signature order (bitwise each `<label>.n` where
                # the label names an output; a further FLUID slot has none, F5-W2a2-3)
                tuple(zip(labels, evaluation.amounts, strict=True)),
                flow,
                tolerance,
                # the slots' held roots (a `single` method's root identity, F5-W2c-1)
                evaluation.roots,
                # each active slot's component amounts in signature order, the opening's
                # `phase_amounts` (read at C > 1 only; finding F6-W5b1-F1)
                evaluation.phase_amounts,
            )
            found += phase_check(provider, state, entry, context)
        streams = [
            StreamPointInput(
                s.connection,
                tuple(self.at[a] for a in s.amounts),
                self.at[s.h],
                self.at[s.pressure],
                s.substream,
            )
            for s in self.e.streams
        ]
        checks, self.stream_points = stream_point_checks(model, streams)
        return found, list(checks)

    def _masses(self, amounts: Sequence[str]) -> tuple[float, ...]:
        for stream in self.e.streams:
            if tuple(stream.amounts) == tuple(amounts):
                return stream.molar_masses
        raise ValueError(f"no connection carries the amounts {amounts}")

    # -- (7): the units' one-sided checks --

    def unit_checks(self) -> list[CheckResult]:
        # Sheet §4.8 per machine: the sign s of the pressure rise and work (P_spec - P_I and W
        # have sign s, else the excess fails) and the inlet phase that is inadmissible; the
        # pump and compressor F6-W5b3's (DECISION F6-W5b3-5)
        machines = {_TURBINE: (-1.0, "LIQUID"), "std.compressor": (1.0, "LIQUID")}
        machines["std.pump"] = (1.0, "VAPOR")
        found: list[CheckResult] = []
        for unit in self.e.units:
            if unit.model_id not in machines:
                continue
            sign, inadmissible = machines[unit.model_id]
            name = unit.instance
            inlet = self.streams[unit.inlets[0]]
            p_spec = (unit.parameters or {})["p_spec"]
            found.append(
                evaluated(
                    id=f"bounds_and_domain.{name}.p_out",
                    category="bounds_and_domain",
                    subject=name,
                    value=max(0.0, -sign * (p_spec - self.at[inlet.pressure])),
                    tolerance=0.0,
                )
            )
            found.append(
                evaluated(
                    id=f"bounds_and_domain.{name}.work",
                    category="bounds_and_domain",
                    subject=name,
                    value=max(0.0, *(-sign * self.at[w] for w in unit.works)),
                    tolerance=0.0,
                )
            )
            # `0 < eta <= 1`, judged exactly (a parameter): v1's `outside`
            # (`verify/thermal.py` `_machine_bounds`; review F6F8-slice F-3).
            eta = (unit.parameters or {})["eta"]
            found.append(
                evaluated(
                    id=f"bounds_and_domain.{name}.efficiency",
                    category="bounds_and_domain",
                    subject=name,
                    value=0.0 if 0.0 < eta <= 1.0 else (1.0 - eta if eta > 1.0 else 1.0),
                    tolerance=0.0,
                )
            )
            labels = self.labels.get(f"{name}#in")
            check_id = f"phase_admissibility.{name}.inlet"
            if labels is None:
                found.append(
                    unsupported(
                        id=check_id,
                        category="phase_admissibility",
                        subject=name,
                        reason="no inlet point",
                    )
                )
                continue
            held = inadmissible in labels
            found.append(
                CheckResult(
                    id=check_id,
                    category="phase_admissibility",
                    subject=name,
                    result="fail" if held else "pass",
                    reason=f"inadmissible_phase(inlet, {inadmissible})" if held else "",
                )
            )
        return found


def _substream(streams: Sequence[StreamSlots]) -> str:
    found = {s.substream for s in streams}
    if len(found) != 1:
        raise ValueError(f"the slice's verifier holds one substream, not {sorted(found)}")
    return next(iter(found))


def _failed(check_id: str, category: Any, subject: str, reason: str) -> CheckResult:
    return CheckResult(
        id=check_id, category=category, subject=subject, result="fail", reason=reason
    )


@dataclass(frozen=True)
class Certified:
    """The certificate and the verifier's measured side numbers (for reports and tests): the
    count of floats compared bitwise in check (2), the derived stream states of check (6)."""

    certificate: SolutionCertificate
    recomposed_floats: int
    stream_points: tuple[StreamPoint, ...]


def certify(evidence: V2Evidence, check_policy: CheckPolicy | None = None) -> Certified:
    """D-S6's certificate of the run `evidence` describes (module docstring)."""
    policy = check_policy or CheckPolicy()
    verifier = _Verifier(evidence)
    rows, points, regularity = verifier.compiled_checks()
    phase, streams = verifier.point_checks()
    checks = [
        *rows,
        *points,
        *verifier.material_checks(),
        *verifier.energy_checks(),
        *phase,
        *streams,
        *verifier.unit_checks(),
    ]
    reason = regularity.ill_conditioned_reason or regularity.inconclusive_reason
    status, limitations = grade(
        checks, policy=policy, regularity_status=regularity.status, regularity_reason=reason
    )
    certificate = SolutionCertificate(
        certificate_id=f"cert-v2-{verifier.state_sha256[:12]}",
        model_version=evidence.model_version,
        constants_sha256=evidence.constants_sha256,
        policy_id=evidence.policy_id,
        plan_id="",
        target_state_sha256=verifier.state_sha256,
        check_policy_id=policy.policy_id,
        check_policy_sha256=policy.sha256,
        verification_status=status,
        false_success_detected=status == "FAILED" and evidence.outcome == "CONVERGED",
        checks=tuple(checks),
        regularity=regularity,
        solution_error_bound_scaled=regularity.solution_error_bound_scaled,
        phase_branch={},
        branch_provenance=(),
        transformations={},
        derivative_provenance={},
        independence_qualifications=(),
        limitations=tuple(limitations),
        statements=STATEMENTS,
        phase_report=evidence.phase_report,
    )
    return Certified(certificate, verifier.recomposed_floats, verifier.stream_points)


def _unscreened(reason: str) -> RegularityEvidence:
    """Check (8) when the fresh compile gives no Jacobian: `INCONCLUSIVE(<reason>)` on the 1x1
    identity, so the run grades `UNVERIFIED` and the evidence still has its shape."""
    return replace(
        screen(sp.csc_matrix(sp.eye(1))), status="INCONCLUSIVE", inconclusive_reason=reason
    )
