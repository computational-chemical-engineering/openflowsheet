"""F6-WO1: E-F2-5 extended to ADR 0065 D4's unit-owned variable and parameter ids.

On 10^4 generated structures that mix every field of the table (connection fields, state-point
fields, the unit-owned fields `Q[<port>]`, `W[<port>]`, `x`, `xi`, `r`, the control-volume fields
`N`, `A`, `U`, `K`, the parameter fields `p`, `z` and a specification's value `<S>~p`, ADR 0065
D4 as amended by Amendment 6), with adversarial ids that include every field name, the test-only
parser (`tests/f2/vid_parse.py`) inverts the rendering, no two structures render alike, every id
holds one `~`, and no v2 id equals a legacy-form id of any structure. A two-substream holdup (`N`
of one control volume on two substreams) and an instance and a specification sharing an id (`<U>~p`
beside `<U>~p[<name>]`, `<U>~x[<name>]`) are in every run.
E-F2-5's own test (`tests/test_f2_vid_layout.py`) runs unchanged beside this one.
"""

from __future__ import annotations

import random

import pytest
from f2.vid_parse import parse_vid
from test_f2_vid_layout import ADVERSARIAL_IDS, _legacy_forms
from test_f2_vid_layout import _random_vid as _random_f2_vid

from openflowsheet.material.phase_id import PhaseId
from openflowsheet.material.vid import (
    PARAMETER_FIELDS,
    UNIT_FIELDS,
    VOLUME_FIELDS,
    VariableId,
)

#: E-F2-5's adversarial ids plus every field name of D4 (a port, a name or a reaction may be
#: called `x`, `N` or `p`).
IDS = [*ADVERSARIAL_IDS, *UNIT_FIELDS, *VOLUME_FIELDS, *PARAMETER_FIELDS, "cv", "out", "rx.1"]
_ALNUM = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"


def _uid(rng: random.Random) -> str:
    if rng.random() < 0.6:
        return rng.choice(IDS)
    return rng.choice(_ALNUM) + "".join(
        rng.choice(_ALNUM + "_.:-") for _ in range(rng.randint(0, 5))
    )


def _owner(rng: random.Random) -> tuple[str, ...]:
    return tuple(_uid(rng) for _ in range(rng.choice([1, 1, 1, 2, 3])))  # an instance path


def _random_vid(rng: random.Random) -> VariableId:
    """One structure: a third of E-F2-5's own (connection and state-point fields), the rest D4's."""
    draw = rng.random()
    if draw < 1 / 3:
        return _random_f2_vid(rng)
    owner = _owner(rng)
    if draw < 0.4:  # a specification's value: `p` without index, owned by the specification id
        return VariableId((_uid(rng),), "p")
    if draw < 0.45:  # a carried-indexed unit parameter's entry (Amendment 9-3): two indices
        return VariableId(owner, "p", (_uid(rng), _uid(rng)))
    if draw < 2 / 3:  # unit-owned or parameter field: one index, no point, no substream
        return VariableId(owner, rng.choice((*UNIT_FIELDS, *PARAMETER_FIELDS)), (_uid(rng),))
    field = rng.choice(VOLUME_FIELDS)
    if field == "N":
        return VariableId(
            owner, field, tuple(_uid(rng) for _ in range(rng.randint(1, 2))), _uid(rng), _uid(rng)
        )
    if field == "A":
        return VariableId(
            owner, field, tuple(_uid(rng) for _ in range(rng.randint(1, 3))), _uid(rng), _uid(rng)
        )
    if field == "K":
        return VariableId(owner, field, (_uid(rng),), None, _uid(rng))
    return VariableId(owner, field, (), None, _uid(rng))


def _two_substream_holdup(rng: random.Random) -> tuple[VariableId, VariableId]:
    owner, cv, component = _owner(rng), _uid(rng), _uid(rng)
    first = _uid(rng)
    second = first + "2"
    return (
        VariableId(owner, "N", (component,), first, cv),
        VariableId(owner, "N", (component,), second, cv),
    )


def _shared_owner(rng: random.Random) -> tuple[VariableId, ...]:
    """An instance and a specification with one id (revision ids are unique per kind only)."""
    shared, name = _uid(rng), _uid(rng)
    return (
        VariableId((shared,), "p"),
        VariableId((shared,), "p", (name,)),
        VariableId((shared,), "p", (name, name)),
        VariableId((shared,), "x", (name,)),
    )


