"""The store stack (ADR 0061 D8): reads through `[project store, legacy store]`, writes to the
project store.

A record already in the project store is not written again (the write protocol keeps an existing
object). A legacy record the project registers, or that a data lock built for it names (F3-WO4),
is copied into the project store (`adopt`), so the project keeps it however the package is
installed. A SHA no layer holds is `data_unavailable(<sha>)`.

The **legacy store** is read-only and virtual: on first access it stores, in memory, the records
its loader gives (F3-WO3's import of the profiled files available as package data or in a source
checkout, with its drift check against the committed legacy index). A file that is not available
contributes no records. The installation's legacy store is opened by digest (PERF E0, design
§10.3): its first access reads and checks every file's bytes (integrity stays eager), and a file is
imported at the first read of one of its records; a key lookup or a listing imports every file
first.
"""

from __future__ import annotations

import threading
from collections.abc import Callable, Iterable, Mapping
from typing import Any, Final

from openflowsheet.records.importers.legacy import available_parts
from openflowsheet.records.model import RecordOutcome
from openflowsheet.records.store import ObjectRow, RecordStore, RecordStoreError, Registration
from openflowsheet.registry.tokens import Coded

#: What a legacy loader returns: the normalised identity projections of the available records.
LegacyLoader = Callable[[], Iterable[Mapping[str, Any]]]
#: What a legacy opener returns (PERF E0): each record's SHA mapped to the loader of the part (a
#: legacy file) that holds it; one loader gives every record of its part.
LegacyOpener = Callable[[], Mapping[str, Callable[[], Iterable[Mapping[str, Any]]]]]


def unavailable(sha: str) -> Coded:
    """Q9.R7's `data_unavailable(<sha>)`: no store of the stack holds the record."""
    return Coded("data_unavailable", {"sha": sha})


class LegacyStore:
    """D8's read-only virtual legacy store: an in-memory store filled from `loader` at its
    first access (the loader runs once), or opened by digest from `opener` (`by_digest`)."""

    def __init__(self, loader: LegacyLoader | None, *, opener: LegacyOpener | None = None) -> None:
        self._loader = loader
        self._opener = opener
        self._store: RecordStore | None = None
        self._lock = threading.Lock()

    @classmethod
    def by_digest(cls, opener: LegacyOpener) -> LegacyStore:
        """A legacy store whose first access runs `opener` (the eager checks and the digest
        index) and whose parts are loaded at the first read of one of their records."""
        return cls(None, opener=opener)

    def store(self) -> RecordStore:
        """The in-memory store: filled, or opened by digest, at the first call."""
        with self._lock:
            if self._store is None:
                if self._opener is not None:
                    self._store = _PartStore(self._opener())
                    return self._store
                assert self._loader is not None
                store = RecordStore.in_memory()
                for record in self._loader():
                    store.add(record)
                self._store = store
            return self._store


class _PartStore(RecordStore):
    """An in-memory store filled part by part (PERF E0): reading a SHA loads the part that holds
    it, and a SHA no part is indexed under loads every part before it is answered as not held, so
    a stale index is refused as the eager fill refuses it (DECISION E0-1); a key lookup, the object
    list, registrations, rights and a rebuild load every part first. A part whose loader raises
    stays unloaded, so the next read retries it."""

    def __init__(self, parts: Mapping[str, Callable[[], Iterable[Mapping[str, Any]]]]) -> None:
        super().__init__(None)
        self._parts = dict(parts)
        self._filling = threading.Lock()

    def _load(self, sha: str | None) -> None:
        with self._filling:
            # Another thread may have loaded the part while this one waited (review S1): re-check
            # under the lock, so a second first-read of one part neither imports every part nor
            # meets a refusal that depends on thread timing.
            if sha is not None and super().object_bytes(sha) is not None:
                return
            if sha is None or sha not in self._parts:
                loaders = list(dict.fromkeys(self._parts.values()))
            else:
                loaders = [self._parts[sha]]
            for load in loaders:
                for record in list(load()):
                    self.add(record)
                self._parts = {k: v for k, v in self._parts.items() if v is not load}

    def object_bytes(self, sha: str) -> bytes | None:
        found = super().object_bytes(sha)
        if found is None and self._parts:
            self._load(sha)
            found = super().object_bytes(sha)
        return found

    def shas_for(
        self, scheme: str, value: str, *, record_type: str | None = None
    ) -> frozenset[str]:
        self._load(None)
        return super().shas_for(scheme, value, record_type=record_type)

    def objects(self) -> list[ObjectRow]:
        self._load(None)
        return super().objects()

    def registrations(self, sha: str) -> list[dict[str, Any]]:
        self._load(None)
        return super().registrations(sha)

    def rights_rows(self) -> list[dict[str, Any]]:
        self._load(None)
        return super().rights_rows()

    def rebuild(self) -> tuple[Coded, ...]:
        self._load(None)
        return super().rebuild()


#: ADR 0061 D8: the installation's records, one legacy store per process (PERF P1-4), opened by
#: digest (PERF E0).
INSTALLATION_LEGACY: Final = LegacyStore.by_digest(available_parts)


class StoreStack:
    """D8's stack over a project store and, when given, the legacy store. It is the `KeyIndex`
    resolution (`records.resolve`) reads. `revisions`, when given, reads the project's v2 revision
    of a `content_hash`: the template store of ADR 0065 D13."""

    def __init__(
        self,
        project: RecordStore,
        legacy: LegacyStore | None = None,
        revisions: Callable[[str], Mapping[str, Any] | None] | None = None,
    ) -> None:
        self.project = project
        self.legacy = legacy
        self.revisions = revisions

    def layers(self) -> tuple[RecordStore, ...]:
        """The stores in read order: the project store, then the legacy store."""
        return (self.project,) if self.legacy is None else (self.project, self.legacy.store())

    def object_bytes(self, sha: str) -> bytes:
        """The verified bytes of record `sha` from the first layer holding it. Raises
        `data_unavailable(<sha>)` when none does, `store_object_corrupt` from a corrupt file."""
        for layer in self.layers():
            data = layer.object_bytes(sha)
            if data is not None:
                return data
        raise RecordStoreError(unavailable(sha))

    def record(self, sha: str) -> Mapping[str, Any]:
        """The identity projection of record `sha` from the first layer holding it. Raises as
        `object_bytes` does."""
        for layer in self.layers():
            found = layer.record(sha)
            if found is not None:
                return found
        raise RecordStoreError(unavailable(sha))

    def shas_for(
        self, scheme: str, value: str, *, record_type: str | None = None
    ) -> frozenset[str]:
        """The SHAs, over every layer, of the records (of `record_type`, when given) holding D9
        key `scheme:value`."""
        found: frozenset[str] = frozenset()
        for layer in self.layers():
            found |= layer.shas_for(scheme, value, record_type=record_type)
        return found

    def register(
        self, outcome: RecordOutcome, *, principal: str, at: str | None = None
    ) -> Registration:
        """Register an identified record in the project store (`RecordStore.register`); a legacy
        record registered so is thereby copied into it."""
        return self.project.register(outcome, principal=principal, at=at)

    def adopt(self, sha: str) -> bool:
        """Copy record `sha` into the project store from the first lower layer holding it (D8:
        a data lock names it); returns whether this call wrote the object. A record the
        project store holds already is not written again. Raises `data_unavailable(<sha>)` when
        no layer holds it."""
        if self.project.object_bytes(sha) is not None:
            return False
        record = self.record(sha)
        return self.project.add(record, expected=sha)[1]
