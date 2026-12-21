"""D5 item 2 (W3 review S1; W3 rulings §15.4 "Conversion state"): on a problem with a
`trial_map`, `_Run.blocked` builds the full blocked step x̂ as a full trial is: L's outlet amounts
set to `+0.0` first, then `trial_map(x, d, 1.0, x̂, Z)` with `Z` those positions, ascending, before
the bound check and P's kernel read x̂. The case is X08-WO4-B finding F-B1's reproducer
(`tests/f5/test_boundary_diagnostics._f_b1`: PR-LB, the decanter `drum#drum`, acyclic, so its
problem has no map): attempt 0 ends `BOUND_BLOCKED` and `blocked` converts it to the
`vanishing_slot` restart. A map is injected on the compiled problem that acts only while
`_Run.blocked` runs (outside it returns `trial` itself, so the line search is the base's).
Mutations (W3-D5-1 log): without the map line in `blocked`, or with the reviewer's order (map,
then zero), the test fails."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Final

import numpy as np
import numpy.typing as npt

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / p) for p in ("tests/w3", "tests/f5")]

from test_boundary_diagnostics import (  # type: ignore[import-not-found]  # noqa: E402
    DRUM,
    RUN_POLICY,
    _document,
    _duty,
    _feed_start,
    _route,
    path,
)

from openflowsheet.application.v2_compiled_run import run_v2_compiled  # noqa: E402
from openflowsheet.phase import contract  # noqa: E402

FLUID_2: Final = "FLUID.2"


def _converted(shift: bool | None) -> dict[str, Any]:
    """F-B1's case with what `_Run.blocked` saw and returned. `shift` None: no map; False: a map
    that records its calls under `blocked` and returns `trial`; True: as False, and it adds 1.0 to
    the first `specific_enthalpy` carrier outside `landed`."""
    seen: dict[str, Any] = {"calls": [], "kernel": []}
    flag = {"blocked": False}
    blocked, kernel, init = contract._Run.blocked, contract._Run._kernel, contract._Run.__init__  # noqa: SLF001

    def trial_map(
        x: npt.NDArray[np.float64],
        d: npt.NDArray[np.float64],
        alpha: float,
        trial: npt.NDArray[np.float64],
        landed: tuple[int, ...],
    ) -> npt.NDArray[np.float64]:
        if not flag["blocked"]:
            return trial
        seen["calls"].append((x.copy(), d.copy(), alpha, trial.copy(), landed))
        mapped = trial.copy()
        if shift:
            mapped[seen["carrier"]] += 1.0
        return mapped

    def opened(self: Any, problem: Any, policy: Any) -> None:
        init(self, problem, policy)
        if shift is not None:
            kinds = problem.topology.kinds
            seen["enthalpies"] = [
                at
                for at, vid in enumerate(problem.variable_ids)
                if kinds.get(vid) == "specific_enthalpy"
            ]
            problem.trial_map = trial_map

    def watched(self: Any, result: Any) -> Any:
        if "outlet" not in seen:  # L's outlet amounts, read under the frozen routing
            amounts = self.problem.phase_amounts
            seen["outlet"] = tuple(
                at
                for at, vid in enumerate(self.problem.variable_ids)
                if {(p, s) for p, s, _ in amounts(vid, result.x)} == {(DRUM, FLUID_2)}
            )
            if seen.get("enthalpies"):
                seen["carrier"] = next(a for a in seen["enthalpies"] if a not in seen["outlet"])
        flag["blocked"] = True
        try:
            found = blocked(self, result)
        finally:
            flag["blocked"] = False
        seen.setdefault("blocked", []).append((result, found))
        return found

    def read(self: Any, point: str, x: npt.NDArray[np.float64]) -> Any:
        if flag["blocked"]:
            seen["kernel"].append((point, x.copy()))
        return kernel(self, point, x)

    at = path("PR-LB")
    t_feed = at.boundary - 1.0
    q = _duty("PR-LB", t_feed, at.one)
    with _route(at) as mp:
        _feed_start(mp)
        mp.setattr(contract._Run, "__init__", opened)  # noqa: SLF001
        mp.setattr(contract._Run, "blocked", watched)  # noqa: SLF001
        mp.setattr(contract._Run, "_kernel", read)  # noqa: SLF001
        seen["run"] = run_v2_compiled(_document(at, t_feed, q), None, RUN_POLICY)  # type: ignore[arg-type]
    return seen


def _conversion(seen: dict[str, Any]) -> tuple[Any, Any]:
    """The one `blocked` call that converted: its `NewtonResult` and `Conversion`."""
    ((result, conversion),) = [(r, c) for r, c in seen["blocked"] if c is not None]
    return result, conversion


def _base(result: Any, outlet: tuple[int, ...]) -> npt.NDArray[np.float64]:
    """x̂ as the base builds it: x + d with L's outlet amounts `+0.0`."""
    x_hat = np.asarray(result.x, dtype=np.float64) + result.blocked_direction
    x_hat[list(outlet)] = 0.0
    return x_hat


def test_the_conversion_state_goes_through_the_trial_map() -> None:
    seen = _converted(shift=False)
    assert seen["run"].result.outcome == "CONVERGED", seen["run"].result.render()
    result, conversion = _conversion(seen)
    assert conversion.cause == f"vanishing_slot({DRUM}, {FLUID_2})"
    outlet = seen["outlet"]
    assert outlet and list(outlet) == sorted(outlet)
    ((x, d, alpha, trial, landed),) = seen["calls"]
    assert x.tobytes() == np.asarray(result.x, dtype=np.float64).tobytes()
    assert d.tobytes() == np.asarray(result.blocked_direction, dtype=np.float64).tobytes()
    base = _base(result, outlet)
    assert trial.tobytes() == base.tobytes()  # zeroed first, then mapped
    assert alpha == 1.0 and landed == outlet
    assert not np.signbit(trial[list(outlet)]).any()  # +0.0, not -0.0
    assert np.asarray(conversion.opening).tobytes() == base.tobytes()


def test_the_mapped_state_is_what_the_kernel_and_the_opening_read() -> None:
    seen = _converted(shift=True)
    carrier = seen["carrier"]
    assert carrier not in seen["outlet"]
    (call,) = seen["calls"]
    expected = call[3][carrier] + 1.0
    assert expected != call[3][carrier]
    converted = [c for _, c in seen["blocked"] if c is not None]
    if converted:
        (conversion,) = converted
        assert np.asarray(conversion.opening)[carrier] == expected
    else:  # the kernel refused at the shifted state: the x̂ it received carries the value
        assert seen["kernel"] and seen["kernel"][-1][1][carrier] == expected


def test_without_a_map_the_conversion_state_is_the_base() -> None:
    seen = _converted(shift=None)
    assert not seen["calls"]
    assert getattr(seen["run"].problem, "trial_map", None) is None  # F-B1 is acyclic
    result, conversion = _conversion(seen)
    assert seen["outlet"]
    assert np.asarray(conversion.opening).tobytes() == _base(result, seen["outlet"]).tobytes()
