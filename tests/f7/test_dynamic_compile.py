"""F7-WO2a (ADR 0066 D2 to D4, Amendment 1 A-3, A-5): the v2 compiler carries differential rows.

E-F7-3 on `probes.ProbeVessel`: a PI integral is a `state_rate` column, M is exactly 1.0 on the
map and 0 elsewhere, and pseudo-time stepping gives the integral's row no mass entry. The map is
in the metadata and in the structure document v2; a steady problem has none. One test per refusal.
"""

from __future__ import annotations

import json
import re
import sys
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from probes import GAIN, SETPOINT, TAU, ProbeVessel  # type: ignore[import-not-found]  # noqa: E402

# isort: split
from probe_units import (  # type: ignore[import-not-found]  # noqa: E402
    M_H2O,
    ProbeHeater,
    binding,
    connection,
    material,
    wiring,
)

from openflowsheet.application.v2_compiled_run import _lower_bounds  # noqa: E402
from openflowsheet.canonical import document_sha256, structure_sha256  # noqa: E402
from openflowsheet.compile.casadi_backend import compile_problem  # noqa: E402
from openflowsheet.compile.structure_v2 import spec_model_version  # noqa: E402
from openflowsheet.compiled import DifferentialPair, EvaluationContext  # noqa: E402
from openflowsheet.orchestrator.mass import RegionMass, resolve_mass  # noqa: E402
from openflowsheet.registry import Registry, discovery  # noqa: E402
from openflowsheet.schema_check import schema_errors  # noqa: E402
from openflowsheet.serialize import (  # noqa: E402
    DocumentError,
    check_metadata_document,
    metadata_from_document,
    metadata_to_document,
)
from openflowsheet.units import KINDS  # noqa: E402
from openflowsheet.units_v2.compile import (  # noqa: E402
    CompiledUnitsV2,
    CompileRefusedError,
    PointOpening,
    UnitToCompile,
    compile_units,
)
from openflowsheet.units_v2.holdups import (  # noqa: E402
    HOLDUP_COLUMN_KINDS,
    NON_MATERIAL_KINDS,
    mass_entries,
    state_dimension,
)
from openflowsheet.units_v2.types import ContributionV2, HoldupDecl, TransferDecl  # noqa: E402

VAPOR = PointOpening(("VAPOR",), frozenset({"VAPOR"}))
AMOUNT = "V1@mixed#cv~N[H2O]"
INTEGRAL = "V1~r[integral]"
MAP = (
    DifferentialPair("V1.rate", INTEGRAL, "rate_state", None),
    DifferentialPair("V1.n_hold[H2O]", AMOUNT, "holdup", "amount"),
)
type Change = Callable[[ContributionV2], ContributionV2]


def _compiled(unit: Any = None, mode: str = "dynamic") -> CompiledUnitsV2:
    s1, s2 = connection("S1"), connection("S2")
    probe = unit or ProbeVessel()
    points = ("held",) if isinstance(probe, ProbeVessel) else ("inlet", "outlet")
    return compile_units(
        [UnitToCompile(probe, replace(binding("V1", s1, s2), mode=mode), wiring(s1, s2))],
        [s1, s2],
        material(),
        {f"V1#{point}": VAPOR for point in points},
        configuration_sha256="c" * 64,
        data_lock_sha256="a" * 64,
    )


def _refused(change: Change, mode: str = "dynamic") -> list[str]:
    with pytest.raises(CompileRefusedError) as raised:
        _compiled(ProbeVessel(change), mode)
    return [f"{c.code}({', '.join(c.params.values())})" for c in raised.value.refusals]


# -- E-F7-3 -----------------------------------------------------------------------------------


def test_the_integral_is_a_state_rate_column_and_the_map_is_in_row_order() -> None:
    compiled = _compiled()
    assert compiled.spec.row_accumulation == {
        "V1.rate": "state_rate",
        "V1.output": "algebraic",
        "V1.n_hold[H2O]": "holdup_balance",
        "V1.contents": "algebraic",
    }
    assert compiled.spec.differential_map == MAP
    assert compile_problem(compiled.spec).metadata.differential_map == MAP


def test_m_is_one_on_the_map_and_zero_elsewhere() -> None:
    spec = _compiled().spec
    entries = mass_entries(MAP, spec.variable_ids, spec.equation_ids)
    m = np.zeros((len(spec.equation_ids), len(spec.variable_ids)))
    for row, column, value in entries:
        m[row, column] += value
    # By hand: S1 and S2 have 3 columns each, then N, h, p, content, integral, out.
    expected = np.zeros((4, 12))
    expected[0, 10] = 1.0  # rate, integral
    expected[2, 6] = 1.0  # n_hold, N
    assert np.array_equal(m, expected)
    assert len(entries) == 2


def test_pseudo_time_stepping_gives_the_integral_no_mass() -> None:
    mass = resolve_mass(None, spec=_compiled().spec, rows=["V1.rate"], residence_time=1.0)
    assert isinstance(mass, RegionMass)
    assert mass.entries == ()


