"""X09-WO5 T1-T5 (design note `docs/design/X09-reactor-start.md` §5.1, §5.2, §6): the runner of
profile `M01-S123C-v1`, `adapters/pymrm/child_cont.py`, without the reactor environment.

- T1 its pin of `child.py` (v3's `runner_sha256`); a copy beside an edited `child.py` exits 72.
- T2 its profile: the provisional's, S1, S2, S3 the base's, not start-capable, C's dt_init 1e-6.
- T3 `continuation_path`: §5.1's paths, the anchor interval, one ulp, 80 K ± 1 ulp.
- T4 the window with a stub model: the call order, every solve's T and start fields, the
  fallback, the refusals, `model_exception`, the n = 0 identity with the base, the cold march.
- T5 `pinned_program`: v3 → `child.py`, the provisional → `child_cont.py`.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from openflowsheet.adapters import variants
from openflowsheet.adapters.experiments.backends import pinned_program, start_capable

ROOT = Path(__file__).resolve().parents[2]
PYMRM = ROOT / "src" / "openflowsheet" / "adapters" / "pymrm"
CHILD = PYMRM / "child.py"
CHILD_CONT = PYMRM / "child_cont.py"
PROVISIONAL = ROOT / "benchmarks" / "x09" / "variant-v4-provisional.json"
V3_ID = "pymrm-6089593-g2-nz800-s123-v3"


def _load(path: Path, name: str) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


CONT = _load(CHILD_CONT, "x09_child_cont_under_test")
BASE = CONT.base


def _provisional() -> variants.Variant:
    return variants.variant_from_document(json.loads(PROVISIONAL.read_text(encoding="utf-8")))


# -- T1 ----------------------------------------------------------------------------------------


def test_t1_the_runner_pins_child_py_at_v3s_runner_hash() -> None:
    v3 = variants.registered_variant(V3_ID)
    measured = hashlib.sha256(CHILD.read_bytes()).hexdigest()
    assert CONT.BASE_CHILD_SHA256 == measured == v3.evaluation["runner_sha256"]


def test_t1_a_copy_beside_an_edited_child_py_exits_72(tmp_path: Path) -> None:
    (tmp_path / "child_cont.py").write_bytes(CHILD_CONT.read_bytes())
    (tmp_path / "child.py").write_bytes(CHILD.read_bytes() + b"\n# edited\n")
    ended = subprocess.run(
        [sys.executable, "-I", str(tmp_path / "child_cont.py")],
        input=b"",
        capture_output=True,
        cwd=tmp_path,
        timeout=60,
    )
    assert ended.returncode == 72
    (line,) = ended.stderr.decode("utf-8").splitlines()
    assert line.startswith("environment_mismatch: child.py is ")


# -- T2 ----------------------------------------------------------------------------------------


def test_t2_the_profile_is_the_provisionals_with_the_bases_s1_s2_s3() -> None:
    profile = CONT.PROFILE_C
    provisional = _provisional()
    assert provisional.evaluation["profile"] == profile
    assert profile["id"] == "M01-S123C-v2"
    assert profile["round2_after_C"] == {
        "when": "the C path is not empty, certificate₁ refused and δ₁ <= "
        "S3.round2.defect_threshold",
        "polish": "S3.round2 verbatim on the same object",
        "accepted": "S3 is accepted iff round 2 converged; the repeated certificate decides",
        "at_most": 1,
    }
    for name in ("S1", "S2", "S3"):
        assert profile[name] == BASE.PROFILE[name]
    assert profile["acceptance"][1:] == BASE.PROFILE["acceptance"]
    assert "start" not in profile and not start_capable(provisional)
    assert profile["C"]["dt_init"] == 1e-6 == BASE.PROFILE["S2"]["dt_init"]
    assert profile["C"]["solver"] == f"group SOLVER_1D with num_timesteps {CONT.C_MAX_STEPS}"
    assert CONT.C_MAX_STEPS == 100
    assert (profile["C"]["fallback"]["dt"], profile["C"]["fallback"]["max_steps"]) == (0.5, 4000)


# -- T3 ----------------------------------------------------------------------------------------


def _formula(t_in: float, t_a: float, n: int) -> list[float]:
    return [t_a + ((t_in - t_a) * k) / n for k in range(1, n)] + [t_in]


@pytest.mark.parametrize(
    ("t_in", "t_a", "n"),
    [(573.15, 653.15, 4), (773.15, 693.15, 4), (643.15, 653.15, 1), (733.15, 693.15, 2)],
)
def test_t3_the_paths_of_5_1(t_in: float, t_a: float, n: int) -> None:
    anchor, path = CONT.continuation_path(t_in)
    assert anchor == t_a
    assert path == _formula(t_in, t_a, n)
    assert len(path) == n and path[-1] == t_in


def test_t3_the_named_temperatures() -> None:
    expected = {
        573.15: [633.15, 613.15, 593.15],
        773.15: [713.15, 733.15, 753.15],
        733.15: [713.15],
    }
    for t_in, inner in expected.items():
        _, path = CONT.continuation_path(t_in)
        assert path[:-1] == pytest.approx(inner, rel=0, abs=1e-12)


@pytest.mark.parametrize("t_in", [653.15, 673.15, 693.15])
def test_t3_inside_the_anchor_interval_the_path_is_empty(t_in: float) -> None:
    assert CONT.continuation_path(t_in) == (t_in, [])


def test_t3_one_ulp_is_one_step_and_80_k_plus_or_minus_one_ulp_is_four() -> None:
    below = math.nextafter(653.15, 0.0)
    assert CONT.continuation_path(below) == (653.15, [below])
    for t_in in (573.15, math.nextafter(573.15, 0.0), math.nextafter(573.15, 1e3)):
        assert len(CONT.continuation_path(t_in)[1]) == 4
    for t_in in (773.15, math.nextafter(773.15, 0.0), math.nextafter(773.15, 1e3)):
        assert len(CONT.continuation_path(t_in)[1]) == 4


# -- T4 ----------------------------------------------------------------------------------------

TUBE = {
    "composition": [0.6975, 0.2325, 0.03, 0.017142857142857144, 0.022857142857142857],
    "temperature": 573.15,
    "coolant_temperature": 573.15,
    "flow": 0.0089,
}


def _stub(
    cls: Any,
    refuse: Any = None,
    failing: str | None = None,
    cold: bool = False,
    certificates: list[bool] | None = None,
) -> Any:
    """`cls` (the base `Reactor` or `ContReactor`) without the pinned model. Model k's fields
    hold k, so a solve's start is the index of the model its fields came from (None: no fields).
    `refuse(name, T)` makes that solve not accepted; `failing` names a solve that raises;
    `certificates` are the certificates' verdicts in call order (default: every one passes)."""
    verdicts = list(certificates or [])
    import numpy as np

    calls: list[dict[str, Any]] = []
    built: list[Any] = []

    class Model:
        def __init__(self, config: Any, **start: Any) -> None:
            self.index = len(built)
            built.append(self)
            self.config = config
            self.start = None if not start else int(start["c"].flat[0])
            assert not start or {int(start[n].flat[0]) for n in ("c", "p", "T")} == {self.start}
            self.cpT = np.full((4, 2, 7), float(self.index))
            self.rtol = self.atol = None

        def solve(self, **options: Any) -> Any:
            plain = sum(call["name"] in ("S1", "S2") for call in calls)
            s3 = any(call["name"] == "S3" for call in calls)
            if "dt" in options:
                name = "M"
            elif options.get("num_timesteps") == CONT.C_MAX_STEPS:
                name = "C"
            elif "steady_state_atol" in options:
                name = "round2" if s3 else "S3"
            else:
                name = ("S1", "S2")[plain]
            if name == failing:
                raise ValueError(f"in {name}")
            temperature = self.config.tube["temperature"]
            calls.append(
                {
                    "name": name,
                    "T": temperature,
                    "coolant_T": self.config.tube["coolant_temperature"],
                    "trace": self.config.composition != TUBE["composition"],
                    "model": self.index,
                    "start": self.start,
                    "options": options,
                }
            )
            ok = not (refuse and refuse(name, temperature))
            return SimpleNamespace(
                converged=ok,
                ok=ok,
                steady_state_norm=0.0,
                best_steady_state_norm=None,
                num_steps_attempted=7,
            )

        def compute_flows(self) -> tuple[Any, None, Any, None]:
            return np.ones((2, 5)), None, np.zeros((2, 5)), None

    def config(tube: dict[str, Any], composition: list[float]) -> tuple[Any, Any]:
        record = SimpleNamespace(steady_state_atol=1e-6, tube=tube, composition=composition)
        return record, {"T": tube["temperature"]}

    def certify(model: Any, status: Any, meta: Any) -> dict[str, Any]:
        calls.append({"name": "certificate", "model": model.index, "meta": meta})
        passed = verdicts.pop(0) if verdicts else True
        return {"kpi_drift_ok": passed, "kpi_drift_rel": {"NH3": 0.0}, "achieved_residual": 0.0}

    def outlet(model: Any, t_in: float, t_coolant: float, composition: list[float]) -> Any:
        calls.append({"name": "outlet", "model": model.index, "T": t_in, "coolant_T": t_coolant})
        diagnostics = {"u_ret_min": 1.0, "min_axial_flow_mol_s": 1.0}
        return {"tube_outlet": {"flows": [1.0] * 5}, "diagnostics": diagnostics}

    reactor = object.__new__(cls)
    reactor.np = np
    reactor.configuration = {"num_z": 100}
    reactor.settings = SimpleNamespace(DT_INIT_1D=1e-6, STEADY_STATE_ACCEPT_FACTOR=1.0)
    reactor.kpis = SimpleNamespace(solver_acceptance=lambda status, *rest: {"accepted": status.ok})
    reactor.runner = SimpleNamespace(certify_convergence_1d=certify)
    reactor.config = config
    reactor.model_class = lambda backflow: Model
    reactor.outlet = outlet
    reactor.cold_march = cold
    return reactor, calls


