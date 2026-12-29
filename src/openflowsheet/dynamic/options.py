"""The options of a run of kind `transient` (ADR 0083 D4; `docs/design/TX-design.md` section 4).

`options_of` reads the document against `schemas/transient-options.schema.json`, which holds the
ranges and the defaults. With a problem the options give the weights of its columns (`norm_of`,
`flowsheet_norm`), and with a `TransientPolicy` the settings of the corrector and of the control:
what is no option comes from there.

The absolute tolerance of a column is the one of `atol_columns`, else that of its kind in `atol`,
else `default_atol`. A name that is no column, or a kind that no column has, is refused
`tolerance_target_unknown(<name>)`; a document outside the schema, or a number that is not finite,
`schema_invalid(<pointer>)`.
"""

from __future__ import annotations

import json
import math
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final

import numpy as np

from openflowsheet.dynamic.control import ControlSettings
from openflowsheet.dynamic.row_corrector import RowCorrectorSettings
from openflowsheet.dynamic.schema_findings import judged
from openflowsheet.dynamic.weights import WeightedNorm, blocks_of
from openflowsheet.registry.tokens import Coded
from openflowsheet.schema_check import SCHEMA_DIR, DocumentSchemaError
from openflowsheet.units_v2.binding import owner_of

if TYPE_CHECKING:
    import numpy.typing as npt

    from openflowsheet.orchestrator.dynamic_policy import TransientPolicy
    from openflowsheet.phase.compiled_problem import CompiledProblem

__all__ = [
    "OptionsRefusedError",
    "TransientOptions",
    "control_settings",
    "corrector_settings",
    "default_atol",
    "flowsheet_norm",
    "norm_of",
    "options_of",
]

SCHEMA: Final = "transient-options.schema.json"


class OptionsRefusedError(ValueError):
    """An option document refused: each `Coded` with the pointer it is about."""

    def __init__(self, refusals: Sequence[tuple[Coded, str]], why: str = "") -> None:
        found = "; ".join(f"{c.code}({', '.join(c.params.values())}) at {p}" for c, p in refusals)
        super().__init__(f"{found}: {why}" if why else found)
        self.refusals = tuple(refusals)


@dataclass(frozen=True, slots=True)
class TransientOptions:
    """The document with its defaults filled in."""

    rtol: float
    atol: Mapping[str, float]
    atol_columns: Mapping[str, float]
    max_order: int
    h_max: float | None
    h_initial: float | None
    max_steps: int
    checkpoint_every: int


def _defaults() -> dict[str, Any]:
    schema = json.loads((SCHEMA_DIR / SCHEMA).read_text(encoding="utf-8"))
    return {name: member["default"] for name, member in schema["properties"].items()}


def options_of(document: Mapping[str, Any]) -> TransientOptions:
    """Raises `OptionsRefusedError` with `schema_invalid`."""
    try:
        judged(SCHEMA, document)
    except DocumentSchemaError as error:
        raise OptionsRefusedError([_schema(error.pointer, error.message)], error.message) from error
    unbounded = [_schema(pointer, "a finite number") for pointer in _not_finite(document)]
    if unbounded:
        raise OptionsRefusedError(unbounded, "a number is not finite")
    given = _defaults() | dict(document)
    counts = {name: int(given[name]) for name in ("max_order", "max_steps", "checkpoint_every")}
    return TransientOptions(**given | counts)


def _schema(pointer: str, rule: str) -> tuple[Coded, str]:
    return Coded("schema_invalid", {"pointer": pointer, "rule": rule}), pointer


def _not_finite(document: Mapping[str, Any]) -> Iterator[str]:
    """The schema's bounds let a NaN pass, and an open range an infinity."""
    for name, value in document.items():
        given = _named(name, value) if isinstance(value, Mapping) else [("", f"/{name}", value)]
        for _, pointer, number in given:
            if number is not None and not math.isfinite(number):
                yield pointer


def _named(member: str, given: Mapping[str, float]) -> Iterator[tuple[str, str, float]]:
    """(name, pointer, value) of each entry of `atol` or `atol_columns`; a variable id has a `~`,
    which RFC 6901 escapes."""
    for name, value in given.items():
        yield name, f"/{member}/{name.replace('~', '~0').replace('/', '~1')}", value


# -- the weights -----------------------------------------------------------------------------------


def default_atol(rtol: float, nominal: float) -> float:
    """The absolute tolerance of a column that the options do not name; `nominal` is the policy's of
    its kind."""
    return rtol * nominal


def norm_of(
    options: TransientOptions,
    problem: CompiledProblem,
    kinds: Mapping[str, str],
    blocks: npt.NDArray[np.int64] | None = None,
) -> WeightedNorm:
    """The norm over the columns of `problem`; `kinds` is the kind of each of them, whose nominal
    is the column's scale. Raises `OptionsRefusedError` with every `tolerance_target_unknown`."""
    columns = problem.variable_ids
    held = {"atol": {kinds.get(column, "") for column in columns}, "atol_columns": {*columns}}
    unknown = [
        (Coded("tolerance_target_unknown", {"name": name, "member": member}), pointer)
        for member, given in (("atol", options.atol), ("atol_columns", options.atol_columns))
        for name, pointer, _ in _named(member, given)
        if name not in held[member]
    ]
    if unknown:
        raise OptionsRefusedError(unknown)

    def absolute(column: str) -> float:
        if column in options.atol_columns:
            return options.atol_columns[column]
        kind = kinds.get(column, "")
        if kind in options.atol:
            return options.atol[kind]
        return default_atol(options.rtol, problem.scaling.column[column])

    atol = np.array([absolute(column) for column in columns], dtype=np.float64)
    return WeightedNorm(options.rtol, atol, blocks)


def flowsheet_norm(
    options: TransientOptions, problem: Any, revision: Mapping[str, Any]
) -> WeightedNorm:
    """`norm_of` a bound flowsheet with a block per unit instance (2.2). `revision` is the document
    as compiled (`DynamicBinding.revision`). The signals that leave no instance, those of a probe,
    are one block."""
    leaves = {c["id"]: c["from"].get("instance", "") for c in revision["connections"]}
    blocks = blocks_of(problem.variable_ids, owner_of, leaves)
    return norm_of(options, problem, problem.topology.kinds, blocks)


# -- the settings ----------------------------------------------------------------------------------


def corrector_settings(norm: WeightedNorm, policy: TransientPolicy) -> RowCorrectorSettings:
    return RowCorrectorSettings(norm, policy.integrator.corrector, policy.event_noise.at(norm.rtol))


def control_settings(
    options: TransientOptions, norm: WeightedNorm, policy: TransientPolicy
) -> ControlSettings:
    """Without `h_max` the next stop is the only limit of a length."""
    return ControlSettings(
        norm,
        policy.integrator.steps,
        max_order=options.max_order,
        max_steps=options.max_steps,
        h_max=math.inf if options.h_max is None else options.h_max,
        h_initial=options.h_initial,
    )
