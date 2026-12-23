"""Each node's quantity kind and dimension (ADR 0065 D12; ADR 0001 D1.2 exponent vectors).

`check` infers, bottom up, the dimension of every node, and its kind where one follows: a leaf's
from the `Scope`, `add`/`sub` by `units.combine_kinds` (`None` where it defines none), `neg` its
operand's (`None` for a `temperature`: an absolute temperature negated is not one), a `regime` its
cases' common kind, `exp`/`log` `dimensionless`, every other node `None`. It
refuses `expression_dimension_mismatch(<pointer>, <expected>, <found>)` at the node that breaks a
rule, the dimensions written as their exponent lists:

- an `exp` or `log` argument that is not dimensionless (D12);
- `add`/`sub` operands of unequal dimension (D12), at the first operand that differs from the
  first;
- `regime` cases of unequal dimension, at the first case that differs from the first;
- the body's dimension not the declared `quantity_kind`'s, at `/body`;
- a `sqrt` of odd exponents, a `pow` exponent that is not dimensionless, and a dimensioned `pow`
  base whose exponent is not a constant giving integral exponents: D1.2's vectors are integral
  (DECISION F6-WO3-3).

Of the kinds it refuses ADR 0001 D1.3's two undefined operations only, `temperature + temperature`
and `temperature_difference - temperature`, as `expression_kind_mismatch(<pointer>,
temperature_difference, temperature)` at the right operand (L07-SPEC1 EX-R2, EX-R3); any other two
kinds of equal dimension combine (`heat_rate + power`).

A constant is dimensionless: the grammar gives it no unit, so a dimensioned constant is a
parameter (DECISION F6-WO3-3). A name the `Scope` does not hold, a kind `units.dimension_of` does
not know, a `regime` coordinate not declared or a case value not among its values is
`expression_invalid(<pointer>)`.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from openflowsheet.expressions.grammar import (
    Constant,
    Document,
    ExpressionRefusedError,
    Node,
    Operation,
    Output,
    Parameter,
    Regime,
    Variable,
    invalid,
)
from openflowsheet.registry.tokens import Coded
from openflowsheet.units import UnknownKindError, combine_kinds, dimension_of

__all__ = ["Quantity", "Scope", "check"]

type Dimension = tuple[int, ...]

_NONE: Dimension = (0,) * 7

#: ADR 0001 D1.3's undefined operations. Each has a `temperature` on the right where only a
#: `temperature_difference` is defined.
_UNDEFINED = frozenset(
    {("temperature", "add", "temperature"), ("temperature_difference", "sub", "temperature")}
)


@dataclass(frozen=True)
class Scope:
    """What a use binds an expression's names to: the quantity kind of each variable and
    parameter, of each state-point output `(at, q)` read raw, of each point's amount (a
    `weighted` read is `n_p · o_p`, D6), and each discrete coordinate's values."""

    variables: Mapping[str, str]
    parameters: Mapping[str, str]
    outputs: Mapping[tuple[str, str], str]
    amounts: Mapping[str, str]
    regimes: Mapping[str, frozenset[str]]


@dataclass(frozen=True)
class Quantity:
    kind: str | None
    dimension: Dimension


def check(document: Document, scope: Scope) -> dict[str, Quantity]:
    """Every node's quantity by pointer; `ExpressionRefusedError` at the first rule broken
    (operands before their node, in document order)."""
    found: dict[str, Quantity] = {}
    body = _infer(document.body, scope, found)
    declared = _dimension(document.quantity_kind, "/quantity_kind")
    if body.dimension != declared:
        raise mismatch("/body", declared, body.dimension)
    return found


def mismatch(pointer: str, expected: Dimension | str, found: Dimension) -> ExpressionRefusedError:
    return ExpressionRefusedError(
        Coded(
            "expression_dimension_mismatch",
            {"pointer": pointer, "expected": _text(expected), "found": _text(found)},
        )
    )


def _kind_mismatch(pointer: str) -> ExpressionRefusedError:
    return ExpressionRefusedError(
        Coded(
            "expression_kind_mismatch",
            {"pointer": pointer, "expected": "temperature_difference", "found": "temperature"},
        )
    )


def _text(dimension: Dimension | str) -> str:
    if isinstance(dimension, str):
        return dimension
    return "[" + ",".join(str(e) for e in dimension) + "]"


def _dimension(kind: str, pointer: str) -> Dimension:
    try:
        return dimension_of(kind)
    except UnknownKindError:
        raise invalid(pointer) from None


