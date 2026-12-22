"""Expression documents (ADR 0065 D12): a JSON form of a residual row, a controller law or a
report quantity, kept as written.

This layer was introduced by package F6 (ADR 0065 D12, F6-WO3).

- `grammar`: D12's grammar as an AST of frozen nodes, each with its JSON pointer; `parse` checks a
  document against `schemas/expression.schema.json` and refuses `expression_invalid(<pointer>)`.
- `canonical`: the canonical form (no reordering, folding or simplification; the document's
  `document_sha256` pins the floating-point evaluation order).
- `dimensions`: each node's quantity kind and dimension (ADR 0001 D1.2), refused
  `expression_dimension_mismatch(<pointer>)` or, for ADR 0001 D1.3's two undefined temperature
  operations, `expression_kind_mismatch(<pointer>)`.
- `compile`: a `RowBuilder`-compatible `(x, o, p, a)` callable that builds the expression with the
  backend's operators and the `Algebra`'s `exp`, `log`, `sqrt`, as a hand-written row does.
- `evaluate`: the verifier's own evaluator on plain Python floats. It imports neither
  `openflowsheet.compile` nor `expressions.compile` (D12), so this module imports no submodule:
  importing the package never loads the compiler.

The *uses* of expression documents (unit rows, controller laws, kinetics, events, reports) are
`preview` and are not built here; `content_hash` and the structure-v2 `sources` take documents only
once a use holds them.
"""
