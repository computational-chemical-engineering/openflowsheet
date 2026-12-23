"""An expression document as a row builder (ADR 0065 D12).

`compile_row` returns a `RowBuilder`-compatible `(x, o, p, a)` callable that builds the expression
exactly as a hand-written row builds it: the backend's operators (`+`, `-`, `*`, `/`, `**`, unary
`-`) and the `Algebra`'s `a.exp`, `a.log`, `a.sqrt`, in the document's order (`add` and `mul` fold
left to right as written: `((t0 + t1) + t2)`). A constant is its Python float; a state-point output
is read through D6's handle `o.point(at)`. Nothing is reordered, folded or simplified, so on the
same backend the compiled row and a hand-written row in the same operation order are the same
expression graph, value and Jacobian bit for bit (E-F6-12).

The names a document uses are bound by the caller (`RowNames`): each `v` to a variable id (a key of
`x`), each `p` to a parameter id (a key of `p`), each `regime` coordinate to its value at this
opening, known when the row is built; a `regime` node is replaced by its case then. A name not
bound, or a value with no case, is `expression_invalid(<pointer>)`. A domain violation is the
backend's, as for a hand-written row: CasADi returns a non-finite residual, which the compiled
problem reports `invalid_trial_state`; `FloatAlgebra` raises `ValueError`.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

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

__all__ = ["Builder", "RowNames", "compile_row"]

#: `compile.spec.RowBuilder`'s shape, restated: this package does not import the compiler.
type Builder = Callable[[Mapping[str, Any], Mapping[str, Any], Mapping[str, Any], Any], Any]

_BINARY: dict[str, Callable[[Any, Any], Any]] = {
    "sub": lambda left, right: left - right,
    "div": lambda left, right: left / right,
    "pow": lambda left, right: left**right,
}


@dataclass(frozen=True)
class RowNames:
    """The ids a row's names bind to, and the discrete coordinates' values at this opening."""

    variables: Mapping[str, str]
    parameters: Mapping[str, str]
    regimes: Mapping[str, str]


def compile_row(document: Document, names: RowNames) -> Builder:
    """The row builder of `document`'s body under `names`."""
    return _build(document.body, names)


def _bound(names: Mapping[str, str], name: str, pointer: str) -> str:
    found = names.get(name)
    if found is None:
        raise invalid(pointer)
    return found


def _build(node: Node, names: RowNames) -> Builder:
    match node:
        case Constant(value=value):
            return lambda x, o, p, a: value
        case Variable(name=name, pointer=pointer):
            key = _bound(names.variables, name, pointer)
            return lambda x, o, p, a: x[key]
        case Parameter(name=name, pointer=pointer):
            key = _bound(names.parameters, name, pointer)
            return lambda x, o, p, a: p[key]
        case Output():
            return _output(node)
        case Operation():
            return _operation(node.op, [_build(arg, names) for arg in node.args])
        case Regime(coordinate=coordinate, cases=cases, pointer=pointer):
            held = dict(cases).get(_bound(names.regimes, coordinate, pointer))
            if held is None:
                raise invalid(pointer)
            return _build(held, names)


def _output(node: Output) -> Builder:
    q, at, phase = node.q, node.at, node.phase

    def read(x: Mapping[str, Any], o: Mapping[str, Any], p: Mapping[str, Any], a: Any) -> Any:
        point = getattr(o, "point", None)
        if point is None:
            raise TypeError("a state-point output is read only in a row the v2 compiler lowered")
        handle = point(at)
        if phase is None:
            return handle.point_output(q)
        if node.weighted:
            return handle.amount_weighted(q, phase)
        return handle.raw(q, phase)

    return read


def _operation(op: str, args: Sequence[Builder]) -> Builder:
    if op in ("add", "mul"):
        return _fold(op, args)
    if op in _BINARY:
        left, right = args
        apply = _BINARY[op]
        return lambda x, o, p, a: apply(left(x, o, p, a), right(x, o, p, a))
    (only,) = args
    if op == "neg":
        return lambda x, o, p, a: -only(x, o, p, a)
    return lambda x, o, p, a: getattr(a, op)(only(x, o, p, a))


def _fold(op: str, args: Sequence[Builder]) -> Builder:
    first, *rest = args
    add = op == "add"

    def fold(x: Mapping[str, Any], o: Mapping[str, Any], p: Mapping[str, Any], a: Any) -> Any:
        total = first(x, o, p, a)
        for term in rest:
            total = total + term(x, o, p, a) if add else total * term(x, o, p, a)
        return total

    return fold
