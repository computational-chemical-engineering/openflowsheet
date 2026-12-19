"""W3-WO2c (ADR 0065 Amendment 9-6, row 2 (4), (5)): the `reaction_heat_datum` evidence notice.

For each instance with reactions and each component c with a non-zero coefficient in one of them,
`reaction_heat_datum(<instance>, <c>)`, unless c's enthalpy carries a formation datum on the run's
convention: on `ELEMENTAL-ref-v1` a `formation` entry in the record's anchor phase, on a native
convention membership of ADR 0011 D2's reaction-consistent set (`v2_instances.
reaction_heat_notices`). Six cases with exact sets on W3.1a's records (no formation data) and its
two reactors, R-100 (C2H4 + Cl2 -> EDC) and F-100 (EDC -> VC + HCl); an inert component never.

Through the route (the test-only `x.probe_reactor` at F-100's feed, `test_w3s1_certificate`):
`run-evidence.json` `notices` sorted and unique, no notice in the certificate, and the R0
projection the same with and without the notices.
"""

from __future__ import annotations

import copy
import json
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Any, Final

import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests" / "f4"))
sys.path.insert(0, str(ROOT / "tests"))

from compose_support import stack  # type: ignore[import-not-found]  # noqa: E402
from test_w3_pr_states import RECORDS  # noqa: E402
from test_w3s1_certificate import CHLORINATION, probe_document  # noqa: E402
from test_w3s1_grammar import PYROLYSIS, _registry  # noqa: E402

from openflowsheet.application import v2_compiled_run as route  # noqa: E402
from openflowsheet.application.revision_run import run_v2_compiled_session  # noqa: E402
from openflowsheet.application.v2_instances import reaction_heat_notices  # noqa: E402
from openflowsheet.messages.catalogue import CATALOGUE  # noqa: E402
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1  # noqa: E402
from openflowsheet.registry import Coded, Registry  # noqa: E402
from openflowsheet.run.evidence import evidence_notices  # noqa: E402
from openflowsheet.units_v2 import binding as unit_binding  # noqa: E402
from openflowsheet.verify.verdict import CheckPolicy  # noqa: E402

ELEMENTAL: Final = "ELEMENTAL-ref-v1"
REACTING: Final = {"R-100": {"C2H4", "Cl2", "EDC"}, "F-100": {"EDC", "VC", "HCl"}}


def _records() -> dict[str, dict[str, Any]]:
    """The five W3 records as locked (normalised, `anchor_phase` derived)."""
    store = stack()
    return {c: copy.deepcopy(dict(store.record(sha))) for c, sha in RECORDS.items()}


def _with_formation(records: Mapping[str, Any], *components: str) -> dict[str, Any]:
    """`records` with a test-only `formation` entry in the anchor phase of each of `components`."""
    found = copy.deepcopy(dict(records))
    for c in components:
        record = found[c]
        record["formation"] = [
            {
                "phase": record["anchor_phase"],
                "h": {"value": 0.0, "unit": "J/mol", "kind": "molar_enthalpy"},
            }
        ]
    return found


def _document() -> dict[str, Any]:
    """W3.1a's two reactors, each referencing its own set (the rule reads instances and sets)."""

    def reactor(ident: str, references: list[str]) -> dict[str, Any]:
        return {"id": ident, "references": references}

    return {
        "instances": [reactor("feed", []), reactor("R-100", ["rc"]), reactor("F-100", ["rp"])],
        "reaction_sets": [
            {"id": "rc", "reactions": [{"id": "r", "stoichiometry": CHLORINATION}]},
            {"id": "rp", "reactions": [{"id": "r", "stoichiometry": PYROLYSIS}]},
        ],
    }


def _pairs(records: Mapping[str, Any], convention: str) -> dict[str, set[str]]:
    found: dict[str, set[str]] = {"R-100": set(), "F-100": set()}
    for notice in reaction_heat_notices(_document(), records, convention):
        assert notice.code == "reaction_heat_datum"
        found[notice.params["instance"]].add(notice.params["component"])
    return found


# -- (4) the rule on six cases -----------------------------------------------------------------


def test_w3_records_notice_every_reacting_component() -> None:
    assert _pairs(_records(), ELEMENTAL) == REACTING


@pytest.mark.parametrize("instance", ["R-100", "F-100"])
def test_formation_on_all_three_notices_none(instance: str) -> None:
    """A test-only formation entry on the reactor's three reacting components: none of its."""
    other = "F-100" if instance == "R-100" else "R-100"
    found = _pairs(_with_formation(_records(), *REACTING[instance]), ELEMENTAL)
    assert found[instance] == set()
    assert found[other] == REACTING[other] - REACTING[instance]


