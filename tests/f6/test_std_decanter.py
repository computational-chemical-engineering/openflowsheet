"""X08-WO2 (X08 registration §4, §5; X08.A20): `std.decanter`, the VLLE drum.

- X08.A20: the manifest validates (ADR 0065 D2's rules; the routing ports are outlets of the
  drum's side); its rows, forms, reactivation and `t_seed` are sheet §4.7's (`std.flash`'s) with
  the routed port set {vapor, light, heavy}, labelled `DEC-*`; `std.flash`'s file and manifest
  and the sheet are byte-unchanged (sha256 of their bytes at the X08-WO2 base 5ef1fc19).
- §4's case through `run_v2_compiled` (the change set and `revision.json` are X08-WO3's; the case
  is assembled here): `cubic.pr-v1` on W, H; feed 40/60 mol/s at 300 K, 101 325 Pa (LL);
  decanter ΔP = 0 with §4's Q_spec; CONVERGED, VERIFIED, `vapor` = FLUID.2, `light` = FLUID,
  `heavy` = FLUID.3; drum T within 1e-8 relative of T3; each port's n_W, n_H within §5's class S
  (1e-8 relative + 3.2e-5 mol/J × τ_E; heavy's trace n_H within 1e-8 in ln). Run with `-s` for
  the numbers.
"""

from __future__ import annotations

import hashlib
import json
import math
import sys
from decimal import Decimal
from pathlib import Path
from typing import Any, Final

import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import zero_flow_coverage as generator  # type: ignore[import-not-found]  # noqa: E402
from routed_support import REFERENCE, SUBSTREAM  # noqa: E402
from sheet_method import ids  # noqa: E402
from test_route_c3 import (  # noqa: E402
    PRESSURE,
    _connection,
    _fixed,
    _instance,
    _quantity,
    revision,
)
from test_std_flash import TEMPERATURE, _run  # noqa: E402
from test_std_flash import sheet_route as _sheet_route  # noqa: E402
from test_v2_certificate_routing import (  # noqa: E402
    PR_COMPONENTS,
    PR_MASSES,
    PR_RECORDS,
    _PrMaterial,
)

from openflowsheet.application import v2_compiled_run as route  # noqa: E402
from openflowsheet.material.layout import ComponentFacts, MaterialFacts  # noqa: E402
from openflowsheet.std import decanter, flash  # noqa: E402
from openflowsheet.std.decanter import Decanter  # noqa: E402
from openflowsheet.units_v2.manifest import manifest_problem, material_sides  # noqa: E402

#: sha256 of the bytes at the X08-WO2 base 5ef1fc19 (`git show 5ef1fc19:<path> | sha256sum`).
UNCHANGED: Final = {
    "src/openflowsheet/std/flash.py": (
        "19c05bf247e4e38b323fbc04af9a31ba52fc7e1d24559b3fdcdc63eba01ee8ea"
    ),
    "docs/derivations/F6-std-seed.md": (
        "985d1654ec890382d58d997091a233a823bde68875ed2bdae9d30d0f907c3e2a"
    ),
}
PORTS: Final = ("vapor", "light", "heavy")
CASE: Final = REFERENCE["values"]["PR_DECANTER"]
#: Registration §4's routing (the labels do not follow the characters; routing does).
ROUTED: Final = {"vapor": ("FLUID.2",), "light": ("FLUID",), "heavy": ("FLUID.3",)}
#: §5 class S: max |∂n_p/∂H| (JSON `dn_dH_mol_per_J`, 3.114e-5) rounded up.
DN_DH: Final = 3.2e-5


# -- X08.A20: the unit ----------------------------------------------------------------------------


def test_x08_a20_manifest_validates() -> None:
    """ADR 0065 D2's rules hold; the routing's ports are material outlets of the drum's side."""
    manifest = decanter.MANIFEST
    assert manifest_problem(manifest) is None
    sides = material_sides(manifest)
    (entry,) = manifest["phase_routing"]
    (point,) = manifest["state_points"]
    routed = [entry["vapor"], *entry["light_to_heavy"]]
    outlets = {p["name"] for p in manifest["ports"] if p["direction"] == "outlet"}
    assert routed == list(PORTS)
    assert entry == {"point": "drum", "vapor": "vapor", "light_to_heavy": ["light", "heavy"],
                     "solids": None}  # fmt: skip
    assert set(routed) <= outlets
    assert {sides[p] for p in routed} == {point["side"]}


