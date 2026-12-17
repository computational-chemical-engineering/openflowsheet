"""ADR 0080 Amendment 1 (card `ofs-line07-adr0080-am1`) in F0's `--diff`: its commit reverts
alone, with this module, if the card is declined.

Item 1: a sign-only change of a zero is a STOP, where the hashes agree (`f0_diff.sign_rows`) and
inside a moved M4 row (`f0_diff.sign_only_changes`); D4.4 never substitutes a member other than
`implementation_sha256`. Item 4: `molar_flow_squared`'s floor 9.3e-8 joins the scales."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import corpus_identity as gate  # noqa: E402
import f0_diff  # noqa: E402
from test_f0_diff import (  # noqa: E402
    RUN,
    SYN001_SOURCE,
    _edit_syn001,
    _judge_m6,
    _judge_rows,
    _m4_moved,
    diff,
)


@pytest.fixture(scope="module")
def registered() -> dict[str, Any]:
    document: dict[str, Any] = json.loads(gate.REGISTRY.read_text(encoding="utf-8"))
    return document


@pytest.fixture(scope="module")
def anchors() -> dict[str, Any]:
    document: dict[str, Any] = json.loads(f0_diff.ANCHORS.read_text(encoding="utf-8"))
    return document


def _a_zero(anchors: dict[str, Any]) -> str:
    state = f0_diff.decode(anchors["runs"][RUN]["a0"])
    return str(
        next(n for n, v in zip(state["variable_ids"], state["values"], strict=True) if v == 0.0)
    )


def test_a_sign_only_change_is_a_stop(
    registered: dict[str, Any],
    anchors: dict[str, Any],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    zero = _a_zero(anchors)
    verdict, rows = diff(
        registered, anchors, [{"kind": "sign", "field": zero}], tmp_path, monkeypatch
    )
    (row,) = rows
    assert verdict == "STOP"
    assert row["old"] == row["new"]  # the hash cannot show it
    assert row["discrete"][0]["first_difference"] == f"x/{zero}: '0' -> '-0'"


def test_a_sign_only_change_inside_a_moved_m4_row_is_a_stop(
    registered: dict[str, Any], anchors: dict[str, Any]
) -> None:
    """POL review item 5: an intermediate iterate moved (the trail digest) and a target +0.0
    became -0.0, the target hash equal: a STOP, not INVESTIGATE."""
    raw = f0_diff.decode(anchors["runs"][RUN]["a0"])
    zero = _a_zero(anchors)
    raw["values"][raw["variable_ids"].index(zero)] = -0.0
    verdict, rows = _judge_rows(
        registered, {"M4": {RUN: _m4_moved(registered)}}, set(), raw={RUN: raw}, anchors=anchors
    )
    assert verdict == "STOP"
    assert any(f"x/{zero}" in reason for reason in rows[("M4", RUN)]["reasons"])


def test_the_scales_carry_the_equilibrium_row_floor() -> None:
    assert f0_diff.SCALES["molar_flow_squared"] == 93.0


@pytest.mark.parametrize(
    ("member", "value"), [("components", ["C", "B", "A"]), ("phase_signature", "VAPOR")]
)
def test_a_substitution_that_would_change_a_component_list_or_phase_signature_is_a_stop(
    registered: dict[str, Any],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    member: str,
    value: Any,
) -> None:
    _edit_syn001(tmp_path, monkeypatch)
    name = "provider/syn001/flash"
    verdict, rows = _judge_m6(
        registered, {SYN001_SOURCE}, lambda measured: measured[name].update({member: value})
    )
    assert verdict == "STOP"
    (row,) = (r for r in rows if r["key"] == f"sample/{name}")
    assert row["verdict"] == "STOP" and row["explanation"]["moved_members"] == sorted(
        ["implementation_sha256", member]
    )
    assert f"{member} moved: D4.4 never substitutes it" in " ".join(row["reasons"])
    assert {r["verdict"] for r in rows if r is not row} == {"RE-PIN"}
