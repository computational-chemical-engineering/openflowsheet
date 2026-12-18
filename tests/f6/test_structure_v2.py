"""SL-11 acceptance 2: E-F6-17 (structure v2) and the F4 review's F-5 (ADR 0065 D3).

`model_version` moves on a change of a declaration, a definition SHA, an expression, the data lock
or the compiler self-hash, and not on a numeric parameter value (which moves `constants_sha256`);
through the `configuration` source it moves on a specification's target kind or quantity and on a
stoichiometric coefficient, and not on a specification value. F-5: the compiler's self-hash
module set is the import closure of `units_v2/compile.py` and holds
`material/{model,point_solve,scales}.py`, so an edit to the point solve moves every v2
`model_version`."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path
from typing import Any

import pytest
import yaml
from probe_units import ProbeHeater, binding, connection, material, wiring

from openflowsheet.canonical import constants_sha256, split_model_version
from openflowsheet.compile import structure_v2
from openflowsheet.compile.structure_v2 import (
    COMPILER_MODULES,
    compiler_sha256,
    configuration_sha256,
    structure_document_v2,
    v2_model_version,
)
from openflowsheet.units_v2 import compile as compiler
from openflowsheet.units_v2.compile import PointOpening, UnitToCompile, compile_units

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
VAPOR = PointOpening(("VAPOR",), frozenset({"VAPOR"}))
FIXTURE = ROOT / "tests/fixtures/schemas/v2/process_revision/valid/crystallizer.yaml"


def _compiled(
    unit: ProbeHeater | None = None,
    sha: str = "d" * 64,
    data_lock: str = "a" * 64,
    configuration: str = "c" * 64,
) -> Any:
    s1, s2 = connection("S1", sha=sha), connection("S2", sha=sha)
    return compile_units(
        [UnitToCompile(unit or ProbeHeater(), binding("U1", s1, s2), wiring(s1, s2))],
        [s1, s2],
        material(),
        {"U1#inlet": VAPOR, "U1#outlet": VAPOR},
        configuration_sha256=configuration,
        data_lock_sha256=data_lock,
    )


def test_e_f6_17_model_version_moves_on_each_structural_source(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    base = _compiled()
    moved = {
        "declaration": _compiled(ProbeHeater(self_sha256="6" * 64)),
        "definition": _compiled(sha="f" * 64),
        "data_lock": _compiled(data_lock="b" * 64),
        "configuration": _compiled(configuration="e" * 64),
    }
    for source, other in moved.items():
        assert other.spec.variable_ids == base.spec.variable_ids, source
        assert other.model_version != base.model_version, source
    # the compiler self-hash: the same problem under another compiler hash
    monkeypatch.setattr(compiler, "compiler_sha256", lambda: "0" * 64)
    assert _compiled().model_version != base.model_version
    monkeypatch.undo()
    # an expression source (F6-WO3 compiles none yet): the document D3 defines moves with it
    args = (
        base.spec.variable_ids,
        base.spec.equation_ids,
        base.spec.parameter_ids,
        base.spec.row_accumulation,
    )
    with_expression = structure_document_v2(
        *args, [*(base.spec.structure_sources or ()), ("expression", "e1", "1" * 64)]
    )
    assert (
        v2_model_version("c" * 64, structure_document_v2(*args, base.spec.structure_sources or ()))
        == base.model_version
    )
    assert v2_model_version("c" * 64, with_expression) != base.model_version


def test_e_f6_17_a_numeric_parameter_value_moves_constants_not_model_version(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    base = _compiled()
    monkeypatch.setattr(ProbeHeater, "dp", 2.0e4)
    other = _compiled()
    assert other.model_version == base.model_version
    assert dict(other.spec.parameters) != dict(base.spec.parameters)
    assert constants_sha256(other.spec.parameters, other.spec.parameter_ids) != constants_sha256(
        base.spec.parameters, base.spec.parameter_ids
    )
    label, _ = split_model_version(base.model_version)
    assert label == "FSR2-" + "c" * 12


def _revision() -> dict[str, Any]:
    document: dict[str, Any] = yaml.safe_load(FIXTURE.read_text(encoding="utf-8"))
    document["instances"][0]["parameters"] = {
        "T_out": {"value": 300.0, "unit": "K", "kind": "temperature"}
    }
    document["specifications"] = [
        {
            "id": "t_out",
            "target": {"variable": "S1~h"},
            "kind": "specific_enthalpy",
            "unit": "J/kg",
            "value": 1.0e5,
            "tolerance": {"absolute": 1.0e-9},
            "role": "fixed",
            "provenance": "fixture",
        }
    ]
    return document


def _changed(edit: Any) -> str:
    document = _revision()
    edit(document)
    return configuration_sha256(document)


def test_e_f6_17_the_configuration_source() -> None:
    base = configuration_sha256(_revision())

    def spec(d: dict[str, Any]) -> dict[str, Any]:
        found: dict[str, Any] = d["specifications"][0]
        return found

    def reaction(d: dict[str, Any]) -> dict[str, Any]:
        found: dict[str, Any] = d["reaction_sets"][0]["reactions"][0]
        return found

    moves = {
        "target kind": lambda d: spec(d).update(kind="enthalpy_flow"),
        "target quantity": lambda d: spec(d).update(target={"variable": "S1~P"}),
        "stoichiometric coefficient": lambda d: reaction(d)["stoichiometry"].update(
            {"NaCl": [-2, 1]}
        ),
        "instance model": lambda d: d["instances"][0]["model"].update(version="1.0.1"),
    }
    stays = {
        "specification value": lambda d: spec(d).update(value=2.0e5),
        "specification unit": lambda d: spec(d).update(unit="kJ/kg", value=100.0),
        "specification tolerance": lambda d: spec(d).update(tolerance={"absolute": 1.0}),
        "parameter value": lambda d: d["instances"][0]["parameters"]["T_out"].update(value=310.0),
        "title": lambda d: d.update(title="another title"),
        "content hash": lambda d: d.update(content_hash="f" * 64),
        "revision id": lambda d: d.update(revision_id="rev-2"),
    }
    for name, edit in moves.items():
        assert _changed(edit) != base, name
    for name, edit in stays.items():
        assert _changed(edit) == base, name
    original = _revision()
    configuration_sha256(original)
    assert original == _revision(), "the configuration rule does not edit its input"


def test_f5_the_compiler_closure_holds_the_material_face() -> None:
    import registry_builtin

    closure = registry_builtin.import_closure("openflowsheet.units_v2.compile")
    assert set(COMPILER_MODULES) == set(closure)
    assert list(COMPILER_MODULES) == sorted(COMPILER_MODULES, key=lambda p: p.encode("utf-8"))
    for module in ("model", "point_solve", "scales"):
        assert f"openflowsheet/material/{module}.py" in COMPILER_MODULES
    assert "openflowsheet/compile/structure_v2.py" in COMPILER_MODULES


def test_f5_an_edit_to_the_point_solve_moves_the_compiler_hash(tmp_path: Path) -> None:
    source = Path(structure_v2.__file__).resolve().parents[2]
    for module in COMPILER_MODULES:
        target = tmp_path / module
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / module, target)
    assert compiler_sha256(root=tmp_path) == compiler_sha256()
    edited = tmp_path / "openflowsheet/material/point_solve.py"
    edited.write_bytes(edited.read_bytes() + b"\n")
    assert compiler_sha256(root=tmp_path) != compiler_sha256()


#: `compiler_sha256()` after STAB1, FL1 and VS1 (wp/STAB1's one re-take, ADR 0080 D4 and D7.12):
#: 45b1e19e -> 612a676a (STAB1-WO1: `phase/trials.py`, `phase/stability.py`) -> 735b8a09 (FL1-WO1:
#: `phase/multiphase.py`) -> b0d3d4ed (WO-VS1-2: `material/model.py`, `phase/flash.py`,
#: `phase/multiphase.py`); no later order edits a hashed module (the three decisions logs).
#: -> b85bace6 (wp/STAB1F, the STAB1 review's should-fix 3: `material/model.py`'s `open_claimed`
#: applies sheet C3's refusal; `docs/STAB1_DECISIONS.md` "STAB1F").
#: -> b3fc8ab8 (merge of main into wp/W3, 5597418b, D7.12: W3's edits to `material/model.py`,
#: `methods/cubic_pr.py`, `methods/native.py`, `methods/phase_model.py`, `phase/multiphase.py`,
#: `phase/stability.py`, `phase/trials.py`; `docs/W3_DECISIONS.md` "W3-MM").
#: On main instead: -> a5f4c18f (wp/X10G, WO3: `registry/capability.py`, step 0b of ADR 0065
#: Amendment 8; `docs/X10G_DECISIONS.md` S1, ruling S1-R) -> 23b7d596 (main at ccaee322).
#: Both -> 3f01a2e6 (merge of main 7c958ae5 into wp/W3, W3-MM3: main's `registry/__init__.py`,
#: `registry/capability.py`, `units_v2/manifest.py` with W3's seven modules above;
#: `docs/W3_DECISIONS.md` "W3-MM3-1").
#: -> 61ed3a07 (W3-WO2a, ADR 0065 Amendment 9-1 to 9-4: `units_v2/manifest.py`'s four rules,
#: `units_v2/types.py`'s `BoundReaction`, `material/vid.py`'s two-index `p`,
#: `compile/structure_v2.py`'s carried-map reduction; `docs/W3_DECISIONS.md` "W3-WO2a").
#: On main at 19626c66 instead (its history):
#: -> a5f4c18f (wp/X10G, WO3: `registry/capability.py`, step 0b of ADR 0065 Amendment 8;
#: `docs/X10G_DECISIONS.md` S1, ruling S1-R) -> 23b7d596 (X10G-FIX S1: `registry/__init__.py`).
#: On wp/X09, from b85bace6: -> 93fb7943 (X09-WO2: `phase/multiphase.py`'s saturation route at
#: C_active = 1, registration §4; `docs/X09_DECISIONS.md` X09-WO2-6). -> 0c8e9186 (X09-FIX: the
#: X09 review's M1, S1, S2 and Q2 edit `phase/multiphase.py`; the route's answers in the box
#: unchanged; `docs/X09_DECISIONS.md` X09-FIX-6).
#: -> 6fb51d62 (wp/X09's merge of main at ccaee322: main's `registry/` edits and X09's
#: `phase/multiphase.py` together; `docs/X09_DECISIONS.md` X09-MM-1).
#: Both -> 76de5411 (merge of main 19626c66 into wp/W3, W3-MM4: X09's `phase/multiphase.py`
#: saturation route with W3's edits to it and W3's other modules above;
#: `docs/W3_DECISIONS.md` "W3-MM4-1").
#: 45b1e19e: after the RR fix round (codex RR-REV-1 narrows the flat-first pass and
#: hardens `_rr_kkt` in `phase/multiphase.py`; old
#: 0f86f837f4e06d1463a5a9f1c513532e0762bfc54c7ed89de7a3468a4f070578 at 4772d340, RR1b, itself from
#: 8746d30f1b835287f10ee8cab1698876a02858662cbb1bf1654a2f34fa8f13e4 at 3eab503b, PERF-5c; identity
#: evidence in `docs/RR_DECISIONS.md` "RR-fix" and "RR1b"). ADR 0060
#: D3 hashes the LF-normalized source bytes of `COMPILER_MODULES`, comments and docstrings
#: included, so any edit to those files moves every v2-compiled certificate and structural digest
#: (PERF-5b-4). An intentional change needs the reviewed old and new digest, the reason and the
#: affected identity evidence; never refresh this pin automatically. This file is outside every
#: hashed module.
#: -> 3fceeeca (W3-WO3a-R, the βP point, W3 rulings §17.5 (v): `phase/multiphase.py`,
#: `phase/flash.py`, `phase/types.py`, `material/model.py`, `units_v2/compile.py`; old 76de5411;
#: `docs/W3_DECISIONS.md` "W3-WO3a-R").
#: -> 9facce4f (W3-S2-WO, the claimed opening at a β edge, W3 rulings §20.5: `phase/flash.py`;
#: old 3fceeeca; `docs/W3_DECISIONS.md` "W3-S2-WO").
#: -> f120257c (W3-S3-WO, DECISION LINE07-W3-S3-WO-1; old 9facce4f).
#: -> 0245b67b (W3-WO6 step 0, the two typed refusals: `material/model.py`; old f120257c;
#: `docs/W3_DECISIONS.md` "W3-WO6").
#: -> 99523b41 (W3-WO6b step 2, a singular fixed-set Newton step is its `FlashError`, DECISION
#: W3-WO6b-1: `phase/multiphase.py`; old 0245b67b; `docs/W3_DECISIONS.md` "W3-WO6b").
COMPILER_SHA256_PIN = "99523b41f27a94116f81ee6adf9ba9e2cd563e2aa0b92ff6cc398ee1249d2ee7"


def test_the_compiler_digest_is_pinned() -> None:
    assert all(module.startswith("openflowsheet/") for module in COMPILER_MODULES)
    assert compiler_sha256() == COMPILER_SHA256_PIN


def test_sources_are_sorted_and_checked() -> None:
    base = _compiled()
    keys = [(r.encode(), i.encode()) for r, i, _ in base.spec.structure_sources or ()]
    assert keys == sorted(keys)
    with pytest.raises(ValueError, match="role"):
        structure_document_v2((), (), (), {}, [("revision", "", "0" * 64)])
    with pytest.raises(ValueError, match="twice"):
        structure_document_v2((), (), (), {}, [("unit", "U1", "0" * 64), ("unit", "U1", "1" * 64)])
    assert base.structure["structure_schema"] == "compiled-problem-structure-v2"
