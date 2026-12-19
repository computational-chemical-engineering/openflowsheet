"""A v2 run's evidence report, `artifacts/run-evidence.json`. ADR 0067 D6 (F8-WO4).

DRAFT until ADR 0067 is Accepted. `run_evidence` builds the document
(`schemas/run-evidence.schema.json`); `run.bundle_v2.write_bundle` writes it beside D3's files for
every v2 bundle. Four classes, kept apart (CLAUDE.md's verification / validation / optimality
separation; Q9.R6; ADR 0060 D9):

- **verification**: the certificate's artifact name and its `verification_status`, copied; no
  data origin, validity range or notice enters it (D14, Q9.A4, Q9.A5).
- **validation**: each (component, entry) the composition read, once, with the entry's
  provenance (origin set, derivation, source id and version), its record SHA, its uncertainty,
  and the bounds of its validity box the converged state lies outside (`extrapolated`) or within
  1e-9 relative of (`near_threshold`). The reads are `MaterialModel.entries_read(point_id)` (ADR
  0063 D7, the F4 hook), judged at the converged state of each point only: the writer is given
  those states and never looks at an evaluation the solver made on the way (trial states never
  count, Q9.R6, Q9.A6).
- **optimality**: `none` for a simulation (ADR 0067 D6).
- **extensions** and **notices**: one row per `extensions_used` entry with ADR 0060 D9's evidence
  fields from the run's registry snapshot, and D9's flag, `extension_unreviewed(<id>, <origin>)`
  per `unreviewed` descriptor and `preview_kind(<kind>, <id>)` per `preview` one, sorted by
  (code, params) and each once; with X11's `estimated_data_read(<component>, <entry>)` per
  validation row whose origin contains `estimated`, and the notices the producer hands in
  (`notices`: the v2-compiled route's `reaction_heat_datum(<instance>, <component>)`, ADR 0065
  Amendment 9-6), in the same order.

**Outside every identity.** The document is an artifact: the manifest's `artifacts` index is
`NON_STRUCTURAL`, `run.identity.r0_projection` drops it by name (`R0_EXCLUDED`), and no certificate
check reads it. Review status, attestations and data origin therefore move no `structural_sha256`,
`r0_sha256` or verification verdict (D6, D14, E-F8-7). The certificate carries no notices (D6's
departure from ADR 0060 D9).
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable, Mapping
from typing import TYPE_CHECKING, Any, Final, Protocol

from openflowsheet.registry.tokens import Coded

if TYPE_CHECKING:
    from openflowsheet.material.model import EntryRead
    from openflowsheet.run.manifest_v2 import RunManifestV2

EVIDENCE_FORMAT: Final = "openflowsheet-run-evidence-v1"
#: D3/D6: the artifact name (`application.jobs.model.ARTIFACT_FILE_NAMES["run_evidence"]`).
RUN_EVIDENCE_NAME: Final = "run-evidence.json"
#: The artifact whose `verification_status` the verification class copies.
CERTIFICATE_NAME: Final = "solution-certificate.json"
#: Q9.R6: a converged value within this relative distance of a bound is `near_threshold`.
NEAR_THRESHOLD_RELATIVE: Final = 1e-9
#: ADR 0067 D6: a simulation makes no optimality claim.
SIMULATION: Final[Mapping[str, str]] = {"claim": "none", "basis": "simulation"}


class EntrySource(Protocol):
    """What the writer needs of a material model: ADR 0063 D7's hook."""

    def entries_read(self, point_id: str) -> tuple[EntryRead, ...]: ...


