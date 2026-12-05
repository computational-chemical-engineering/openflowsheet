"""E-F6-10 (b), (c), (d), (f) through test-only routed drums (`probe_routing.RoutedDrum`; F6-W4b2
task 4): X08.A16 (PR-INV, the density inversion between two T specifications), X08.A18 (MG-LL in
a two-port liquid-liquid decanter), a lone FLUID phase (Q4.R9), and that the assignment moves
no declaration (C5). Registration `docs/derivations/X08-decanter-registration.md` (PR-INV 113-116,
MG-LL 79, A16 223-227, A18 230-231); values `benchmarks/x08/reference.json`.
"""

from __future__ import annotations

import dataclasses
import json
import sys
from pathlib import Path
from typing import Final

import pytest
from probe_routing import UNIT, RoutedDrum, face_phases, solve_drum

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "f5"))

import x08_methods as xm  # noqa: E402
from test_stability_cgt1 import _pr  # noqa: E402

from openflowsheet.phase.multiphase import flash_face  # noqa: E402
from openflowsheet.phase.order import key_components  # noqa: E402
from openflowsheet.units_v2 import routing  # noqa: E402
from openflowsheet.units_v2.routing import Routing, route  # noqa: E402

ROOT: Final = Path(__file__).resolve().parents[2]
VALUES: Final = json.loads((ROOT / "benchmarks" / "x08" / "reference.json").read_text("utf-8"))[
    "values"
]
INV: Final = VALUES["PR_INVERSION"]
T3: Final = Routing("drum", "vapor", ("light", "heavy"))
D: Final = Routing("drum", None, ("light", "heavy"))
F: Final = Routing("drum", "vapor", ("liquid",))

PR_W_HO: Final = ("W", "HO")
PR: Final = _pr(PR_W_HO)
KEYS: Final = key_components(PR_W_HO, water="W")


def _pr_inv(t: float):  # type: ignore[no-untyped-def]
    return flash_face(PR, (0.5, 0.5), "TP", 5e5, t, PR.molar_masses, keys=KEYS)


def _mg_ll(t: float):  # type: ignore[no-untyped-def]
    assert t == 300.0
    return flash_face(xm.mg(), (0.4, 0.6), "TP", 1e5, 300.0, xm.MG_M)


def _ports(drum: RoutedDrum) -> dict[str, tuple[str, ...]]:
    assert drum.assignment is not None
    return dict(drum.assignment.ports)


def _rel(found: float, ref: str) -> float:
    return abs(found / float(ref) - 1.0)


# -- X08.A16 (E-F6-10 (b), (d)) --


def test_x08_a16_b_pr_inv_densities_within_1e_8_of_the_registration() -> None:
    for at, t in (("T_a", 300.0), ("T_b", 360.0)):
        rho = {p.id: p.rho for p in face_phases(_pr_inv(t), PR.molar_masses)}
        assert _rel(rho["FLUID"], INV[at]["rho_oil"]) <= 1e-8  # FLUID = oil-rich
        assert _rel(rho["FLUID.2"], INV[at]["rho_aq"]) <= 1e-8  # FLUID.2 = aqueous


def test_x08_a16_b_at_300_k_oil_light_water_heavy_no_flag() -> None:
    drum = RoutedDrum(T3, _pr_inv, PR.molar_masses, 300.0)
    result = solve_drum(drum, 300.0)
    assert result.outcome == "CONVERGED", result.render()
    assert len(result.attempts) == 1
    assert _ports(drum) == {"vapor": (), "light": ("FLUID",), "heavy": ("FLUID.2",)}
    assert result.near_threshold == {UNIT: ()}


def test_x08_a16_b_at_360_k_warm_started_the_inversion_restarts_by_adjacency() -> None:
    drum = RoutedDrum(T3, _pr_inv, PR.molar_masses, 360.0)
    result = solve_drum(drum, 300.0)  # the 300 K solution as the start
    print(result.render())  # the attempt count (pytest -s)
    assert result.outcome == "CONVERGED", result.render()
    assert result.attempts[0].cause == "routing_order_changed(DR)"
    assert result.attempts[0].decision == "restart"
    assert result.attempts[1].opening_source == "closure_projection"
    assert len(result.attempts) == 2
    assert drum.opened == [
        "vapor=-;light=FLUID;heavy=FLUID.2",
        "vapor=-;light=FLUID.2;heavy=FLUID",
    ]
    assert _ports(drum) == {"vapor": (), "light": ("FLUID.2",), "heavy": ("FLUID",)}
    assert result.near_threshold == {UNIT: ()}
    assert float(result.x[0]) == 360.0


