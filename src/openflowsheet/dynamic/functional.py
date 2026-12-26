"""Functional programs: quantities computed from a problem's state, its parameters and the time,
outside its residual (ADR 0066 D9; `schemas/functional-program.schema.json`).

A program is data. Its outputs are expression documents (ADR 0065 D12) named by SHA-256, or the
built-in `time`; `names` binds the names the expressions use to ids of the main problem. The schema
is closed and the expression grammar has no call, so nothing in a document is executed; what is
outside either is refused:

- `functional_program_invalid(<pointer>)`: against the schema, a name bound to no id of the problem,
  a repeated output, an expression document that is not given or is not the one named, or whose
  kind is not the output's;
- `expression_invalid`, `expression_dimension_mismatch`, `expression_kind_mismatch`: the expression
  against the problem's quantity kinds, a name `names` does not bind, a state-point output (`q`) and
  a `regime` included: a program reads variables and parameters only;
- `construct_unavailable(functional_parameters_from, X12)`: parameters from another document.

`FunctionalProblem` compiles the outputs of any number of programs, and the built-in ones of units,
as one `ProblemSpec` of its own over the main problem's variables and parameters and the time `t`.
It is evaluated by the parametric twin: values and derivatives of one expression graph. It is never
part of the main problem, whose `model_version` it cannot move (E-F7-13).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final

from openflowsheet.canonical import document_sha256
from openflowsheet.compile.casadi_backend import TwinMatrix, compile_parametric_twin
from openflowsheet.compile.spec import EquationSpec, ProblemSpec, RowBuilder
from openflowsheet.expressions.canonical import expression_sha256
from openflowsheet.expressions.compile import RowNames, compile_row
from openflowsheet.expressions.dimensions import Scope, check
from openflowsheet.expressions.grammar import parse
from openflowsheet.registry.tokens import Coded
from openflowsheet.schema_check import DocumentSchemaError, validate_document

if TYPE_CHECKING:
    import numpy as np
    import numpy.typing as npt

__all__ = [
    "TIME",
    "FunctionalOutput",
    "FunctionalProblem",
    "FunctionalRefusedError",
    "parse_program",
    "program_outputs",
]

SCHEMA: Final = "functional-program.schema.json"
#: The functional problem's parameter for the time. No id of a compiled problem is without a `~`.
TIME: Final = "t"


class FunctionalRefusedError(ValueError):
    def __init__(self, coded: Coded) -> None:
        super().__init__(f"{coded.code}({', '.join(coded.params.values())})")
        self.coded = coded


@dataclass(frozen=True, slots=True)
class FunctionalOutput:
    id: str
    role: str
    quantity_kind: str
    build: RowBuilder


def _invalid(pointer: str) -> FunctionalRefusedError:
    return FunctionalRefusedError(Coded("functional_program_invalid", {"pointer": pointer}))


def parse_program(document: Any) -> Mapping[str, Any]:
    """`document`, valid against the schema and buildable; raises `FunctionalRefusedError`."""
    try:
        validate_document(SCHEMA, document)
    except DocumentSchemaError as error:
        raise _invalid(error.pointer) from error
    if document["parameters_from"]:
        params = {"construct": "functional_parameters_from", "foundation": "X12"}
        raise FunctionalRefusedError(Coded("construct_unavailable", params))
    return document  # type: ignore[no-any-return]


def program_outputs(
    document: Any,
    expressions: Mapping[str, Any],
    variables: Mapping[str, str],
    parameters: Mapping[str, str],
) -> tuple[FunctionalOutput, ...]:
    """The outputs of a program document, each with the id `<program sha>:<output id>`.
    `expressions` are the expression documents by SHA-256; `variables` and `parameters` the quantity
    kinds of the main problem's ids. Raises `FunctionalRefusedError` or `ExpressionRefusedError`."""
    program = parse_program(document)
    sha = document_sha256(program)
    names = program["names"]
    kinds = {
        member: _bound_kinds(names[member], known, f"/names/{member}")
        for member, known in (("variables", variables), ("parameters", parameters))
    }
    scope = Scope(kinds["variables"], kinds["parameters"], {}, {}, {})
    bound = RowNames(names["variables"], names["parameters"], {})
    found: dict[str, FunctionalOutput] = {}
    for at, output in enumerate(program["outputs"]):
        if output["id"] in found:
            raise _invalid(f"/outputs/{at}/id")
        build = _built(output, f"/outputs/{at}", expressions, scope, bound)
        key = f"{sha}:{output['id']}"
        found[output["id"]] = FunctionalOutput(key, output["role"], output["quantity_kind"], build)
    return tuple(found.values())


