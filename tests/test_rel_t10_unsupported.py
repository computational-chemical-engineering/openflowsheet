"""RP A-18 (iv): `scripts/rel_t10_unsupported.py` gives the seven answers of the record of 0.8.0,
and names a capability that is present."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from conftest import REPO_ROOT

# The script asks the MCP tools and the HTTP server: without the `server` extra (CI's
# `default-install`) there is nothing to ask.
for module in ("mcp", "starlette", "uvicorn"):
    pytest.importorskip(module)

sys.path.insert(0, str(REPO_ROOT / "scripts"))

import rel_t10_unsupported as t10  # noqa: E402

SCRIPT = REPO_ROOT / "scripts" / "rel_t10_unsupported.py"
RECORD = json.loads(
    (
        REPO_ROOT / "evidence/REL080/98d31112676514219dce7cabbb192b019e14a1b2/rc/step8/t10.json"
    ).read_text("utf-8")
)


def _answers(document: dict[str, Any]) -> dict[str, Any]:
    """The record without what differs from run to run: the commit and pytest's times."""
    items = {
        item: {k: v for k, v in seen.items() if k != "last"}
        for item, seen in document["items"].items()
    }
    return {**document, "items": items, "commit": None}


def test_the_script_gives_the_seven_answers_of_the_record(tmp_path: Path) -> None:
    out = tmp_path / "t10.json"
    done = subprocess.run(
        [sys.executable, str(SCRIPT), str(out)],
        capture_output=True,
        text=True,
        check=False,
        cwd=tmp_path,
        timeout=600,
    )
    assert done.returncode == 0, done.stdout + done.stderr
    assert done.stdout.startswith("PASS T10 unsupported 7 of 7")
    written = json.loads(out.read_text("utf-8"))
    assert set(written) == set(RECORD)
    assert _answers(written) == _answers(RECORD)


def test_a_capability_that_is_present_is_named_and_fails_the_script(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    real = t10.call

    def with_publish(app: Any, tool: str, arguments: Any) -> Any:
        """A stub: the tool `publish_revision` is answered, as if the program had it."""
        if tool == "publish_revision":
            return real(app, "get_project", {})
        return real(app, tool, arguments)

    monkeypatch.setattr(t10, "call", with_publish)
    out = tmp_path / "t10.json"
    assert t10.main([str(out)]) == 1
    assert capsys.readouterr().out.startswith("FAIL T10 unsupported 6 of 7; publish")
    written = json.loads(out.read_text("utf-8"))
    assert written["passed"] is False
    assert [k for k, v in written["items"].items() if not v["unsupported"]] == ["publish"]
