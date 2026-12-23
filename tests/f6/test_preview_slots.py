"""FR.1, FR.2 and O-FR-2 (`docs/derivations/L07-SPEC1-rulings.md` §3.3, §3.4): the v2 schema's
frozen and preview slots, one refusal per row, with the code and the construct the table names.

A fixture that admits a preview slot fails here. Row 2 (per-instance `overrides`) is frozen and
admitted: its case holds the stated shape and the refusals beside it; its runs are
`tests/f4/test_bnd_plumbing.py`'s. Row 7 (`instances[].template`), frozen too, is E-F6-11's
`test_templates.py`.
"""

from __future__ import annotations

import copy
import json
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any, Final

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from f1_harness import descriptor, package_document  # noqa: E402
from test_f1_registry_core import _build, _tables  # noqa: E402
from test_f2_definitions import PAYLOADS  # noqa: E402
from test_f2_revision_v2 import V2, _patched, _yaml, context  # noqa: E402
from test_f8_fr1 import _fb04, _liquid_outlet, _section  # noqa: E402

from openflowsheet.registry import (  # noqa: E402
    ExtensionPackage,
    RegistryBuildError,
    default_registry,
)
from openflowsheet.registry.tokens import Coded  # noqa: E402
from openflowsheet.revision_v2 import parse, validate  # noqa: E402
from openflowsheet.units_v2.binding import admit  # noqa: E402
from openflowsheet.units_v2.manifest import manifest_refusal  # noqa: E402

MANIFESTS: Final = Path(__file__).resolve().parent / "fixtures" / "manifest-v2" / "valid"


def _unavailable(construct: str, foundation: str) -> Coded:
    return Coded("construct_unavailable", {"construct": construct, "foundation": foundation})


# -- rows 1, 3, 4: `property_methods`, F2's validator -------------------------------------------


@pytest.mark.parametrize(
    ("fixture", "construct"),
    [
        pytest.param("default", "property_methods", id="row 1: an object default"),
        pytest.param("side", "property_methods:side", id="row 3: a side"),
        pytest.param("method_set", "property_methods", id="row 4: a MethodSet object"),
    ],
)
def test_fr_property_methods(fixture: str, construct: str) -> None:
    path = V2 / "refusals" / f"construct_unavailable_property_methods_{fixture}.yaml"
    errors, _ = validate(parse(_patched(_yaml(path))), context())
    assert errors == (_unavailable(construct, "F4"),)


# -- row 2: per-instance `overrides`, frozen and admitted ----------------------------------------

_METHOD: Final = "composed.iapws95-v1"


@pytest.mark.parametrize(
    ("overrides", "refused"),
    [
        pytest.param([("turbine", _METHOD)], (), id="one instance"),
        pytest.param([("feed", _METHOD), ("turbine", _METHOD)], (), id="two instances"),
        pytest.param(
            [("turbine", _METHOD), ("turbine", _METHOD)],
            (Coded("id_duplicate", {"id": "turbine"}),),
            id="an instance twice",
        ),
        pytest.param(
            [("absent", _METHOD)],
            (Coded("instance_missing", {"instance": "absent"}),),
            id="an unknown instance",
        ),
        pytest.param(
            [("turbine", "no-such-method")],
            (_unavailable("property_method:no-such-method", "F4"),),
            id="an unregistered method",
        ),
    ],
)
def test_fr1_row_2_a_per_instance_override_is_admitted(
    overrides: list[tuple[str, str]], refused: tuple[Coded, ...]
) -> None:
    document = copy.deepcopy(_fb04())
    document["property_methods"]["overrides"] = [
        {"instance": instance, "method_set": method} for instance, method in overrides
    ]
    assert admit(parse(document)) == refused


# -- rows 5, 9, 10, 13: constructs of a revision, the compiled route's admission ----------------


def _kinetics(kind: str) -> Callable[[dict[str, Any]], None]:
    def change(document: dict[str, Any]) -> None:
        reaction = {"id": "r", "stoichiometry": {"H2O": [-1, 1]}, "scope": ["mixed"]}
        kinetics = {"kind": kind, "version": "1.0.0"}
        document["reaction_sets"] = [{"id": "rs", "reactions": [reaction], "kinetics": kinetics}]

    return change


