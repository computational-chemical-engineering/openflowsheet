"""The parts of the verifier's `FreshCompile` and evidence that the compiled route reads off its
own topology (LINE07-slice D-S6): the fresh compile's record, the second compile of a revision with
parameter sinks (`verify/v2_sink.py`) and the connections as written."""

from __future__ import annotations

import copy
from collections.abc import Mapping, Sequence
from dataclasses import replace
from typing import Any

from openflowsheet.compile.casadi_backend import compile_problem
from openflowsheet.revision_v2 import RevisionV2
from openflowsheet.units_v2.compile import CompiledUnitsV2, UnitToCompile
from openflowsheet.units_v2.signals import SignalRow
from openflowsheet.verify.v2_certificate import FreshCompile
from openflowsheet.verify.v2_sink import Pin

__all__ = ["connection_documents", "fresh_record", "pinned_record", "routed_enthalpy", "unsunk"]


def routed_enthalpy(units: Sequence[UnitToCompile]) -> dict[str, dict[str, str]]:
    """Each routed instance's routed enthalpy rows, port -> compiled row id, from its unit's
    `routed_enthalpy_rows` (the verifier's `FreshCompile.routed_enthalpy`)."""
    return {
        u.binding.instance: {port: f"{u.binding.instance}.{row}" for port, row in found.items()}
        for u in units
        if (found := getattr(u.model, "routed_enthalpy_rows", None))
    }


def fresh_record(
    compiled: CompiledUnitsV2, units: Sequence[UnitToCompile], forms: Mapping[tuple[str, str], Any]
) -> FreshCompile:
    """`compiled` with its backend, its forms' triggers and its routed enthalpy rows."""
    triggers = {key: form.trigger for key, form in forms.items()}
    return FreshCompile(compiled, compile_problem(compiled.spec), triggers, routed_enthalpy(units))


def unsunk(signals: Sequence[SignalRow], pinned: Mapping[str, Pin]) -> tuple[SignalRow, ...]:
    """`signals` with the sinks of the connections in `pinned` removed."""
    return tuple(replace(s, sink=None) if s.id in pinned else s for s in signals)


def pinned_record(
    compiled: CompiledUnitsV2,
    units: Sequence[UnitToCompile],
    forms: Mapping[tuple[str, str], Any],
    pinned: Mapping[str, Pin],
) -> FreshCompile:
    """`fresh_record` of `compiled` (on `unsunk` signals) with each pin's parameter at its value."""
    parameters = {**compiled.spec.parameters, **dict(pinned.values())}
    spec = replace(compiled.spec, parameters=parameters)
    return fresh_record(replace(compiled, spec=spec), units, forms)


def connection_documents(revision: RevisionV2, kind: str) -> tuple[dict[str, Any], ...]:
    """The revision's connections of `kind` as written (`V2Evidence.signals`, `.energies`; ADR
    0065 D10)."""
    connections = revision.document["connections"]
    return tuple(copy.deepcopy(c) for c in connections if c["kind"] == kind)
