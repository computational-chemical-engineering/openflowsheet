"""X27-WO4: what the host takes from a child (`adapters/external/unit_messages`), without one."""

from __future__ import annotations

import json
from dataclasses import replace
from typing import Any, Final

import pytest

from openflowsheet.adapters.external.unit_messages import (
    PROTOCOL,
    BadAnswerError,
    Opening,
    OtherProtocolError,
    read_answer,
    read_hello,
    read_line,
    read_opened,
    shown,
    written,
)

OPENING: Final = Opening(
    ports=("a", "b"),
    components=("X",),
    molar_masses={"X": 0.1},
    inputs=("a.n.X", "a.T"),
    outputs=("b.n.X", "b.T", "b.P"),
    settings={},
)
GOOD: Final = {"id": 7, "status": "ok", "y": [1.0, None, 3], "reports": {"peak": None}}


def _read(change: dict[str, Any], slopes: bool = False) -> Any:
    return read_answer({**GOOD, **change}, 7, OPENING, ("peak",), slopes)


def test_an_answer() -> None:
    found = _read({})
    assert (found.status, found.y, found.reports) == ("ok", (1.0, None, 3.0), {"peak": None})
    assert type(found.y[2]) is float
    assert found.jacobian is None
    assert _read({"J": [[1, None]] * 3}, True).jacobian == ((1.0, None),) * 3
    assert _read({"J": None}, True).jacobian is None
    left = _read({"status": "out_of_range", "quantity": "a.T", "y": None})
    assert (left.status, left.quantity, left.y) == ("out_of_range", "a.T", None)


@pytest.mark.parametrize(
    ("change", "slopes", "reason"),
    [
        ({"id": 6}, False, "id"),
        ({"id": "7"}, False, "id"),
        ({"status": "fine"}, False, "status"),
        ({"status": ["ok"]}, False, "status"),
        ({"status": "out_of_range"}, False, "quantity"),
        ({"status": "failed"}, False, "message"),
        ({"status": "not_converged", "message": ""}, False, "message"),
        ({"y": None}, False, "y_length"),
        ({"y": [1.0, 2.0]}, False, "y_length"),
        ({"y": [1.0, 2.0, "3"]}, False, "not_finite"),
        ({"y": [1.0, 2.0, 10**400]}, False, "not_finite"),
        ({"y": [1.0, 2.0, float("inf")]}, False, "not_finite"),
        ({"reports": {"peak": "high"}}, False, "not_finite"),
        ({"reports": []}, False, "reports"),
        ({"z": 1}, False, "members"),
        ({}, True, "members"),
        ({"J": [[1.0, 2.0]] * 2}, True, "J_length"),
        ({"J": [[1.0]] * 3}, True, "J_length"),
        ({"J": [1.0] * 3}, True, "J_length"),
        ({"J": [[1.0, float("nan")]] * 3}, True, "not_finite"),
    ],
)
def test_an_answer_that_breaks_the_rules(change: dict[str, Any], slopes: bool, reason: str) -> None:
    with pytest.raises(BadAnswerError) as found:
        _read(change, slopes)
    assert found.value.reason == reason


@pytest.mark.parametrize(
    ("line", "reason"),
    [
        (b"progress 10 %\n", "not_json"),
        (b"[1, 2]\n", "not_json"),
        (b"\xff\xfe\n", "not_json"),
        (b"[" * 200000 + b"\n", "not_json"),
        (b'{"id": 1, "y": [NaN]}\n', "not_finite"),
        (b'{"id": 1, "y": [-Infinity]}\n', "not_finite"),
        (b'{"y": [' + b"1" * 10000 + b"]}\n", "not_json"),  # above Python's limit of digits
    ],
    # short: pytest puts the id in an environment variable, and Windows limits its length
    ids=["text", "array", "bytes", "deep", "nan", "infinity", "digits"],
)
def test_a_line_that_is_no_message(line: bytes, reason: str) -> None:
    with pytest.raises(BadAnswerError) as found:
        read_line(line)
    assert found.value.reason == reason and len(str(found.value)) < 400


def test_what_open_says() -> None:
    """All that the model gets: with another set of constants, or none, its numbers are others."""
    opening = replace(OPENING, settings={"activity": 0.5}, constants="fit-2")
    assert json.loads(written(opening.message())) == {
        "message": "open",
        "ports": ["a", "b"],
        "components": ["X"],
        "molar_masses": {"X": 0.1},
        "settings": {"activity": 0.5},
        "constants": "fit-2",
    }
    assert OPENING.message()["constants"] is None


def test_opening() -> None:
    good = {"status": "ok", "problems": [], "inputs": list(OPENING.inputs)}
    good["outputs"] = list(OPENING.outputs)
    assert read_opened(good, OPENING) is None
    assert read_opened({**good, "problems": ["no\nlicence"]}, OPENING) == "no\\nlicence"
    assert read_opened({"status": "failed"}, OPENING) == "no reason given"
    many = {**good, "problems": ["x"] * 100}
    assert read_opened(many, OPENING) == "; ".join("x" * 5)
    for change, reason in (
        ({"outputs": ["b.n.X", "b.P", "b.T"]}, "outputs"),
        ({"inputs": None}, "inputs"),
        ({"problems": "none"}, "problems"),
    ):
        with pytest.raises(BadAnswerError) as found:
            read_opened({**good, **change}, OPENING)
        assert found.value.reason == reason


def test_hello() -> None:
    good = {"protocol": PROTOCOL, "description_sha256": "0", "fingerprint": {"tool\x07": "1" * 999}}
    found = read_hello(good)
    assert list(found.fingerprint) == ["tool\\x07"]
    assert len(found.fingerprint["tool\\x07"]) == 303
    for change in ({"protocol": 1}, {"fingerprint": {"tool": 1}}, {"fingerprint": []}):
        with pytest.raises(BadAnswerError):
            read_hello({**good, **change})
    with pytest.raises(BadAnswerError, match="unknown members: features"):
        read_hello({**good, "features": []})


@pytest.mark.parametrize("other", [{"features": ["batch"]}, {"description_sha256": 1}, {}])
def test_hello_of_another_protocol(other: dict[str, Any]) -> None:
    """Review 2, ruling (b): its name is told, whatever else the message holds."""
    with pytest.raises(OtherProtocolError, match="^the child speaks ofs-unit-v2, not ofs-unit-v1$"):
        read_hello({"protocol": "ofs-unit-v2", **other})


def test_a_text_is_shown_escaped_and_cut() -> None:
    assert shown("plain: 10 % µmol") == "plain: 10 % µmol"
    assert shown("\x1b[2J\r\n\u202e\ud800") == "\\x1b[2J\\r\\n\\u202e\\ud800"
    assert shown("a" * 300) == "a" * 300
    assert shown("a" * 301) == "a" * 300 + "..."
    assert shown("\x00" * 300) == ("\\x00" * 75) + "..."


def test_a_number_survives_the_line() -> None:
    values = [0.1, 1e-300, 5e-324, 123456789.123456789, -0.0]
    line = written({"u": values})
    assert line.endswith(b"\n") and line.count(b"\n") == 1
    assert [v.hex() for v in json.loads(line)["u"]] == [v.hex() for v in values]