def _evaluate(reactor: Any, tube: dict[str, Any] = TUBE) -> dict[str, Any]:
    document: dict[str, Any] = reactor.evaluate(tube, None, [0.0] * 5)
    return document


def _solves(calls: list[dict[str, Any]]) -> list[tuple[Any, ...]]:
    return [(c["name"], c.get("T"), c["model"], c.get("start")) for c in calls]


def test_t4_inside_v5_the_calls_are_the_bases_exactly() -> None:
    tube = {**TUBE, "temperature": 673.15, "coolant_temperature": 673.15}
    base, base_calls = _stub(BASE.Reactor)
    cont, cont_calls = _stub(CONT.ContReactor)
    first, second = _evaluate(base, tube), _evaluate(cont, tube)
    assert base_calls == cont_calls
    assert first["tube_outlet"] == second["tube_outlet"]
    assert second["diagnostics"]["continuation"] == {
        "anchor_T_K": 673.15,
        "path_T_K": [],
        "fallback_from_T_K": None,
    }
    assert (second["diagnostics"]["stages"]["C"], second["diagnostics"]["stages"]["M"]) == (
        [],
        None,
    )


def test_t4_the_continuation_from_the_anchor_to_the_request() -> None:
    reactor, calls = _stub(CONT.ContReactor)
    document = _evaluate(reactor)
    assert document["outcome"] == "outlet"
    _, path = CONT.continuation_path(573.15)
    expected: list[tuple[Any, ...]] = [("S1", 653.15, 0, None), ("S2", 653.15, 1, 0)]
    expected += [("C", t, 2 + k, 1 + k) for k, t in enumerate(path)]
    expected += [("S3", 573.15, 5, 4), ("certificate", None, 5, None), ("outlet", 573.15, 5, None)]
    assert [(n, t, m, s) for n, t, m, s in _solves(calls)] == expected
    assert [c["trace"] for c in calls[:2]] == [True, False]
    assert all(c["coolant_T"] == c["T"] for c in calls if "coolant_T" in c)
    for call in calls:
        if call["name"] == "C":
            assert call["options"] == {
                "num_timesteps": 100,
                "dt_init": 1e-6,
                "return_status": True,
                "verbose": 0,
            }
    assert calls[-2]["meta"] == {"T": 573.15}  # the certificate's meta is the last step's
    steps = document["diagnostics"]["stages"]["C"]
    assert [s["T_K"] for s in steps] == path and all(s["accepted"] for s in steps)
    assert document["diagnostics"]["continuation"]["fallback_from_T_K"] is None


