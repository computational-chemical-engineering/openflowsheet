"""The certificate of a v2-compiled run (LINE07-slice D-S6; ADR 0063 D8, ADR 0064 D7, ADR 0065 D11).

The existing `SolutionCertificate` and `grade()` carry D-S6's eight checks, each required; a check
that cannot run is `unsupported` in a required category, so the run grades `UNVERIFIED`. No notice
enters the certificate (ADR 0067 D6). The verifier is handed the run's state `x`, the solver's
material model (only to read the solver-side point values check (2) compares against) and the
solver's `phase_report`; everything it judges it rebuilds itself through `fresh_material` (a fresh
composition from the data lock, ADR 0063 D8) and `fresh_compile` (a fresh compile on it):

1. `residual.<row>`: every compiled row of the fresh compile at `x`, within the policy's row
   tolerance a + r·s of its kind (K04's rule |e| <= a + r s, the policy's `residual_tolerances`);
   after them `specification.<S>` per declared specification (`V2Evidence.specifications`), the
   declared target and tolerance judged by `verify/specification_check.py` (ADR 0065 Amendment
   VR; `residual.<S>#spec` keeps the policy's tolerance, so a declared one can only tighten);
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
   with a `phase_report`, `phase_admissibility.phase_report` then reconciles its ids with the
   compiled points (ADR 0064 Amendment VR, D7): an entry for a point not compiled or dormant in
   `x` is unaccounted for, the value is their count at tolerance 0 (a compiled active point with
   no entry stays `unsupported("no phase_report entry")`; without closure no row is written);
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

Routed outlets (ruling LINE07-F6-cert R3, R6 to R8, R10; CERT-2). Each routed instance, in the
fresh compile's order, is routed from `x`: `discover` on the fresh model at the point's inputs
and `units_v2.routing.route` over each phase's id, family, character, q and 1/v. Each routed row
`<instance>.route_<port>_<k>` is `x[port_k] - sum_{p in port} n_p,k` (from +0.0, assignment
order, check (2)'s stored evaluation's per-slot amounts at the fresh signature's slot), its
Jacobian row `+1` at the port's amount and `-dn_p,k/d(inputs)` at the point's inputs, replacing
the declared row in check (1) and in check (8)'s matrix. Each routed enthalpy row
(`FreshCompile.routed_enthalpy`, std.flash's `fls_h_<port>`, declared `ṁ_port ĥ_port`) gets
`- sum_{p in port} n_p h_p` added to its declared value and `-(h dn + n dh)` to its declared row,
n_p, h_p and their rows by slot from the stored evaluation's channels (`phase_amounts`,
`phase_enthalpies`; LINE07-X08 round 2, ruling 1), unless a form swaps it (DECISION F6-W5b4b-1). A
phase the fresh signature lacks (`routing_phase_not_open(<phase>)`) or a refused `discover`
fails every routed row of the instance, and check (8) is `INCONCLUSIVE(routing_undetermined)`. A
dormant point (R10) is neither discovered nor evaluated: every port empty, each routed row
`x[port_k] - 0.0`. After the form checks, `phase_admissibility.<instance>.phase_routing` compares
the run's claimed rendering with `Assignment.render()` of the verifier's own routing (a mismatch
fails it; flagged `near_threshold` when the verifier's `route` flags the instance; `dormant` at a
dormant point; `unsupported(routing_undetermined)` when R3 cannot route). Limitation: the
verifier reuses `units_v2.routing.route`, D9's rule itself, as the run does; E-F6-10's registered
vectors check that function independently.
"""

from __future__ import annotations

import math
import struct
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from types import MappingProxyType
from typing import TYPE_CHECKING, Any, Final

import numpy as np
import scipy.sparse as sp

