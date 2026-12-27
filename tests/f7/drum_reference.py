"""An independent solution of the level loop of `drum_runs.py` for water with both phases: own
rows on CoolProp's saturation properties (IAPWS-95), integrated by IDAS (`casadi.integrator`,
SUNDIALS). Not collected; IDAS is never used by a run (design note F7-refresh, section 5).

Differential: the contents N, the energy U and the integral r. Algebraic: P, by U = nV hV + nL hL -
P V, with nV and nL from N and V. The controller is R1's with tau_t = tau_i. Between two events the
right-hand side is smooth; an event is the root of the output against its limit, found in the
length of the integration."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, Final

import casadi as ca
import CoolProp.CoolProp as CoolProp
import numpy as np
from drum_runs import Reference
from scipy.optimize import brentq

MASS: Final = CoolProp.PropsSI("M", "Water")
#: The documents' numbers: capacities, mol/s; the vapour's opening; dp and the outer P, Pa; the
#: controller's gain, setpoint, bias and tau_i, s; the feed's T, K, and P, Pa.
VAPOR, LIQUID, OPENING, DP, OUTER = 80.0, 120.0, 0.5, 5.0e5, 5.0e5
GAIN, SETPOINT, BIAS, TAU = -2.0, 0.5, 0.5, 200.0
FEED: Final = (420.0, 2.0e6)
_SCALE: Final = 1e6
TOL = 1e-11
#: First steps to try, s.
_FIRST: Final = (1e-3, 1e-2, 1e-4, 1e-5, 1e-6, 1e-7, 1e-1, 1.0)


class _GaveUpError(Exception):
    """IDAS has no answer from any of `_FIRST`."""


class _Slopes(ca.Callback):  # type: ignore[misc]
    """The derivatives of `_Saturated` along the saturation line."""

    def __init__(self, name: str, options: Any) -> None:
        ca.Callback.__init__(self)
        self._state = CoolProp.AbstractState("HEOS", "Water")
        self.construct(name, options)

    def get_n_in(self) -> int:
        return 2

    def get_n_out(self) -> int:
        return 1

    def get_sparsity_in(self, i: int) -> Any:
        return ca.Sparsity.dense(4 if i else 1)

    def get_sparsity_out(self, i: int) -> Any:
        return ca.Sparsity.dense(4)

    def eval(self, arg: Any) -> Any:
        h, v = [], []
        for quality in (0.0, 1.0):
            self._state.update(CoolProp.PQ_INPUTS, float(arg[0]) * _SCALE, quality)
            slope = self._state.first_saturation_deriv
            h.append(slope(CoolProp.iHmolar, CoolProp.iP) * _SCALE)
            v.append(-slope(CoolProp.iDmolar, CoolProp.iP) * _SCALE / self._state.rhomolar() ** 2)
        return [ca.DM([*h, *v])]


class _Saturated(ca.Callback):  # type: ignore[misc]
    """P in MPa to hL, hV (J/mol) and vL, vV (m3/mol)."""

    def __init__(self) -> None:
        ca.Callback.__init__(self)
        self._state = CoolProp.AbstractState("HEOS", "Water")
        self.construct("saturated", {})

    def get_n_in(self) -> int:
        return 1

    def get_n_out(self) -> int:
        return 1

    def get_sparsity_out(self, i: int) -> Any:
        return ca.Sparsity.dense(4)

    def has_jacobian(self, *_: Any) -> bool:
        return True

    def get_jacobian(self, name: str, inames: Any, onames: Any, options: Any) -> Any:
        self._slopes = _Slopes(name, options)
        return self._slopes

    def values(self, p: float) -> list[float]:
        found = []
        for quality in (0.0, 1.0):
            self._state.update(CoolProp.PQ_INPUTS, p, quality)
            found.append((self._state.hmolar(), 1.0 / self._state.rhomolar()))
        return [found[0][0], found[1][0], found[0][1], found[1][1]]

    def eval(self, arg: Any) -> Any:
        return [ca.DM(self.values(float(arg[0]) * _SCALE))]


class Loop:
    def __init__(self, volume: float, duty: float) -> None:
        self.volume, self.duty = volume, duty
        self._saturated = _Saturated()
        self._enthalpy = CoolProp.PropsSI("Hmolar", "T", FEED[0], "P", FEED[1], "Water")
        self._rows = {name: self._built(name) for name in ("tracking", "high", "low")}

    def _built(self, regime: str) -> Any:
        x, z = ca.SX.sym("x", 3), ca.SX.sym("z")
        n, u, r = x[0], x[1] * _SCALE, x[2]
        feed, s = ca.SX.sym("feed"), ca.SX.sym("s", 4)
        hl, hv, vl, vv = s[0], s[1], s[2], s[3]
        p = z * _SCALE
        liquid = (self.volume - n * vv) / (vl - vv)
        vapor = n - liquid
        level = liquid * vl / self.volume
        output = BIAS + GAIN * ((SETPOINT - level) + r / TAU)
        limit = {"tracking": output, "high": 1.0, "low": 0.0}[regime]
        rate = SETPOINT - level + (limit - output) / GAIN
        out_v = OPENING * VAPOR * (p - OUTER) / DP
        out_l = limit * LIQUID * (p - OUTER) / DP
        ode = ca.vertcat(
            feed - out_v - out_l,
            (feed * self._enthalpy - out_v * hv - out_l * hl + self.duty) / _SCALE,
            rate,
        )
        energy = (u - vapor * hv - liquid * hl + p * self.volume) / _SCALE
        rows = ca.Function("rows", [x, z, feed, s], [ode, energy, output, level])
        xm, zm, fm = ca.MX.sym("x", 3), ca.MX.sym("z"), ca.MX.sym("feed")
        ode_m, alg, out, lev = rows(xm, zm, fm, self._saturated(zm))
        dae = {"x": xm, "z": zm, "p": fm, "ode": ode_m, "alg": alg}
        return dae, ca.Function("read", [xm, zm, fm], [out, lev])

    def start(self, pressure: float, level: float) -> tuple[Any, float]:
        """N, U and r = 0 at a pressure and a level."""
        hl, hv, vl, vv = self._saturated.values(pressure)
        liquid, vapor = level * self.volume / vl, (1.0 - level) * self.volume / vv
        energy = liquid * hl + vapor * hv - pressure * self.volume
        return np.array([liquid + vapor, energy / _SCALE, 0.0]), pressure / _SCALE

    def _to(self, regime: str, x: Any, z: float, feed: float, times: Sequence[float]) -> Any:
        dae, read = self._rows[regime]
        found = None
        for first in _FIRST:  # IDAS gives up at some first steps
            options = {"abstol": TOL, "reltol": TOL, "max_num_steps": 100000, "max_step_size": 2.0}
            grid = (times[0], list(times[1:]))
            solver = ca.integrator("segment", "idas", dae, *grid, {**options, "step0": first})
            try:
                found = solver(x0=x, z0=z, p=feed)
                break
            except RuntimeError:
                continue
        if found is None:
            raise _GaveUpError(regime, times[0], times[-1])
        xs, zs = np.array(found["xf"]), np.array(found["zf"])[0]
        outputs = [float(read(xs[:, k], zs[k], feed)[0]) for k in range(len(zs))]
        return xs, zs, outputs

    def run(
        self, pressure: float, level: float, breaks: Sequence[float], feeds: Sequence[float],
        t_end: float,
    ) -> Reference:  # fmt: skip
        found, regime = Reference(), "tracking"
        x, z = self.start(pressure, level)
        for t, stop, feed in zip((0.0, *breaks), (*breaks, t_end), feeds, strict=True):
            points = 41
            while t < stop:
                grid = np.linspace(t, stop, 41)[:points]
                try:
                    xs, zs, outputs = self._to(regime, x, z, feed, grid)
                except _GaveUpError:
                    # The regime can end long before the grid does, and its rows break down
                    # beyond that: the first half of the same grid.
                    points = points // 2 + 1
                    if points < 6:
                        raise
                    continue
                past = [self._past(regime, u) for u in outputs]
                k = next((k for k, g in enumerate(past) if g > 0.0), None)
                if k is None:
                    x, z, t, points = xs[:, -1], float(zs[-1]), float(grid[-1]), 41
                    continue
                at = (xs[:, k - 1], float(zs[k - 1]), grid[k]) if k else (x, z, grid[0])
                low = float(grid[k])

                def beyond(
                    c: float,
                    at: Any = at,
                    low: float = low,
                    regime: str = regime,
                    feed: float = feed,
                ) -> float:
                    _, _, found = self._to(regime, at[0], at[1], feed, (low, c))
                    return self._past(regime, found[0])

                event = float(brentq(beyond, low + 1e-9, float(grid[k + 1]), xtol=1e-10))
                xs, zs, outputs = self._to(regime, at[0], at[1], feed, (low, event))
                x, z, t, points = xs[:, 0], float(zs[0]), event, 41
                above = "high" if outputs[0] > 0.5 else "low"
                regime = above if regime == "tracking" else "tracking"
                found.events.append((event, regime))
        output, height = (float(v) for v in self._rows[regime][1](x, z, feeds[-1]))
        limited = min(max(output, 0.0), 1.0)
        found.end = (z * _SCALE, height, limited, float(x[2]))
        return found

    @staticmethod
    def _past(regime: str, output: float) -> float:
        """Above zero where the regime no longer holds."""
        if regime == "high":
            return 1.0 - output
        if regime == "low":
            return output
        return max(output - 1.0, -output)
