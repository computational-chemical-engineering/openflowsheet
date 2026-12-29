"""The one finding of a document against its published schema that helps to repair it.

`schema_check` gives the first error of the validator as it is. For a member that takes one of
several forms that is "... is not valid under any of the given schemas" at the member. `judged`
goes on: into the form that fits best, if one of them has the member's own names, or it names the
forms. It gives all members that are missing from one object at once. The pointer is at the member
to correct, which can lie deeper than the one of `schema_check`.

It has a module of its own because `schema_check` is one of the compiler's sources
(`compile.structure_v2.COMPILER_MODULES`), and no refusal of a steady document moves by it.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Any, Final

from jsonschema.exceptions import ValidationError

from openflowsheet.schema_check import DocumentSchemaError, _pointer, _validator

__all__ = ["judged"]

_CHOICES: Final = ("oneOf", "anyOf")
#: A message of the validator quotes the value, which can be a whole document.
_LONGEST: Final = 300


def judged(reference: str, document: Any) -> None:
    """Raise `DocumentSchemaError` unless `document` satisfies `schemas/<reference>`."""
    errors = list(_validator(reference).iter_errors(document))
    if errors:
        pointer, message = _finding(errors)
        raise DocumentSchemaError(reference, pointer, message)


def _finding(errors: Sequence[ValidationError]) -> tuple[str, str]:
    first = min(errors, key=lambda e: list(e.absolute_path))
    pointer = _pointer(list(first.absolute_path))
    if first.validator == "required":
        return pointer, _missing(first, errors)
    if first.validator not in _CHOICES or not first.context:
        return pointer, _short(first.message)
    forms = _forms(first)
    best = min(forms, key=_misfit)
    if not _misfit(best)[0]:
        return _finding(best)
    return pointer, f"none of the forms fits: {', '.join(dict.fromkeys(map(_named, forms)))}"


def _missing(first: ValidationError, errors: Iterable[ValidationError]) -> str:
    """Every member that is missing from the object of `first`."""
    here = [
        e for e in errors if e.validator == "required" and e.absolute_path == first.absolute_path
    ]
    needed: list[Any] = [name for e in here for name in _list(e.validator_value)]
    names = [name for name in dict.fromkeys(needed) if name not in _list(first.instance)]
    listed = ", ".join(repr(name) for name in names)
    return f"{listed} is a required property" if len(names) == 1 else f"required: {listed}"


def _forms(choice: ValidationError) -> list[list[ValidationError]]:
    """The errors of each form of `choice`, in the schema's order."""
    forms: dict[int, list[ValidationError]] = {}
    for error in choice.context or ():
        forms.setdefault(int(error.relative_schema_path[0]), []).append(error)
    return [forms[place] for place in sorted(forms)]


def _misfit(form: Sequence[ValidationError]) -> tuple[bool, int]:
    """How far the value is from `form`: whether it is not of it at all, then the number of
    errors. A value is of a form if it has one of the members that the form needs, and the fixed
    text, such as a `kind`, that the form has."""
    apart = any(e.validator == "const" and len(e.relative_path) <= 1 for e in form)
    root = next((e for e in form if not e.relative_path), None)
    if root is not None:
        needed = _schema(root).get("required", ())
        apart = apart or not set(needed) & set(_list(root.instance))
    return apart, len(form)


def _named(form: Sequence[ValidationError]) -> str:
    """The members that a value of `form` needs, a fixed text with them, or what else it is."""
    root = next((e for e in form if not e.relative_path), None)
    if root is None:
        fixed = next(e for e in form if e.validator == "const")
        return f"`{{{fixed.relative_path[0]}: {fixed.validator_value!r}}}`"
    schema = _schema(root)
    if "required" in schema:
        members = schema.get("properties", {})
        return f"`{{{', '.join(_member(n, members.get(n, {})) for n in schema['required'])}}}`"
    if "const" in schema:
        return repr(schema["const"])
    return f"a {schema['type']}" if "type" in schema else _short(root.message)


def _member(name: str, schema: Mapping[str, Any]) -> str:
    return f"{name}: {schema['const']!r}" if "const" in schema else name


def _schema(error: ValidationError) -> Mapping[str, Any]:
    return error.schema if isinstance(error.schema, Mapping) else {}


def _list(value: Any) -> list[Any]:
    """The members of an object or of a list; of anything else, none."""
    return list(value) if isinstance(value, Mapping | list) else []


def _short(message: str) -> str:
    return message if len(message) <= _LONGEST else f"... {message[-_LONGEST:]}"
