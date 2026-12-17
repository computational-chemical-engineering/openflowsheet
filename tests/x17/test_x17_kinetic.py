"""X17-WO2: S-KG, `transport.kinetic-gas-v1` (registration `docs/derivations/X17-registration.md`
§4 forms, §6 tolerances (a) and (b), §7 refusals, §8 assertions A1-A5, R1-R3, E4, B1).

Expectations are the 50-digit values of `benchmarks/x17/reference.json` (`x17_reference.py
--check`); the inputs are the l01 and m01 component records as the legacy importer makes them and
the shipped `x17-transport-v1` parameter set."""

from __future__ import annotations

import copy
import json
from collections.abc import Callable, Mapping
from typing import Any

import numpy as np
import pytest
from conftest import REPO_ROOT

from openflowsheet.methods.transport import kinetic_gas
from openflowsheet.methods.transport.kinetic_gas import SOURCE_ID, KineticGas, Served
from openflowsheet.records.importers import legacy

#: §6 (a): S-KG against the JSON; identities.
TOL_A = 1e-10
TOL_IDENTITY = 1e-15
#: §8 A5.
TOL_A5 = 1e-6
#: §6 (b), reported, not gated.
BANDS = {"mu": 0.08, "lambda_nonpolar": 0.10, "lambda_polar": 0.35}
POLAR = {"H2O", "NH3"}
R = 8.31446261815324
#: §2 group M in the registration's component order (the order of the JSON's `D` keys).
MIXTURES = {
    "MX1": ("N2", "O2", "Ar", "CO2"),
    "MX2": ("CH4", "C2H6", "C3H8", "N2"),
    "MX3": ("N2", "CO2", "H2O", "O2"),
    "MX4": ("H2", "N2", "NH3", "Ar", "CH4"),
}

Record = dict[str, Any]


@pytest.fixture(scope="module")
def records() -> dict[str, Record]:
    """The v2 component records of l01 (nine) and m01 (NH3), as `x17_reference.py` reads them."""
    found: dict[str, Record] = {}
    for profile in ("l01", "m01"):
        chosen = legacy.profile_named(profile)
        imported = legacy.import_file(chosen, (REPO_ROOT / chosen.file).read_bytes())
        for outcome in imported.records:
            if outcome.record["record_type"] == "component":
                found.setdefault(outcome.record["id"], dict(outcome.record))
    return found


@pytest.fixture(scope="module")
def build(
    records: dict[str, Record], x17_parameter_set: dict[str, Any]
) -> Callable[..., KineticGas]:
    def make(names: tuple[str, ...], parameter_set: Mapping[str, Any] | None = None) -> KineticGas:
        chosen: Mapping[str, Any] = x17_parameter_set if parameter_set is None else parameter_set
        components = [(name, records[name]) for name in names]
        return KineticGas(kinetic_gas.parameters_from_records(components, [chosen]))

    return make


def _one(source: KineticGas, phase: str, t: float, p: float, y: list[float]) -> dict[str, Served]:
    return source.evaluate(phase, np.array([t]), np.array([p]), np.array([y]))


def _y(mixture: Mapping[str, Any], names: tuple[str, ...]) -> list[float]:
    return [float(mixture["y"][name]) for name in names]


def _rel(value: float, expected: float) -> float:
    return abs(value / expected - 1.0)


def _grade(found: Mapping[str, float], expected: Mapping[str, float], tolerance: float) -> str:
    """§9's outcome of one value assertion: `verified` when every value is within `tolerance`
    relative of its expectation, else `failure`."""
    worst = max(_rel(found[key], expected[key]) for key in expected)
    return "verified" if worst <= tolerance else "failure"


def _pair(mixture: Mapping[str, Any], a: str, b: str) -> Mapping[str, str]:
    found: Mapping[str, str] = mixture["D"].get(f"{a}|{b}") or mixture["D"][f"{b}|{a}"]
    return found


# -- A1: group G ----------------------------------------------------------------------------------