def run_evidence(
    manifest: RunManifestV2,
    artifacts: Mapping[str, Any],
    snapshot: Mapping[str, Any],
    *,
    model: EntrySource | None,
    converged: Mapping[str, Mapping[str, float]],
    records: Callable[[str], Mapping[str, Any]],
    optimality: Mapping[str, str] = SIMULATION,
    notices: Iterable[Coded] = (),
) -> dict[str, Any]:
    """D6's `run-evidence.json` of the v2 run `manifest` records.

    `artifacts` are the run's artifact documents (the certificate is read from them, never
    changed); `snapshot` is the registry snapshot it ran under (`write_bundle`'s); `model` is its
    material model and `converged` maps each of the model's state points the run solved to its
    converged state, `{variable: value}` with every variable a validity box of a read entry names
    (`T`, `P`); `records` returns a locked record by SHA (`StoreStack.record`). `model` is `None`
    only for a run without a material model, which reads no entry through the F4 hook; it then
    takes no `converged` state. `notices` are the producer's own evidence notices (module
    docstring), sorted and made unique with the others. Raises `ValueError` for inputs that do
    not describe one run."""
    if model is None and converged:
        raise ValueError("converged states were given for a run without a material model")
    validation = {"entries": [] if model is None else validation_entries(model, converged, records)}
    return {
        "evidence_format": EVIDENCE_FORMAT,
        "verification": _verification(artifacts),
        "validation": validation,
        "optimality": dict(optimality),
        "extensions": (rows := extension_rows(manifest.extensions_used, snapshot)),
        "notices": [
            notice.as_document()
            for notice in evidence_notices(rows, validation["entries"], notices)
        ],
    }


def _verification(artifacts: Mapping[str, Any]) -> dict[str, Any]:
    certificate = artifacts.get(CERTIFICATE_NAME)
    if certificate is None:
        return {"certificate": None, "verification_status": None}
    if not isinstance(certificate, Mapping):
        raise ValueError(f"{CERTIFICATE_NAME} is not a certificate document")
    return {
        "certificate": CERTIFICATE_NAME,
        "verification_status": certificate["verification_status"],
    }


def validation_entries(
    model: EntrySource,
    converged: Mapping[str, Mapping[str, float]],
    records: Callable[[str], Mapping[str, Any]],
) -> list[dict[str, Any]]:
    """Q9.R6's validation class: each (component, entry) the points in `converged` read, sorted,
    once, judged against every converged state that reads it (a bound is listed once however many
    points cross or approach it, DECISION F8-WO4-2)."""
    found: dict[tuple[str, str], tuple[str, set[tuple[str, float]], set[tuple[str, float]]]] = {}
    for point_id in sorted(converged):
        for read in model.entries_read(point_id):
            key = (read.component, read.entry)
            sha, outside, near = found.setdefault(key, (read.record_sha256, set(), set()))
            if sha != read.record_sha256:
                raise ValueError(f"{key} is read from two records, {sha} and {read.record_sha256}")
            _judge(read, point_id, converged[point_id], outside, near)
    return [
        _entry(component, entry, sha, outside, near, records(sha))
        for (component, entry), (sha, outside, near) in sorted(found.items())
    ]


def _judge(
    read: EntryRead,
    point_id: str,
    state: Mapping[str, float],
    outside: set[tuple[str, float]],
    near: set[tuple[str, float]],
) -> None:
    """Add to `outside` each bound of `read`'s validity box (closed) the converged `state` lies
    beyond, and to `near` each bound it lies within 1e-9 relative of, either side."""
    for variable, (low, high) in read.validity.items():
        value = _converged_value(point_id, state, variable)
        near.update((variable, bound) for bound in (low, high) if _near(value, bound))
        if value < low:
            outside.add((variable, low))
        elif value > high:
            outside.add((variable, high))


def _converged_value(point_id: str, state: Mapping[str, float], variable: str) -> float:
    if variable not in state:
        raise ValueError(f"point {point_id!r}: no converged {variable!r} to judge a validity range")
    value = float(state[variable])
    if not math.isfinite(value):
        raise ValueError(f"point {point_id!r}: converged {variable!r} is {value}")
    return value


def _near(value: float, bound: float) -> bool:
    """Q9.R6: within 1e-9 relative of `bound`, on either side."""
    return abs(value - bound) <= NEAR_THRESHOLD_RELATIVE * abs(bound)


