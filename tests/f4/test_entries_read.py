"""F4-WO4a: `MaterialModel.entries_read` (ADR 0063 D7, ADR 0067 D6's F4 hook) equals the record
entries the delegate reads at the state: the whole records of a `file`- or `record`-admitted
delegate (D2: it reads exactly the lock's data), none for `composed.iapws95-v1` (identity and
formation are read at composition; DECISION F4-WO4a-4)."""

from __future__ import annotations

from compose_support import SUBSTREAM, legacy_lock
from material_support import PH, TP, model_of, point

from openflowsheet.material.model import OutputRequest

OUT = OutputRequest(per_phase=("h",), mixture=("T", "enthalpy_flow"))


def _expected(identifier: str) -> tuple[tuple[str, str, str, dict[str, tuple[float, float]]], ...]:
    """Independently of the model: each component's record entries in lock and entry order."""
    lock = legacy_lock(identifier)
    rows = []
    for component, sha in lock.components(SUBSTREAM):
        for entry in lock.record(sha).get("entries", ()):
            name = entry["property"] + (f":{entry['phase']}" if "phase" in entry else "")
            validity = {k: (float(v[0]), float(v[1])) for k, v in entry.get("validity", {}).items()}
            rows.append((component, name, sha, validity))
    return tuple(rows)


def _read(identifier: str, convention: str | None, components: int, phase: str) -> tuple:  # type: ignore[type-arg]
    model = model_of(identifier, convention)
    point(model, "tp", TP, phase, components, OUT)
    point(model, "ph", PH, phase, components, OUT)
    assert model.entries_read("tp") == model.entries_read("ph")
    return tuple(
        (e.component, e.entry, e.record_sha256, dict(e.validity)) for e in model.entries_read("ph")
    )


def test_pr_c1_reads_its_records_whole() -> None:
    found = _read("composed.pr-c1-v1", "ELEMENTAL-ref-v1", 5, "VAPOR")
    assert found == _expected("composed.pr-c1-v1")
    assert ("N2", "ideal_gas_cp:ig", found[4][2], {"T": (200.0, 1000.0)}) in found
    assert len(found) == 20


def test_wilson_reads_cp_and_vapour_pressure() -> None:
    found = _read("composed.wilson-ig-v2", None, 3, "LIQUID")
    assert found == _expected("composed.wilson-ig-v2")
    assert {name for _, name, _, _ in found} == {"ideal_gas_cp:ig", "vapour_pressure:l"}


def test_iapws95_reads_no_entry_at_a_state() -> None:
    assert _read("composed.iapws95-v1", "ELEMENTAL-ref-v1", 1, "VAPOR") == ()