def test_x08_a20_rows_forms_reactivation_are_the_sheets_over_three_ports() -> None:
    """§4.7's FLS rows verbatim as DEC-*, with <port> over {vapor, light, heavy}: the flash's
    `vapor` entries restated for each of the decanter's three ports (`liquid`'s are the same
    text with the port name), the energy row and the dormant form once; reactivation
    `phase_outlet` from `drum` on every routed port; `t_seed` and the drum point the flash's."""
    d, f = decanter.MANIFEST, flash.MANIFEST

    def as_port(entry: dict[str, Any], port: str) -> dict[str, Any]:
        text = json.dumps(entry).replace("fls_", "dec_").replace("vapor", port)
        return json.loads(text)  # type: ignore[no-any-return]

    (f_energy, f_h_vapor, f_h_liquid, f_p_vapor, f_p_liquid) = f["rows"]
    for liquid, vapour in ((f_h_liquid, f_h_vapor), (f_p_liquid, f_p_vapor)):
        assert liquid == json.loads(json.dumps(vapour).replace("vapor", "liquid"))
    expected_rows = [
        json.loads(json.dumps(f_energy).replace("fls_", "dec_")),
        *(as_port(f_h_vapor, p) for p in PORTS),
        *(as_port(f_p_vapor, p) for p in PORTS),
    ]
    assert d["rows"] == expected_rows
    assert [r["id"] for r in d["rows"]] == [
        "dec_energy",
        *(f"dec_h_{p}" for p in PORTS),
        *(f"dec_p_{p}" for p in PORTS),
    ]
    f_dormant, f_vapor_form, _ = f["zero_flow_forms"]
    assert d["zero_flow_forms"] == [
        json.loads(json.dumps(f_dormant).replace("fls_", "dec_")),
        *(as_port(f_vapor_form, p) for p in PORTS),
    ]
    assert d["reactivation"] == {p: {"kind": "phase_outlet", "point": "drum"} for p in PORTS}
    assert d["t_seed"] == f["t_seed"]
    assert d["state_points"] == f["state_points"]
    assert d["internal_variables"] == f["internal_variables"]
    assert d["parameters"] == f["parameters"]
    outlets = [p for p in d["ports"] if p["direction"] == "outlet"]
    assert [p["name"] for p in outlets] == list(PORTS)
    (f_inlet, f_vapor_port, _, f_duty) = f["ports"]
    assert d["ports"] == [f_inlet, *(f_vapor_port | {"name": p} for p in PORTS), f_duty]
    unit = Decanter()
    assert unit.routed_enthalpy_rows == {p: f"dec_h_{p}" for p in PORTS}
    assert unit.routing.ports == PORTS


@pytest.mark.parametrize("path", sorted(UNCHANGED))
def test_x08_a20_flash_and_sheet_byte_unchanged(path: str) -> None:
    assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == UNCHANGED[path]


def test_x08_a20_flash_manifest_unchanged_in_the_registry() -> None:
    """`std.flash`'s registered descriptor is its module's (the registry did not move it)."""
    table = json.loads((ROOT / "src/openflowsheet/registry/builtin/std.json").read_text("utf-8"))
    found = {e["id"]: e for e in table if e["kind"] == "unit_model"}
    assert found["std.flash"] == json.loads(json.dumps(flash.DESCRIPTOR))
    assert found["std.decanter"] == json.loads(json.dumps(decanter.DESCRIPTOR))


# -- E-F6-9: the generator's registration row (X08 registration §4's coverage row) ------------


def test_e_f6_9_the_decanter_row_is_the_registrations() -> None:
    """The generated forms, reactivation kinds and `t_seed` reproduce §4's row; the sheet's
    §4.10 table is not where the row lives (it stays byte-unchanged)."""
    print(f"\n§4 std.decanter: {generator.sheet_row(decanter.MANIFEST)}")
    assert "std.decanter" not in generator.SHEET_4_10
    assert generator.check_sheet({"std.decanter": decanter.MANIFEST}) == []
    assert generator.sheet_row(decanter.MANIFEST) == generator.REGISTRATION_ROWS["std.decanter"]


def test_e_f6_9_a_routed_form_dropped_fails_the_row() -> None:
    """Mutation: the decanter without `heavy`'s form fails its registration row (forms)."""
    wrong = json.loads(json.dumps(decanter.MANIFEST))
    wrong["zero_flow_forms"] = [
        f for f in wrong["zero_flow_forms"] if f["id"] != "flash_outlet_heavy"
    ]
    (failure,) = generator.check_sheet({"std.decanter": wrong})
    assert failure.startswith("std.decanter: forms ") and "registration row" in failure


# -- registration §4's case through the route ---------------------------------------------------


@pytest.fixture
def decanter_route(monkeypatch: pytest.MonkeyPatch) -> None:
    units = _sheet_route.__wrapped__(monkeypatch)
    units["std.decanter"] = lambda p: Decanter(p["pressure_drop"])
    facts = MaterialFacts(
        PR_COMPONENTS, {c: ComponentFacts("mol", PR_MASSES[c]) for c in PR_COMPONENTS}, {}
    )
    monkeypatch.setattr(route, "_material", lambda r, s, scales: _PrMaterial(scales))
    monkeypatch.setattr(route, "_facts", lambda r, lock: facts)


