"""F4-WO2 test support: data locks of the legacy records, the four compositions, and a bitwise
comparison of provider results that counts the floats it compares.

A lock here is built as ADR 0061 D10 builds one (`records.lock.build_lock` over a store stack
holding the legacy records), with one substream, `mixed`, holding the named components.
"""

from __future__ import annotations

import copy
import struct
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import fields, is_dataclass
from typing import Any

from openflowsheet.methods.compose import ComposedProvider, compose
from openflowsheet.methods.lock_view import DataLock
from openflowsheet.records import identify
from openflowsheet.records.importers.legacy import available_records, committed_index
from openflowsheet.records.lock import build_lock, method_entry
from openflowsheet.records.stack import LegacyStore, StoreStack
from openflowsheet.records.store import RecordStore
from openflowsheet.registry import default_registry
from openflowsheet.registry.descriptor import Registered

SUBSTREAM = "mixed"
WATER_INCHIKEY = "XLYOFNOQVPJJNP-UHFFFAOYSA-N"

#: Each delegating method: (legacy provider id, the legacy file of its records, the component ids
#: of the substream, or `None` for the file's whole component set in file order).
METHODS: Mapping[str, tuple[str, str, tuple[str, ...] | None]] = {
    "composed.pr-c1-v1": ("pr-c1-v1", "benchmarks/m01/components.yaml", None),
    "composed.wilson-ig-v2": ("wilson-ig-v2", "benchmarks/s10/records.yaml", None),
    # `s05`'s water: identified by CAS, M = `iapws95.M` (D2, ADR 0063 Amendment SL-09).
    "composed.iapws95-v1": ("iapws95-v1", "benchmarks/s05/components.yaml", ("H2O",)),
    "composed.coolprop-heos-v1": ("coolprop-heos-v1", "benchmarks/s07/components.yaml", ("R134a",)),
}


def stack() -> StoreStack:
    """A fresh stack: an empty in-memory project store over the legacy store."""
    return StoreStack(RecordStore.in_memory(), LegacyStore(available_records))


def indexed(path: str) -> list[Mapping[str, Any]]:
    """The committed legacy index's rows of the file at `path`, in index order."""
    (entry,) = [entry for entry in committed_index()["files"] if entry["path"] == path]
    return list(entry["records"])


def method(identifier: str) -> Registered:
    return default_registry().resolve("property_method", identifier)


def lock_of(
    components: Sequence[tuple[str, str]],
    parameter_sets: Iterable[str],
    methods: Sequence[Registered],
    store: StoreStack,
    *,
    substreams: Mapping[str, Sequence[str]] | None = None,
    options: Mapping[str, Mapping[str, Any]] | None = None,
) -> DataLock:
    """The lock of `components` ((id, SHA) in revision order), with each method bound on the
    first substream of `substreams` (default: one substream, `mixed`, of every component)."""
    members = substreams or {SUBSTREAM: [ident for ident, _ in components]}
    rows = [method_entry(next(iter(members)), descriptor) for descriptor in methods]
    lock = build_lock(components, parameter_sets, rows, options or {}, store)
    return DataLock.resolved(lock, store.record, members)


def legacy_lock(identifier: str, store: StoreStack | None = None) -> DataLock:
    """The lock D2 admits for the delegating method `identifier` (`METHODS`)."""
    _, path, ids = METHODS[identifier]
    rows = indexed(path)
    components = [
        (row["id"], row["sha256"])
        for row in sorted(
            (row for row in rows if row["record_type"] == "component"),
            key=lambda row: row["position"],
        )
        if ids is None or row["id"] in ids
    ]
    sets = [row["sha256"] for row in rows if row["record_type"] == "parameter_set"]
    return lock_of(components, sets if ids is None else (), [method(identifier)], store or stack())


def water_with_formation(store: StoreStack, offset: float = 0.0) -> DataLock:
    """`composed.iapws95-v1`'s lock on `s05`'s water given `l01`'s H2O `formation` (Δf h°(ig) +
    `offset` J/mol), registered in `store`'s project store: the formation-data path on the record
    D2 admits (`s05` itself carries none; ADR 0063 Amendment SL-09)."""
    (row,) = indexed("benchmarks/s05/components.yaml")
    (source,) = [
        r
        for r in indexed("benchmarks/l01/components.yaml")
        if r["record_type"] == "component" and r["id"] == "H2O"
    ]
    record = copy.deepcopy(dict(store.record(row["sha256"])))
    donor = store.record(source["sha256"])
    record["formation"] = copy.deepcopy(donor["formation"])
    record["sources"] = {**record["sources"], **copy.deepcopy(donor["sources"])}  # its provenance
    record["formation"][0]["h"]["value"] = float(record["formation"][0]["h"]["value"]) + offset
    outcome = identify(record)
    assert outcome.errors == (), outcome.errors
    sha = store.register(outcome, principal="tester").record_sha256
    return lock_of([("H2O", sha)], (), [method("composed.iapws95-v1")], store)


def composed(identifier: str) -> ComposedProvider:
    """A fresh composition of `identifier` on its legacy lock."""
    return compose(method(identifier), legacy_lock(identifier), SUBSTREAM)


class Bitwise:
    """Compares two values structurally; floats by their IEEE-754 bit patterns. Counts the
    floats compared."""

    def __init__(self) -> None:
        self.floats = 0

    def equal(self, a: Any, b: Any, where: str = "") -> None:
        if isinstance(a, float) or isinstance(b, float):
            assert isinstance(a, float) and isinstance(b, float), (where, a, b)
            assert struct.pack("<d", a) == struct.pack("<d", b), (where, a, b)
            self.floats += 1
            return
        if is_dataclass(a) and not isinstance(a, type):
            assert type(a) is type(b), (where, type(a), type(b))
            for item in fields(a):
                self.equal(getattr(a, item.name), getattr(b, item.name), f"{where}.{item.name}")
            return
        if isinstance(a, Mapping):
            assert isinstance(b, Mapping) and list(a) == list(b), (where, a, b)
            for key in a:
                self.equal(a[key], b[key], f"{where}[{key}]")
            return
        if isinstance(a, tuple | list):
            assert type(a) is type(b) and len(a) == len(b), (where, a, b)
            for position, (x, y) in enumerate(zip(a, b, strict=True)):
                self.equal(x, y, f"{where}[{position}]")
            return
        assert type(a) is type(b) and a == b, (where, a, b)


def results_equal(
    check: Bitwise, composed_result: Any, legacy_result: Any, provider_id: str, where: str
) -> None:
    """D2: a composed result is the legacy one with the composed method's `provider_id`."""
    assert composed_result.provider_id == provider_id, where
    for item in fields(legacy_result):
        if item.name != "provider_id":
            check.equal(
                getattr(composed_result, item.name),
                getattr(legacy_result, item.name),
                f"{where}.{item.name}",
            )
