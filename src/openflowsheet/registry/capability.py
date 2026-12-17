"""The admission function (ADR 0060 D5).

`admit(unit, method, definition)` is a pure, deterministic function of three registered
descriptors. It reads no platform, file, clock or environment, so the admission set is identical on
every platform (R0). The steps, in order, stop at the first refusal:

```
0. unit.payload.bindable is false               -> model_unsupported(<unit id>)
0a. unit.payload.coverage.feed is "liquid" and method.payload.liquid_excludes is non-empty
                                                -> liquid_components_excluded(U, M)
0b. unit.payload.coverage.min_components (default 1) > method.payload.max_components (default
    unbounded)                                  -> too_few_components(U, M)
1. P_m = provides(method), P_d = provides(definition)
   "conn:<definition id>" not satisfied by P_m  -> capability_missing(U, M, conn:<definition id>)
2. for clause in normalised unit.requires:
       no token t of clause satisfied by S(t)   -> capability_missing(U, M, <render(clause)>)
       where S(t) = P_d if t is a conn: token, else P_m ∪ P_d
3. for clause in normalised method.requires:
       no token of clause satisfied by P_d      -> capability_missing(U, M, <render(clause)>)
4. admitted; notices = sorted(evidence notices of unit, method, definition)   (D9)
```

Step 0a is ADR 0065 D5's amendment (card ofs-line07-prc1-liquid-2): a unit whose D16 coverage feed
is a liquid is refused on a method whose liquid cannot hold some of its components (`pr-c1-v1`'s
H2, N2, Ar and CH4, ADR 0026), since no liquid state of the method's components exists. Step 0b is
ADR 0065 Amendment 8 (1) (card ofs-line07-adr0065-am8): a unit whose equations need at least k
distinct components (a conversion reaction: k = 2) is refused on a method whose composition
represents fewer (`composed.iapws95-v1`, `composed.coolprop-heos-v1`: `max_components: 1`).
`capability_unresolved(<token>)` notices (D4) are attached whether the pair is admitted or
refused. Admission checks no platform, component coverage, parameter or revision content: factory
resolution and validation do. The frozen core is D5 for **single-side units** (D12); ADR-F6 may add
per-side `requires` additively.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Final, Protocol

from openflowsheet.registry.descriptor import Registered
from openflowsheet.registry.tokens import Coded, Token, parse, render, satisfied


@dataclass(frozen=True)
class Admission:
    """D5's verdict on one (unit, method, definition) triple."""

    admitted: bool
    refusal: Coded | None
    notices: tuple[Coded, ...]

    def as_document(self) -> dict[str, Any]:
        return {
            "admitted": self.admitted,
            "refusal": None if self.refusal is None else self.refusal.as_document(),
            "notices": [notice.as_document() for notice in self.notices],
        }


def _sorted_notices(notices: Iterable[Coded]) -> tuple[Coded, ...]:
    unique = {notice.sort_key(): notice for notice in notices}
    return tuple(unique[key] for key in sorted(unique))


def _expect(descriptor: Registered, kind: str) -> None:
    if descriptor.kind != kind:
        raise ValueError(f"{descriptor.id!r} is a {descriptor.kind}, not a {kind}")


#: ADR 0065 Amendment 8 (2): a unit's `coverage.min_components` when it declares none.
MIN_COMPONENTS_DEFAULT: Final = 1


def _coverage_refusal(unit: Registered, method: Registered) -> Coded | None:
    """Steps 0a and 0b: the refusal of a unit whose D16 `coverage` the method cannot pose, or
    `None` (a unit without a `coverage` block is not judged here)."""
    coverage = unit.payload.get("coverage")
    if not isinstance(coverage, Mapping):
        return None
    pair = {"unit": unit.id, "method": method.id}
    if coverage.get("feed") == "liquid" and method.payload.get("liquid_excludes"):
        return Coded("liquid_components_excluded", pair)
    bound = method.payload.get("max_components")
    if bound is not None and coverage.get("min_components", MIN_COMPONENTS_DEFAULT) > bound:
        return Coded("too_few_components", pair)
    return None


def admit(unit: Registered, method: Registered, definition: Registered) -> Admission:
    """D5 over three registered descriptors (`unit_model`, `property_method`,
    `connection_definition`). A token is resolved unless one of the three lists it in its
    `unresolved` (D4: an unregistered name is never satisfied)."""
    _expect(unit, "unit_model")
    _expect(method, "property_method")
    _expect(definition, "connection_definition")
    unresolved_tokens = (*unit.unresolved, *method.unresolved, *definition.unresolved)
    unresolved = {(token.space, token.name) for token in map(parse, unresolved_tokens)}

    def resolved(token: Token) -> bool:
        return (token.space, token.name) not in unresolved

    flags = tuple(Coded("capability_unresolved", {"token": token}) for token in unresolved_tokens)

    def refuse(capability: str) -> Admission:
        refusal = Coded(
            "capability_missing", {"unit": unit.id, "method": method.id, "capability": capability}
        )
        return Admission(False, refusal, _sorted_notices(flags))

    if unit.payload.get("bindable") is False:
        return Admission(
            False, Coded("model_unsupported", {"model": unit.id}), _sorted_notices(flags)
        )
    excluded = _coverage_refusal(unit, method)
    if excluded is not None:
        return Admission(False, excluded, _sorted_notices(flags))
    p_m = method.provides
    p_d = definition.provides
    own = f"conn:{definition.id}"
    if not satisfied(own, p_m, resolved):
        return refuse(own)
    for clause in unit.requires:
        if not any(
            satisfied(token, p_d if parse(token).space == "conn" else (*p_m, *p_d), resolved)
            for token in clause
        ):
            return refuse(render(clause))
    for clause in method.requires:
        if not any(satisfied(token, p_d, resolved) for token in clause):
            return refuse(render(clause))
    evidence = (
        *unit.evidence_notices(),
        *method.evidence_notices(),
        *definition.evidence_notices(),
    )
    return Admission(True, None, _sorted_notices((*evidence, *flags)))


class RegistryView(Protocol):
    """What `admission_matrix` reads of a registry: its registered descriptors, sorted."""

    def descriptors(self, kinds: Sequence[str] | None = None) -> tuple[Registered, ...]: ...


@dataclass(frozen=True)
class Verdict:
    """One row of the admission matrix."""

    unit: Registered
    method: Registered
    admission: Admission


def admission_matrix(registry: RegistryView, definition: Registered) -> tuple[Verdict, ...]:
    """D5: every (unit, method) verdict over the registered `unit_model` × `property_method`
    descriptors on `definition`, sorted by (unit id, unit version, method id, method version):
    the input of §2.4.3's coverage matrix (F6)."""
    units = registry.descriptors(("unit_model",))
    methods = registry.descriptors(("property_method",))
    return tuple(
        Verdict(unit, method, admit(unit, method, definition))
        for unit in units
        for method in methods
    )
