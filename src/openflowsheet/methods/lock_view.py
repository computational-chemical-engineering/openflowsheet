"""The data lock as a composition reads it (ADR 0063 D2, ADR 0061 D10), F4-WO2.

A `DataLock` is an `openflowsheet-data-lock-v1` document (`records.lock.build_lock`) with the
records its SHAs name, resolved, and each substream's component ids (the material definition's,
ADR 0062 D3; the lock itself does not say which substream a component is in). It is read-only
and holds no cache: `compose` reads it afresh each call.

`narrowed(substream, method, version)` is D2's `L_m`, the lock restricted to one substream and
one method, an `openflowsheet-data-lock-v1` document:

- `components`: the substream's entries, in revision order;
- `parameter_sets`: every set with at least one key matched to them (ADR 0061 D5: by record SHA
  or by an InChIKey one of them carries), ascending;
- `methods`: this substream's entry for the method;
- `method_options`: this method's options, if the lock has any.

The module reads no store and imports nothing from `records` or `registry`, so the composed
methods' implementation sets (ADR 0060 D3's import closure) stay narrow (DECISION F4-WO2-2).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from types import MappingProxyType
from typing import Any

__all__ = ["DataLock", "LockViewError"]

Record = Mapping[str, Any]


class LockViewError(ValueError):
    """A lock view off D10's shape: a substream naming a component the lock does not bind, a
    SHA with no resolved record, or a composition of a method the lock does not hold for the
    substream (a caller's bug, not a refusal)."""


class DataLock:
    """A data lock with its records resolved and its substreams' component ids."""

    def __init__(
        self,
        lock: Mapping[str, Any],
        records: Mapping[str, Record],
        substreams: Mapping[str, Sequence[str]],
    ) -> None:
        self._lock = lock
        self._records = MappingProxyType(dict(records))
        self._order = {item["id"]: index for index, item in enumerate(lock["components"])}
        self._sha = {item["id"]: item["record"] for item in lock["components"]}
        named = [*self._sha.values(), *lock["parameter_sets"]]
        missing = [sha for sha in named if sha not in records]
        if missing:
            raise LockViewError(f"no record resolved for {missing[0]}")
        members: dict[str, tuple[str, ...]] = {}
        for substream, ids in substreams.items():
            unbound = [ident for ident in ids if ident not in self._order]
            if unbound or len(set(ids)) != len(ids):
                raise LockViewError(f"substream {substream!r}: components {list(ids)} off the lock")
            members[substream] = tuple(ids)
        self._substreams = MappingProxyType(members)

    @classmethod
    def resolved(
        cls,
        lock: Mapping[str, Any],
        resolve: Callable[[str], Record],
        substreams: Mapping[str, Sequence[str]],
    ) -> DataLock:
        """The view of `lock` with each SHA resolved by `resolve` (`StoreStack.record`)."""
        shas = [item["record"] for item in lock["components"]] + list(lock["parameter_sets"])
        return cls(lock, {sha: resolve(sha) for sha in shas}, substreams)

    @property
    def document(self) -> Mapping[str, Any]:
        """The lock document."""
        return self._lock

    def record(self, sha: str) -> Record:
        """The resolved record of `sha`."""
        return self._records[sha]

    def components(self, substream: str) -> tuple[tuple[str, str], ...]:
        """`(component id, record SHA)` of the substream's components, in the substream's order
        (the order of an `EvaluationState`'s amounts)."""
        return tuple((ident, self._sha[ident]) for ident in self._members(substream))

    def parameter_sets(self, substream: str) -> tuple[str, ...]:
        """The SHAs of the lock's parameter sets with at least one key matched to the
        substream's records (ADR 0061 D5), ascending (the lock's order)."""
        shas = {sha for _, sha in self.components(substream)}
        keys = {self._records[sha].get("identifiers", {}).get("inchikey") for sha in shas} - {None}
        return tuple(
            sha
            for sha in self._lock["parameter_sets"]
            if any(
                component["match"].get("record") in shas
                or component["match"].get("inchikey") in keys
                for component in self._records[sha].get("components", ())
            )
        )

    def method_row(self, substream: str, method: str, version: str) -> Mapping[str, str]:
        """The lock's `methods` row of (substream, method, version)."""
        for row in self._lock["methods"]:
            if (row["substream"], row["method"], row["version"]) == (substream, method, version):
                found: Mapping[str, str] = row
                return found
        raise LockViewError(f"the lock holds no {method} {version} for substream {substream!r}")

    def narrowed(self, substream: str, method: str, version: str) -> dict[str, Any]:
        """D2's `L_m` of the substream and method (module docstring)."""
        options = self._lock["method_options"]
        return {
            "lock_format": self._lock["lock_format"],
            "components": [
                {"id": ident, "record": sha}
                for ident, sha in sorted(self.components(substream), key=self._revision_order)
            ],
            "parameter_sets": list(self.parameter_sets(substream)),
            "methods": [dict(self.method_row(substream, method, version))],
            "method_options": {method: dict(options[method])} if method in options else {},
        }

    def _revision_order(self, pair: tuple[str, str]) -> int:
        return self._order[pair[0]]

    def _members(self, substream: str) -> tuple[str, ...]:
        try:
            return self._substreams[substream]
        except KeyError:
            raise LockViewError(f"no substream {substream!r}") from None
