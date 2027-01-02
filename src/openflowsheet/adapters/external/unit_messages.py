"""The messages of `ofs-unit-v1` (X27, design note section 4.2): what the host writes, and what it
takes from a child.

One message is one line of JSON. A request names itself in `message`: `hello`, `open`, `calculate`,
`linearize`, `close`. Nothing of an answer is believed: `read_*` check members, types, lengths and
numbers, and raise `BadAnswerError` with a short `reason` at the first fault. A text of the child
is only shown, never run or opened, and only as `shown` gives it: escaped and cut.
"""

from __future__ import annotations

import json
import math
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Final, NoReturn

from openflowsheet.units_v2.external_block import ExternalAnswer

__all__ = [
    "PROTOCOL",
    "BadAnswerError",
    "Hello",
    "Opening",
    "OtherProtocolError",
    "read_answer",
    "read_hello",
    "read_line",
    "read_opened",
    "shown",
    "written",
]

PROTOCOL: Final = "ofs-unit-v1"
#: A text of the child is shown up to this length, and at most this many texts of one list.
TEXT_LIMIT: Final = 300
TEXTS: Final = 5
#: Entries of a fingerprint that are kept.
VERSIONS: Final = 50


class OtherProtocolError(Exception):
    """The child speaks `protocol`, another one than the host: nothing else of it is read."""

    def __init__(self, protocol: str) -> None:
        super().__init__(f"the child speaks {shown(protocol)}, not {PROTOCOL}")


class BadAnswerError(Exception):
    """An answer that breaks the rules of section 4.2. No `ValueError`, which a parser catches."""

    def __init__(self, reason: str, words: str) -> None:
        super().__init__(words)
        self.reason = reason


@dataclass(frozen=True)
class Opening:
    """What `open` tells the model: the connected `ports`, the `components` in the order of the
    flows, kg/mol by component, the parameters that do not move and the chosen set of constants.
    `inputs`, `outputs`: the names that the host expects back, in order."""

    ports: tuple[str, ...]
    components: tuple[str, ...]
    molar_masses: Mapping[str, float]
    inputs: tuple[str, ...]
    outputs: tuple[str, ...]
    settings: Mapping[str, float]
    constants: str | None = None

    def message(self) -> dict[str, Any]:
        return {
            "message": "open",
            "ports": list(self.ports),
            "components": list(self.components),
            "molar_masses": dict(self.molar_masses),
            "settings": dict(self.settings),
            "constants": self.constants,
        }


@dataclass(frozen=True)
class Hello:
    """What a child of this protocol says of itself."""

    description_sha256: str
    fingerprint: Mapping[str, str]


def written(message: Mapping[str, Any]) -> bytes:
    """`message` as its line. Floats are written by `repr`, an exact round trip."""
    return (json.dumps(message, allow_nan=False) + "\n").encode("utf-8")


def shown(text: str) -> str:
    """A text of the child for a person: what is not printable is escaped, the rest is cut."""
    found = []
    for character in text[:TEXT_LIMIT]:
        plain = character.isprintable()
        found.append(character if plain else character.encode("unicode_escape").decode("ascii"))
    escaped = "".join(found)
    return escaped if len(text) <= TEXT_LIMIT >= len(escaped) else escaped[:TEXT_LIMIT] + "..."


def read_line(line: bytes) -> Mapping[str, Any]:
    """The JSON object on `line`."""
    try:
        found = json.loads(line, parse_constant=_no_number)
    except (ValueError, RecursionError):
        start = shown(line[:TEXT_LIMIT].decode("utf-8", errors="replace").strip())
        _bad("not_json", f"a line that is not a JSON message: {start}")
    if not isinstance(found, dict):
        _bad("not_json", "a line of JSON that is not an object")
    return found


def _no_number(name: str) -> NoReturn:
    _bad("not_finite", f"{name} is not a number of JSON")


def _bad(reason: str, words: str) -> NoReturn:
    raise BadAnswerError(reason, words)


def _members(answer: Mapping[str, Any], needed: Collection[str], other: Collection[str]) -> None:
    missing = [name for name in needed if name not in answer]
    if missing:
        _bad("members", f"without {', '.join(missing)}")
    unknown = [shown(name) for name in answer if name not in needed and name not in other]
    if unknown:
        _bad("members", f"unknown members: {', '.join(unknown[:TEXTS])}")