def test_t4_the_last_step_uses_the_requests_own_tube() -> None:
    seen: list[Any] = []
    reactor, _ = _stub(CONT.ContReactor)
    config = reactor.config

    def recording(tube: dict[str, Any], composition: list[float]) -> Any:
        seen.append(tube)
        return config(tube, composition)

    reactor.config = recording
    _evaluate(reactor)
    assert seen[-1] is TUBE  # C's step n and S3 build at the request's dictionary
    assert all(tube is not TUBE for tube in seen[:-1])


def test_t4_a_refused_step_is_one_march_at_the_request_from_the_last_accepted_fields() -> None:
    reactor, calls = _stub(CONT.ContReactor, refuse=lambda name, t: name == "C" and t < 600.0)
    document = _evaluate(reactor)
    assert document["outcome"] == "outlet"
    _, path = CONT.continuation_path(573.15)
    assert _solves(calls)[:6] == [
        ("S1", 653.15, 0, None),
        ("S2", 653.15, 1, 0),
        ("C", path[0], 2, 1),
        ("C", path[1], 3, 2),
        ("C", path[2], 4, 3),
        ("M", 573.15, 5, 3),
    ]
    assert calls[5]["options"] == {
        "dt": 0.5,
        "num_timesteps": 4000,
        "return_status": True,
        "verbose": 0,
    }
    assert _solves(calls)[6] == ("S3", 573.15, 5, 3)
    assert document["diagnostics"]["continuation"]["fallback_from_T_K"] == path[2]
    assert document["diagnostics"]["stages"]["M"]["T_K"] == 573.15