def _pure_keys() -> list[str]:
    path = REPO_ROOT / "benchmarks" / "x17" / "reference.json"
    document = json.loads(path.read_text(encoding="utf-8"))
    return sorted(document["pure"])


@pytest.mark.parametrize("key", _pure_keys())
def test_a1_pure_vapour_mu_and_lambda(
    key: str, build: Callable[..., KineticGas], x17_reference: dict[str, Any]
) -> None:
    row = x17_reference["pure"][key]
    served = _one(build((row["component"],)), "VAPOR", float(row["T_K"]), 1e3, [1.0])
    found = {"mu": served["mu"].values[0], "lambda": served["lambda"].values[0]}
    expected = {"mu": float(row["mu_Pa_s"]), "lambda": float(row["lambda_W_mK"])}
    assert _grade(found, expected, TOL_A) == "verified", (found, expected)
    assert served["mu"].refusals == served["lambda"].refusals == (None,)
    assert served["D_ms"].values.shape == (1, 0)


def test_a1_covers_the_twenty_states(x17_reference: dict[str, Any]) -> None:
    assert len(_pure_keys()) == len(x17_reference["pure"]) == 20


# -- A2, A3: groups M and D -----------------------------------------------------------------------


def _mixture_values(
    source: KineticGas, mixture: Mapping[str, Any], names: tuple[str, ...]
) -> dict[str, float]:
    t, p = float(mixture["T_K"]), float(mixture["P_Pa"])
    served = _one(source, "VAPOR", t, p, _y(mixture, names))
    mu_i, lambda_i = source.pure(np.array([t]))
    found = {"mu": float(served["mu"].values[0]), "lambda": float(served["lambda"].values[0])}
    for index, name in enumerate(names):
        found[f"mu_i:{name}"] = float(mu_i[0, index])
        found[f"lambda_i:{name}"] = float(lambda_i[0, index])
    return found


def _mixture_expected(mixture: Mapping[str, Any], names: tuple[str, ...]) -> dict[str, float]:
    expected = {"mu": float(mixture["mu_Pa_s"]), "lambda": float(mixture["lambda_W_mK"])}
    for name in names:
        expected[f"mu_i:{name}"] = float(mixture["mu_i_Pa_s"][name])
        expected[f"lambda_i:{name}"] = float(mixture["lambda_i_W_mK"][name])
    return expected


@pytest.mark.parametrize("key", sorted(MIXTURES))
def test_a2_mixture_mu_lambda_and_their_pure_values(
    key: str, build: Callable[..., KineticGas], x17_reference: dict[str, Any]
) -> None:
    names = MIXTURES[key]
    mixture = x17_reference["mixtures"][key]
    found = _mixture_values(build(names), mixture, names)
    expected = _mixture_expected(mixture, names)
    assert _grade(found, expected, TOL_A) == "verified", (found, expected)


@pytest.mark.parametrize("key", sorted(MIXTURES))
def test_a3_every_pair_symmetric_and_inverse_in_pressure(
    key: str, build: Callable[..., KineticGas], x17_reference: dict[str, Any]
) -> None:
    names = MIXTURES[key]
    mixture = x17_reference["mixtures"][key]
    t, p = float(mixture["T_K"]), float(mixture["P_Pa"])
    source = build(names)
    d = _one(source, "VAPOR", t, p, _y(mixture, names))["D_ms"]
    assert d.refusals == (None,)
    found = {
        f"{names[i]}|{names[j]}": float(d.values[0, k]) for k, (i, j) in enumerate(source.pairs)
    }
    expected = {
        f"{names[i]}|{names[j]}": float(_pair(mixture, names[i], names[j])["D_m2_s"])
        for i, j in source.pairs
    }
    assert len(found) == len(mixture["D"]) == len(names) * (len(names) - 1) // 2
    assert _grade(found, expected, TOL_A) == "verified", (found, expected)
    reverse = names[::-1]
    swapped = build(reverse)
    d_swapped = _one(swapped, "VAPOR", t, p, _y(mixture, reverse))["D_ms"]
    for k, (i, j) in enumerate(swapped.pairs):
        assert d_swapped.values[0, k] == found[f"{reverse[j]}|{reverse[i]}"]  # bitwise
    doubled = _one(source, "VAPOR", t, 2.0 * p, _y(mixture, names))["D_ms"]
    assert np.all(np.abs(doubled.values[0] / (d.values[0] / 2.0) - 1.0) <= TOL_IDENTITY)