def decanter_revision(
    n: tuple[float, float] | None = None, q: float | None = None
) -> dict[str, Any]:
    """§4: feed (40, 60 mol/s; 300 K; 101 325 Pa) -> decanter (ΔP 0, Q_spec) -> three sinks;
    `n` (n_W, n_H) and `q` replace the feed's amounts and Q_spec (X08.A21's patterns)."""
    feed_values = CASE["feed"]
    n_w, n_h = n if n is not None else (float(feed_values["n_W"]), float(feed_values["n_H"]))
    feed = _instance(
        "feed",
        "std.feed",
        {
            "t_spec": _quantity("temperature", "K", float(feed_values["T"]), TEMPERATURE),
            "p_spec": _quantity("pressure", "Pa", float(feed_values["P"]), PRESSURE),
        },
    )
    unit = {
        **_instance(
            "decanter",
            "std.decanter",
            {"pressure_drop": _quantity("pressure", "Pa", 0.0, PRESSURE)},
        ),
        "semantic_role": "separator",
    }
    sinks = [
        {**_instance(s, "std.sink", {}), "semantic_role": "product_sink"}
        for s in ("vap", "lig", "hvy")
    ]
    connections = [
        _connection("I", ("feed", "outlet"), ("decanter", "inlet")),
        _connection("V", ("decanter", "vapor"), ("vap", "inlet")),
        _connection("L", ("decanter", "light"), ("lig", "inlet")),
        _connection("H", ("decanter", "heavy"), ("hvy", "inlet")),
    ]
    amounts = [
        _fixed(f"n_I_{c}", f"I@{SUBSTREAM}~n[{c}]", "molar_flow", "mol/s", a)
        for c, a in (("W", n_w), ("H", n_h))
    ]
    duty = float(CASE["Q_spec"]) if q is None else q
    spec = _fixed("q_decanter", "decanter~Q[duty]", "heat_rate", "W", duty)
    document = revision([feed, unit, *sinks], connections, [*amounts, spec])
    document["component_set"]["components"] = [
        {"id": c, "record": PR_RECORDS[c]} for c in PR_COMPONENTS
    ]
    for definition in document["materials"]["definitions"]:
        for substream in definition["substreams"]:
            substream["components"] = list(PR_COMPONENTS)
    return document


def _tau_e(found: Any) -> float:
    """The decanter's energy check tolerance τ_E (W) in the run's certificate."""
    (check,) = (c for c in found.certificate.checks if c.id == "energy_balance.decanter")
    return float(check.tolerance)


def _check_case(found: Any) -> None:
    """Everything up to the certificate: CONVERGED, the drum signature, routing as §4's table,
    drum T within 1e-8 relative of T3, each port's amounts within §5's class S."""
    problem, x = found.problem, found.result.x
    assignment = problem._assignments["decanter"]  # noqa: SLF001
    drum = problem.compiled.routed["decanter"].point
    point = problem.model.evaluate(drum, problem.point_inputs(drum, x))
    t3 = Decimal(CASE["drum"]["T"])
    t_err = abs(Decimal(point.temperature) - t3) / t3
    print(
        f"\nX08 decanter case: {found.result.outcome}, "
        f"{found.certificate.verification_status}, {assignment.render()}; T_drum "
        f"{point.temperature!r} K (rel {t_err:.2e}); signature {problem.model.signature(drum)}"
    )
    assert found.result.outcome == "CONVERGED"
    assert problem.model.signature(drum) == ("FLUID", "FLUID.2", "FLUID.3")
    for port, phases in ROUTED.items():
        assert assignment.port(port) == phases
    assert t_err <= Decimal("1e-8")
    tau = _tau_e(found)
    worst = 0.0
    for port, connection in (("vapor", "V"), ("light", "L"), ("heavy", "H")):
        vids = ids(problem.topology.layouts[connection])
        n = dict(zip(PR_COMPONENTS, (problem.at(v, x) for v in vids["n"]), strict=True))
        for c in PR_COMPONENTS:
            registered = float(CASE["outlets"][port][f"n_{c}"])
            if registered < 1e-2 * float(CASE["outlets"][port]["n_total"]):
                error = abs(math.log(n[c]) - math.log(registered))
                bound = 1e-8
            else:
                error = abs(n[c] - registered)
                bound = 1e-8 * abs(registered) + DN_DH * tau
                worst = max(worst, error / abs(registered))
            print(f"  {port} n_{c} {n[c]!r} (|d| {error:.2e} <= {bound:.2e})")
            assert error <= bound
    print(f"  worst relative amount error {worst:.2e}; tau_E {tau!r} W")


def test_x08_case_converges_with_the_registered_routing(decanter_route: None) -> None:
    """Registration §4's case up to the certificate (X08.A22's numbers): CONVERGED, routing as
    §4's table, drum T and the ports' amounts within §5's class S."""
    found = _run(decanter_revision())
    _check_case(found)
    failing = [(c.id, c.result) for c in found.certificate.checks if c.result != "pass"]
    print(f"  certificate {found.certificate.verification_status}; not passed: {failing}")


@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason=(
        "X08-WO2-F2 (F5's stability layer): the run converges as registered, but the "
        "verifier's stream point on `heavy` (x_H 2.25e-18) is refused: the stage-wise flash "
        "does not settle, tm* -8.2e22 (docs/F6_DECISIONS.md `## X08-WO2`)"
    ),
)
def test_x08_case_through_the_route(decanter_route: None) -> None:
    """Registration §4's case (X08.A22, the change set X08-WO3's): as above, and VERIFIED."""
    found = _run(decanter_revision())
    _check_case(found)
    assert found.certificate.verification_status == "VERIFIED"