def _bound_kinds(
    names: Mapping[str, str], known: Mapping[str, str], pointer: str
) -> dict[str, str]:
    for name, target in names.items():
        if target not in known:
            raise _invalid(f"{pointer}/{name}")
    return {name: known[target] for name, target in names.items()}


def _built(
    output: Mapping[str, Any],
    pointer: str,
    expressions: Mapping[str, Any],
    scope: Scope,
    names: RowNames,
) -> RowBuilder:
    named = output["expression"]
    if isinstance(named, Mapping):  # the schema's one built-in
        if output["quantity_kind"] != "time":
            raise _invalid(f"{pointer}/quantity_kind")
        return lambda x, o, p, a: p[TIME]
    if named not in expressions or expression_sha256(parse(expressions[named])) != named:
        raise _invalid(f"{pointer}/expression")
    expression = parse(expressions[named])
    if expression.quantity_kind != output["quantity_kind"]:
        raise _invalid(f"{pointer}/quantity_kind")
    check(expression, scope)
    return compile_row(expression, names)


class FunctionalProblem:
    """`outputs` over the variables and parameters of `problem`."""

    def __init__(self, problem: ProblemSpec, outputs: Sequence[FunctionalOutput]) -> None:
        self.outputs = tuple(outputs)
        self.kinds = {output.id: output.quantity_kind for output in self.outputs}
        self._twin = None
        if self.outputs:
            parameters = {**problem.parameters, TIME: 0.0}
            spec = ProblemSpec(
                label="functional",
                variable_ids=problem.variable_ids,
                equations=tuple(EquationSpec(o.id, o.build, "algebraic") for o in self.outputs),
                parameter_ids=(*problem.parameter_ids, TIME),
                parameters=parameters,
            )
            self._twin = compile_parametric_twin(spec, spec.parameter_ids)

    def values(
        self, x: npt.NDArray[np.float64], t: float, parameters: Mapping[str, float]
    ) -> dict[str, float]:
        """Every output by id at the state `x`, the time `t` and the full parameter vector."""
        if self._twin is None:
            return {}
        found = self._twin.residual(x, {**parameters, TIME: t})
        return dict(zip(self.kinds, found, strict=True))

    def slopes(
        self, x: npt.NDArray[np.float64], t: float, parameters: Mapping[str, float]
    ) -> dict[str, dict[int, float | None]]:
        """By output, the columns it reads and d(output)/d(column) where that is a constant of the
        problem, `None` where it depends on a column, a parameter or the time. Which is which comes
        from the structure. The constants are read at (x, t), where a derivative that is no constant
        may be infinite (TX-design 2.6, "Band")."""
        found: dict[str, dict[int, float | None]] = {output.id: {} for output in self.outputs}
        if self._twin is None:
            return found
        values = self._twin.entries_x(x, {**parameters, TIME: t})
        for (row, column, constant), value in zip(self._twin.structure_x(), values, strict=True):
            found[self.outputs[row].id][column] = value if constant else None
        return found

    def gradients(
        self, x: npt.NDArray[np.float64], t: float, parameters: Mapping[str, float]
    ) -> tuple[TwinMatrix, TwinMatrix] | None:
        """d(outputs)/dx and d(outputs)/dp, `t` the last parameter; `None` without outputs."""
        if self._twin is None:
            return None
        values = {**parameters, TIME: t}
        return self._twin.jacobian_x(x, values), self._twin.jacobian_p(x, values)