def _text(answer: Mapping[str, Any], name: str) -> str:
    value = answer.get(name)
    if not isinstance(value, str) or not value:
        _bad(name, f"{name} is not a text")
    return value


def read_hello(answer: Mapping[str, Any]) -> Hello:
    """`protocol` is read first, and the other members only when it is this one: a later protocol
    may have others. Raises `OtherProtocolError`."""
    if "protocol" in answer and (protocol := _text(answer, "protocol")) != PROTOCOL:
        raise OtherProtocolError(protocol)
    _members(answer, ("protocol", "description_sha256", "fingerprint"), ())
    given = answer["fingerprint"]
    if not isinstance(given, dict) or not all(isinstance(v, str) for v in given.values()):
        _bad("fingerprint", "fingerprint is not an object of texts")
    versions = {shown(name): shown(value) for name, value in list(given.items())[:VERSIONS]}
    return Hello(_text(answer, "description_sha256"), versions)


def read_opened(answer: Mapping[str, Any], opening: Opening) -> str | None:
    """`None` when the model is open with the names of `opening`, else its problems in its own
    words."""
    _members(answer, ("status",), ("problems", "inputs", "outputs"))
    problems = answer.get("problems", [])
    if not isinstance(problems, list) or not all(isinstance(p, str) for p in problems):
        _bad("problems", "problems is not a list of texts")
    if answer["status"] != "ok" or problems:
        return "; ".join(shown(problem) for problem in problems[:TEXTS]) or "no reason given"
    for name, expected in (("inputs", opening.inputs), ("outputs", opening.outputs)):
        if answer.get(name) != list(expected):
            _bad(name, f"the {name} are not {', '.join(expected)}")
    return None


def read_answer(
    answer: Mapping[str, Any], call: int, opening: Opening, reports: Collection[str], slopes: bool
) -> ExternalAnswer:
    """The answer to call number `call`; with `slopes`, the one to `linearize`. `reports`: the
    names that the description allows."""
    _members(answer, ("id", "status"), ("y", "J", "reports", "quantity", "message"))
    if answer["id"] != call or isinstance(answer["id"], bool):
        _bad("id", f"an answer to another question than number {call}")
    status = answer["status"]
    if status == "out_of_range":
        return ExternalAnswer("out_of_range", quantity=shown(_text(answer, "quantity")))
    if status == "not_converged" or status == "failed":
        return ExternalAnswer(status, message=shown(_text(answer, "message")))
    if status != "ok":
        _bad("status", f"the status {shown(str(status))}")
    return ExternalAnswer(
        "ok",
        y=_row(answer.get("y"), len(opening.outputs), "y"),
        jacobian=_matrix(answer, opening) if slopes else None,
        reports=_reports(answer.get("reports", {}), reports),
    )


def _row(given: object, length: int, name: str) -> tuple[float | None, ...]:
    if not isinstance(given, list):
        _bad(f"{name}_length", f"{name} is not a list")
    if len(given) != length:
        _bad(f"{name}_length", f"{name} has {len(given)} numbers in place of {length}")
    return tuple(_number(value, name) for value in given)


def _number(value: object, name: str) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int | float):
        _bad("not_finite", f"{name} holds something else than numbers")
    try:
        found = float(value)
    except OverflowError:
        found = math.inf
    if not math.isfinite(found):
        _bad("not_finite", f"{name} holds a number that is not finite")
    return found


def _matrix(answer: Mapping[str, Any], opening: Opening) -> Sequence[Sequence[float | None]] | None:
    """J, rows as the outputs; `null` in place of all of it when no column is offered."""
    if "J" not in answer:
        _bad("members", "without J")
    given = answer["J"]
    if given is None:
        return None
    if not isinstance(given, list) or len(given) != len(opening.outputs):
        _bad("J_length", f"J does not have {len(opening.outputs)} rows")
    return tuple(_row(row, len(opening.inputs), "J") for row in given)


def _reports(given: object, names: Collection[str]) -> dict[str, float | None]:
    if not isinstance(given, dict):
        _bad("reports", "reports is not an object")
    unknown = [shown(name) for name in given if name not in names]
    if unknown:
        _bad("reports", f"reports that the description does not name: {', '.join(unknown[:TEXTS])}")
    return {name: _number(value, f"reports.{name}") for name, value in given.items()}