def test_t4_a_refused_first_step_marches_from_s2s_fields() -> None:
    reactor, calls = _stub(CONT.ContReactor, refuse=lambda name, t: name == "C")
    _evaluate(reactor)
    first = CONT.continuation_path(573.15)[1][0]
    assert _solves(calls)[2:5] == [("C", first, 2, 1), ("M", 573.15, 3, 1), ("S3", 573.15, 3, 1)]


def test_t4_a_refused_march_is_the_stage_continuation() -> None:
    reactor, calls = _stub(CONT.ContReactor, refuse=lambda name, t: name in ("C", "M"))
    document = _evaluate(reactor)
    assert (document["outcome"], document["stage"]) == ("not_accepted", "continuation")
    assert [c["name"] for c in calls] == ["S1", "S2", "C", "M"]


@pytest.mark.parametrize("failing", ["C", "M"])
def test_t4_an_exception_in_c_or_m_is_model_exception(failing: str) -> None:
    reactor, _ = _stub(CONT.ContReactor, refuse=lambda name, t: name == "C", failing=failing)
    document = _evaluate(reactor)
    assert (document["outcome"], document["stage"]) == ("not_accepted", "model_exception")
    assert document["diagnostics"]["model_exception"]["message"] == f"in {failing}"


@pytest.mark.parametrize("stage", ["S1", "S2"])
def test_t4_an_anchor_refusal_is_its_stage(stage: str) -> None:
    reactor, _ = _stub(CONT.ContReactor, refuse=lambda name, t: name == stage)
    assert _evaluate(reactor)["stage"] == stage


def test_t4_the_cold_march_switch_is_one_march_from_no_fields() -> None:
    reactor, calls = _stub(CONT.ContReactor, cold=True)
    document = _evaluate(reactor)
    assert document["outcome"] == "outlet"
    assert _solves(calls)[:2] == [("M", 573.15, 0, None), ("S3", 573.15, 0, None)]
    assert "S1" not in document["diagnostics"]["stages"]
    assert document["diagnostics"]["continuation"]["cold_march"] is True