def test_e_f2_5_extended_unit_owned_ids_render_injectively_and_parse_back() -> None:
    """[gen] 10^4 structures over the whole field table, plus a two-substream holdup per 100."""
    rng = random.Random(6504)
    seen: dict[str, VariableId] = {}
    legacy: set[str] = set()
    fields: dict[str, int] = {}
    for step in range(10_000):
        batch = [_random_vid(rng)]
        if step % 100 == 0:
            batch.extend(_two_substream_holdup(rng))
            batch.extend(_shared_owner(rng))
        for vid in batch:
            text = vid.render()
            assert parse_vid(text) == vid, text
            assert seen.setdefault(text, vid) == vid, text
            assert text.count("~") == 1
            legacy |= _legacy_forms(vid)
            kind = vid.field if vid.point is None and vid.index else vid.field + "*"
            kind = "p[][]" if vid.field == "p" and len(vid.index) == 2 else kind
            fields[kind] = fields.get(kind, 0) + 1
    print(f"E-F2-5 (unit-owned ids): {len(seen)} distinct, {len(legacy)} legacy, fields {fields}")
    assert len(seen) > 8_000
    for field in (*UNIT_FIELDS, *PARAMETER_FIELDS):
        assert fields.get(field, 0) > 200, field  # unit-owned and parameter fields, indexed
    for field in VOLUME_FIELDS:
        assert fields.get(field + "*", 0) > 200, field  # control-volume fields
    assert fields.get("Q*", 0) > 100  # a connection's `Q` beside the unit's `Q[<port>]`
    assert fields.get("p*", 0) > 200  # a specification's `<S>~p` beside a unit's `p[<name>]`
    assert fields.get("p[][]", 0) > 200  # and a carried-indexed entry `p[<name>][<c>]` (9-3)
    assert not set(seen) & legacy


@pytest.mark.parametrize(
    ("vid", "text"),
    [
        (VariableId(("U1",), "Q", ("duty",)), "U1~Q[duty]"),
        (VariableId(("T1", "U1"), "W", ("shaft",)), "T1/U1~W[shaft]"),
        (VariableId(("U1",), "x", ("eta",)), "U1~x[eta]"),
        (VariableId(("R1",), "xi", ("rx.1",)), "R1~xi[rx.1]"),
        (VariableId(("U1",), "x", ("a", "1")), "U1~x[a][1]"),  # at node k (ADR 0082 D3)
        (VariableId(("U1",), "xi", ("r1", "12")), "U1~xi[r1][12]"),
        (VariableId(("C1",), "r", ("integral",)), "C1~r[integral]"),
        (VariableId(("D1",), "N", ("water",), "mixed", "drum"), "D1@mixed#drum~N[water]"),
        (VariableId(("D1",), "N", ("CaCO3", "2"), "solid", "drum"), "D1@solid#drum~N[CaCO3][2]"),
        (
            VariableId(("D1",), "A", ("probe.moments", "1"), "solid", "drum"),
            "D1@solid#drum~A[probe.moments][1]",
        ),
        (VariableId(("D1",), "U", (), None, "drum"), "D1#drum~U"),
        (VariableId(("D1",), "K", ("wall_energy",), None, "drum"), "D1#drum~K[wall_energy]"),
        (VariableId(("U1",), "p", ("eta",)), "U1~p[eta]"),
        (VariableId(("C1",), "z", ("regime",)), "C1~z[regime]"),
        (VariableId(("feed_n",), "p"), "feed_n~p"),  # a specification's value (Amendment 6)
        (VariableId(("E1",), "Q"), "E1~Q"),  # a connection's `Q` is unchanged
    ],
)
def test_d4_examples_render_and_parse(vid: VariableId, text: str) -> None:
    assert vid.render() == text
    assert parse_vid(text) == vid


@pytest.mark.parametrize(
    "text",
    [
        "U1~x",  # an internal variable takes its name
        "U1~x[a][b]",  # exactly one index
        "U1~x[a][0]",  # a second index is the node k, from 1 (ADR 0082 D3)
        "U1~x[a][01]",  # without leading zeros
        "U1~xi[r][b]",
        "U1~Q[a][b]",  # a connection's `Q` takes none, a unit's one
        "U1@s~xi[r]",  # unit-owned fields are never on a substream
        "U1@s~p[eta]",
        "U1#pt~p[eta]",  # a parameter id has no point
        "U1~p[a][b][c]",  # `p` takes one index (a unit's), two (Amendment 9-3) or none
        "S1@s~p",
        "S1#pt~p",
        "C1~z",  # `z` keeps its one index
        "U1#pt~x[a]",
        "D1#drum~N[water]",  # `N` is on a substream, as a connection's `n`
        "D1@s#drum~N",  # and indexed
        "D1@s#drum~N[a][b][c]",
        "D1@s#drum~U",  # `U` is not on a substream
        "D1#drum~U[a]",  # and takes no index
        "D1#drum~K",  # `K` names its holdup kind
        "D1#drum#VAPOR~U",  # a control volume takes no phase
        "D1@s#drum#LIQUID~N[water]",
        "U1~N[water]",  # holdup lives at a control volume
        "U1~y[a]",  # not in the field table
    ],
)
def test_d4_text_no_variable_renders_as_does_not_parse(text: str) -> None:
    with pytest.raises(ValueError):
        parse_vid(text)


def test_d4_a_state_point_keeps_its_phase_and_fields() -> None:
    """D7's state-point fields are untouched by D4: a point still takes a phase and any index."""
    vid = VariableId(("U1",), "T", (), None, "out", PhaseId("VAPOR", None, 1))
    assert parse_vid(vid.render()) == vid
