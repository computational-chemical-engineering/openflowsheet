"""F2's findings on a v2 revision that the compiled route keeps (ADR 0062 D11, D12), against
F2's context of the revision and of the registry's v2 units."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
from typing import TYPE_CHECKING

from openflowsheet.application.confinement import adsorbed_refusals, with_confined
from openflowsheet.application.revision_context import revision_context
from openflowsheet.revision_v2 import validate
from openflowsheet.units_v2.binding import unit_facts, unit_field_targets, with_record_components

if TYPE_CHECKING:
    from openflowsheet.records.stack import StoreStack
    from openflowsheet.registry import Registry
    from openflowsheet.registry.tokens import Coded
    from openflowsheet.revision_v2 import RevisionV2, ValidationContext


def validation_context(revision: RevisionV2, registry: Registry | None = None) -> ValidationContext:
    """F2's context of `revision` plus the registry's v2 units (D-S5 step 1). A v2 unit's id
    shadows a v1 builder of the same id."""
    base = revision_context(revision)
    return replace(base, models={**base.models, **unit_facts(registry)})


def compiled_findings(
    revision: RevisionV2,
    context: ValidationContext,
    records: StoreStack | None,
    found: tuple[tuple[Coded, ...], tuple[Coded, ...]],
    registry: Registry | None = None,
) -> tuple[tuple[Coded, ...], tuple[Coded, ...]]:
    """F2's `(errors, notices)` on the compiled branch (`v2_admission`): `found`, or F2's again
    against `context` widened from `records`, without the targets `admit` judges, and with
    `adsorbed_refusals`."""
    errors, notices = found
    if records is not None:
        widened = with_confined(
            with_record_components(context, revision, records), revision, records
        )
        if widened is not context:
            errors, notices = validate(revision, widened)
    judged = unit_field_targets(revision, registry)
    kept = tuple(coded for coded in errors if not _judged_target(coded, judged))
    if records is not None:
        kept += adsorbed_refusals(revision, records)
    return kept, notices


def compiled_errors(
    revision: RevisionV2, records: StoreStack, registry: Registry
) -> tuple[Coded, ...]:
    """F2's refusals of a flattened `revision` that the compiled route keeps, against the units of
    `registry` (the binder of a dynamic document, `v2_dynamic`)."""
    context = validation_context(revision, registry)
    found = validate(revision, context)
    errors, _ = compiled_findings(revision, context, records, found, registry)
    return tuple(coded for coded in errors if not f4_preview(coded))


def _judged_target(coded: Coded, judged: Mapping[str, Coded | None]) -> bool:
    """F2's `specification_target_unknown(<S>)` for a specification whose target names an
    instance of a v2 unit, which `admit` judges (DECISION LINE07-X08-WO3a-ii)."""
    return coded.code == "specification_target_unknown" and coded.params["specification"] in judged


def f4_preview(coded: Coded) -> bool:
    """F2's `construct_unavailable(<construct>, F4)`: a construct F2 previews as F4's."""
    return coded.code == "construct_unavailable" and coded.params["foundation"] == "F4"