def test_the_batch_equals_the_states_one_by_one(
    build: Callable[..., KineticGas], x17_reference: dict[str, Any]
) -> None:
    """Batched over states: no value depends on N or on a state's neighbours (bitwise)."""
    names = MIXTURES["MX4"]
    mixture = x17_reference["mixtures"]["MX4"]
    source = build(names)
    t = np.array([300.0, 500.0, 700.0, 900.0, 300.0])
    p = np.array([1e5, 1e6, 3e5, 2e6, 2e7])
    y = np.array(
        [
            _y(mixture, names),
            [0.2, 0.2, 0.2, 0.2, 0.2],
            [1.0, 0, 0, 0, 0],
            [0.1, 0.6, 0.1, 0.1, 0.1],
            [0.2, 0.2, 0.2, 0.2, 0.2],
        ]
    )
    batch = source.evaluate("FLUID", t, p, y)
    assert [code is None for code in batch["mu"].refusals] == [True] * 4 + [False]
    for n in range(5):
        single = _one(source, "FLUID", float(t[n]), float(p[n]), list(y[n]))
        for item in kinetic_gas.ITEMS:
            assert np.array_equal(batch[item].values[n], single[item].values[0], equal_nan=True)
            assert batch[item].refusals[n] == single[item].refusals[0]


# -- A4: identities -------------------------------------------------------------------------------


@pytest.mark.parametrize("key", sorted(MIXTURES))
def test_a4_a_pure_composition_returns_the_pure_values_bitwise(
    key: str, build: Callable[..., KineticGas], x17_reference: dict[str, Any]
) -> None:
    names = MIXTURES[key]
    mixture = x17_reference["mixtures"][key]
    t, p = float(mixture["T_K"]), float(mixture["P_Pa"])
    source = build(names)
    served = _one(source, "VAPOR", t, p, [1.0] + [0.0] * (len(names) - 1))
    mu_i, lambda_i = source.pure(np.array([t]))
    assert served["mu"].values[0] == mu_i[0, 0]
    assert served["lambda"].values[0] == lambda_i[0, 0]


@pytest.mark.parametrize("key", sorted(MIXTURES))
def test_a4_a_zero_fraction_component_changes_nothing_bitwise(
    key: str, build: Callable[..., KineticGas], x17_reference: dict[str, Any]
) -> None:
    names = MIXTURES[key]
    extra = next(name for name in ("C2H6", "O2", "H2O") if name not in names)
    mixture = x17_reference["mixtures"][key]
    t, p = float(mixture["T_K"]), float(mixture["P_Pa"])
    source, wider = build(names), build((*names, extra))
    base = _one(source, "VAPOR", t, p, _y(mixture, names))
    served = _one(wider, "VAPOR", t, p, [*_y(mixture, names), 0.0])
    assert served["mu"].values[0] == base["mu"].values[0]
    assert served["lambda"].values[0] == base["lambda"].values[0]
    wide_pairs = {pair: k for k, pair in enumerate(wider.pairs)}
    for k, pair in enumerate(source.pairs):
        assert served["D_ms"].values[0, wide_pairs[pair]] == base["D_ms"].values[0, k]


