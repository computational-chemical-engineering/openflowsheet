"""The reactor child of profile `M01-S123C-v2`: v3's child (`child.py`) with a continuation in
T_in from the request's projection onto V5's T interval (X09 design note
`docs/design/X09-reactor-start.md` §4, §5.1, §5.2, §8; registration §6; ADR 0070 D8, D10).

Run as `child.py` is (`<env>/venv/bin/python -I child_cont.py [--handshake]`, one fresh process
per attempt) when a variant's `runner_sha256` is this file's. It loads the packaged `child.py`
beside it by path, **after** checking that file's SHA-256 against `BASE_CHILD_SHA256` (v3's
`runner_sha256`); a mismatch is one line on stderr and exit 72 (`environment_mismatch`). Its own
hash pins that literal, so a variant on this runner pins `child.py` transitively; `child.py` is
never edited (v3 stays runnable, constraint (4)). Besides that load, the standard library only;
no module of `openflowsheet` imports this script.

**The evaluation** is the base's (`Reactor.evaluate`: the `model_exception` window, the
acceptance order, the `nonfinite` screen), with `_window` replaced: S1 and S2 at the anchor inlet
(T_in and the coolant's inlet temperature set to T_a, the request's T_in clamped to V5's
[653.15, 693.15] K); then the continuation C in T_in to the request's value in equal steps of at
most 20 K, each an adaptive group solve of at most 100 pseudo-steps warm from the last accepted
fields, the last step at the request's own inlet; at the first refused step the rest of the path
is skipped and one fixed-dt march (dt 0.5, 4000 steps) runs at the request from the last
accepted fields (the fallback M; refused: the stage `continuation`); then S3, its second round,
the certificate and the outlet exactly as the base's, at the request's inlet. One more trigger
for the base's round 2 (§8, `round2_after_C`): after a non-empty path, when the first certificate
refused and round 2 did not run (δ₁ at or below its threshold), round 2 runs verbatim on the same
object and the repeated certificate decides. Inside V5 the path is empty and every call, argument
and inlet dictionary is the base's: the outlet is v3's bitwise.

**Evidence-only switch** `OFS_EVIDENCE_COLD_MARCH = "1"` (besides the base's two, read alike and
keyed by the fingerprint's `env_allowlist`): S1, S2 and C are replaced by the march at the
request from the inlet state (no fields), recorded as `M`; then S3 onward. It is DG1's
independent route; no variant, request or API reaches it.
"""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import math
import os
import signal
import sys
import threading
import time
import traceback
from pathlib import Path
from typing import Any

EXIT_ENVIRONMENT_MISMATCH = 72
BASE_CHILD_FILE = "child.py"
#: v3's `runner_sha256`: the bytes of `child.py` this runner loads.
BASE_CHILD_SHA256 = "0d2c345f1d414c457e047f698b9e6a3235701b91c4990ef2300d4375f753d893"
COLD_MARCH_VARIABLE = "OFS_EVIDENCE_COLD_MARCH"


