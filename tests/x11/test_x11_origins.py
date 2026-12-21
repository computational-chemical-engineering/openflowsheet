"""X11-WO3: the estimated flag on record search (`docs/derivations/X11-registration.md` 1.4, 7).

Assertions: X11.E3 (`search_records` items carry `origins`, the sorted union of
`provenance.origin` over a record's Constants and entries, and no other member of an item changes)
and X11.E4 (`estimated_data_read` is a complete catalogue entry that `explain` renders). The run
notice is X11.E1 (`tests/f4/test_q9_route.py`) and X11.E2 (`tests/test_f8_run_evidence.py`).
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest
from test_x11_fit import _base

from openflowsheet.application.local import LocalApplication
from openflowsheet.application.operations import dispatch
from openflowsheet.messages.catalogue import CATALOGUE

ITEM_MEMBERS = {
    "amount_basis",
    "effective_rights",
    "id",
    "identifiers",
    "name",
    "origins",
    "record_sha256",
    "record_type",
    "source_ids",
    "store",
}


@pytest.fixture
def app() -> Iterator[LocalApplication]:
    with LocalApplication.in_memory() as opened:
        yield opened


def _item(app: LocalApplication, **request: Any) -> dict[str, Any]:
    (item,) = dispatch(app, "search_records", request)["items"]
    assert isinstance(item, dict)
    return item


def _formation_estimated() -> dict[str, Any]:
    """The synthetic base (every datum origin [synthetic]) with one formation `h` [estimated]."""
    record = _base()
    record["formation"] = [
        {
            "phase": "ig",
            "h": {
                "value": 0.0,
                "unit": "J/mol",
                "kind": "molar_enthalpy",
                "provenance": {
                    "origin": ["estimated"],
                    "derivation": "generated",
                    "source": "base",
                },
            },
        }
    ]
    return record


def test_x11_e3_origins_is_the_sorted_union_over_entries_and_constants(
    app: LocalApplication,
) -> None:
    plain = dispatch(app, "register_record", {"record": _base()})["results"][0]["record_sha256"]
    assert _item(app, key="X11BASE")["origins"] == ["synthetic"]
    flagged = _formation_estimated()
    flagged["id"] = "X11FORM"
    dispatch(app, "register_record", {"record": flagged})
    item = _item(app, key="X11FORM")
    # the only estimated datum is formation[0].h; the Constants and entries are synthetic
    assert item["origins"] == ["estimated", "synthetic"]
    assert item["record_sha256"] != plain
    assert set(item) == ITEM_MEMBERS


def test_x11_e3_the_m01_nitrogen_legacy_record_lists_computed_and_measured(
    app: LocalApplication,
) -> None:
    page = dispatch(app, "search_records", {"key": "N2", "limit": 20})["items"]
    (item,) = [i for i in page if i["source_ids"] == ["legacy.m01"]]
    assert item["origins"] == ["computed", "measured"]
    assert set(item) == ITEM_MEMBERS


def test_x11_e4_the_notice_is_a_complete_catalogue_entry() -> None:
    entry = CATALOGUE.entry("estimated_data_read")
    assert entry is not None
    assert (entry.family, entry.kind, entry.complete) == ("notice", "notice", True)
    assert [name for name in entry.args] == ["component", "entry"]