def _kind(names: Mapping[Any, str], key: object, at: str) -> str:
    kind = names.get(key)
    if kind is None:
        raise invalid(at)
    return kind


def _infer(node: Node, scope: Scope, found: dict[str, Quantity]) -> Quantity:
    match node:
        case Constant():
            quantity = Quantity("dimensionless", _NONE)
        case Variable(name=name, pointer=at):
            kind = _kind(scope.variables, name, at)
            quantity = Quantity(kind, _dimension(kind, at))
        case Parameter(name=name, pointer=at):
            kind = _kind(scope.parameters, name, at)
            quantity = Quantity(kind, _dimension(kind, at))
        case Output():
            quantity = _output(node, scope)
        case Operation():
            args = [_infer(arg, scope, found) for arg in node.args]
            quantity = _operation(node, args)
        case Regime():
            quantity = _regime(node, scope, found)
    found[node.pointer] = quantity
    return quantity


def _output(node: Output, scope: Scope) -> Quantity:
    kind = _kind(scope.outputs, (node.at, node.q), node.pointer)
    dimension = _dimension(kind, node.pointer)
    if not node.weighted:
        return Quantity(kind, dimension)
    amount = _dimension(_kind(scope.amounts, node.at, node.pointer), node.pointer)
    return Quantity(None, tuple(a + b for a, b in zip(dimension, amount, strict=True)))


def _operation(node: Operation, args: Sequence[Quantity]) -> Quantity:
    match node.op:
        case "add" | "sub":
            return _additive(node, args)
        case "mul":
            return Quantity(None, tuple(map(sum, zip(*(q.dimension for q in args), strict=True))))
        case "div":
            left, right = args
            return Quantity(
                None, tuple(a - b for a, b in zip(left.dimension, right.dimension, strict=True))
            )
        case "neg":
            return Quantity(None, args[0].dimension) if args[0].kind == "temperature" else args[0]
        case "exp" | "log":
            if args[0].dimension != _NONE:
                raise mismatch(node.args[0].pointer, _NONE, args[0].dimension)
            return Quantity("dimensionless", _NONE)
        case "sqrt":
            return Quantity(None, _scaled(node, args[0].dimension, 0.5, "even exponents"))
    return _power(node, args)


def _additive(node: Operation, args: Sequence[Quantity]) -> Quantity:
    first = args[0]
    kind = first.kind
    for arg, quantity in zip(node.args[1:], args[1:], strict=True):
        if quantity.dimension != first.dimension:
            raise mismatch(arg.pointer, first.dimension, quantity.dimension)
        if (kind, node.op, quantity.kind) in _UNDEFINED:
            raise _kind_mismatch(arg.pointer)
        kind = _combined(kind, "+" if node.op == "add" else "-", quantity.kind)
    return Quantity(kind, first.dimension)


def _combined(left: str | None, operator: str, right: str | None) -> str | None:
    if left is None or right is None:
        return None
    try:
        return combine_kinds(left, operator, right)
    except ValueError:
        return None


def _power(node: Operation, args: Sequence[Quantity]) -> Quantity:
    base, exponent = args
    if exponent.dimension != _NONE:
        raise mismatch(node.args[1].pointer, _NONE, exponent.dimension)
    if base.dimension == _NONE:
        return Quantity("dimensionless", _NONE)
    power = node.args[1]
    if not isinstance(power, Constant):
        raise mismatch(node.args[0].pointer, _NONE, base.dimension)
    return Quantity(None, _scaled(node, base.dimension, power.value, "integral exponents"))


def _scaled(node: Operation, dimension: Dimension, factor: float, rule: str) -> Dimension:
    scaled = [e * factor for e in dimension]
    if not all(s.is_integer() for s in scaled):
        raise mismatch(node.args[0].pointer, rule, dimension)
    return tuple(int(s) for s in scaled)


def _regime(node: Regime, scope: Scope, found: dict[str, Quantity]) -> Quantity:
    values = scope.regimes.get(node.coordinate)
    if values is None:
        raise invalid(node.pointer)
    quantities = []
    for value, case in node.cases:
        if value not in values:
            raise invalid(case.pointer)
        quantities.append(_infer(case, scope, found))
    first = quantities[0]
    kind = first.kind
    for (_, case), quantity in zip(node.cases[1:], quantities[1:], strict=True):
        if quantity.dimension != first.dimension:
            raise mismatch(case.pointer, first.dimension, quantity.dimension)
        kind = kind if quantity.kind == kind else None
    return Quantity(kind, first.dimension)