@pytest.mark.parametrize(
    ("change", "refused"),
    [
        pytest.param(_liquid_outlet, _unavailable("phase_assertion:S2", "F5"), id="row 5"),
        pytest.param(_kinetics("expression"), _unavailable("expression:rs", "F6-WO3"), id="row 9"),
        pytest.param(_kinetics("mass_action"), _unavailable("reaction_set:rs", "F6"), id="row 10"),
        pytest.param(_section, _unavailable("section:ext.notes", "F6"), id="row 13"),
    ],
)
def test_fr2_a_revisions_preview_construct_is_refused(
    change: Callable[[dict[str, Any]], None], refused: Coded
) -> None:
    document = copy.deepcopy(_fb04())
    assert admit(parse(document)) == ()
    change(document)
    assert admit(parse(document)) == (refused,)


# -- rows 6, 8: the manifest schema -------------------------------------------------------------


def _candidates(manifest: dict[str, Any]) -> None:
    manifest["state_points"][0]["candidates"] = ["LIQUID"]


def _port_map(manifest: dict[str, Any]) -> None:
    manifest["ports"][0]["map"] = {"S1": "S1"}


@pytest.mark.parametrize(
    ("change", "pointer"),
    [
        pytest.param(_candidates, "/state_points/0/candidates", id="row 6: manifest candidates"),
        pytest.param(_port_map, "/ports/0", id="row 8: a declared port map"),
    ],
)
def test_fr2_a_manifests_preview_member_is_schema_invalid(
    change: Callable[[dict[str, Any]], None], pointer: str
) -> None:
    text = (MANIFESTS / "flash-point-routing.json").read_text(encoding="utf-8")
    manifest = json.loads(text)
    assert manifest_refusal(manifest, entry_point="acme", where="/descriptors/0") is None
    change(manifest)
    assert manifest_refusal(manifest, entry_point="acme", where="/descriptors/0") == Coded(
        "extension_invalid", {"entry_point": "acme", "pointer": f"/descriptors/0/payload{pointer}"}
    )


# -- rows 6, 11 (O-FR-2): a derived-quantity descriptor at registration ---------------------------


def _quantity(change: Callable[[dict[str, Any]], None] | None = None) -> dict[str, Any]:
    payload = copy.deepcopy(PAYLOADS["derived_quantity"])
    if change is not None:
        change(payload)
    return descriptor("derived_quantity", "acme.bubble", payload=payload)


def _listed(payload: dict[str, Any]) -> None:
    payload["auxiliary_points"][0]["candidates"] = ["LIQUID", "VAPOR"]


def _expression(payload: dict[str, Any]) -> None:
    payload["expression"] = {"op": "add"}


def _quarantine(document: dict[str, Any], root: Path) -> list[Coded]:
    package = ExtensionPackage("acme", "1.0.0", "acme", root, package_document("acme", [document]))
    return [q.reason for q in _build(packages=[package]).quarantined]


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        pytest.param(
            _listed, _unavailable("derived_quantity:candidates", "F6"), id="row 6: candidates"
        ),
        pytest.param(
            _expression,
            Coded(
                "extension_invalid",
                {"entry_point": "acme", "pointer": "/descriptors/0/payload/expression"},
            ),
            id="row 11: expression",
        ),
    ],
)
def test_fr2_a_derived_quantitys_preview_member_is_refused_at_registration(
    change: Callable[[dict[str, Any]], None], reason: Coded, tmp_path: Path
) -> None:
    assert _quarantine(_quantity(), tmp_path) == []
    assert _quarantine(_quantity(change), tmp_path) == [reason]


def test_fr2_a_built_in_derived_quantity_with_listed_candidates_fails_the_build() -> None:
    tables = _tables()
    tables["derived"] = [_quantity(_listed)]
    with pytest.raises(RegistryBuildError) as refused:
        _build(builtin_tables=tables)
    assert refused.value.reason == _unavailable("derived_quantity:candidates", "F6")


# -- row 12: equipment --------------------------------------------------------------------------


def test_fr2_row_12_no_equipment_is_registered() -> None:
    registry = default_registry()
    assert registry.descriptors(("equipment_class",)) == ()
    units = [u for u in registry.descriptors(("unit_model",)) if u.id.startswith("std.")]
    assert units
    assert [u.id for u in units if "equipment" in u.document["payload"]] == []
