"""PrISMa registration 14.6: the sorbents of a revision's isotherm sets, as `ValidationContext`'s
`confined`, read from the records on `v2_admission`'s compiled branch (beside
`units_v2.binding.with_record_components`).

A parameter set of `component_set.parameter_sets` with an `isotherm_*` entry names its sorbent by
the key of its `isotherm_t_ref`; the revision's components that key matches (ADR 0061 D5,
`records.lock.matches`, the lock's own function) are confined.

The run computes neither an adsorbed phase nor amounts other than mol (`adsorbed_refusals`)."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING, Any, Final

from openflowsheet.records.isotherm_rules import isotherm_sorbents
from openflowsheet.records.lock import matches
from openflowsheet.records.store import RecordStoreError
from openflowsheet.registry.tokens import Coded
from openflowsheet.revision_v2.definitions import used_definitions

if TYPE_CHECKING:
    from collections.abc import Mapping

    from openflowsheet.records.stack import StoreStack
    from openflowsheet.revision_v2 import RevisionV2, ValidationContext


def with_confined(
    context: ValidationContext, revision: RevisionV2, records: StoreStack
) -> ValidationContext:
    """`context` with the sorbents of the revision's isotherm sets confined
    (`confined_ids`). `context` itself when nothing is added."""
    confined = confined_ids(revision, records)
    if confined <= context.confined:
        return context
    return replace(context, confined=context.confined | confined)


def confined_ids(revision: RevisionV2, records: StoreStack) -> frozenset[str]:
    """The components of `revision` that are sorbents of its isotherm sets. A record no layer
    holds (`data_unavailable`) adds nothing, as in `with_record_components`; any other store
    error propagates."""
    document = revision.document["component_set"]
    bound = [
        (entry["id"], entry["record"], _inchikey(records, entry["record"]))
        for entry in document["components"]
    ]
    return frozenset(
        ident
        for sha in document["parameter_sets"]
        for match in _sorbent_matches(records, sha)
        for ident, record_sha, inchikey in bound
        if matches(match, record_sha, inchikey)
    )


#: The foundation of a component whose amounts are on a basis other than `mol`.
_BASIS_FOUNDATION: Final = {"kg": "X19", "segment_mol": "X20"}


def adsorbed_refusals(revision: RevisionV2, records: StoreStack) -> tuple[Coded, ...]:
    """Of the components in a substream of a used definition, by id: `adsorbed_phase:<c>` for a
    confined one, and `amount_basis:<c>:<basis>` for another whose record is not on `mol`."""
    document = revision.document
    held = {
        component
        for definition in used_definitions(document)
        for substream in definition["substreams"]
        for component in substream["components"]
    }
    confined = confined_ids(revision, records)
    found = []
    for entry in sorted(document["component_set"]["components"], key=lambda e: e["id"]):
        ident = entry["id"]
        if ident not in held:
            continue
        if ident in confined:
            found.append(_unavailable(f"adsorbed_phase:{ident}", "design-lane"))
            continue
        record = _read(records, entry["record"])
        basis = None if record is None else record.get("amount_basis")
        if basis in _BASIS_FOUNDATION:
            found.append(_unavailable(f"amount_basis:{ident}:{basis}", _BASIS_FOUNDATION[basis]))
    return tuple(found)


def _unavailable(construct: str, foundation: str) -> Coded:
    return Coded("construct_unavailable", {"construct": construct, "foundation": foundation})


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
