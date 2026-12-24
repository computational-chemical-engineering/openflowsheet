"""The verifier's evaluator of an expression document (ADR 0065 D12): plain Python floats.

It imports neither `openflowsheet.compile` nor `openflowsheet.expressions.compile`, so the
verifier's re-evaluation shares no code with the row the solver ran
(`tests/f6/test_expressions.py` proves the import closure). It walks the AST in the document's
order (`add` and `mul` left to right as written) with `math.exp`, `math.log`, `math.sqrt` and
`math.pow`; it agrees with the compiled row to rounding (E-F6-12: 1e-14 relative), not bit for
bit.

**Domain.** A node whose value is not a finite float is a domain violation: `log` of a value
`<= 0`, `sqrt` of a negative, a division by zero, an `exp` or `pow` that overflows or a `pow`
outside its domain, an overflow anywhere. `evaluate` raises `ExpressionDomainError`, the
evaluator's `compile.spec.DomainError`: its `status` is the `EvaluationStatus` the compiled problem
reports for the same state, `invalid_trial_state` (CasADi's residual is then non-finite), and a
verifier maps it there (DECISION F6-WO3-4).
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any, ClassVar

from openflowsheet.expressions.grammar import (
    Constant,
    Document,
    Node,
    Operation,
    Output,
    Parameter,
    Regime,
    Variable,
    invalid,
)

__all__ = ["ExpressionDomainError", "Values", "evaluate"]


class ExpressionDomainError(ValueError):
    """A node evaluated outside its domain: an invalid trial state, never a value."""

    status: ClassVar[str] = "invalid_trial_state"


@dataclass(frozen=True)
class Values:
    """The floats a document's names read: variables and parameters by name; raw state-point
    outputs by `(at, q, phase)` (`phase` `None` for a point-level output), each slot's amount
    `n_p` by `(at, phase)`; each discrete coordinate's value."""

    variables: Mapping[str, float]
    parameters: Mapping[str, float]
    outputs: Mapping[tuple[str, str, str | None], float]
    amounts: Mapping[tuple[str, str], float]
    regimes: Mapping[str, str]


_FUNCTIONS: dict[str, Callable[..., float]] = {
    "sub": lambda left, right: left - right,
    "div": lambda left, right: left / right,
    "pow": math.pow,
    "neg": lambda value: -value,
    "exp": math.exp,
    "log": math.log,
    "sqrt": math.sqrt,
}


def evaluate(document: Document, values: Values) -> float:
    """The value of `document`'s body at `values`."""
    return _value(document.body, values)


def _read(found: Mapping[Any, float], key: object, pointer: str) -> float:
    value = found.get(key)
    if value is None:
        raise invalid(pointer)
    return value


def _value(node: Node, values: Values) -> float:
    match node:
        case Constant(value=value):
            return value
        case Variable(name=name, pointer=pointer):
            return _read(values.variables, name, pointer)
        case Parameter(name=name, pointer=pointer):
            return _read(values.parameters, name, pointer)
        case Output():
            return _output(node, values)
        case Operation():
            return _operation(node, values)
        case Regime(coordinate=coordinate, cases=cases, pointer=pointer):
            value_held = values.regimes.get(coordinate)
            held = None if value_held is None else dict(cases).get(value_held)
            if held is None:
                raise invalid(pointer)
            return _value(held, values)


def _output(node: Output, values: Values) -> float:
    raw = _read(values.outputs, (node.at, node.q, node.phase), node.pointer)
    if not node.weighted or node.phase is None:
        return raw
    return _finite(node, _read(values.amounts, (node.at, node.phase), node.pointer) * raw)


def _operation(node: Operation, values: Values) -> float:
    args = [_value(arg, values) for arg in node.args]
    if node.op in ("add", "mul"):
        total = args[0]
        for term in args[1:]:
            total = _finite(node, total + term if node.op == "add" else total * term)
        return total
    try:
        result = _FUNCTIONS[node.op](*args)
    except (ArithmeticError, ValueError):
        raise ExpressionDomainError(f"{node.pointer}: {node.op} outside its domain") from None
    return _finite(node, result)


def _finite(node: Node, value: float) -> float:
    if not math.isfinite(value):
        raise ExpressionDomainError(f"{node.pointer}: non-finite value")
    return value
