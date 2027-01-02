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
#: wp/PRISMA's own history from b85bace6 (the base 1698d8b9's pin):
#: -> 5bff6cc6 (wp/PRISMA, PRISMA-WO3: `units/__init__.py` registers ADR 0062 Amendment PRISMA-A2's
#: three quantity kinds; x, state values, check values, reasons and outcomes bitwise equal to
#: b2467c1e, `docs/PRISMA_DECISIONS.md` "PRISMA-WO3 identity").
#: -> 5c333187 (wp/PRISMA, PRISMA-WO2 part 1: `phase/multiphase.py` admits PH with an active
#: adsorbed slot; x, check values and reasons, outcomes bitwise equal to a705632b on F1 cold and
#: replay, F4 cold, F5 cold, F5D cold, `docs/PRISMA_DECISIONS.md` "PRISMA-WO2 identity").
#: -> 530eb2dd (wp/PRISMA, PRISMA-WO2 part 2: `methods/native.py` binds an isotherm set and
#: `methods/isotherm.py` joins the closure; x, checks, outcomes and the 15 count files equal to
#: 9430faae, `docs/PRISMA_DECISIONS.md` "PRISMA-WO2 identity (part 2)").
#: -> d1a99170 (wp/PRISMA, PRISMA-FIX: `phase/multiphase.py` types isotherm refusals and takes PH's
#: box within the active sets' validity, `methods/isotherm.py` (validity, N1), `methods/native.py`
#: (S1); x, checks, outcomes and the count files equal to 84230a4c, `docs/PRISMA_DECISIONS.md`
#: "PRISMA-FIX identity").
#: -> bf5e58a7 (wp/PRISMA, PRISMA-FIX2: `material/model.py` types isotherm refusals off the flash
#: and drops a non-held NaN partial from an output row, `phase/multiphase.py` (`carries` public),
#: `methods/isotherm.py` (N2, N3); x, checks, outcomes and the 15 count files equal to e3fa7781,
#: `docs/PRISMA_DECISIONS.md` "PRISMA-FIX2 identity").
#: -> 65cca388 (the merge of main ccaee322 into wp/PRISMA: the union of both parents' modules,
#: no hashed module edited on both sides; x, values, checks, reasons and outcomes equal to main's
#: and PRISMA's own counts as at 43548594, `docs/PRISMA_DECISIONS.md` "PRISMA-MM identity").
#: -> c7f787fd (the merge of main 19626c66 (wp/X09) into wp/PRISMA: `phase/multiphase.py` edited
#: on both sides, X09's saturation route and PrISMa's adsorbed phase taken together,
#: `docs/PRISMA_DECISIONS.md` PRISMA-MM2-1; x, values, checks, reasons, outcomes and Newton
#: counters equal to main's at 19626c66, `docs/PRISMA_DECISIONS.md` "PRISMA-MM2 identity").
#: wp/X17's own history from b85bace6 (the base 1698d8b9's pin):
#: -> c088e230 (wp/X17, WO1: `methods/vocabulary.py` (`vocab-v2`) and `units/__init__.py` (four
#: kinds), ruling LINE07-X17-WO1-R3; `docs/X17_DECISIONS.md` X17-WO1-6).
#: -> 17feda87 (wp/X17, WO3: `methods/compose.py`, per-(item, family) source routing;
#: `docs/X17_DECISIONS.md` X17-WO3-10).
#: -> 20810088 (wp/X17, WO5: `resources.py`'s `PACKAGED` gains the `x17-transport-v1` record;
#: `docs/X17_DECISIONS.md` X17-WO5-2).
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
#: -> 4c026e7a (W3-WO6b step 2, a singular fixed-set Newton step is its `FlashError`, DECISION
#: W3-WO6b-1: `phase/multiphase.py`; old 0245b67b; `docs/W3_DECISIONS.md` "W3-WO6b").
#: On main at a4c82ef6 instead, after c7f787fd (above): -> 1a46d3ae (PRISMA-CI-2, FINDING
#: PRISMA-CI-3): annotation-only edit to `material/model.py` (`NDArray[np.bool_]` on `_chained`,
#: `_held_terms`); identity evidence `docs/PRISMA_DECISIONS.md` "PRISMA-CI-3 identity".
#: Both -> ea1fbb08 (merge of main a4c82ef6 (wp/PRISMA) into wp/W3, W3-MM5: `material/model.py`,
#: `methods/native.py`, `phase/multiphase.py` edited on both sides, each side's hunks kept; old
#: 4c026e7a (W3) and 1a46d3ae (main); `docs/W3_DECISIONS.md` "W3-MM5").
#: -> 31cdf471 (PERF-VCM-a, P1-2's store per provider and the model's solved-state reads on it:
#: `phase/reuse.py`, `phase/flash.py`, `methods/native.py`, `material/model.py`; old ea1fbb08;
#: `docs/PERF-VCM_DECISIONS.md` "PERF-VCM-PIN-1").
#: -> c3387a9e (wp/CH07 M1: `phase/multiphase.py` restructured, `phase/pure_saturation.py` and
#: `phase/rachford_rice.py` split off it and added to `COMPILER_MODULES`, `compile/structure_v2.py`;
#: old 31cdf471; `docs/CH07_DECISIONS.md` "CH07-M1-PIN").
#: -> a96f1e20 (wp/CH07 M1FIX: `phase/pure_saturation.py` refuses without `Coded`,
#: `phase/multiphase.py` builds `saturation_absent`; old c3387a9e; "CH07-M1FIX-PIN").
#: -> 30270884 (wp/CH07 M2: `phase/multiphase.py` set logic and spec flashes restructured; old
#: a96f1e20; "CH07-M2-PIN").
#: -> 84ede3cd (wp/CH07 MM: `material/model.py` restructured, `phase/multiphase.py`'s early union
#: on `_TCase`, `methods/cubic_pr.py` comment; old 30270884; "CH07-MM-PIN").
#: -> 5e6421d3 (wp/F6GAP GAP-2: `phase/flash.py` serves a delegated PS point at an exactly
#: zero amount, F6GAP-rulings §3.2 item 3; old 84ede3cd; `docs/F6GAP_DECISIONS.md` "F6GAP-PIN-1").
#: -> 12bbc29b (wp/F6GAP GAP-1: `phase/flash.py` and `phase/fixed_set.py` serve the saturated βP
#: pair, `material/model.py` registers and opens it, F6GAP-rulings §2.1 to §2.4; old 5e6421d3;
#: `docs/F6GAP_DECISIONS.md` "F6GAP-PIN-4").
#: -> 4884c0fb (wp/F6GAP: `material/model.py` forms a βP point's o_p rows from §2.2's table,
#: F6GAP-rulings A4 §12.2; old 12bbc29b; `docs/F6GAP_DECISIONS.md` "F6GAP-PIN-5").
#: -> 02afedcf (wp/F6-WO7 F6-WO7s: ADR 0065 D10's signal constructs, `units_v2/signals.py` added
#: to `COMPILER_MODULES`, `units_v2/compile.py`; old 4884c0fb; `docs/F6_DECISIONS.md`
#: "F6-WO7s-PIN").
#: -> b417e4ec (wp/F6-WO7 F6-WO7b1: port-ended signals for `std.pid`, `units_v2/signals.py`,
#: `units_v2/compile.py`, `units_v2/types.py` (`WiringV2.kinds`); old 02afedcf;
#: `docs/F6_DECISIONS.md` "F6-WO7b1-PIN").
#: -> 973c1959 (wp/F6-WO7 F6-WO7b2: `units_v2/compile.py`'s `_lowered_probes`, DECISION
#: F6-WO7b-7's paydown, no behaviour change; old b417e4ec; `docs/F6_DECISIONS.md` "F6-WO7b2-PIN").
#: -> 53a88e26 (wp/F6-WO7 F6-WO7c: `units_v2/energy.py` joins `COMPILER_MODULES`, energy
#: connections in `units_v2/compile.py`; old 973c1959;
#: `docs/F6_DECISIONS.md` "F6-WO7c-PIN").
#: -> cd38a253 (wp/F6-WO7 F6-WO7d: `units_v2/manifest.py` admits `heat_ports` and `heat_curve`,
#: ADR 0065 D11; old 53a88e26; `docs/F6_DECISIONS.md` "F6-WO7d-PIN").
#: -> f530ce11 (wp/F6-WO8: owner paths in `material/layout.py` and `units_v2/compile.py`, whose
#: `compile_units` takes the `template` sources, ADR 0065 D13; old 973c1959;
#: `docs/F6_DECISIONS.md` "F6-WO8-1").
#: -> d9db315e (LINE07-F6-MM, wp/F6-WO8 merged into wp/F6-WO7: both causes above, no other edit;
#: old cd38a253 and f530ce11; `docs/F6_DECISIONS.md` "F6-MM-PIN").
#: -> e6f21188 (F6-WO9a: `registry/__init__.py` refuses a derived quantity's listed candidates at
#: registration, L07-SPEC1 O-FR-2; old d9db315e; `docs/F6_DECISIONS.md` "F6-WO9a-PIN").
#: -> a5192e85 (wp/F6-INT, one re-pin for F6-FIX, F6-WO9a and F6-SATB merged: F6-FIX's
#: `phase/stability.py` and `phase/trials.py`, WO9a's above, F6-SAT ruling 1's `phase/flash.py`,
#: `phase/stability.py` and `material/model.py`; old e6f21188; `docs/F6_DECISIONS.md`
#: "F6-SATB-PIN").
#: wp/X17's own history continues above (c088e230 -> 17feda87 -> 20810088, from b85bace6).
#: Both -> 76f2c644 (merge of main 2d019182 into wp/X17, X17-MM: main's modules as at 4884c0fb
#: with X17's `methods/compose.py`, `methods/vocabulary.py`, `resources.py`, `units/__init__.py`
#: (both sides add kinds); old 20810088 (X17) and 4884c0fb (main); x, values, checks, reasons and
#: outcomes equal to main's at 2d019182, `docs/X17_DECISIONS.md` "X17-MM identity").
#: -> c4276c09 (wp/F5-W3, F5-W5 and F5-W5b: `phase/exclusion.py` added to `COMPILER_MODULES`,
#: read by `phase/multiphase.py`, `phase/stability.py`, `phase/trials.py`; old 4884c0fb;
#: `docs/F5_DECISIONS.md` "F5-W5b-6").
#: -> 86e9df42 (wp/F5-W3, F5-FIX: `phase/exclusion.py` `unconfined` counts no sorbent, F5 review
#: M-3; old c4276c09; `docs/F5_DECISIONS.md` "F5-FIX-3").
#: Both -> c8dca8b1 (merge of main c7d43871 into wp/F5-W3, F5-MM: main's modules as at
#: 76f2c644 with F5's `phase/` changes; old 86e9df42 (F5) and 76f2c644 (main);
#: `docs/F5_DECISIONS.md` "F5-MM").
#: -> ca840fff (F4-BND: model.py, compile.py; F4-WO4c's registered code-hash move, F4-BND design
#: §5: composition keys `<substream>@<digest>` and per-unit dispatch; old 4884c0fb;
#: `docs/F4_DECISIONS.md` "F4-WO4c-PIN").
#: -> 32e29090 (F4-WO6a: `phase/stability.py` ends an unanswered scalar test as a refused job;
#: old ca840fff; `docs/F4_DECISIONS.md` "F4-WO6a-PIN").
#: -> a061bd49 (F4-FIX S-1 (a): `methods/convention.py` always computes the shifts on ELEMENTAL;
#: old 32e29090; `docs/F4_DECISIONS.md` "F4-FIX-PIN").
#: Both -> 30962450 (merge of F5's head c6ea558f, main c7d43871 included, into wp/F4-WO4b, F4-WO6:
#: F4's `material/model.py`, `units_v2/compile.py`, `phase/stability.py` and `methods/convention.py`
#: over F5's `phase/` changes and X17's modules; old a061bd49 (F4) and c8dca8b1 (F5/main);
#: `docs/F4_DECISIONS.md` "F4-WO6").
#: Both -> 1d8b9be7 (merge of F4's head c31ebd9f, main and F5 included, into wp/F6-INT, F6-INTEG3:
#: F6's modules as at a5192e85 with F4's, F5's and X17's; old a5192e85 (F6) and 30962450 (F4);
#: `docs/F6_DECISIONS.md` "F6-INTEG3-PIN").
#: -> 2a5ffb57 (wp/F7 F7-WO1: `compiled.py` gains `state_rate` and the differential map,
#: `units/__init__.py` four quantity kinds, `registry/__init__.py` and `registry/descriptor.py` the
#: kind `holdup_kind`, `units_v2/manifest.py` a comment; no computed bit moves; old 1d8b9be7;
#: `docs/F7_DECISIONS.md` "F7-WO1-PIN").
#: -> e9f207f5 (F7-WO2a: `serialize.py` and the new `units_v2/holdups.py` join the set; the
#: differential map in `compile/spec.py`, `compile/structure_v2.py`, `units_v2/{compile,types,
#: manifest}.py`; no computed bit moves; old 2a5ffb57; `docs/F7_DECISIONS.md` "F7-WO2a-PIN").
#: -> fdb84c4b (F7-WO4: the new `material/opening.py` joins the set; `material/model.py`,
#: `compile/structure_v2.py` and `units_v2/compile.py`; no computed bit moves; old e9f207f5;
#: `docs/F7_DECISIONS.md` "F7-WO4-PIN").
#: -> fbd0293b (F7-WO2c: the new `phase/entering.py` joins the set; `phase/multiphase.py`,
#: `material/model.py`, `methods/delegated_face.py`, `compile/structure_v2.py` and
#: `units_v2/compile.py`; no computed bit moves; old fdb84c4b;
#: `docs/F7_DECISIONS.md` "F7-WO2c-PIN").
#: -> a77655f2 (X13-WO3b to WO3e: `reaction/*.py`, `phase/reactive.py`, `methods/wilson_k.py` and
#: `units_v2/reacting.py` join the set at the merge of wp/F7; no computed bit moves without a
#: conserved basis; old fbd0293b; `docs/X13_DECISIONS.md` "X13-WO3e-PIN").
#: -> a8be83c1 (X13-UNITS: `phase/{reactive,flash}.py`, `material/model.py` (claims at a conserved
#: basis), `units_v2/compile.py` (derived T there), docstrings of `reaction/`; the module set is
#: the same and no computed bit moves without a conserved basis; old a77655f2;
#: `docs/X13_DECISIONS.md` "X13-UNITS-PIN").
#: -> 004d78b0 (X13-UNITS part 2: `units_v2/rates.py` joins the set; `units_v2/compile.py`,
#: `material/{model,point_eval}.py`, `methods/native.py` and others for the units with rates; no
#: computed bit moves without one; old a8be83c1; `docs/X13_DECISIONS.md` "X13-UNITS-PIN2").
#: -> 0c438136 (X13-UNITS part 3: `units_v2/nodes.py` and `material/reacted.py` join the set;
#: `material/{model,point_eval,vid}.py`, `units_v2/{compile,forms,manifest,types}.py` and others for
#: the index `node`, and functions split without a computed bit; old 004d78b0;
#: `docs/X13_DECISIONS.md` "X13-UNITS-PIN3").
#: -> d44d603b (X13-WO9: `units_v2/{compile,forms}.py`, a row freed by a void label passes to the
#: unit's next label also in its next form; no other unit's label row moves; old 0c438136;
#: `docs/X13_DECISIONS.md` "X13-WO9-PIN").
#: -> 0584013d (X13-WO10: `material/vid.py` refuses a node of `x` or `xi` that is not a decimal
#: without leading zeros; no rendered id changes; old d44d603b; `docs/X13_DECISIONS.md`
#: "X13-WO10-PIN").
#: -> 3af63d52 (X13-CLOSE2: `units_v2/manifest.py` accepts a steady unit's `holdup_balance` row
#: without a holdup column, as 0.7.1 did; old 0584013d; `docs/X13_DECISIONS.md` "X13-CLOSE2-PIN").
#: The seven entries above are X13's from fbd0293b; F7's from fbd0293b, on wp/F7:
#: -> 9c4954a2 (F7-WO5: `units_v2/{types,holdups}.py` and `material/model.py`; no computed bit
#: moves; old fbd0293b; `docs/F7_DECISIONS.md` "F7-WO5-PIN").
#: -> 1bde9fd1 (F7-WO7a: `registry/descriptor.py` gains the run-kind payload definitions; no
#: compiler code is edited; old 9c4954a2; `docs/F7_DECISIONS.md` "F7-WO7a-PIN").
#: -> 97cd71c4 (F7-WO6e: `units_v2/manifest.py` checks `default_from` and `separated_contents`,
#: `units_v2/types.py` gives a discrete state its kind; no computed bit moves; old 1bde9fd1;
#: `docs/F7_DECISIONS.md` "F7-WO6e-PIN").
#: -> aaf8915b (F7-FIX-A: the checks of the differential map: the new `units_v2/manifest_holdups.py`
#: joins the set; `units_v2/{manifest,holdups,compile,types}.py`, `serialize.py` and
#: `compile/structure_v2.py`; A1 in `units_v2/manifest.py`, f67f37698, moved it to c4d88972 before;
#: no computed bit moves; old 97cd71c4; `docs/F7_DECISIONS.md` "F7-FIX-A-PIN").
#: -> e20fb280 (F7-FIX-B: `units_v2/holdups.py` compares the index of a holdup's row and column; no
#: computed bit moves; old aaf8915b; `docs/F7_DECISIONS.md` "F7-FIX-B-PIN").
#: Both -> ff700815 (merge of X13's head 55929000a into wp/F7, F7-MRG: the union of the two module
#: sets, `units_v2/{manifest,compile,types}.py` and `material/model.py` with both sides'
#: changes; no computed bit moves; old e20fb280 (F7) and 3af63d52 (X13); `docs/F7_DECISIONS.md`
#: "F7-MRG-PIN").
#: -> 875b9656 (SCALE-B2: the trial jobs in lockstep; the new `phase/lockstep.py` joins the set;
#: `phase/{trials,reuse,multiphase}.py`, `methods/{cubic_pr,phase_model}.py` and
#: `compile/structure_v2.py`; no computed bit moves; old ff700815; `docs/PERF_DECISIONS.md`
#: "SCALE-B2-PIN").
#: -> 7b22066b (TX-MRG, `main` into TX: `canonical.py` spells a float of numpy as its binary64;
#: TX's `units_v2/manifest.py`, and `units_v2/cosimulation.py`, which joins the set, with
#: `compile/structure_v2.py`; no computed bit moves; old 875b9656; `docs/TX_DECISIONS.md`
#: "TX-MRG-PIN").
#: -> 70343f4a (CH08 and F7-WO11: `units_v2/compile.py` in stages and with its refusal of carried
#: names, `units_v2/holdups.py` with those names, `phase/stability.py` in steps; no computed bit
#: moves; old 7b22066b; `docs/CH08_DECISIONS.md` "CH08-PIN").
#: -> d76c30c6 (X27-WO1: `units_v2/binding.py` refuses the constructs of ADR 0084 at admission and
#: `units_v2/types.py` says so; no computed bit moves; old 70343f4a; `docs/X27_DECISIONS.md`
#: "X27-WO1-PIN").
#: -> 9e2ddf9f (X27-WO2: a unit's own blocks and a row's own tolerance, and
#: `units_v2/unit_blocks.py`, which joins the set; no computed bit moves; old
#: 70343f4a; `docs/X27_DECISIONS.md` "X27-WO2-PIN").
#: -> fd2eb9eb (the merge of X27-WO2 into X27: both changes together, nothing else; no computed bit
#: moves; `docs/X27_DECISIONS.md` "X27-MRG-PIN").
#: -> 38e97f7b (X27-FIX3: `units_v2/unit_blocks.py` names a fault of a block by a code of its own;
#: no computed bit moves; old fd2eb9eb; `docs/X27_DECISIONS.md` "X27-FIX3-PIN").
#: -> 195809d9 (X27-WO4: `compile/spec.py` and `compile/casadi_backend.py`, a block that can answer
#: no more leaves with its own exception; no computed bit moves; old 38e97f7b;
#: `docs/X27_DECISIONS.md` "X27-WO4-PIN").
#: -> 7247c239 (X27-WO5a: admission of external units, a trigger of several ports, a block's
#: failure with its code; no computed bit moves; old 195809d9; `docs/X27_DECISIONS.md`
#: "X27-WO5a-PIN").
COMPILER_SHA256_PIN = "7247c2395cf6e17682f05d3ded9989dadfe880266ff25e5f3e628c31d8863a79"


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