from openflowsheet.compile.spec import DomainError
from openflowsheet.compiled import EvaluationContext
from openflowsheet.material.model import (
    MaterialModel,
    OutputRequest,
    PhasePolicy,
    PointEvaluation,
    StateInputs,
    StatePointRefusedError,
)
from openflowsheet.material.scales import EnergyScales, energy_tolerance
from openflowsheet.units_v2 import forms as zero_flow
from openflowsheet.units_v2.routing import Phase, route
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
from openflowsheet.verify.specification_check import specification_checks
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
#: The same without the entropy flow, for a method that describes no `s` (ruling
#: LINE07-F5-WO2b4-F2); nothing reads the entropy flow, and such a point would be refused.
_PHASE_OUTPUTS_NO_S: Final = OutputRequest(per_phase=("n",), mixture=("T", "enthalpy_flow"))
_TURBINE: Final = "std.turbine"
#: ADR 0065 D9's attempt-signature coordinate of a routed instance (R7).
_ROUTING: Final = "phase_routing"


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
    """A fresh compile on a fresh material model: the compiled problem, its backend, each
    zero-flow form's declared trigger by (instance, form) (ruling LINE07-F6-cert §5) and each
    routed instance's routed enthalpy rows, port -> compiled row id (the unit's
    `routed_enthalpy_rows`, DECISION F6-W5b4a-2; DECISION F6-W5b4b-1)."""

    compiled: CompiledUnitsV2
    backend: Any
    triggers: Mapping[tuple[str, str], tuple[str, ...]]
    routed_enthalpy: Mapping[str, Mapping[str, str]]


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
    #: The revision document's `specifications` list as written (VR-3, ADR 0065 Amendment VR):
    #: check (1)'s `specification.<S>` rows read the declared targets and tolerances from it.
    specifications: Sequence[Mapping[str, Any]]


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


@dataclass(frozen=True)
class _Route:
    """R3, R10: one routed instance at `x`. `rendering` is the verifier's `Assignment.render()`
    (`None` when dormant or undetermined); `reason` says why the routing is undetermined;
    `rows` holds each routed row's value and Jacobian entries, and `energy` each routed
    enthalpy row's increment to its declared value and the entries added to its declared row,
    by compiled row id."""

    rendering: str | None
    near_threshold: bool = False
    dormant: bool = False
    reason: str | None = None
    rows: Mapping[str, tuple[float, tuple[tuple[str, float], ...]]] = MappingProxyType({})
    energy: Mapping[str, tuple[float, tuple[tuple[str, float], ...]]] = MappingProxyType({})


