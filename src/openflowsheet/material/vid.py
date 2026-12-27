"""Variable ids (ADR 0062 D7, S6): the core grammar, rendered.

A v2 variable id is::

    vid   := owner ("@" sub)? ("#" point ("#" phase)?)? "~" field ("[" index "]")*
    owner := uid ("/" uid)*
    point := uid

with `uid` the revision's id alphabet (`^[A-Za-z0-9][A-Za-z0-9_.:-]*$`, ADR 0062 D11), `sub` a
substream id, `phase` a D6 phase rendering and every `index` in the id alphabet too (a component,
group or attribute-kind id, or a 1-based class index in decimal). None of `/ @ # ~ [ ]` is in any
of those alphabets or in a phase rendering, so each delimiter is unambiguous and every v2 id holds
exactly one `~`, which no legacy id holds.

**Field table** (closed, core; additions by an amendment of ADR 0062). Connection fields: `n`
(carried amount; indices `[component]`, `[component][class]` or `[group]`; on a substream), `a`
(non-partition attribute; `[kind][component]?[class]?`; on a substream), and `h`, `T`, `P`, `Q`,
`W`, `s` (one per connection, no substream, no index). State-point fields: `n`, `T`, `h`, `P`,
`beta`, `v` (their indices are ADR-F5's and F6's).

**Unit-owned fields** (ADR 0065 D4, appended to the table; the owner is the instance path).
Without a state point, one index each and no substream: `Q[<energy port>]`, `W[<energy port>]`
(heat and work through an unconnected energy port; a connection's `Q`, `W` take no index),
`x[<name>]` (an algebraic internal variable), `xi[<reaction id>]` (an extent rate; both
take the node k as a second index, `x[<name>][<k>]`, ADR 0082 D3: a decimal from 1 without
leading zeros; the number of nodes is not known here, so the upper bound K is not checked) and
`r[<name>]` (a `state_rate` state). At a control volume (`#<cv>`, the point slot): `N` and `A`
(material and attribute holdup, indexed and on a substream exactly as a connection's `n` and
`a`), `U` (energy holdup; no index) and `K[<holdup kind id>]` (non-material holdup); a control
volume takes no phase. **Parameter ids** of v2-compiled problems use the same grammar:
`p[<name>]` (a unit parameter) and `z[<name>]` (a discrete state held as a pinned input), one
index, no point, no substream; `p` without an index is a specification's value, owned by the
specification id (`<S>~p`, ADR 0065 D4 as amended by Amendment 6), and `p[<name>][<c>]` one
entry of a carried-indexed unit parameter (Amendment 9-3). The field and the number of indices
tell a connection's `Q` from a unit's `Q[<port>]`, and a specification's `p` from a unit's
`p[<name>]`, so the rendering stays injective.

Production code renders only; ids stay opaque (R-019). `tests/f2/vid_parse.py` is the test-only
left inverse that proves the rendering injective (E-F2-5), and the layout (`material.layout`) reads
a state by index, never by parsing an id (E-F2-6). An `nTP-v1` connection keeps today's ids
exactly: `legacy_variable_id` renders them as `openflowsheet.models`' `flow_id`, `temperature_id`
and `pressure_id` do (a test holds the two equal; this layer sits below `models`).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Final

from openflowsheet.material.phase_id import PhaseId

__all__ = [
    "CONNECTION_FIELDS",
    "PARAMETER_FIELDS",
    "POINT_FIELDS",
    "UID",
    "UNIT_FIELDS",
    "VOLUME_FIELDS",
    "VariableId",
    "legacy_variable_id",
]

#: The revision's id alphabet (ADR 0062 D11; `connection-definition.schema.json`'s `uid`), which
#: also holds every component id, F1 id and decimal class index an `index` can be.
UID: Final = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]*")
#: The node k of an `x` or an `xi` (ADR 0082 D3): a decimal from 1 without leading zeros.
_NODE: Final = re.compile(r"[1-9][0-9]*")
#: D7's connection fields.
CONNECTION_FIELDS: Final = ("n", "a", "h", "T", "P", "Q", "W", "s")
#: D7's state-point fields (ADR-F5, F6).
POINT_FIELDS: Final = ("n", "T", "h", "P", "beta", "v")
#: ADR 0065 D4's unit-owned fields without a state point.
UNIT_FIELDS: Final = ("Q", "W", "x", "xi", "r")
#: ADR 0065 D4's control-volume fields (`#<cv>` in the point slot).
VOLUME_FIELDS: Final = ("N", "A", "U", "K")
#: ADR 0065 D4's parameter-id fields of v2-compiled problems.
PARAMETER_FIELDS: Final = ("p", "z")
#: How many indices a connection field takes, and whether it is on a substream.
_CONNECTION_SHAPE: Final = {
    "n": (True, 1, 2),
    "a": (True, 1, 3),
    **{field: (False, 0, 0) for field in ("h", "T", "P", "Q", "W", "s")},
}
#: The same for a control volume's fields (`N`, `A` carried as a connection's `n`, `a`).
_VOLUME_SHAPE: Final = {
    "N": (True, 1, 2),
    "A": (True, 1, 3),
    "U": (False, 0, 0),
    "K": (False, 1, 1),
}
#: A unit-owned or parameter field off any point: one index, no substream.
_OWNED_SHAPE: Final = (False, 1, 1)
#: An `x` or an `xi` with a node (ADR 0082 D3): the name or the reaction, then k.
_NODE_SHAPE: Final = (False, 1, 2)
#: `p` also without an index, a specification's value (ADR 0065 D4, Amendment 6), and with two,
#: one entry of a carried-indexed unit parameter (Amendment 9-3).
_SPECIFICATION_VALUE_SHAPE: Final = (False, 0, 2)


def _shape_problem(
    kind: str, field: str, shape: tuple[bool, int, int], substream: str | None, count: int
) -> str | None:
    on_substream, least, most = shape
    if (substream is not None) != on_substream:
        where = "on a substream" if on_substream else "never on a substream"
        return f"{kind} field {field!r} is {where}"
    if not least <= count <= most:
        return f"{kind} field {field!r} takes {least} to {most} indices"
    return None


def _uid(text: object, what: str) -> None:
    if not (isinstance(text, str) and UID.fullmatch(text)):
        raise ValueError(f"{what} {text!r} is not in the id alphabet")


@dataclass(frozen=True, slots=True)
class VariableId:
    """One variable's structure (D7): its owner path, substream, state point and phase, field and
    indices. Construction refuses (`ValueError`) anything outside the grammar or the field table;
    `render()` is its id."""

    owner: tuple[str, ...]
    field: str
    index: tuple[str, ...] = ()
    substream: str | None = None
    point: str | None = None
    phase: PhaseId | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.owner, tuple) or not self.owner:
            raise ValueError("a variable's owner is a non-empty tuple of ids")
        for part in self.owner:
            _uid(part, "owner id")
        if self.substream is not None:
            _uid(self.substream, "substream id")
        if not isinstance(self.index, tuple):
            raise ValueError("a variable's index is a tuple of ids")
        for part in self.index:
            _uid(part, "index")
        if self.point is None:
            if self.phase is not None:
                raise ValueError("a phase qualifies a state point only")
            self._check_off_point()
        else:
            _uid(self.point, "state point id")
            if self.phase is not None and not isinstance(self.phase, PhaseId):
                raise ValueError("a state point's phase is a PhaseId")
            if self.field in VOLUME_FIELDS:
                if self.phase is not None:
                    raise ValueError(f"control-volume field {self.field!r} takes no phase")
                found = _shape_problem(
                    "control-volume",
                    self.field,
                    _VOLUME_SHAPE[self.field],
                    self.substream,
                    len(self.index),
                )
                if found is not None:
                    raise ValueError(found)
            elif self.field not in POINT_FIELDS:
                raise ValueError(f"{self.field!r} is not a state-point or control-volume field")

    def _check_off_point(self) -> None:
        """A connection field, or (ADR 0065 D4) a unit-owned or parameter field: a connection's
        `Q` and `W` take no index, a unit's one; `p` takes one (a unit's), two (a carried-indexed
        unit parameter's entry) or none (a specification's)."""
        problems = []
        if self.field in CONNECTION_FIELDS:
            shape = _CONNECTION_SHAPE[self.field]
            problems.append(
                _shape_problem("connection", self.field, shape, self.substream, len(self.index))
            )
        if self.field in UNIT_FIELDS or self.field in PARAMETER_FIELDS:
            shapes = {"p": _SPECIFICATION_VALUE_SHAPE, "x": _NODE_SHAPE, "xi": _NODE_SHAPE}
            shape = shapes.get(self.field, _OWNED_SHAPE)
            problems.append(
                _shape_problem("unit-owned", self.field, shape, self.substream, len(self.index))
            )
        if not problems:
            raise ValueError(f"{self.field!r} is not a connection, unit-owned or parameter field")
        if None not in problems:
            raise ValueError("; ".join(str(problem) for problem in problems))
        at_node = self.field in ("x", "xi") and len(self.index) == 2
        if at_node and not _NODE.fullmatch(self.index[1]):
            raise ValueError(f"node {self.index[1]!r} is not a decimal without leading zeros")

    def render(self) -> str:
        """D7's rendering, the variable's id."""
        text = "/".join(self.owner)
        if self.substream is not None:
            text += f"@{self.substream}"
        if self.point is not None:
            text += f"#{self.point}"
            if self.phase is not None:
                text += f"#{self.phase.render()}"
        return text + f"~{self.field}" + "".join(f"[{part}]" for part in self.index)


def legacy_variable_id(stream: str, field: str, component: str | None = None) -> str:
    """Today's id of an `nTP-v1` connection's variable (D7: kept exactly): `<stream>.n.<component>`
    for a flow, `<stream>.T` and `<stream>.P` (`models.flow_id`, `temperature_id`,
    `pressure_id`)."""
    if field == "n" and component is not None:
        return f"{stream}.n.{component}"
    if field in ("T", "P") and component is None:
        return f"{stream}.{field}"
    raise ValueError(f"nTP-v1 has no variable {field!r} with component {component!r}")