def test_the_rows_evaluate_and_the_contents_are_the_volume_s() -> None:
    """Values by hand; `content` is N M h of the held steam, J and not W."""
    problem = compile_problem(_compiled().spec)
    context = EvaluationContext(problem.metadata.model_version, problem.metadata.constants_sha256)
    held, h, pressure, integral = 250.0, 568081.8, 3.0e6, 8.0e6
    x = np.array([7.0, 6.0e5, 3.0e6, 5.0, 5.6e5, 1.9e6, held, h, pressure, 0.0, integral, 0.0])
    result = problem.residual(x, context)
    assert result.status == "ok", result.message
    rate, output, hold, contents = result.values or ()
    assert rate == SETPOINT - 1.9e6
    assert output == -GAIN * (SETPOINT - 1.9e6 + integral / TAU)
    assert hold == 2.0
    assert contents == pytest.approx(-held * M_H2O * h, rel=1e-9)


# -- Identity -----------------------------------------------------------------------------------


def test_the_map_is_in_the_structure_document_and_moves_the_version() -> None:
    compiled = _compiled()
    assert compiled.structure["differential_map"] == [
        {"row": "V1.rate", "column": INTEGRAL, "kind": "rate_state", "holdup_kind": None},
        {"row": "V1.n_hold[H2O]", "column": AMOUNT, "kind": "holdup", "holdup_kind": "amount"},
    ]
    assert compiled.model_version.endswith("@" + document_sha256(compiled.structure))
    assert spec_model_version(compiled.spec) == compiled.model_version
    swapped = tuple(
        replace(pair, column=other.column) for pair, other in zip(MAP, MAP[::-1], strict=True)
    )
    versions = {
        spec_model_version(replace(compiled.spec, differential_map=pairs))
        for pairs in (MAP, swapped, None)
    }
    assert len(versions) == 3


def test_a_steady_problem_has_no_map() -> None:
    compiled = _compiled(ProbeHeater(), "steady")
    assert compiled.spec.differential_map is None
    assert "differential_map" not in compiled.structure
    assert compile_problem(compiled.spec).metadata.differential_map is None


def test_a_map_needs_a_v2_compiled_spec() -> None:
    spec = replace(_compiled().spec, structure_sources=None)
    with pytest.raises(ValueError, match=re.escape("differential_map_invalid(not_v2_compiled)")):
        spec.validate()


def test_a_spec_refuses_an_invalid_map() -> None:
    spec = replace(_compiled().spec, differential_map=MAP[::-1])
    with pytest.raises(ValueError, match=re.escape("differential_map_invalid(order)")):
        spec.validate()


# -- The metadata document of a v2-compiled problem (FINDING F7-WO1-8) ---------------------------


@pytest.mark.parametrize("mode", ["steady", "dynamic"])
def test_the_metadata_of_a_v2_compiled_problem_passes_its_checks(mode: str) -> None:
    compiled = _compiled(ProbeHeater() if mode == "steady" else None, mode)
    document = metadata_to_document(compile_problem(compiled.spec).metadata)
    assert schema_errors("compiled-problem-metadata.schema.json", document) == []
    check_metadata_document(document)
    decoded = json.loads(json.dumps(document))
    assert metadata_to_document(metadata_from_document(decoded)) == document


def _with_version(version: Callable[[dict[str, Any], str], str]) -> dict[str, Any]:
    document = metadata_to_document(compile_problem(_compiled().spec).metadata)
    v1 = structure_sha256(
        document["variable_ids"],
        document["equation_ids"],
        document["parameter_ids"],
        document["row_accumulation"],
    )
    document["model_version"] = version(document, v1)
    return document


@pytest.mark.parametrize(
    ("version", "message"),
    [
        (lambda d, v1: "FSR2-" + "c" * 12 + "@" + v1, "that of the v1 structure document"),
        (lambda d, v1: "FSR2-xyz@" + "5" * 64, "does not match"),
        (lambda d, v1: "FSR1-abc@" + "5" * 64, "does not match"),
        (lambda d, v1: "FSR1-abc@" + v1, "not that of a v2-compiled problem"),
    ],
    ids=["v1-digest-under-v2-label", "not-a-v2-label", "wrong-v1-digest", "map-on-v1"],
)
def test_a_wrong_version_is_refused(version: Any, message: str) -> None:
    with pytest.raises(DocumentError, match=message):
        check_metadata_document(_with_version(version))


# -- Lower bounds --------------------------------------------------------------------------------


def test_held_amounts_have_bound_zero_and_rate_states_none() -> None:
    topology: Any = SimpleNamespace(layouts={c: connection(c) for c in ("S1", "S2")})
    amounts = {"S1@mixed~n[H2O]": 0.0, "S2@mixed~n[H2O]": 0.0}
    assert _lower_bounds(topology, _compiled()) == amounts | {AMOUNT: 0.0}
    assert _lower_bounds(topology, _compiled(ProbeHeater(), "steady")) == amounts


# -- Refusals ------------------------------------------------------------------------------------