def _sequence(calls: list[dict[str, Any]]) -> list[tuple[Any, ...]]:
    """From S3 on: each call's name and model."""
    first = next(i for i, call in enumerate(calls) if call["name"] == "S3")
    return [(call["name"], call["model"]) for call in calls[first:]]


def test_t4_a_refused_first_certificate_after_c_runs_round_2_on_the_same_model() -> None:
    reactor, calls = _stub(CONT.ContReactor, certificates=[False, True])
    document = _evaluate(reactor)
    assert document["outcome"] == "outlet"
    assert _sequence(calls) == [
        ("S3", 5),
        ("certificate", 5),
        ("round2", 5),
        ("certificate", 5),
        ("outlet", 5),
    ]
    round2 = calls[-3]
    assert round2["start"] == 4 and round2["options"]["steady_state_atol"] == pytest.approx(1e-7)
    s3 = document["diagnostics"]["stages"]["S3"]
    assert s3["round2"]["trigger"] == "certificate" and s3["accepted"] is True
    assert s3["round2"]["certificate_round1"]["kpi_drift_ok"] is False
    assert s3["defect_round1"] == 0.0
    assert document["diagnostics"]["certificate"]["kpi_drift_ok"] is True


def test_t4_a_refused_second_certificate_is_the_stage_certificate() -> None:
    reactor, calls = _stub(CONT.ContReactor, certificates=[False, False])
    document = _evaluate(reactor)
    assert (document["outcome"], document["stage"]) == ("not_accepted", "certificate")
    assert [name for name, _ in _sequence(calls)] == [
        "S3",
        "certificate",
        "round2",
        "certificate",
        "outlet",  # read as the base reads it; the certificate's refusal decides
    ]


def test_t4_an_unconverged_round_2_after_c_is_the_stage_s3() -> None:
    reactor, calls = _stub(
        CONT.ContReactor, refuse=lambda name, t: name == "round2", certificates=[False]
    )
    document = _evaluate(reactor)
    assert (document["outcome"], document["stage"]) == ("not_accepted", "S3")
    assert [name for name, _ in _sequence(calls)] == ["S3", "certificate", "round2"]
    assert document["diagnostics"]["stages"]["S3"]["accepted"] is False


@pytest.mark.parametrize("cold", [False, True])
def test_t4_no_round_2_after_a_refused_certificate_without_a_c_path(cold: bool) -> None:
    tube = TUBE if cold else {**TUBE, "temperature": 673.15, "coolant_temperature": 673.15}
    reactor, calls = _stub(CONT.ContReactor, cold=cold, certificates=[False, True])
    document = _evaluate(reactor, tube)
    assert (document["outcome"], document["stage"]) == ("not_accepted", "certificate")
    assert [name for name, _ in _sequence(calls)] == ["S3", "certificate", "outlet"]
    assert document["diagnostics"]["stages"]["S3"]["round2"] is None


def test_t4_after_the_bases_round_2_a_refused_certificate_gets_no_second_round_2() -> None:
    reactor, calls = _stub(CONT.ContReactor, certificates=[False, False, True])
    reactor._defect = lambda model, composition: 1e-6  # δ₁ over the threshold: v3's trigger
    document = _evaluate(reactor)
    assert (document["outcome"], document["stage"]) == ("not_accepted", "certificate")
    assert [name for name, _ in _sequence(calls)] == [
        "S3",
        "certificate",
        "round2",
        "certificate",
        "outlet",  # read as the base reads it; the certificate's refusal decides
    ]
    assert "trigger" not in document["diagnostics"]["stages"]["S3"]["round2"]


# -- T5 ----------------------------------------------------------------------------------------


def test_t5_pinned_program_selects_child_py_for_v3_and_child_cont_py_for_the_provisional() -> None:
    assert pinned_program(variants.registered_variant(V3_ID)).script.name == "child.py"
    assert pinned_program(_provisional()).script.name == "child_cont.py"