def _opened(
    matrix: sp.csc_matrix,
    swaps: Mapping[int, zero_flow.LabelRow],
    columns: Sequence[str],
    routed: Sequence[tuple[int, str, float]] = (),
    replaced: frozenset[int] = frozenset(),
) -> sp.csc_matrix:
    """R6: `matrix` (the declared Jacobian) with each swapped row replaced in place by its label
    row's entries, each routed row's (in `replaced`) by R3's, and the routed enthalpy rows'
    entries added (`routed`: the routed rows', then the enthalpy rows', in row order, as the
    run appends them)."""
    coo = matrix.tocoo()
    kept = np.array([row not in swaps and row not in replaced for row in coo.row], dtype=bool)
    column = {v: i for i, v in enumerate(columns)}
    labels = _label_entries(swaps) + list(routed)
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
        #: R3/R10's routing per routed instance, in the fresh compile's order.
        self.routing: dict[str, _Route] = {}
        self.opened: tuple[tuple[float, ...], sp.csc_matrix] | None = None
        #: The verifier's own derived values, built on first use (PERF-3, I2): the energy
        #: bookkeeping per unit, the unit -> its energy, the amounts -> molar masses.
        self._energy_units: list[UnitEnergy] | None = None
        self._energy_by_unit: dict[str, UnitEnergy] | None = None
        self._molar_masses: dict[tuple[str, ...], tuple[float, ...]] | None = None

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
        #: Check (2)'s fresh evaluation per point (R3 reads it; never evaluated twice).
        evaluations: dict[str, PointEvaluation] = {}
        floats = 0
        for point in fresh.compiled.points:
            values = self.inputs(point)
            subject = f"state_point.{point}"
            try:
                model.open(point, values)
                evaluations[point] = model.evaluate(point, values)
                found = evaluations[point].values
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
        self.routing = {
            name: self.route(fresh, model, name, evaluations) for name in fresh.compiled.routed
        }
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
        # R3, R10: the routed rows (replaced in place) and the routed enthalpy rows (added to)
        routes = {
            row: (name, part)
            for name, found in self.routing.items()
            for part in (found.rows, found.energy)
            for row in part
        }
        rows: list[CheckResult] = []
        opened: list[float] = []
        nominal: list[float] = []
        routed: dict[int, tuple[tuple[str, float], ...]] = {}
        energy: dict[int, tuple[tuple[str, float], ...]] = {}
        unscaled = False
        for at, (row, value) in enumerate(zip(residual.equation_ids, residual.values, strict=True)):
            if at not in swaps and row in routes:
                name, part = routes[row]
                undetermined = self.routing[name].reason
                if undetermined is not None:
                    rows.append(_failed(f"residual.{row}", "residual", row, undetermined))
                    opened.append(math.nan)
                    nominal.append(self.e.row_nominal[row])
                    continue
                change, entries = part[row]
                if part is self.routing[name].rows:
                    value, routed[at] = change, entries
                else:
                    value, energy[at] = float(value) + change, entries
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
        rows.extend(self.specification_rows(fresh, residual, jac, matrix, swaps))
        if routed or energy:
            added = [
                (at, v, d)
                for found in (routed, energy)
                for at, entries in sorted(found.items())
                for v, d in entries
            ]
            matrix = _opened(matrix, swaps, jac.col_ids, added, frozenset(routed))
        elif swaps:
            matrix = _opened(matrix, swaps, jac.col_ids)
        #: The verifier's opened system at `x` (CF-7, CR-7): residual values and Jacobian.
        self.opened = (tuple(opened), matrix)
        if None in self.selection.values():
            return rows, points, _unscreened("selection_undetermined")
        if any(found.reason is not None for found in self.routing.values()):
            return rows, points, _unscreened("routing_undetermined")
        if unscaled:
            return rows, points, _unscreened("label_row_unscaled")
        if swaps or routed or energy:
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

    def specification_rows(
        self,
        fresh: FreshCompile,
        residual: Any,
        jac: Any,
        matrix: sp.csc_matrix,
        swaps: Mapping[int, zero_flow.LabelRow],
    ) -> list[CheckResult]:
        """Check (1)'s `specification.<S>` rows (`verify/specification_check.py`): the declared
        specifications at their declared tolerances, on the fresh compile's residual and (unopened)
        Jacobian at `x`, the verifier's own swaps and the fresh points dormant in `x`."""
        rows = {row: at for at, row in enumerate(jac.row_ids)}
        cols = {col: at for at, col in enumerate(jac.col_ids)}

        def entry(row: str, col: str) -> float | None:
            if row not in rows or col not in cols:
                return None
            return float(matrix[rows[row], cols[col]])

        asleep = frozenset(
            point
            for point, bound in fresh.compiled.points.items()
            if _dormant([self.at[v] for v in bound.amounts])
        )
        return specification_checks(
            self.e.specifications,
            self.at,
            compiled=residual.equation_ids,
            swapped=frozenset(label.swapped for label in swaps.values()),
            asleep=asleep,
            residual={
                row: float(v) for row, v in zip(residual.equation_ids, residual.values, strict=True)
            },
            jacobian=entry,
        )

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

    # -- R3, R10: the routed points --

    def route(
        self,
        fresh: FreshCompile,
        model: MaterialModel,
        name: str,
        evaluations: Mapping[str, PointEvaluation],
    ) -> _Route:
        """R3 (R10 when the point's amounts in `x` are `_dormant`): the routing of instance
        `name`'s point on the fresh model at `x`, its routed rows and routed enthalpy rows from
        check (2)'s evaluation (module docstring)."""
        routed = fresh.compiled.routed[name]
        bound = fresh.compiled.points[routed.point]
        inputs = (*bound.amounts, *bound.spec_inputs)
        enthalpy = fresh.routed_enthalpy.get(name, {})
        rows = [
            (port, k, row, vid)
            for port, found in routed.ports
            for k, (row, vid) in enumerate(found)
        ]
        if _dormant([self.at[v] for v in bound.amounts]):
            return _Route(
                None,
                dormant=True,
                rows={row: (self.at[vid] - 0.0, ((vid, 1.0),)) for _, _, row, vid in rows},
                energy={row: (-0.0, ()) for row in enthalpy.values()},
            )
        reason = None
        try:
            result = model.discover(routed.point, tuple(self.at[v] for v in inputs))
        except (DomainError, StatePointRefusedError) as error:
            reason = f"fresh routing refused: {error}"
        else:
            phases = [
                Phase(p.phase.render(), p.phase.family, p.character, p.q, 1.0 / p.v)
                for p in result.phases
            ]
            answer = route(routed.routing, phases)
            assignment = answer.assignment
            signature = model.signature(routed.point) or ()
            slots = {rendering: slot for slot, rendering in enumerate(signature)}
            missing = [
                p for port, _ in routed.ports for p in assignment.port(port) if p not in slots
            ]
            if missing:
                reason = f"routing_phase_not_open({missing[0]})"
            elif routed.point not in evaluations:
                reason = f"fresh routing refused: state_point.{routed.point} not evaluated"
        if reason is not None:
            undetermined = {row: (math.nan, ()) for _, _, row, _ in rows}
            return _Route(
                None,
                reason=reason,
                rows=undetermined,
                energy={row: (math.nan, ()) for row in enthalpy.values()},
            )
        evaluation = evaluations[routed.point]
        values: dict[str, tuple[float, tuple[tuple[str, float], ...]]] = {}
        for port, k, row, vid in rows:
            total = 0.0
            entries = [(vid, 1.0)]
            for phase in assignment.port(port):
                slot = slots[phase]
                total += evaluation.phase_amounts[slot][k]
                derivative = evaluation.phase_amount_rows[slot][k]
                entries.extend((v, -d) for v, d in zip(inputs, derivative, strict=True))
            values[row] = (self.at[vid] - total, tuple(entries))
        # DECISION F6-W5b4b-1: FLS-h:<port> is declared ṁ_port ĥ_port; the verifier's own
        # assignment subtracts Σ n_p h_p of the port's phases (from +0.0, assignment order) and
        # adds -(h dn + n dh) to the row, n_p, h_p and their rows by slot from the point's
        # channels (LINE07-X08 round 2, ruling 1; `V2Problem._routed`'s form)
        energy: dict[str, tuple[float, tuple[tuple[str, float], ...]]] = {}
        for port, row in enthalpy.items():
            flow = 0.0
            added: list[tuple[str, float]] = []
            for phase in assignment.port(port):
                slot = slots[phase]
                amounts, amount_rows = (
                    evaluation.phase_amounts[slot],
                    evaluation.phase_amount_rows[slot],
                )
                n = 0.0
                for amount in amounts:
                    n += amount
                h = evaluation.phase_enthalpies[slot]
                d_n = [sum(r[j] for r in amount_rows) for j in range(len(inputs))]
                flow += n * h
                pairs = zip(d_n, evaluation.phase_enthalpy_rows[slot], strict=True)
                added.extend(
                    (v, -(h * dn + n * dh)) for v, (dn, dh) in zip(inputs, pairs, strict=True)
                )
            energy[row] = (-flow, tuple(added))
        return _Route(assignment.render(), bool(answer.near_threshold), rows=values, energy=energy)

    def form_checks(self, fresh: FreshCompile) -> list[CheckResult]:
        """R7: the run's claimed forms against the selection (O4: a mismatch fails; O5: no check
        when both sides are `absent`); then the run's claimed routing of each routed instance
        against R3's (R8: flagged near threshold when the verifier's routing is; R10: `dormant`
        at a dormant point; `unsupported(routing_undetermined)` when R3 cannot route, DECISION
        F6-W5b4b-2); then each claim the compile does not declare."""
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
        routings = {
            subject: value
            for coordinate, subject, value in self.e.claimed
            if coordinate == _ROUTING
        }
        for instance, routing in self.routing.items():
            check_id = f"phase_admissibility.{instance}.{_ROUTING}"
            if routing.dormant:
                found.append(dormant(id=check_id, category="phase_admissibility", subject=instance))
                continue
            if routing.rendering is None:
                found.append(
                    unsupported(
                        id=check_id,
                        category="phase_admissibility",
                        subject=instance,
                        reason="routing_undetermined",
                    )
                )
                continue
            run = routings.get(instance)
            check = evaluated(
                id=check_id,
                category="phase_admissibility",
                subject=instance,
                value=0.0 if run == routing.rendering else 1.0,
                tolerance=0.0,
            )
            if check.result == "fail":
                reason = f"selection_mismatch(run={run or 'unclaimed'}, state={routing.rendering})"
                check = replace(check, reason=reason)
            found.append(replace(check, near_threshold=routing.near_threshold))
        declared = {f"{instance}:{form}" for instance, form in self.selection}
        for coordinate, subject, _ in self.e.claimed:
            if coordinate == zero_flow.COORDINATE and subject not in declared:
                instance, _, form = subject.partition(":")
                check_id = f"phase_admissibility.{instance}.{zero_flow.COORDINATE}.{form}"
            elif coordinate == _ROUTING and subject not in self.routing:
                check_id = f"phase_admissibility.{subject}.{_ROUTING}"
            else:
                continue
            check = evaluated(
                id=check_id,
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
        if self._energy_units is None:
            self._energy_units = self._build_energy_units()
        return self._energy_units

    def _build_energy_units(self) -> list[UnitEnergy]:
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
        if self._energy_by_unit is None:
            # first match wins, as the scan it replaces
            self._energy_by_unit = {}
            for entry in self.energy_units():
                self._energy_by_unit.setdefault(entry.unit, entry)
        unit = self._energy_by_unit.get(instance)
        if unit is None:
            return None
        return energy_tolerance(
            self.e.energy,
            unit.duties,
            unit.works,
            [s.mass_flow for s in (*unit.inlets, *unit.outlets)],
        )

    # -- (5), (6): the verifier's own points --

    def point_checks(self) -> tuple[list[CheckResult], list[CheckResult]]:
        model, provider = self.e.fresh_material()
        entries = {
            p.point_id: p for p in (self.e.phase_report.points if self.e.phase_report else ())
        }
        context = EvaluationContext(self.e.method_id, provider.describe().data_sha256)
        found: list[CheckResult] = []
        asleep: set[str] = set()
        for point, (spec, variables) in self.e.points.items():
            values = self.inputs(point)
            count = len(values) - 2
            entry = entries.get(point)
            if _dormant(values[:count]):
                asleep.add(point)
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
                    _PHASE_OUTPUTS
                    if "s" in provider.describe().properties
                    else _PHASE_OUTPUTS_NO_S,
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
        if self.e.phase_report is not None:
            found.append(_reconciled(entries.keys(), self.e.points.keys(), asleep))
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
        if self._molar_masses is None:
            # first match wins, as the scan it replaces
            self._molar_masses = {}
            for stream in self.e.streams:
                self._molar_masses.setdefault(tuple(stream.amounts), stream.molar_masses)
        try:
            return self._molar_masses[tuple(amounts)]
        except KeyError:
            raise ValueError(f"no connection carries the amounts {amounts}") from None

    # -- (7): the units' one-sided checks --

    def unit_checks(self) -> list[CheckResult]:
        # Sheet §4.8 per machine: the sign s of the pressure rise and work (P_spec - P_I and W
        # have sign s, else the excess fails) and the inlet phase that is inadmissible; the
        # pump and compressor F6-W5b3's (DECISION F6-W5b3-5)
        machines = {_TURBINE: (-1.0, "LIQUID"), "std.compressor": (1.0, "LIQUID")}
        machines["std.pump"] = (1.0, "VAPOR")
        found: list[CheckResult] = []
        single: bool | None = None
        for unit in self.e.units:
            if unit.model_id not in machines:
                continue
            if single is None:
                # Sheet §4.8, batch ruling 12 (review X08 F-1): under `single` no character
                # test; the method's own `description.fluid_model` decides
                single = self.e.fresh_material()[1].describe_method().fluid_model == "single"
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
            if single:
                found.append(
                    dormant(
                        id=check_id,
                        category="phase_admissibility",
                        subject=name,
                        reason="single fluid model: no character test (sheet §4.8)",
                    )
                )
                continue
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


def _reconciled(
    reported: Iterable[str], compiled: Iterable[str], asleep: Iterable[str]
) -> CheckResult:
    """ADR 0064 Amendment VR (D7, ruling VR §3.2): `phase_admissibility.phase_report`, the count
    of the report's entries for a point not compiled (`unknown`) or dormant in `x` (`dormant`),
    at tolerance 0; on failure the reason lists both sets, each sorted by UTF-8 bytes."""
    ids = set(reported)
    unknown = ids - set(compiled)
    vanished = ids & set(asleep)
    check = evaluated(
        id="phase_admissibility.phase_report",
        category="phase_admissibility",
        subject="phase_report",
        value=float(len(unknown) + len(vanished)),
        tolerance=0.0,
    )
    if check.result == "pass":
        return check

    def listed(found: set[str]) -> str:
        return ", ".join(sorted(found, key=lambda point: point.encode("utf-8")))

    return replace(
        check,
        reason=(
            f"unreconciled phase_report entries: unknown [{listed(unknown)}], "
            f"dormant [{listed(vanished)}]"
        ),
    )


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
