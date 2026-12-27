"""Functional programs: quantities computed from a problem's state, its parameters and the time,
outside its residual (ADR 0066 D9; `schemas/functional-program.schema.json`).

A program is data, complete in itself (Amendment 3, C-3). Its outputs are expression documents
(ADR 0065 D12) or the built-in `time`; `names` binds the names the expressions use to ids of the
main problem, or a parameter's name to a value with its kind, a constant of the program's own rows.
The schema is closed and the expression grammar has no call, so nothing in a document is executed;
what is outside either is refused, at a pointer in the program:

- `functional_program_invalid(<pointer>)`: against the schema, a name bound to no id of the problem,
  a value of an unregistered kind, a repeated output, or an expression whose kind is not the
  output's;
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

from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final

from openflowsheet.canonical import document_sha256
from openflowsheet.compile.casadi_backend import TwinMatrix, compile_parametric_twin
from openflowsheet.compile.spec import EquationSpec, ProblemSpec, RowBuilder
from openflowsheet.expressions.compile import RowNames, compile_row
from openflowsheet.expressions.dimensions import Scope, check
from openflowsheet.expressions.grammar import ExpressionRefusedError, parse
from openflowsheet.registry.tokens import Coded
from openflowsheet.schema_check import DocumentSchemaError, validate_document
from openflowsheet.units import UnknownKindError, dimension_of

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


#: What a name that stands for a value is bound to. No parameter of a problem has such an id.
_CONSTANT: Final = "constant:"


class FunctionalRefusedError(ValueError):
    """A program refused at `pointer`, which `coded` has too where its code has one."""

    def __init__(self, coded: Coded, pointer: str) -> None:
        super().__init__(f"{coded.code}({', '.join(coded.params.values())})")
        self.coded = coded
        self.pointer = pointer


@dataclass(frozen=True, slots=True)
class FunctionalOutput:
    id: str
    role: str
    quantity_kind: str
    build: RowBuilder


def _invalid(pointer: str) -> FunctionalRefusedError:
    return FunctionalRefusedError(
        Coded("functional_program_invalid", {"pointer": pointer}), pointer
    )


def parse_program(document: Any) -> Mapping[str, Any]:
    """`document`, valid against the schema and buildable; raises `FunctionalRefusedError`."""
    try:
        validate_document(SCHEMA, document)
    except DocumentSchemaError as error:
        raise _invalid(error.pointer) from error
    if document["parameters_from"]:
        params = {"construct": "functional_parameters_from", "foundation": "X12"}
        raise FunctionalRefusedError(Coded("construct_unavailable", params), "/parameters_from")
    return document  # type: ignore[no-any-return]


def program_outputs(
    document: Any, variables: Mapping[str, str], parameters: Mapping[str, str]
) -> tuple[FunctionalOutput, ...]:
    """The outputs of a program document, each with the id `<program sha>:<output id>`.
    `variables` and `parameters` are the quantity kinds of the main problem's ids. Raises
    `FunctionalRefusedError`."""
    program = parse_program(document)
    sha = document_sha256(program)
    names = program["names"]
    given = {name: v for name, v in names["parameters"].items() if isinstance(v, Mapping)}
    ids = {name: v for name, v in names["parameters"].items() if name not in given}
    scope = Scope(
        _bound_kinds(names["variables"], variables, "/names/variables"),
        _bound_kinds(ids, parameters, "/names/parameters") | _value_kinds(given),
        {},
        {},
        {},
    )
    bound = RowNames(names["variables"], ids | {name: _CONSTANT + name for name in given}, {})
    constants = {_CONSTANT + name: float(entry["value"]) for name, entry in given.items()}
    found: dict[str, FunctionalOutput] = {}
    for at, output in enumerate(program["outputs"]):
        if output["id"] in found:
            raise _invalid(f"/outputs/{at}/id")
        build = _with_constants(_built(output, f"/outputs/{at}", scope, bound), constants)
        key = f"{sha}:{output['id']}"
        found[output["id"]] = FunctionalOutput(key, output["role"], output["quantity_kind"], build)
    return tuple(found.values())


def _member(name: str) -> str:
    """`name` as a part of a JSON pointer: an index in brackets may hold any character."""
    return name.replace("~", "~0").replace("/", "~1")


def _bound_kinds(
    names: Mapping[str, str], known: Mapping[str, str], pointer: str
) -> dict[str, str]:
    for name, target in names.items():
        if target not in known:
            raise _invalid(f"{pointer}/{_member(name)}")
    return {name: known[target] for name, target in names.items()}


def _value_kinds(given: Mapping[str, Mapping[str, Any]]) -> dict[str, str]:
    """The kind of each value with its kind, a registered one."""
    for name, entry in given.items():
        try:
            dimension_of(entry["kind"])
        except UnknownKindError as error:
            raise _invalid(f"/names/parameters/{_member(name)}") from error
    return {name: entry["kind"] for name, entry in given.items()}


def _with_constants(build: RowBuilder, constants: Mapping[str, float]) -> RowBuilder:
    """`build` with `constants` among the parameters it reads."""
    if not constants:
        return build
    return lambda x, o, p, a: build(x, o, {**p, **constants}, a)


def _built(output: Mapping[str, Any], pointer: str, scope: Scope, names: RowNames) -> RowBuilder:
    given = output["expression"]
    if "builtin" in given:
        if output["quantity_kind"] != "time":
            raise _invalid(f"{pointer}/quantity_kind")
        return lambda x, o, p, a: p[TIME]
    if given["quantity_kind"] != output["quantity_kind"]:
        raise _invalid(f"{pointer}/quantity_kind")
    with _at(f"{pointer}/expression"):
        expression = parse(given)
        check(expression, scope)
        return compile_row(expression, names)


@contextmanager
def _at(pointer: str) -> Iterator[None]:
    """A refusal of the expression at `pointer`, as one of the program with its pointer there."""
    try:
        yield
    except ExpressionRefusedError as error:
        where = pointer + error.coded.params["pointer"]
        coded = Coded(error.coded.code, {**error.coded.params, "pointer": where})
        raise FunctionalRefusedError(coded, where) from error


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
