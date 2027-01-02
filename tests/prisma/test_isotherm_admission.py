"""PRISMA-WO3 (registration section 14.5, 14.6, assertion A27 without its equality clause): the
sorbent of a revision's isotherm set is confined at validation, and a `kg`-basis sorbent (A16) or
a reaction naming it (A17) is refused `construct_unavailable(<construct>, design-lane)`.

The revision is `tests/f6/test_record_admission.py`'s X08 case (W, H; `std.decanter`) with the
sorbent S1 last in `component_set` (in no substream, no feed, as HO there) and the isotherm set
NE beside the `pr_kij` set, whose adsorbates are W and H (the case's own records, matched by SHA).
A27's equality clause (PRISMA-WO2) puts S1 in the decanter's substream and composes `cubic.pr-v1`
on the revision's lock as the compiled run builds it (DECISION PRISMA-WO2-8)."""

from __future__ import annotations

import copy
import json
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any, Final

import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
for part in ("tests", "tests/f6", "tests/prisma"):
    sys.path.insert(0, str(ROOT / part))

from test_isotherm_records import _adsorbate, _entry, _sorbent  # noqa: E402
from test_record_admission import (  # type: ignore[import-not-found]  # noqa: E402
    X08,
    _projections,
    case_revision,
)

from openflowsheet.application.confinement import with_confined  # noqa: E402
from openflowsheet.application.local import LocalApplication  # noqa: E402
from openflowsheet.application.operations import dispatch  # noqa: E402
from openflowsheet.application.v2_compiled_run import (  # noqa: E402
    V2RunRefusedError,
    compile_v2,
    run_v2_compiled,
)
from openflowsheet.application.v2_findings import (  # noqa: E402
    compiled_errors,
    validation_context,
)
from openflowsheet.application.validation import v2_admission  # noqa: E402
from openflowsheet.methods.lock_view import DataLock  # noqa: E402
from openflowsheet.methods.native import compose_method  # noqa: E402
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1  # noqa: E402
from openflowsheet.phase.labels import confined_components  # noqa: E402
from openflowsheet.records import identify  # noqa: E402
from openflowsheet.records.lock import build_lock, method_entry  # noqa: E402
from openflowsheet.registry import default_registry  # noqa: E402
from openflowsheet.revision_v2 import parse  # noqa: E402
from openflowsheet.units_v2.binding import (  # noqa: E402
    with_record_components,
)

#: The isotherm set NE over S1 (sorbent), W and H (adsorbates), matched to the records by SHA.
KEYS: Final = ("S1", "W", "H")


def _s1(basis: str = "mol") -> dict[str, Any]:
    document = _sorbent()
    if basis == "kg":
        document["amount_basis"] = "kg"
        del document["molar_mass"]
    return document


def _ne(s1_sha: str) -> dict[str, Any]:
    shas = {"S1": s1_sha, "W": X08["W"], "H": X08["H"]}
    entries = [
        _entry("isotherm_t_ref", 298.15, "temperature", "K", ["S1"]),
        *(e for key in ("W", "H") for e in _adsorbate_for(key)),
    ]
    return {
        "record_format": "openflowsheet-record-v2",
        "record_type": "parameter_set",
        "type_version": "1.0.0",
        "id": "NE",
        "name": "isotherm set NE",
        "sources": {"s": {"version": "1"}},
        "components": [{"key": key, "match": {"record": shas[key]}} for key in KEYS],
        "entries": entries,
        "validity": {"T": [273.15, 473.15]},
        "synthetic": True,
    }


def _adsorbate_for(key: str) -> list[dict[str, Any]]:
    return [{**e, "indices": ["S1", key]} for e in _adsorbate("CO2")]


class Case:
    """One project with the X08 records, S1 and NE registered, and the revision over them."""

    def __init__(self, app: LocalApplication, basis: str, with_set: bool) -> None:
        s1 = _s1(basis)
        sha = identify(s1).record_sha256
        assert sha is not None
        records = [*_projections(), json.loads(json.dumps(s1)), _ne(sha)]
        out = dispatch(
            app,
            "register_record",
            {"file": {"format": "record-v2-json", "content": json.dumps(records)}},
        )
        assert [r["record_sha256"] for r in out["results"]][-2] == sha
        self.app = app
        self.sha = sha
        self.ne = out["results"][-1]["record_sha256"]
        self.document = case_revision()
        self.document["component_set"]["components"].append({"id": "S1", "record": sha})
        if with_set:
            self.document["component_set"]["parameter_sets"].append(self.ne)

    def admission(self) -> Any:
        return v2_admission(parse(copy.deepcopy(self.document)), self.app._core.records)  # noqa: SLF001

    def confined(self) -> frozenset[str]:
        revision = parse(copy.deepcopy(self.document))
        records = self.app._core.records  # noqa: SLF001
        context = with_record_components(validation_context(revision), revision, records)
        return with_confined(context, revision, records).confined


def _rendered(admission: Any) -> list[str]:
    return [f"{c.code}({', '.join(c.params.values())})" for c in admission.refusals]