def test_x08_a16_d_at_t_x_the_pair_is_flagged() -> None:
    found = route(T3, face_phases(_pr_inv(float(INV["T_x_double"])), PR.molar_masses))
    assert len(found.near_threshold) == 1
    assert found.near_threshold[0].startswith("rho(")
    assert not any(flag.startswith("q(") for flag in found.near_threshold)  # Pi > 12


# -- X08.A18 (E-F6-10 (f)) --


def test_x08_a18_f_mg_ll_lighter_liquid_to_light() -> None:
    rho = {p.id: p.rho for p in face_phases(_mg_ll(300.0), xm.MG_M)}
    assert round(rho["LIQUID.2"], 2) == 744.76
    assert round(rho["LIQUID"], 2) == 1094.35
    drum = RoutedDrum(D, _mg_ll, xm.MG_M, 300.0)
    result = solve_drum(drum, 300.0)
    assert result.outcome == "CONVERGED", result.render()
    assert _ports(drum) == {"light": ("LIQUID.2",), "heavy": ("LIQUID",)}


def test_x08_a18_mutation_routing_by_slot_ordinal_sends_liquid_to_light(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def by_ordinal(phases):  # type: ignore[no-untyped-def]
        vapour = tuple(p.id for p in phases if p.family == "VAPOR")
        return vapour, tuple(p.id for p in phases if p.id not in vapour), ()

    monkeypatch.setattr(routing, "_groups", by_ordinal)
    drum = RoutedDrum(D, _mg_ll, xm.MG_M, 300.0)
    solve_drum(drum, 300.0)
    assert _ports(drum)["light"] == ("LIQUID",)
    assert _ports(drum) != {"light": ("LIQUID.2",), "heavy": ("LIQUID",)}


# -- E-F6-10 (c): a lone FLUID phase (Q4.R9) --

W: Final = _pr(("W",))
T_SAT: Final = float(VALUES["PR_WATER_SAT"]["T_sat"])


def _water(t: float):  # type: ignore[no-untyped-def]
    return flash_face(W, (1.0,), "TP", 101325.0, t, W.molar_masses)


@pytest.mark.parametrize(
    ("t", "port", "dormant"), [(-5.0, "liquid", "vapor"), (5.0, "vapor", "liquid")]
)
def test_c_a_lone_fluid_phase_routes_as_its_character(t: float, port: str, dormant: str) -> None:
    drum = RoutedDrum(F, _water, W.molar_masses, T_SAT + t)
    result = solve_drum(drum, T_SAT + t)
    assert result.outcome == "CONVERGED", result.render()
    assert _ports(drum) == {port: ("FLUID",), dormant: ()}
    at = dict(zip(drum.variable_ids, result.x, strict=True))
    assert at[f"{dormant}.n0"] == 0.0  # dormant: its form and label are W4b1's


# -- C5: the assignment is not part of the declaration --


def test_c5_two_assignments_move_neither_digest_nor_model_version() -> None:
    from probe_forms import compiled_of, mixer_flowsheet

    units, connections, specs = mixer_flowsheet(1.0, 0.0)
    compiled = compiled_of(units, connections, specs)
    before = [d.declaration_sha256 for d in compiled.declarations], compiled.model_version
    for t in (300.0, 360.0):  # the two PR-INV assignments, opened in turn
        drum = RoutedDrum(T3, _pr_inv, PR.molar_masses, t)
        solve_drum(drum, t)
        assert [d.declaration_sha256 for d in compiled.declarations] == before[0]
        assert compiled.model_version == before[1]


def test_c5_v2_problem_refuses_a_routing_declaration(monkeypatch: pytest.MonkeyPatch) -> None:
    import probe_forms

    from openflowsheet.application.v2_compiled_run import V2RunRefusedError

    units, connections, specs = probe_forms.mixer_flowsheet(1.0, 0.0)
    compiled = probe_forms.compiled_of(units, connections, specs)
    first = dataclasses.replace(compiled.declarations[0], routing=(("p", ("outlet",)),))
    assert first.declaration_sha256 != compiled.declarations[0].declaration_sha256
    routed = dataclasses.replace(compiled, declarations=(first, *compiled.declarations[1:]))
    monkeypatch.setattr(probe_forms, "compiled_of", lambda *_, **__: routed)
    with pytest.raises(V2RunRefusedError, match="phase_routing"):
        probe_forms.problem_of(units, connections, specs)