def test_a4_nitrogen_split_into_two_identical_components_is_pure_nitrogen(
    build: Callable[..., KineticGas], x17_parameter_set: dict[str, Any], records: dict[str, Record]
) -> None:
    twin = copy.deepcopy(records["N2"])
    twin["id"] = "N2b"
    components = [("N2", records["N2"]), ("N2b", twin)]
    split = KineticGas(kinetic_gas.parameters_from_records(components, [x17_parameter_set]))
    assert split.parameters.missing == (frozenset(), frozenset())
    pure = _one(build(("N2",)), "VAPOR", 300.0, 1e5, [1.0])
    served = _one(split, "VAPOR", 300.0, 1e5, [0.3, 0.7])
    for item in ("mu", "lambda"):
        assert _rel(served[item].values[0], pure[item].values[0]) <= TOL_IDENTITY


# -- A5: the monatomic limit ----------------------------------------------------------------------


@pytest.mark.parametrize("t", [300.0, 600.0])
def test_a5_argon_lambda_is_the_eucken_limit(t: float, build: Callable[..., KineticGas]) -> None:
    source = build(("Ar",))
    served = _one(source, "VAPOR", t, 1e3, [1.0])
    mu, lam = served["mu"].values[0], served["lambda"].values[0]
    mass = source.parameters.columns["molar_mass"][0]
    assert _rel(lam, 3.75 * R * mu / mass) <= TOL_A5


# -- R1-R3: refusals ------------------------------------------------------------------------------


def _assert_refused(served: Served, code: str, params: Mapping[str, str]) -> None:
    (refusal,) = served.refusals
    assert refusal is not None
    assert (refusal.code, dict(refusal.params)) == (code, dict(params))
    assert np.all(np.isnan(served.values))


def test_r1_the_loop_pressure_is_out_of_domain(
    build: Callable[..., KineticGas], x17_reference: dict[str, Any]
) -> None:
    dense = x17_reference["refused_dense"]
    names = MIXTURES[dense["mix"]]
    y = _y(x17_reference["mixtures"][dense["mix"]], names)
    served = _one(build(names), "VAPOR", float(dense["T"]), float(dense["P"]), y)
    expected = float(dense["rho_r"])
    for item in kinetic_gas.ITEMS:
        (refusal,) = served[item].refusals
        assert refusal is not None
        assert refusal.code == "transport_out_of_domain"
        params = dict(refusal.params)
        assert _rel(float(params.pop("value")), expected) <= TOL_A
        assert params == {"source": SOURCE_ID, "variable": "reduced_density", "bound": "0.05"}
        assert np.all(np.isnan(served[item].values))


def test_r1_the_registered_mixtures_lie_inside_the_domain(
    build: Callable[..., KineticGas], x17_reference: dict[str, Any]
) -> None:
    for key, names in MIXTURES.items():
        mixture = x17_reference["mixtures"][key]
        t, p = float(mixture["T_K"]), float(mixture["P_Pa"])
        y = np.array([_y(mixture, names)])
        rho_r = build(names).reduced_density(np.array([t]), np.array([p]), y)[0]
        assert _rel(rho_r, float(mixture["rho_r"])) <= TOL_A


def test_r1_a_pair_outside_neufelds_range_refuses_only_d(build: Callable[..., KineticGas]) -> None:
    """T* below 0.3 (CO2-propane at 60 K, a state no registered group has) refuses `D_ms` only."""
    source = build(("CO2", "C3H8"))
    served = _one(source, "VAPOR", 60.0, 10.0, [0.5, 0.5])
    (refusal,) = served["D_ms"].refusals
    assert refusal is not None and refusal.code == "transport_out_of_domain"
    assert (refusal.params["variable"], refusal.params["bound"]) == ("Tstar", "0.3")
    assert float(refusal.params["value"]) < 0.3
    assert served["mu"].refusals == served["lambda"].refusals == (None,)


@pytest.mark.parametrize("family", ["LIQUID", "SOLID"])
def test_r2_a_condensed_phase_is_refused(
    family: str, build: Callable[..., KineticGas], x17_reference: dict[str, Any]
) -> None:
    mixture = x17_reference["mixtures"]["MX1"]
    names = MIXTURES["MX1"]
    served = _one(build(names), family, 300.0, 101325.0, _y(mixture, names))
    for item in kinetic_gas.ITEMS:
        _assert_refused(
            served[item], "transport_phase_unsupported", {"source": SOURCE_ID, "family": family}
        )


