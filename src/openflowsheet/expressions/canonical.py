"""The canonical form of an expression document (ADR 0065 D12, ADR 0002 D3).

No reordering, folding or simplification: `to_document` writes the AST back node for node, `args`
in their order, and the bytes are ADR 0002's canonical JSON (keys sorted, numbers in their
canonical spelling). Two documents that differ only in key order have the same bytes; two that
differ in operand order do not, so `expression_sha256` pins the floating-point evaluation order.
"""

from __future__ import annotations

from typing import Any

from openflowsheet.canonical import canonical_json, document_sha256
from openflowsheet.expressions.grammar import (
    EXPRESSION_FORMAT,
    Constant,
    Document,
    Node,
    Operation,
    Output,
    Parameter,
    Regime,
    Variable,
)

__all__ = ["canonical_bytes", "expression_sha256", "to_document"]


def to_document(document: Document) -> dict[str, Any]:
    """The JSON document of the AST, node for node."""
    return {
        "expression_format": EXPRESSION_FORMAT,
        "quantity_kind": document.quantity_kind,
        "body": _node(document.body),
    }


def canonical_bytes(document: Document) -> bytes:
    return canonical_json(to_document(document))


def expression_sha256(document: Document) -> str:
    """`document_sha256` of the canonical form."""
    return document_sha256(to_document(document))


def _node(node: Node) -> dict[str, Any]:
    match node:
        case Constant(value=value):
            return {"c": value}
        case Variable(name=name):
            return {"v": name}
        case Parameter(name=name):
            return {"p": name}
        case Output():
            return _output(node)
        case Operation(op=op, args=args):
            return {"op": op, "args": [_node(arg) for arg in args]}
        case Regime(coordinate=coordinate, cases=cases):
            return {"regime": coordinate, "cases": {value: _node(case) for value, case in cases}}


def _output(node: Output) -> dict[str, Any]:
    found: dict[str, Any] = {"q": node.q, "at": node.at}
    if node.phase is not None:
        found["phase"] = node.phase
    if node.weighted:
        found["weighted"] = True
    return found
