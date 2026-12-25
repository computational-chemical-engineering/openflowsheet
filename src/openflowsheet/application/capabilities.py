"""The registry's two operations (ADR 0060 D11, ADR 0019 Amendment 7): `list_capabilities` and
`check_admission`, over a built registry (`openflowsheet.registry`).

Both read the registry only: no project state, no file, no clock. `LocalApplication` authorizes
the call (`read`) and audits a refusal; the CLI's `capabilities` and `admission` commands call the
same functions on the process registry, without a project.

`capability_page` lists the registered descriptors sorted by (kind, id, version key), filtered by
kind and id prefix. The cursor is the base64url (no padding) of the canonical JSON of the last
item's `[kind, id, version]`; the next page holds the items after it in that order, so a cursor
stays valid whatever was registered since, and a page never repeats an item.

`admission_report` takes the pair form: D5 on the unit, method and definition named, the
versions defaulting to the highest registered. The definition defaults to the unit's one `conn:`
requirement when it names exactly one. An unknown id or version is `not_found` with
`detail {kind, id, version?, suggestions}`. Admission is a query, not a use: nothing is recorded
in the usage record (F1 decision W3-11).

The draft form (F1-WO4b) takes a schema_version 1 revision: one pair per unit instance, in
document order, (the instance's model id, the provider id `component_basis(document)` selects,
`nTP-v1`), each at the highest registered versions (the revision's `model.version` is not a
registry version and is not read; F1 decision W4b-2); `admitted` is their conjunction. It reads
`schema_version`, the component set and the instances' ids and model ids, nothing else:
admission does not validate a revision (D5; W4b-1). A later `schema_version` is
`revision_unsupported` (ADR-F2's validator reads v2). `components_unsupported` from the basis
selection is `revision_unsupported` with the binder's refusal as `unbound` (`<kind>(<code>)`, as
a solve's) and its `hint`. A model id no unit model is registered under is `not_found` for the
whole report with `detail.suggestions`, as in the pair form (W4b-3), and `detail.pointer` names
the instance (`/revision/instances/<i>/model/id`; F1 review N-5).

The per-side form (ADR 0065 D5, ADR 0019 Amendment 10; R-1079) takes a unit and a (method,
definition) per side, each at the highest registered version: `units_v2.admission`'s per-side
verdicts, one pair per side evaluated in manifest order up to and including the first refused
side, whose `capability_missing` carries `params.side`. A side set other than the unit's manifest
sides (`main` for a unit without `sides`) is `invalid_request` at `/sides/sides`. A unit without
`sides` sent with `{"main": {method, definition}}` reports exactly the pair form's verdict.
"""

from __future__ import annotations

import base64
import binascii
import json
import re
from collections.abc import Mapping, Sequence
from typing import Any, Final

from openflowsheet.application.errors import api_error
from openflowsheet.application.inspection_types import (
    AdmissionPair,
    AdmissionReport,
    CapabilityDescriptor,
    CapabilityPage,
)
from openflowsheet.canonical import canonical_json
from openflowsheet.messages.render import closest
from openflowsheet.models.revision_flowsheet import RevisionError, component_basis
from openflowsheet.registry import Registered, Registry
from openflowsheet.registry.descriptor import schema_problem, sort_key
from openflowsheet.registry.legacy import CONNECTION_DEFINITION
from openflowsheet.registry.tokens import Coded, parse
from openflowsheet.units_v2.admission import side_ids, side_verdicts