def _without(parameter_set: Mapping[str, Any], prop: str, component: str) -> dict[str, Any]:
    stripped = copy.deepcopy(dict(parameter_set))
    stripped["entries"] = [
        e for e in stripped["entries"] if (e["property"], e["indices"]) != (prop, [component])
    ]
    assert len(stripped["entries"]) == len(parameter_set["entries"]) - 1
    return stripped


@pytest.mark.parametrize(
    ("component", "prop"),
    [("NH3", "x17.dipole_moment"), ("H2", "x17.lucas_quantum_parameter")],
)
def test_r3_a_missing_set_parameter_refuses_mu_and_lambda(
    component: str,
    prop: str,
    build: Callable[..., KineticGas],
    x17_parameter_set: dict[str, Any],
    x17_reference: dict[str, Any],
) -> None:
    names = MIXTURES["MX4"]
    mixture = x17_reference["mixtures"]["MX4"]
    t, p, y = float(mixture["T_K"]), float(mixture["P_Pa"]), _y(mixture, names)
    full = _one(build(names), "VAPOR", t, p, y)
    served = _one(build(names, _without(x17_parameter_set, prop, component)), "VAPOR", t, p, y)
    params = {"source": SOURCE_ID, "component": component, "id": prop}
    for item in ("mu", "lambda"):
        _assert_refused(served[item], "record_parameter_missing", params)
    assert served["D_ms"].refusals == (None,)
    assert np.array_equal(served["D_ms"].values, full["D_ms"].values)


def test_r3_lucas_fp_at_a_critical_compressibility_above_0_292_refuses_mu_and_lambda(
    build: Callable[..., KineticGas], x17_parameter_set: dict[str, Any]
) -> None:
    """Review S1, ruling 1: NH3 (polar) with V_c scaled to Z_c = 0.30, at zero mole fraction in an
    H2/N2 vapour (the reviewer measured μ = NaN, served): μ and λ are
    `transport_out_of_domain(…, critical_compressibility, repr(Z_c), "0.292")`, Đ unchanged."""
    names = ("H2", "N2", "NH3")
    source = build(names)
    k = names.index("NH3")
    t_c = source.parameters.columns["critical_temperature"][k]
    p_c = source.parameters.columns["critical_pressure"][k]
    scaled = copy.deepcopy(x17_parameter_set)
    (entry,) = (
        e
        for e in scaled["entries"]
        if (e["property"], e["indices"]) == ("x17.critical_volume", ["NH3"])
    )
    entry["value"] = 0.30 * kinetic_gas.R * t_c / p_c
    z_c = p_c * entry["value"] / (kinetic_gas.R * t_c)
    assert z_c > 0.292
    state = (300.0, 101325.0, [0.75, 0.25, 0.0])
    served = _one(build(names, scaled), "VAPOR", *state)
    params = {
        "source": SOURCE_ID,
        "variable": "critical_compressibility",
        "value": repr(float(z_c)),
        "bound": "0.292",
    }
    for item in ("mu", "lambda"):
        _assert_refused(served[item], "transport_out_of_domain", params)
    assert served["D_ms"].refusals == (None,)
    assert np.all(np.isfinite(served["D_ms"].values))
    assert served["D_ms"].values.tobytes() == _one(source, "VAPOR", *state)["D_ms"].values.tobytes()
    unscaled = _one(source, "VAPOR", *state)
    assert unscaled["mu"].refusals == unscaled["lambda"].refusals == (None,)


