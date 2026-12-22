"""ADR 0065 D12's grammar as an AST, and `parse`.

```
document := {expression_format: "openflowsheet-expression-v1", quantity_kind, body: expr}
expr := {c: <finite float>} | {v: <field>[index]} | {p: <parameter name>}
      | {q: <vocabulary item>, at: <point>, phase?: <rendering>, weighted?: true}
      | {op: "add"|"mul", args: [expr, expr, ...]}
      | {op: "sub"|"div"|"pow", args: [expr, expr]} | {op: "neg"|"exp"|"log"|"sqrt", args: [expr]}
      | {regime: <discrete coordinate id>, cases: {<value>: expr}}
```

Every node carries its RFC 6901 pointer into the document, so a refusal names the node. `parse`
keeps the document as written: `args` in their order, `cases` in the document's order, a constant
as its binary64 (`-0.0` read as `+0.0`, ADR 0001 D1.5, the value its canonical spelling `0` reads
back as; DECISION F6-WO3-2).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Final

from openflowsheet.canonical import first_noncanonical
from openflowsheet.registry.tokens import Coded
from openflowsheet.schema_check import DocumentSchemaError, validate_document

__all__ = [
    "EXPRESSION_FORMAT",
    "SCHEMA",
    "Constant",
    "Document",
    "ExpressionRefusedError",
    "Node",
    "Operation",
    "Output",
    "Parameter",
    "Regime",
    "Variable",
    "parse",
]

SCHEMA: Final = "expression.schema.json"
EXPRESSION_FORMAT: Final = "openflowsheet-expression-v1"


class ExpressionRefusedError(ValueError):
    """An expression document refused with a typed code: `expression_invalid(<pointer>)`,
    `expression_dimension_mismatch(<pointer>, <expected>, <found>)` or
    `expression_kind_mismatch(<pointer>, <expected>, <found>)`."""

    def __init__(self, coded: Coded) -> None:
        super().__init__(f"{coded.code}({', '.join(coded.params.values())})")
        self.coded = coded


def invalid(pointer: str) -> ExpressionRefusedError:
    return ExpressionRefusedError(Coded("expression_invalid", {"pointer": pointer}))


@dataclass(frozen=True)
class Constant:
    value: float
    pointer: str


@dataclass(frozen=True)
class Variable:
    """A unit-local variable `<field>[index]` (D4's grammar, read by name)."""

    name: str
    pointer: str


@dataclass(frozen=True)
class Parameter:
    name: str
    pointer: str


@dataclass(frozen=True)
class Output:
    """A state-point output through D6's accessors: `point_output(q)` without a phase,
    `raw(q, phase)` with one, `amount_weighted(q, phase)` when `weighted`."""

    q: str
    at: str
    phase: str | None
    weighted: bool
    pointer: str


@dataclass(frozen=True)
class Operation:
    op: str
    args: tuple[Node, ...]
    pointer: str


@dataclass(frozen=True)
class Regime:
    """Piecewise only through a declared discrete coordinate (E01 D3): `cases` value -> node, in
    the document's order."""

    coordinate: str
    cases: tuple[tuple[str, Node], ...]
    pointer: str


type Node = Constant | Variable | Parameter | Output | Operation | Regime


@dataclass(frozen=True)
class Document:
    quantity_kind: str
    body: Node


def parse(document: Mapping[str, Any]) -> Document:
    """The AST of `document`, or `ExpressionRefusedError` (`expression_invalid`) at the first
    schema error or non-canonical node."""
    try:
        validate_document(SCHEMA, document)
    except DocumentSchemaError as error:
        raise invalid(error.pointer) from error
    found = first_noncanonical(document)
    if found is not None:
        raise invalid(found)
    return Document(document["quantity_kind"], _node(document["body"], "/body"))


def _node(item: Mapping[str, Any], pointer: str) -> Node:
    if "c" in item:
        value = float(item["c"])
        return Constant(0.0 if value == 0.0 else value, pointer)
    if "v" in item:
        return Variable(item["v"], pointer)
    if "p" in item:
        return Parameter(item["p"], pointer)
    if "q" in item:
        return Output(
            item["q"], item["at"], item.get("phase"), item.get("weighted", False), pointer
        )
    if "op" in item:
        args = tuple(_node(arg, f"{pointer}/args/{i}") for i, arg in enumerate(item["args"]))
        return Operation(item["op"], args, pointer)
    cases = tuple(
        (value, _node(case, f"{pointer}/cases/{_escape(value)}"))
        for value, case in item["cases"].items()
    )
    return Regime(item["regime"], cases, pointer)


def _escape(token: str) -> str:
    return token.replace("~", "~0").replace("/", "~1")