A16: Final = "construct_unavailable(sorbent_basis:kg:S1, design-lane)"
A17: Final = "construct_unavailable(reaction:confined_sorbent:rs/r1/S1, design-lane)"
ADSORBED: Final = "construct_unavailable(adsorbed_phase:S1, design-lane)"


@pytest.fixture
def app() -> Iterator[LocalApplication]:
    with LocalApplication.in_memory() as application:
        yield application


def test_a27_the_sorbent_of_the_set_is_confined_and_nothing_is_refused(
    app: LocalApplication,
) -> None:
    case = Case(app, "mol", with_set=True)
    assert case.confined() == {"S1"}
    admission = case.admission()
    assert admission.outcome == "compiled"
    assert _rendered(admission) == []


def test_a27_control_without_the_set_nothing_is_confined(app: LocalApplication) -> None:
    case = Case(app, "kg", with_set=False)
    assert case.confined() == frozenset()
    assert A16 not in _rendered(case.admission())


def test_a16_a_kg_basis_sorbent_is_refused_naming_it(app: LocalApplication) -> None:
    case = Case(app, "kg", with_set=True)
    admission = case.admission()
    assert admission.outcome == "refused"
    assert A16 in _rendered(admission)


def test_a17_a_reaction_naming_the_sorbent_is_refused(app: LocalApplication) -> None:
    case = Case(app, "mol", with_set=True)
    scope = [case.document["materials"]["definitions"][0]["substreams"][0]["id"]]
    case.document["reaction_sets"] = [
        {
            "id": "rs",
            "reactions": [
                {"id": "r1", "stoichiometry": {"W": [-1, 1], "S1": [1, 1]}, "scope": scope}
            ],
        }
    ]
    assert A17 in _rendered(case.admission())
    unset = Case(app, "mol", with_set=False)
    unset.document["reaction_sets"] = case.document["reaction_sets"]
    assert A17 not in _rendered(unset.admission())


def test_a27_a_confined_sorbent_in_a_solid_substream_is_a_role_conflict(
    app: LocalApplication,
) -> None:
    """S1 in a `solid` substream: F2's existing `solid_role_conflict(S1)`, live now that
    `confined` is populated (registration 14.6)."""
    case = Case(app, "mol", with_set=True)
    definitions = case.document["materials"]["definitions"]
    substreams = definitions[0]["substreams"]
    substreams.append({**copy.deepcopy(substreams[0]), "id": "sol", "kind": "solid"})
    substreams[-1]["components"] = ["S1"]
    assert "solid_role_conflict(S1)" in _rendered(case.admission())


def test_a27_confined_equals_the_composed_methods_confined_components(
    app: LocalApplication,
) -> None:
    """A27's equality clause: with S1 in the substream, neither A16 nor A17 refuses and
    `confined` is the composed method's `confined_components`, {S1}. The run computes no adsorbed
    phase, so that refusal is the only one (FIT-2)."""
    case = Case(app, "mol", with_set=True)
    document = case.document
    substream = document["materials"]["definitions"][0]["substreams"][0]
    substream["components"].append("S1")
    admission = case.admission()
    assert admission.outcome == "refused"
    assert _rendered(admission) == [ADSORBED]
    revision = parse(copy.deepcopy(document))
    assert [
        f"{c.code}({', '.join(c.params.values())})"
        for c in compiled_errors(revision, app._core.records, default_registry())  # noqa: SLF001
    ] == [ADSORBED]
    with pytest.raises(V2RunRefusedError) as refused:
        compile_v2(copy.deepcopy(document), app._core.records, F6_COMPILED_V1)  # noqa: SLF001
    assert list(refused.value.refusals) == list(admission.refusals)
    store = app._core.records  # noqa: SLF001
    descriptor = default_registry().resolve("property_method", "cubic.pr-v1")
    components = [(c["id"], c["record"]) for c in document["component_set"]["components"]]
    rows = [method_entry(substream["id"], descriptor)]
    lock = build_lock(components, document["component_set"]["parameter_sets"], rows, {}, store)
    view = DataLock.resolved(lock, store.record, {substream["id"]: substream["components"]})
    provider = compose_method(
        descriptor, view, substream["id"], convention=document.get("convention")
    )
    composed = set(confined_components(provider.describe_method()))
    assert case.confined() == composed == {"S1"}


def test_a_sorbent_only_in_an_unused_definition_is_admitted_and_runs(
    app: LocalApplication,
) -> None:
    """FIT-2's control: `adsorbed_phase` reads the substreams of the used definitions only."""
    case = Case(app, "mol", with_set=True)
    definitions = case.document["materials"]["definitions"]
    unused = copy.deepcopy(definitions[0])
    unused["id"] = "unused"
    unused["substreams"][0]["components"].append("S1")
    definitions.append(unused)
    admission = case.admission()
    assert admission.outcome == "compiled"
    assert _rendered(admission) == []
    run = run_v2_compiled(case.document, app._core.records, F6_COMPILED_V1)  # noqa: SLF001
    assert run.result.outcome == "CONVERGED"