def _load_base() -> Any:
    """`child.py` beside this file, executed under its own module name (its `__main__` block does
    not run), after its hash check (mismatch: exit 72)."""
    path = Path(__file__).with_name(BASE_CHILD_FILE)
    try:
        measured = hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError as error:
        measured = f"unreadable ({error.strerror})"
    if measured != BASE_CHILD_SHA256:
        sys.stderr.write(f"environment_mismatch: {BASE_CHILD_FILE} is {measured}, not pinned\n")
        sys.stderr.flush()
        os._exit(EXIT_ENVIRONMENT_MISMATCH)
    spec = importlib.util.spec_from_file_location("ofs_pymrm_child_base", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


base: Any = _load_base()

#: The continuation's pseudo-step count per step (C's "solver" names it).
C_MAX_STEPS = 100
#: The solver profile this runner implements (design note §5.1); the variant's `profile` must
#: equal it. S1, S2 and S3 are the base's, verbatim.
PROFILE_C: dict[str, Any] = {
    "id": "M01-S123C-v2",
    "anchor": {
        "T_K": [653.15, 693.15],
        "rule": "T_a = min(max(T_in, 653.15), 693.15); S1 and S2 at the request's inlet with "
        "temperature and coolant_temperature set to T_a; at the request's own inlet when n = 0",
    },
    "S1": copy.deepcopy(base.PROFILE["S1"]),
    "S2": copy.deepcopy(base.PROFILE["S2"]),
    "C": {
        "parameter": "temperature and coolant_temperature together (the configuration's "
        "T_perm_in = T_in)",
        "max_step_K": 20.0,
        "count": "d = |T_in - T_a|; n = 0 if d == 0 else max(1, ceil((d - 1e-6) / max_step_K))",
        "path": "T_k = T_a + ((T_in - T_a) * k) / n for k = 1..n-1, binary64, in this order; "
        "step n at the request's own inlet",
        "from": "the previous accepted fields (c, p, T); step 1 from S2's",
        "solver": f"group SOLVER_1D with num_timesteps {C_MAX_STEPS}",
        "dt_init": 1e-06,
        "acceptance": "group solver_acceptance, STEADY_STATE_ACCEPT_FACTOR",
        "fallback": {
            "when": "the first refused step k; steps k+1..n are skipped",
            "at": "the request's own inlet",
            "from": "the last accepted fields (S2's when k = 1); the refused step's state is "
            "discarded",
            "solver": "group solve with a fixed dt (solve(dt=...)), no adaptive dt",
            "dt": 0.5,
            "max_steps": 4000,
            "acceptance": "group solver_acceptance, STEADY_STATE_ACCEPT_FACTOR",
        },
        "refusal_stage": "continuation (the fallback refused)",
    },
    "S3": copy.deepcopy(base.PROFILE["S3"]),
    "round2_after_C": {
        "when": "the C path is not empty, certificate₁ refused and δ₁ <= "
        "S3.round2.defect_threshold",
        "polish": "S3.round2 verbatim on the same object",
        "accepted": "S3 is accepted iff round 2 converged; the repeated certificate decides",
        "at_most": 1,
    },
    "acceptance": [
        "the continuation accepted (every step, or the fallback)",
        *base.PROFILE["acceptance"],
    ],
}
STAGE_CONTINUATION = "continuation"
#: The representation allowance of `count` (K): decimal kelvins are not binary64.
COUNT_ALLOWANCE_K = 1e-6


def continuation_path(t_in: float) -> tuple[float, list[float]]:
    """§5.1's anchor T_a and path T_1..T_n (empty when T_in is in the anchor interval); T_n is
    `t_in` itself. A pure function of `t_in` and the profile's constants."""
    low, high = PROFILE_C["anchor"]["T_K"]
    t_a = min(max(t_in, low), high)
    span = abs(t_in - t_a)
    if span == 0.0:
        return t_a, []
    step = PROFILE_C["C"]["max_step_K"]
    n = max(1, math.ceil((span - COUNT_ALLOWANCE_K) / step))
    return t_a, [t_a + ((t_in - t_a) * k) / n for k in range(1, n)] + [t_in]


def at_temperature(tube: dict[str, Any], temperature: float) -> dict[str, Any]:
    """The tube's inlet with T_in and the coolant's inlet temperature set to `temperature`."""
    return {**tube, "temperature": temperature, "coolant_temperature": temperature}


def _configuration_c(request: dict[str, Any]) -> dict[str, Any]:
    """The base's configuration check, with `PROFILE_C` in place of the base's profile."""
    configuration = dict(request["configuration"])
    if configuration.get("profile") != PROFILE_C:
        raise base.MismatchError("the variant's profile is not the one this child implements")
    configuration["profile"] = base.PROFILE
    checked: dict[str, Any] = base._configuration({**request, "configuration": configuration})
    return checked


def _cold_march_switch() -> bool:
    return os.environ.get(COLD_MARCH_VARIABLE) == "1"


class ContReactor(base.Reactor):  # type: ignore[misc]
    """The base reactor with §5.2's window: S1 and S2 at the anchor, C, the fallback M, then the
    base's S3 tail at the request's inlet."""

    def __init__(
        self, configuration: dict[str, Any], database_path: Path, cold_march: bool = False
    ) -> None:
        super().__init__(configuration, database_path)
        if PROFILE_C["C"]["dt_init"] != self.settings.DT_INIT_1D:
            raise base.MismatchError("the group's DT_INIT_1D is not the profile's C dt_init")
        self.cold_march = cold_march

    def _window(
        self,
        tube: dict[str, Any],
        y_in: list[float],
        y_trace: list[float],
        s2_dt_init: float | None,
        backflow: list[float],
        diagnostics: dict[str, Any],
    ) -> str | tuple[dict[str, Any], dict[str, Any]]:
        """R-251's window (the base's): the stage refused at (`S1`, `S2`, `continuation`, `S3`),
        or the certificate and the outlet."""
        model = self.model_class(backflow)
        if self.cold_march:
            diagnostics["continuation"] = {"anchor_T_K": None, "path_T_K": [], "cold_march": True}
            diagnostics["stages"]["C"] = []
            reached = self._march(model, tube, y_in, None, diagnostics)
        else:
            t_a, path = continuation_path(float(tube["temperature"]))
            record = {"anchor_T_K": t_a, "path_T_K": path, "fallback_from_T_K": None}
            diagnostics["continuation"] = record
            anchor = tube if not path else at_temperature(tube, t_a)
            reached = self._anchor(model, anchor, (y_in, y_trace), s2_dt_init, diagnostics)
            if not isinstance(reached, str):
                reached = self._continue(model, tube, y_in, reached, diagnostics)
        if isinstance(reached, str):
            return reached
        return self._polish(reached[0], reached[1], tube, y_in, diagnostics)

    def _warm(self, model: Any, config: Any, previous: Any) -> Any:
        count = len(base.SPECIES)
        return model(
            config=config,
            c=previous.cpT[..., :count].copy(),
            p=previous.cpT[..., -2].copy(),
            T=previous.cpT[..., -1].copy(),
        )

    def _anchor(
        self,
        model: Any,
        anchor: dict[str, Any],
        compositions: tuple[list[float], list[float]],
        s2_dt_init: float | None,
        diagnostics: dict[str, Any],
    ) -> str | tuple[Any, Any]:
        """The base's S1 and S2 at `anchor` (`compositions`: the request's and the trace start's):
        S2's model and meta, or the stage refused at."""
        y_in, y_trace = compositions
        stages: dict[str, Any] = diagnostics["stages"]
        started = time.perf_counter()
        config1, meta = self.config(anchor, y_trace)
        first = model(config=config1)
        status1 = first.solve(dt_init=self.settings.DT_INIT_1D, return_status=True, verbose=0)
        stages["S1"] = self._stage(status1, self._accepted(status1, config1), started)
        if not stages["S1"]["accepted"]:
            return "S1"
        started = time.perf_counter()
        config2, meta = self.config(anchor, y_in)
        second = self._warm(model, config2, first)
        dt2 = self.settings.DT_INIT_1D if s2_dt_init is None else s2_dt_init
        status2 = second.solve(dt_init=dt2, return_status=True, verbose=0)
        stages["S2"] = self._stage(status2, self._accepted(status2, config2), started)
        stages["S2"]["dt_init"] = dt2
        if not stages["S2"]["accepted"]:
            return "S2"
        return second, meta

    def _continue(
        self,
        model: Any,
        tube: dict[str, Any],
        y_in: list[float],
        reached: tuple[Any, Any],
        diagnostics: dict[str, Any],
    ) -> str | tuple[Any, Any]:
        """C along the recorded path from S2's fields; at the first refused step, the fallback
        march."""
        record: dict[str, Any] = diagnostics["continuation"]
        path: list[float] = record["path_T_K"]
        stages: dict[str, Any] = diagnostics["stages"]
        previous, meta = reached
        stages["C"] = []
        stages["M"] = None
        continuation: Any = PROFILE_C["C"]
        for k, t_k in enumerate(path, start=1):
            started = time.perf_counter()
            step_tube = tube if k == len(path) else at_temperature(tube, t_k)
            config, step_meta = self.config(step_tube, y_in)
            current = self._warm(model, config, previous)
            status = current.solve(
                num_timesteps=C_MAX_STEPS,
                dt_init=continuation["dt_init"],
                return_status=True,
                verbose=0,
            )
            stage = self._stage(status, self._accepted(status, config), started)
            stages["C"].append({**stage, "T_K": t_k})
            if not stage["accepted"]:
                record["fallback_from_T_K"] = t_k
                return self._march(model, tube, y_in, previous, diagnostics)
            previous, meta = current, step_meta
        return previous, meta

    def _march(
        self,
        model: Any,
        tube: dict[str, Any],
        y_in: list[float],
        previous: Any,
        diagnostics: dict[str, Any],
    ) -> str | tuple[Any, Any]:
        """The fixed-dt march at the request's inlet from `previous`'s fields (the inlet state
        when None): its model and meta, or the stage `continuation`."""
        stages: dict[str, Any] = diagnostics["stages"]
        march: Any = PROFILE_C["C"]["fallback"]
        started = time.perf_counter()
        config, meta = self.config(tube, y_in)
        current = model(config=config) if previous is None else self._warm(model, config, previous)
        status = current.solve(
            dt=march["dt"], num_timesteps=march["max_steps"], return_status=True, verbose=0
        )
        stage = self._stage(status, self._accepted(status, config), started)
        stages["M"] = {**stage, "T_K": float(tube["temperature"])}
        if not stage["accepted"]:
            return STAGE_CONTINUATION
        return current, meta

    def _polish(
        self,
        second: Any,
        meta: Any,
        tube: dict[str, Any],
        y_in: list[float],
        diagnostics: dict[str, Any],
    ) -> str | tuple[dict[str, Any], dict[str, Any]]:
        """The base `_window`'s tail on `second`: S3, `after_s3`, the outlet at the request."""
        num_z = int(self.configuration["num_z"])
        stages: dict[str, Any] = diagnostics["stages"]
        started = time.perf_counter()
        polish: Any = PROFILE_C["S3"]
        target = base.steady_state_target(num_z)
        second.rtol, second.atol = polish["rtol"], polish["atol_factor"] * target
        status3 = second.solve(
            num_timesteps=polish["max_steps"],
            dt_init=polish["dt_init"],
            steady_state_atol=target,
            return_status=True,
            verbose=0,
        )
        stages["S3"] = self._stage(status3, bool(status3.converged), started)
        stages["S3"]["steady_state_target"] = target
        if not stages["S3"]["accepted"]:
            return "S3"
        refused, certificate = base.after_s3(
            status3,
            lambda status: self.runner.certify_convergence_1d(second, status, meta),
            lambda: self._defect(second, y_in),
            lambda: self._round2(second, target),
            stages["S3"],
            diagnostics,
        )
        if refused == "certificate" and _round2_after_c(diagnostics):
            refused, certificate = self._round2_after_certificate(second, target, meta, diagnostics)
        if refused == "S3" or certificate is None:
            return "S3"
        outlet = self.outlet(
            second, float(tube["temperature"]), float(tube["coolant_temperature"]), y_in
        )
        return certificate, outlet

    def _round2_after_certificate(
        self, second: Any, target: float, meta: Any, diagnostics: dict[str, Any]
    ) -> tuple[str | None, dict[str, Any] | None]:
        """§8's `round2_after_C`: the tail of the base's `after_s3` (round 2 on the same object,
        S3's acceptance its convergence, certificate₂ decides), triggered by certificate₁'s
        refusal; `diagnostics.certificate` holds certificate₁ on entry, the deciding one after."""
        stage: dict[str, Any] = diagnostics["stages"]["S3"]
        status, record = self._round2(second, target)
        record["trigger"] = "certificate"
        record["certificate_round1"] = diagnostics["certificate"]
        stage["round2"] = record
        stage["accepted"] = bool(record["converged"])
        if not stage["accepted"]:
            return "S3", None
        started = time.perf_counter()
        certificate = self.runner.certify_convergence_1d(second, status, meta)
        elapsed = time.perf_counter() - started
        diagnostics["certificate"] = base.certificate_diagnostics(certificate, elapsed)
        return (None if base.certificate_passed(certificate) else "certificate"), certificate


def _round2_after_c(diagnostics: dict[str, Any]) -> bool:
    """§8's trigger beyond the base's, given certificate₁ refused: the C path is not empty and
    round 2 did not run (δ₁ at or below its threshold); at most one round 2 per evaluation."""
    ran = diagnostics["stages"]["S3"]["round2"] is not None
    return bool(diagnostics["continuation"]["path_T_K"]) and not ran


# -- main (the base `main` with this file's hash, `_configuration_c` and `ContReactor`) -----------


def _prepare(request: dict[str, Any], handshake: bool) -> tuple[Any, Any, dict[str, Any], Any]:
    """The environment, the reactor, the configuration and the evidence switches; a mismatch
    exits 72 with its reason."""
    try:
        if request.get("protocol") != base.PROTOCOL_VERSION:
            raise base.MismatchError(
                f"protocol {request.get('protocol')!r} is not {base.PROTOCOL_VERSION}"
            )
        environment = base.Environment(request.get("expected", {}), base._sha256(Path(__file__)))
        configuration = _configuration_c(request)
        s2_dt_init, backflow_alt = base._evidence_switches()
        cold_march = _cold_march_switch()
        if handshake:
            environment.verify_fully()
        environment.import_reactor()
        reactor = ContReactor(configuration, environment.database, cold_march)
    except base.MismatchError as error:
        sys.stderr.write(f"environment_mismatch: {error}\n")
        sys.stderr.flush()
        base._exit(base.EXIT_ENVIRONMENT_MISMATCH)
        raise  # unreachable: `_exit` does not return
    evidence = {"s2_dt_init": s2_dt_init, "backflow_alt": backflow_alt, "cold_march": cold_march}
    return environment, reactor, configuration, evidence


def main_c() -> None:
    started = time.monotonic()
    attempt = Path.cwd()
    request = json.loads(sys.stdin.buffer.readline())
    threading.Thread(target=base._lifeline, daemon=True).start()
    margin = float(os.environ.get(base.DEADLINE_MARGIN_VARIABLE, base.SELF_DEADLINE_MARGIN_S))
    deadline = threading.Timer(
        float(request["deadline_s"]) + margin, base._exit, args=(base.EXIT_SELF_DEADLINE,)
    )
    deadline.daemon = True
    deadline.start()
    handshake = base.HANDSHAKE_ARGUMENT in sys.argv
    environment, reactor, configuration, evidence = _prepare(request, handshake)
    full = environment.fingerprint(attempt)
    solve_started = time.monotonic()
    timing: dict[str, float] = {"startup_s": solve_started - started}
    if handshake:
        document: dict[str, Any] = {"outcome": base.OUTCOME_HANDSHAKE, "fingerprint": full}
    else:
        alternative = evidence["backflow_alt"]
        backflow = base.BACKFLOW_ALT if alternative else list(configuration["backflow"])
        document = reactor.evaluate(request["tube_inlet"], evidence["s2_dt_init"], backflow)
        document["fingerprint"] = {name: full[name] for name in base.CHEAP}
        document["diagnostics"]["evidence"] = evidence
    timing["solve_s"] = time.monotonic() - solve_started
    result = {
        "protocol": base.PROTOCOL_VERSION,
        "request_sha256": request["request_sha256"],
        **document,
        "timing": timing,
    }
    base._write(result if handshake else base.nonfinite_screen(result), attempt)
    base._exit(0)


if __name__ == "__main__":
    # As the base's guard: SIGINT keeps its default action, every other failure is exit 1 with
    # its traceback on stderr, and every exit is `os._exit`.
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    try:
        main_c()
    except Exception:
        traceback.print_exc()
        sys.stderr.flush()
        os._exit(1)
    os._exit(0)  # unreachable: `main_c` leaves through `os._exit`