def _pairs(*changes: tuple[int, dict[str, Any]]) -> Change:
    def change(c: ContributionV2) -> ContributionV2:
        pairs = list(c.differential_pairs)
        for index, members in changes:
            pairs[index] = replace(pairs[index], **members)
        return replace(c, differential_pairs=tuple(pairs))

    return change


def _owned_kind(vid: str, kind: str) -> Change:
    return lambda c: replace(
        c,
        owned_variables=tuple(
            replace(v, quantity_kind=kind) if v.vid == vid else v for v in c.owned_variables
        ),
    )


def _rate_state_as_held(c: ContributionV2) -> ContributionV2:
    """The integral declared a held attribute, by its pair and by its role; its row is a rate."""
    found = _pairs((1, {"kind": "holdup", "holdup_kind": "attribute"}))(c)
    owned = (replace(v, role="holdup") if v.vid == INTEGRAL else v for v in found.owned_variables)
    return replace(found, owned_variables=tuple(owned))


@pytest.mark.parametrize(
    ("change", "construct"),
    [
        (
            lambda c: replace(
                c, transfers=(TransferDecl("wall", "n_hold[H2O]", "rate", lambda *_: 0.0),)
            ),
            "transfers:V1",
        ),
        (
            lambda c: replace(c, holdups=(HoldupDecl("cv", "main", "mixed", (AMOUNT,), "empty"),)),
            "zero_holdup_form:V1:cv",
        ),
        (_pairs((0, {"holdup_kind": "wall_energy"})), "holdup_kind:wall_energy"),
        (_pairs((0, {"holdup_kind": "angular_momentum"})), "holdup_kind:angular_momentum"),
    ],
    ids=["transfers", "zero-holdup-form", "wall", "rotor"],
)
def test_what_x26_builds_is_refused(change: Change, construct: str) -> None:
    assert _refused(change) == [f"construct_unavailable({construct}, X26)"]


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        (lambda c: replace(c, differential_pairs=c.differential_pairs[:1]), "unpaired_row"),
        (lambda c: replace(c, differential_pairs=c.differential_pairs[1:]), "unpaired_row"),
        (_pairs((0, {"holdup_kind": "enthalpy"})), "holdup_kind"),
        (_pairs((0, {"holdup_kind": "internal_energy"})), "holdup_kind"),
        (_pairs((1, {"column": "S2~P"})), "unknown_column"),
        (
            lambda c: replace(
                c,
                differential_pairs=(
                    *c.differential_pairs,
                    DifferentialPair("absent", INTEGRAL, "rate_state", None),
                ),
            ),
            "unknown_row",
        ),
        (
            lambda c: replace(
                c, differential_pairs=(*c.differential_pairs, c.differential_pairs[1])
            ),
            "repeated_row",
        ),
        (
            lambda c: replace(
                c,
                differential_pairs=(
                    *c.differential_pairs,
                    DifferentialPair("output", INTEGRAL, "rate_state", None),
                ),
                rows=(
                    c.rows[0],
                    replace(c.rows[1], dimension=c.rows[0].dimension),
                    *c.rows[2:],
                ),
            ),
            "repeated_column",
        ),
        (_pairs((0, {"kind": "rate_state", "holdup_kind": None})), "column_role"),
        (_rate_state_as_held, "accumulation"),
        (_owned_kind(INTEGRAL, "pressure"), "dimension"),
        (_owned_kind(INTEGRAL, "integral(nothing)"), "dimension"),
    ],
)
def test_a_broken_map_is_refused(change: Change, reason: str) -> None:
    assert _refused(change) == [f"differential_map_invalid({reason})"]


def test_a_steady_binding_with_a_differential_row_is_refused() -> None:
    assert _refused(lambda c: c, "steady") == ["differential_map_invalid(steady_unit)"]


def test_a_contents_point_names_its_volume_and_its_inputs() -> None:
    def no_volume(c: ContributionV2) -> ContributionV2:
        return replace(c, holdups=())

    def no_inputs(c: ContributionV2) -> ContributionV2:
        return replace(c, state_points=(replace(c.state_points[0], inputs=None),))

    for change, message in ((no_volume, "no declared control volume"), (no_inputs, "its inputs")):
        with pytest.raises(ValueError, match=message):
            _compiled(ProbeVessel(change))


# -- Kinds ---------------------------------------------------------------------------------------


def test_the_column_kinds_are_the_registered_ones() -> None:
    registry = Registry.build(builtin_tables=discovery.builtin_tables())
    payloads = {entry.id: entry.payload for entry in registry.descriptors(("holdup_kind",))}
    material_kinds = {i: p["quantity_kind"] for i, p in payloads.items() if p["material"]}
    assert dict(HOLDUP_COLUMN_KINDS) == material_kinds
    assert {i for i, p in payloads.items() if not p["material"]} == NON_MATERIAL_KINDS


def test_the_dimension_of_a_rate_state() -> None:
    assert state_dimension("integral(pressure)", KINDS) == (-1, 1, -1, 0, 0, 0, 0)
    assert state_dimension("temperature", KINDS) == (0, 0, 0, 1, 0, 0, 0)
    assert state_dimension("integral(integral(time))", KINDS) is None
