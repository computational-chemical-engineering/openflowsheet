"""PrISMa registration 14.6: the sorbents of a revision's isotherm sets, as `ValidationContext`'s
`confined`, read from the records on `v2_admission`'s compiled branch (beside
`units_v2.binding.with_record_components`).

A parameter set of `component_set.parameter_sets` with an `isotherm_*` entry names its sorbent by
the key of its `isotherm_t_ref`; the revision's components that key matches (ADR 0061 D5,
`records.lock.matches`, the lock's own function) are confined."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, Any

from openflowsheet.records.isotherm_rules import isotherm_sorbents
from openflowsheet.records.lock import matches
from openflowsheet.records.store import RecordStoreError

if TYPE_CHECKING:
    from collections.abc import Mapping

    from openflowsheet.records.stack import StoreStack
    from openflowsheet.revision_v2 import RevisionV2, ValidationContext


def with_confined(
    context: ValidationContext, revision: RevisionV2, records: StoreStack
) -> ValidationContext:
    """`context` with the sorbents of the revision's isotherm sets confined. A record no layer
    holds (`data_unavailable`) adds nothing, as in `with_record_components`; any other store
    error propagates. `context` itself when nothing is added."""
    document = revision.document["component_set"]
    bound = [
        (entry["id"], entry["record"], _inchikey(records, entry["record"]))
        for entry in document["components"]
    ]
    confined = {
        ident
        for sha in document["parameter_sets"]
        for match in _sorbent_matches(records, sha)
        for ident, record_sha, inchikey in bound
        if matches(match, record_sha, inchikey)
    }
    if confined <= context.confined:
        return context
    return replace(context, confined=context.confined | frozenset(confined))


def _read(records: StoreStack, sha: str) -> Mapping[str, Any] | None:
    """The record `sha`, `None` when no layer holds it (`data_unavailable`)."""
    try:
        found: Mapping[str, Any] = records.record(sha)
    except RecordStoreError as error:
        if error.coded is not None and error.coded.code == "data_unavailable":
            return None
        raise
    return found


def _inchikey(records: StoreStack, sha: str) -> str | None:
    record = _read(records, sha)
    return None if record is None else record.get("identifiers", {}).get("inchikey")


def _sorbent_matches(records: StoreStack, sha: str) -> list[Mapping[str, Any]]:
    """The `match` of each component of parameter set `sha` that is the sorbent of its isotherm
    entries (none for a record that is no isotherm set)."""
    record = _read(records, sha)
    if record is None or record["record_type"] != "parameter_set":
        return []
    named = isotherm_sorbents(record)
    return [item["match"] for item in record["components"] if item["key"] in named]