def _entry(
    component: str,
    name: str,
    sha: str,
    outside: Iterable[tuple[str, float]],
    near: Iterable[tuple[str, float]],
    record: Mapping[str, Any],
) -> dict[str, Any]:
    """One validation row: the record entry `name` (`property`, `:<phase>` when it names one, as
    `entries_read` spells it) with its provenance (ADR 0061 D4, Q9.R4)."""
    matches = [entry for entry in record.get("entries", ()) if _entry_name(entry) == name]
    if len(matches) != 1:
        raise ValueError(f"record {sha} holds {len(matches)} entries {name!r} of {component!r}")
    (entry,) = matches
    provenance = entry["provenance"]
    source = provenance["source"]
    uncertainty = entry.get("uncertainty")
    return {
        "component": component,
        "entry": name,
        "origin": sorted(provenance["origin"]),
        "derivation": provenance["derivation"],
        "source_id": source,
        "source_version": record["sources"][source]["version"],
        "record_sha256": sha,
        "uncertainty": None if uncertainty is None else dict(uncertainty),
        "extrapolated": _bounds(outside),
        "near_threshold": _bounds(near),
    }


def _entry_name(entry: Mapping[str, Any]) -> str:
    phase = entry.get("phase")
    return str(entry["property"]) if phase is None else f"{entry['property']}:{phase}"


def _bounds(bounds: Iterable[tuple[str, float]]) -> list[dict[str, Any]]:
    """`[{variable, bound}]` sorted by variable, then bound (DECISION F8-WO4-1: `bound` is the
    bound's value)."""
    return [{"variable": variable, "bound": bound} for variable, bound in sorted(bounds)]


def extension_rows(
    extensions_used: Iterable[tuple[str, ...]], snapshot: Mapping[str, Any]
) -> list[dict[str, Any]]:
    """D6's `extensions`: one row per `extensions_used` entry (kind, id, version,
    descriptor_sha256, self_sha256), in its order, with ADR 0060 D9's evidence fields from the
    snapshot's row of that descriptor. Raises `ValueError` when the snapshot has no such row or
    its row names other hashes (it is not the snapshot the run ran under)."""
    rows = {(row["kind"], row["id"], row["version"]): row for row in snapshot["extensions"]}
    found = []
    for kind, ident, version, descriptor_sha, self_sha in extensions_used:
        row = rows.get((kind, ident, version))
        if row is None or (row["descriptor_sha256"], row["self_sha256"]) != (
            descriptor_sha,
            self_sha,
        ):
            raise ValueError(
                f"the snapshot does not hold the used extension {kind}:{ident}@{version}"
            )
        found.append(
            {
                "kind": kind,
                "id": ident,
                "version": version,
                "origin": row["origin"],
                "effective_status": row["effective_status"],
                "evidence_class": row["evidence_class"],
                "stability": row["stability"],
            }
        )
    return found


def evidence_notices(
    rows: Iterable[Mapping[str, Any]],
    entries: Iterable[Mapping[str, Any]] = (),
    given: Iterable[Coded] = (),
) -> tuple[Coded, ...]:
    """ADR 0060 D9's flag over D6's `extensions` rows, as `registry.ExtensionsUsed.notices` gives
    it: `extension_unreviewed(<id>, <origin>)` per `unreviewed` row, `preview_kind(<kind>, <id>)`
    per `preview` row; X11's `estimated_data_read(<component>, <entry>)` per validation row
    of `entries` whose origin contains `estimated` (registration 1.4); and the `given` notices
    (ADR 0065 Amendment 9-6). Sorted by (code, params), each once. Evidence only: no
    verification verdict or identity reads it."""
    found = []
    for row in rows:
        if row["evidence_class"] == "unreviewed":
            found.append(Coded("extension_unreviewed", {"id": row["id"], "origin": row["origin"]}))
        if row["stability"] == "preview":
            found.append(Coded("preview_kind", {"kind": row["kind"], "id": row["id"]}))
    found.extend(
        Coded("estimated_data_read", {"component": row["component"], "entry": row["entry"]})
        for row in entries
        if "estimated" in row["origin"]
    )
    found.extend(given)
    unique = {notice.sort_key(): notice for notice in found}
    return tuple(unique[key] for key in sorted(unique))