def test_formation_on_edc_only() -> None:
    assert _pairs(_with_formation(_records(), "EDC"), ELEMENTAL) == {
        "R-100": {"C2H4", "Cl2"},
        "F-100": {"VC", "HCl"},
    }


def test_formation_outside_the_anchor_phase_is_no_datum() -> None:
    records = _with_formation(_records(), "EDC")
    records["EDC"]["formation"][0]["phase"] = "s:test"
    assert _pairs(records, ELEMENTAL) == REACTING


def test_a_reaction_consistent_native_convention_notices_none() -> None:
    assert _pairs(_records(), "PR-C1-ref-v1") == {"R-100": set(), "F-100": set()}


def test_another_native_convention_notices_every_reacting_component() -> None:
    assert _pairs(_records(), "WILSON-IG-ref-v1") == REACTING


@pytest.mark.parametrize("convention", [ELEMENTAL, "PR-C1-ref-v1", "WILSON-IG-ref-v1"])
def test_an_inert_component_is_never_noticed(convention: str) -> None:
    for records in (_records(), _with_formation(_records(), "EDC")):
        found = _pairs(records, convention)
        assert not found["R-100"] & {"VC", "HCl"}
        assert not found["F-100"] & {"C2H4", "Cl2"}


def test_once_per_pair() -> None:
    document = _document()
    document["instances"][1]["references"] = ["rc", "rc"]
    notices = reaction_heat_notices(document, _records(), ELEMENTAL)
    keys = [n.sort_key() for n in notices]
    assert len(keys) == len(set(keys)) == 6


def test_the_code_is_catalogued() -> None:
    entry = CATALOGUE.entry("reaction_heat_datum")
    assert entry is not None
    assert (entry.family, entry.kind, tuple(entry.args)) == (
        "notice",
        "notice",
        ("instance", "component"),
    )


def test_the_writer_sorts_and_dedupes_given_notices() -> None:
    a = Coded("reaction_heat_datum", {"instance": "R", "component": "EDC"})
    b = Coded("reaction_heat_datum", {"instance": "R", "component": "HCl"})
    c = Coded("estimated_data_read", {"component": "EDC", "entry": "cp_ig:ig"})
    assert evidence_notices([], [], [b, a, b, c, a]) == (c, a, b)


# -- (5) through the route ----------------------------------------------------------------------


@pytest.fixture(scope="module")
def registry() -> Registry:
    return _registry()


@pytest.fixture
def served(registry: Registry, monkeypatch: pytest.MonkeyPatch) -> Registry:
    """The probe's registry, served to the route, to admission and to the session."""
    import openflowsheet.registry as registry_module  # noqa: PLC0415

    monkeypatch.setattr(route, "default_registry", lambda: registry)
    monkeypatch.setattr(unit_binding, "_registry", lambda _=None: registry)
    monkeypatch.setattr(registry_module, "default_registry", lambda: registry)
    return registry


def _session(directory: Path) -> tuple[Any, dict[str, Any], dict[str, Any]]:
    manifest = run_v2_compiled_session(
        probe_document(),
        directory,
        run_id="w3-wo2c",
        store=stack(),
        policy=F6_COMPILED_V1,
        check_policy=CheckPolicy(),
        policy_requested=F6_COMPILED_V1.policy_id,
    )
    artifacts = directory / "artifacts"
    evidence = json.loads((artifacts / "run-evidence.json").read_text(encoding="utf-8"))
    certificate = json.loads((artifacts / "solution-certificate.json").read_text(encoding="utf-8"))
    return manifest, evidence, certificate


def test_the_route_writes_the_notices_as_evidence_only(
    served: Registry, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    manifest, evidence, certificate = _session(tmp_path / "with")
    notices = [(n["code"], n["params"]) for n in evidence["notices"]]
    expected = [
        ("reaction_heat_datum", {"component": c, "instance": "R"}) for c in ("EDC", "HCl", "VC")
    ]
    assert [n for n in notices if n[0] == "reaction_heat_datum"] == expected
    keys = [Coded(code, params).sort_key() for code, params in notices]
    assert keys == sorted(keys) and len(set(keys)) == len(keys)
    assert "reaction_heat_datum" not in json.dumps(certificate)
    # without the notices the R0 projection, the certificate and the outcome are the same
    monkeypatch.setattr(route, "reaction_heat_notices", lambda *_: ())
    bare, bare_evidence, bare_certificate = _session(tmp_path / "without")
    assert not [n for n in bare_evidence["notices"] if n["code"] == "reaction_heat_datum"]
    assert bare.artifact_r0_sha256 == manifest.artifact_r0_sha256
    assert bare_certificate == certificate
    assert (bare.outcome, bare.verification_status) == (
        manifest.outcome,
        manifest.verification_status,
    )