#: D11: a page's default and largest size.
DEFAULT_LIMIT: Final[int] = 50
MAX_LIMIT: Final[int] = 200
#: D2's version grammar, which a cursor's version must meet.
_VERSION: Final = re.compile(r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$")
#: The members of a pair, and the descriptor schema's subschema each must meet (D11's request).
_PAIR_MEMBERS: Final[Mapping[str, str]] = {
    "unit": "/$defs/id",
    "method": "/$defs/id",
    "definition": "/$defs/id",
    "unit_version": "/properties/version",
    "method_version": "/properties/version",
}
#: The kind names `not_found` uses in its message.
_KIND_TEXT: Final[Mapping[str, str]] = {
    "unit_model": "unit model",
    "property_method": "property method",
    "connection_definition": "stream definition",
    "run_kind": "run kind",
    "solver_route": "solver route",
}


# ======================================================================= list_capabilities


def _unreadable(pointer: str, message: str) -> Exception:
    """`invalid_request` at `pointer`: an argument the operation's request schema refuses, so
    the Python transport refuses it as `dispatch` does (rule C1; F1 review SF-1)."""
    return api_error("invalid_request", message, pointer=pointer)


def _check_page_request(kind: object, id_prefix: object) -> None:
    """D11's request for `list_capabilities`: `kind` one kind or a non-empty list of distinct
    kinds, `id_prefix` a string of 1 to 128 characters (`cursor` is `_after`'s)."""
    if kind is not None:
        kinds = (kind,) if isinstance(kind, str) else kind
        if (
            not isinstance(kinds, Sequence)
            or not kinds
            or any(schema_problem(each, "/properties/kind") is not None for each in kinds)
            or len(set(kinds)) != len(kinds)
        ):
            raise _unreadable("/kind", "kind is a registry kind or a list of distinct kinds")
    if id_prefix is not None and (not isinstance(id_prefix, str) or not 1 <= len(id_prefix) <= 128):
        raise _unreadable("/id_prefix", "id_prefix is a string of 1 to 128 characters")


def encode_cursor(entry: Registered) -> str:
    """D11: the cursor after `entry`."""
    text = canonical_json([entry.kind, entry.id, entry.version])
    return base64.urlsafe_b64encode(text).decode("ascii").rstrip("=")


def _after(cursor: str) -> tuple[bytes, bytes, tuple[int, int, int]]:
    """The sort key a cursor continues after; `invalid_request` at `/cursor` for one this list
    did not issue."""
    try:
        decoded = json.loads(base64.urlsafe_b64decode(cursor + "=" * (-len(cursor) % 4)))
    except (ValueError, TypeError, binascii.Error):
        decoded = None
    if (
        not isinstance(decoded, list)
        or len(decoded) != 3
        or not all(isinstance(member, str) for member in decoded)
        or not _VERSION.match(decoded[2])
    ):
        raise api_error(
            "invalid_request", "the cursor is not one this list issued", pointer="/cursor"
        )
    kind, identifier, version = decoded
    return sort_key(kind, identifier, version)


def capability_page(
    registry: Registry,
    *,
    kind: str | Sequence[str] | None = None,
    id_prefix: str | None = None,
    cursor: str | None = None,
    limit: int = DEFAULT_LIMIT,
) -> CapabilityPage:
    """D11 `list_capabilities`: the registered descriptors of `kind` (one kind or several; all
    when `None`) whose id starts with `id_prefix`, after `cursor`, at most `limit`. The caller
    checks `limit` (`InspectionService.check_limit`)."""
    _check_page_request(kind, id_prefix)
    kinds = None if kind is None else ((kind,) if isinstance(kind, str) else tuple(kind))
    entries = [
        entry
        for entry in registry.descriptors(kinds)
        if id_prefix is None or entry.id.startswith(id_prefix)
    ]
    if cursor is not None:
        after = _after(cursor)
        entries = [entry for entry in entries if entry.sort_key() > after]
    page = entries[:limit]
    return CapabilityPage(
        registry_sha256=registry.registry_sha256,
        items=tuple(CapabilityDescriptor(entry.as_document()) for entry in page),
        next_cursor=encode_cursor(page[-1]) if len(entries) > limit else None,
    )


# ========================================================================= check_admission


def registered_descriptor(
    registry: Registry,
    kind: str,
    identifier: str,
    version: str | None,
    pointer: str | None = None,
) -> Registered:
    """The descriptor (kind, id, version), the highest version when `version` is `None`, read
    without recording a use; `not_found` with close ids (or the id's versions) otherwise. An
    unknown id's refusal carries `pointer` when one is given (the draft form's instance)."""
    of_kind = registry.descriptors((kind,))
    versions = [entry for entry in of_kind if entry.id == identifier]
    if not versions:
        where: dict[str, Any] = {} if pointer is None else {"pointer": pointer}
        raise api_error(
            "not_found",
            f"no {_KIND_TEXT[kind]} with this id is registered",
            kind=kind,
            id=identifier,
            suggestions=closest(identifier, (entry.id for entry in of_kind)),
            **where,
        )
    if version is None:
        return versions[-1]  # `descriptors` sorts by version key last
    for entry in versions:
        if entry.version == version:
            return entry
    raise api_error(
        "not_found",
        f"no {_KIND_TEXT[kind]} with this id and version is registered",
        kind=kind,
        id=identifier,
        version=version,
        suggestions=[entry.version for entry in versions],
    )


def _check_pair(pair: object) -> None:
    """D11's request for the pair form: `unit` and `method` ids, and optionally `definition`,
    `unit_version` and `method_version`, each meeting the descriptor schema's grammar."""
    if not isinstance(pair, Mapping) or not {"unit", "method"} <= set(pair) <= set(_PAIR_MEMBERS):
        raise _unreadable(
            "/pair",
            "pair is an object with unit and method and optionally definition, unit_version "
            "and method_version",
        )
    for member, definition in _PAIR_MEMBERS.items():
        if member in pair and schema_problem(pair[member], definition) is not None:
            raise _unreadable(
                f"/pair/{member}",
                f"{member} is a registry {'version' if 'version' in member else 'id'}",
            )


def _side_pointer(side: str) -> str:
    return "/sides/sides/" + side.replace("~", "~0").replace("/", "~1")


def _check_sides(form: object) -> None:
    """D5's per-side request (Amendment 10): `unit`, and `sides`, a non-empty object mapping each
    side id to its `method` and `definition`, each id meeting the descriptor schema's grammar."""
    if not isinstance(form, Mapping) or set(form) != {"unit", "sides"}:
        raise _unreadable("/sides", "sides is an object with unit and sides")
    if schema_problem(form["unit"], "/$defs/id") is not None:
        raise _unreadable("/sides/unit", "unit is a registry id")
    bindings = form["sides"]
    if not isinstance(bindings, Mapping) or not bindings:
        raise _unreadable(
            "/sides/sides", "sides maps each side id to its method and definition, at least one"
        )
    for side, binding in bindings.items():
        where = _side_pointer(side)
        if not isinstance(binding, Mapping) or set(binding) != {"method", "definition"}:
            raise _unreadable(where, "a side is an object with method and definition")
        for member in ("method", "definition"):
            if schema_problem(binding[member], "/$defs/id") is not None:
                raise _unreadable(f"{where}/{member}", f"{member} is a registry id")


def default_definition(unit: Registered) -> str | None:
    """D11: the definition a pair takes when it names none — the unit's one `conn:`
    requirement, when its `requires` name exactly one definition — else `None`."""
    names = {
        token.name
        for clause in unit.requires
        for token in map(parse, clause)
        if token.space == "conn"
    }
    return names.pop() if len(names) == 1 else None


def _pair(
    registry: Registry,
    pair: Mapping[str, Any],
    instance: str | None = None,
    unit_pointer: str | None = None,
) -> tuple[AdmissionPair, tuple[Coded, ...]]:
    unit = registered_descriptor(
        registry, "unit_model", pair["unit"], pair.get("unit_version"), unit_pointer
    )
    method = registered_descriptor(
        registry, "property_method", pair["method"], pair.get("method_version")
    )
    definition_id = pair.get("definition")
    if definition_id is None:
        definition_id = default_definition(unit)
        if definition_id is None:
            raise api_error(
                "invalid_request",
                f"name the definition: unit model {unit.id} does not require exactly one "
                "stream definition",
                pointer="/pair/definition",
            )
    definition = registered_descriptor(registry, "connection_definition", definition_id, None)
    admission = registry.admit(
        unit.id,
        method.id,
        definition.id,
        unit_version=unit.version,
        method_version=method.version,
    )
    verdict = AdmissionPair(
        instance=instance,
        unit=unit.id,
        unit_version=unit.version,
        method=method.id,
        method_version=method.version,
        definition=definition.id,
        admitted=admission.admitted,
        refusal=None if admission.refusal is None else admission.refusal.as_document(),
        notices=tuple(notice.as_document() for notice in admission.notices),
    )
    return verdict, admission.notices


def _sides_pairs(
    registry: Registry, form: Mapping[str, Any]
) -> list[tuple[AdmissionPair, tuple[Coded, ...]]]:
    """D5's per-side form: one pair per side evaluated, in manifest order, up to and including
    the first refused side (`units_v2.admission.side_verdicts`)."""
    unit = registered_descriptor(registry, "unit_model", form["unit"], None, "/sides/unit")
    expected = side_ids(unit)
    bindings: Mapping[str, Mapping[str, str]] = form["sides"]
    if set(bindings) != set(expected):
        raise api_error(
            "invalid_request",
            f"unit model {unit.id} has the sides {', '.join(expected)}: name each once, and no "
            "other",
            pointer="/sides/sides",
        )
    resolved = {
        side: (
            registered_descriptor(
                registry,
                "property_method",
                bindings[side]["method"],
                None,
                f"{_side_pointer(side)}/method",
            ),
            registered_descriptor(
                registry,
                "connection_definition",
                bindings[side]["definition"],
                None,
                f"{_side_pointer(side)}/definition",
            ),
        )
        for side in expected
    }
    try:
        verdicts = side_verdicts(unit, resolved)
    except ValueError as error:
        raise api_error("invalid_request", str(error), pointer="/sides/sides") from None
    found = []
    for side, admission in verdicts:
        method, definition = resolved[side]
        verdict = AdmissionPair(
            instance=None,
            unit=unit.id,
            unit_version=unit.version,
            method=method.id,
            method_version=method.version,
            definition=definition.id,
            admitted=admission.admitted,
            refusal=None if admission.refusal is None else admission.refusal.as_document(),
            notices=tuple(notice.as_document() for notice in admission.notices),
        )
        found.append((verdict, admission.notices))
    return found


def _invalid(pointer: str, message: str) -> Exception:
    return api_error("invalid_request", message, pointer=f"/revision{pointer}")


def _draft_pairs(revision: Mapping[str, Any]) -> tuple[str, list[tuple[str, str]]]:
    """D11's draft form: the provider id the revision's component set selects, and its
    (instance id, model id) pairs in document order. Reads `schema_version`, `component_set` and
    each instance's `id` and `model.id`, and nothing else (F1 decision W4b-1)."""
    version = revision.get("schema_version")
    if not isinstance(version, int) or isinstance(version, bool):
        raise _invalid("/schema_version", "a revision states its schema_version, an integer")
    if version != 1:
        raise api_error(
            "revision_unsupported",
            f"check_admission reads a schema_version 1 or 2 revision in this build, not {version}",
        )
    if not isinstance(revision.get("component_set", {}), Mapping):
        raise _invalid("/component_set", "component_set is an object")
    instances = revision.get("instances")
    if not isinstance(instances, Sequence) or isinstance(instances, str) or not instances:
        raise _invalid("/instances", "instances is a non-empty array of unit instances")
    found: list[tuple[str, str]] = []
    for index, instance in enumerate(instances):
        where = f"/instances/{index}"
        if not isinstance(instance, Mapping):
            raise _invalid(where, "a unit instance is an object")
        identifier = instance.get("id")
        if not isinstance(identifier, str) or not identifier:
            raise _invalid(f"{where}/id", "a unit instance has an id, a non-empty string")
        model = instance.get("model")
        model_id = model.get("id") if isinstance(model, Mapping) else None
        if not isinstance(model_id, str) or not model_id:
            raise _invalid(f"{where}/model/id", "a unit instance names its model by id")
        found.append((identifier, model_id))
    try:
        method = component_basis(revision).provider_id
    except RevisionError as error:
        raise api_error(
            "revision_unsupported",
            "the revision's component set selects no property method",
            unbound=f"{error.kind}({error.code})",
            hint=error.hint,
        ) from error
    return method, found


def _lowered_draft(revision: Mapping[str, Any]) -> tuple[Mapping[str, Any], tuple[Coded, ...]]:
    """ADR 0062 D12 (ADR 0019 Amendment 9) for a `schema_version` 2 draft: its lowering, from
    which the pairs are read as from a v1 draft, and the notices of F2's checks
    (`revision_v2.validate` against `validation.revision_context`). The v2 schema's refusal is
    `invalid_request` at its pointer; F2's errors and the lowering's `construct_unavailable` refuse
    it `revision_unsupported`, the first in `detail.unbound`, all of them in `detail.hint`, sorted
    (F2 decision WO6b-5)."""
    from openflowsheet.application.validation import rendered_coded, v2_admission
    from openflowsheet.revision_v2 import RevisionV2Error, parse

    try:
        parsed = parse(revision)
    except RevisionV2Error as error:
        pointer = error.coded.params["pointer"]
        message = f"the v2 revision schema refuses {pointer or '/'}"
        raise _unreadable(f"/revision{pointer}", message) from error
    admission = v2_admission(parsed)
    if admission.outcome == "compiled":
        # DECISION F8-SL18b-3: a revision on the v2-compiled route (LINE07-slice D-S5) has no
        # v1 pairs; its units are checked per side (`sides`, ADR 0065 D5).
        raise api_error(
            "revision_unsupported",
            "the v2 revision runs on the v2-compiled route; check its units per side",
            unbound="unsupported(v2_compiled)",
            hint="send `sides` (ADR 0065 D5) for each unit",
        )
    lowered, refusals, notices = admission.lowered, admission.refusals, admission.notices
    if lowered is None:
        rendered = [rendered_coded(coded) for coded in refusals]
        raise api_error(
            "revision_unsupported",
            "the v2 revision is refused by ADR 0062's rules or does not lower to v1",
            unbound=f"unsupported({rendered[0]})",
            hint="; ".join(rendered),
        )
    return lowered, notices


def _union(notices: Sequence[tuple[Coded, ...]]) -> tuple[Mapping[str, Any], ...]:
    """Every pair's notices once each, in the registry's notice order (code, then params by
    name; F1 decisions W1-12, W4a-4)."""
    unique = {notice.sort_key(): notice for each in notices for notice in each}
    return tuple(unique[key].as_document() for key in sorted(unique))


def admission_report(
    registry: Registry,
    *,
    pair: Mapping[str, Any] | None = None,
    revision: Mapping[str, Any] | None = None,
    sides: Mapping[str, Any] | None = None,
) -> AdmissionReport:
    """D11 `check_admission`. The pair form: one pair's verdict. The draft form (`revision`, a
    schema_version 1 or 2 document): one verdict per unit instance, `admitted` their conjunction.
    A v2 draft is read as its lowering, with F2's checks (`_lowered_draft`, ADR 0062 D12). The
    per-side form (`sides`, ADR 0065 D5): one verdict per side evaluated (`_sides_pairs`)."""
    if sum(form is not None for form in (pair, revision, sides)) != 1:
        raise api_error(
            "invalid_request",
            "send exactly one of pair and revision"
            if sides is None
            else "send exactly one of pair, revision and sides",
        )
    checked: tuple[Coded, ...] = ()
    if sides is not None:
        _check_sides(sides)
        verdicts = _sides_pairs(registry, sides)
    elif revision is not None:
        if not isinstance(revision, Mapping):
            raise _unreadable("/revision", "revision is a ProcessRevision document, an object")
        if revision.get("schema_version") == 2:
            revision, checked = _lowered_draft(revision)
        method, instances = _draft_pairs(revision)
        verdicts = [
            _pair(
                registry,
                {"unit": model, "method": method, "definition": CONNECTION_DEFINITION},
                instance,
                f"/revision/instances/{index}/model/id",
            )
            for index, (instance, model) in enumerate(instances)
        ]
    else:
        _check_pair(pair)
        assert pair is not None
        verdicts = [_pair(registry, pair)]
    pairs = tuple(verdict for verdict, _ in verdicts)
    return AdmissionReport(
        registry_sha256=registry.registry_sha256,
        admitted=all(entry.admitted for entry in pairs),
        pairs=pairs,
        notices=_union([*(notices for _, notices in verdicts), checked]),
    )
