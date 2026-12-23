"""The revision's assignment of property methods to state points and streams (review F4 M-2, ADR
0063 D5 per instance, D8).

Which method a unit is evaluated by is a declaration, so the verifier reads it from copies of the
revision's `property_methods`, `connections` and `specifications`, never from the run: not from the
solver's model, the topology or the lock. An override names its instance's method, the default every
other instance's; a point `<U>#<p>` is U's, a derived specification's point `<S>#xp` and a
connection's stream its producer's (Q1.R3)."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Final

__all__ = ["MethodAssignment", "mismatch"]

#: `units_v2.compile`'s XP point name (sheet C3): the derived point is `<S>#xp`.
_XP_POINT: Final = "xp"


@dataclass(frozen=True)
class MethodAssignment:
    """The default method's id, the override by instance, the producing instance by connection and
    the connection by derived specification or derived signal probe (whose point is `<c>#xp`)."""

    default: str
    overrides: Mapping[str, str]
    producers: Mapping[str, str]
    derived: Mapping[str, str]

    @classmethod
    def read(
        cls,
        property_methods: Mapping[str, Any],
        connections: Sequence[Mapping[str, Any]],
        specifications: Sequence[Mapping[str, Any]],
    ) -> MethodAssignment:
        targets = {s["id"]: s["target"] for s in specifications}
        targets |= {c["id"]: c["from"]["probe"] for c in connections if "probe" in c["from"]}
        material = [c for c in connections if c["kind"] == "material"]
        return cls(
            property_methods["default"],
            {o["instance"]: o["method_set"] for o in property_methods["overrides"]},
            {c["id"]: c["from"]["instance"] for c in material},
            {i: t["stream"] for i, t in targets.items() if "derived" in t and "stream" in t},
        )

    def of_stream(self, connection: str) -> str | None:
        """The method id of `connection`'s producer; `None` for a connection not declared."""
        producer = self.producers.get(connection)
        return None if producer is None else self.overrides.get(producer, self.default)

    def of_point(self, point: str) -> str | None:
        """The method id the state point `point` is to be evaluated by."""
        owner, _, name = point.partition("#")
        if name == _XP_POINT and owner in self.derived:
            return self.of_stream(self.derived[owner])
        return self.overrides.get(owner, self.default)


def mismatch(found: Iterable[str], assigned: str | None) -> str | None:
    """The failing row's reason when a method id of `found` is not the `assigned` one (the first
    such); `assigned` `None`: the revision has no such stream."""
    wrong = next((method for method in found if method != assigned), None)
    return None if wrong is None else f"method_not_assigned({wrong}, {assigned or 'none'})"