def test_r3_a_missing_cp_refuses_lambda_only(
    build: Callable[..., KineticGas],
    records: dict[str, Record],
    x17_parameter_set: dict[str, Any],
    x17_reference: dict[str, Any],
) -> None:
    names = MIXTURES["MX2"]
    mixture = x17_reference["mixtures"]["MX2"]
    t, p, y = float(mixture["T_K"]), float(mixture["P_Pa"]), _y(mixture, names)
    stripped = copy.deepcopy(records["CH4"])
    stripped["entries"] = [e for e in stripped["entries"] if e["property"] != "ideal_gas_cp"]
    components = [(name, stripped if name == "CH4" else records[name]) for name in names]
    source = KineticGas(kinetic_gas.parameters_from_records(components, [x17_parameter_set]))
    served = _one(source, "VAPOR", t, p, y)
    full = _one(build(names), "VAPOR", t, p, y)
    _assert_refused(
        served["lambda"],
        "record_parameter_missing",
        {"source": SOURCE_ID, "component": "CH4", "id": "ideal_gas_cp"},
    )
    for item in ("mu", "D_ms"):
        assert served[item].refusals == (None,)
        assert np.array_equal(served[item].values, full[item].values)


def test_r3_no_parameter_set_refuses_every_item_on_the_critical_volume(
    records: dict[str, Record],
) -> None:
    source = KineticGas(kinetic_gas.parameters_from_records([("N2", records["N2"])]))
    served = _one(source, "VAPOR", 300.0, 1e5, [1.0])
    params = {"source": SOURCE_ID, "component": "N2", "id": "x17.critical_volume"}
    for item in kinetic_gas.ITEMS:
        _assert_refused(served[item], "record_parameter_missing", params)


# -- E4: the negative control ---------------------------------------------------------------------


def _herning_zipperer(
    y: list[float], lambda_i: kinetic_gas.Array, mass: tuple[float, ...]
) -> float:
    """λ by Herning and Zipperer, Σ_i y_i λ_i / Σ_j y_j (M_j/M_i)^½: the wrong mixing rule."""
    count = len(y)
    return float(
        sum(
            y[i] * lambda_i[i] / sum(y[j] * (mass[j] / mass[i]) ** 0.5 for j in range(count))
            for i in range(count)
        )
    )


@pytest.mark.parametrize("key", sorted(MIXTURES))
def test_e4_herning_zipperer_for_lambda_fails_a2(
    key: str, build: Callable[..., KineticGas], x17_reference: dict[str, Any]
) -> None:
    names = MIXTURES[key]
    mixture = x17_reference["mixtures"][key]
    source = build(names)
    found = _mixture_values(source, mixture, names)
    _, lambda_i = source.pure(np.array([float(mixture["T_K"])]))
    mass = source.parameters.columns["molar_mass"]
    found["lambda"] = _herning_zipperer(_y(mixture, names), lambda_i[0], mass)
    assert _grade(found, _mixture_expected(mixture, names), TOL_A) == "failure"


# -- B1: validation against CoolProp (reported, not gated) ----------------------------------------


def test_b1_pure_states_against_coolprop_reported(
    build: Callable[..., KineticGas], x17_reference: dict[str, Any], capsys: Any
) -> None:
    worst = {"mu": 0.0, "lambda_nonpolar": 0.0, "lambda_polar": 0.0}
    for key in _pure_keys():
        row = x17_reference["pure"][key]
        served = _one(build((row["component"],)), "VAPOR", float(row["T_K"]), 1e3, [1.0])
        lam_class = "lambda_polar" if row["component"] in POLAR else "lambda_nonpolar"
        for band, item, column in (
            ("mu", "mu", "coolprop_mu_Pa_s"),
            (lam_class, "lambda", "coolprop_lambda_W_mK"),
        ):
            deviation = _rel(served[item].values[0], float(row[column]))
            worst[band] = max(worst[band], deviation)
    outcome = "verified" if all(worst[band] <= BANDS[band] for band in BANDS) else "mismatch"
    with capsys.disabled():
        print(f"\nX17.B1 {outcome}: worst " + ", ".join(f"{k} {v:.4g}" for k, v in worst.items()))
    assert outcome in {"verified", "mismatch"}
