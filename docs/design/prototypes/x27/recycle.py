"""X27 prototype: an external reactor with two outlets inside a recycle
(docs/design/X27-external-models.md, section 8; the output is `measured.txt`).

A water-gas-shift membrane reactor with a closed-form solution (first order in CO, linear
permeation) stands for the external model; the package's `solve_newton` solves the flowsheet around
it. Measured, for exact derivatives, finite differences and two secant forms: iterations, distinct
model calls, the error against the solution with the exact model, and the element balance of the
unit, with a repeatability error of relative size `eps` on every output of the model. That error is
a function of the bits of the inputs: the worst case, rough at every scale. Run:

    PYTHONPATH=src:. python docs/design/prototypes/x27/recycle.py
"""

from __future__ import annotations

import hashlib
import struct
from dataclasses import dataclass, field

import casadi as ca
import numpy as np
import scipy.sparse as sp

from openflowsheet.compile.spec import DomainError
from openflowsheet.numerics import newton
from openflowsheet.numerics.newton import Evaluation, Problem, solve_newton
from openflowsheet.numerics.scaling import Scaling
from openflowsheet.numerics.solve_record import SolvePolicy, Trace

C = ("CO", "H2O", "CO2", "H2", "N2", "H2S")
#: rows C, H, O, N, S
A = np.array(
    [
        [1, 0, 1, 0, 0, 0],
        [0, 2, 0, 2, 0, 2],
        [1, 1, 2, 0, 0, 0],
        [0, 0, 0, 0, 2, 0],
        [0, 0, 0, 0, 0, 1],
    ],
    dtype=float,
)
FEED = np.array([1.0, 3.0, 0.05, 0.05, 0.02, 1e-6])  # mol/s; H2S is a trace at 0.25 ppm
T_FEED, P_IN = 620.0, 20e5
CP = np.array([30.0, 36.0, 46.0, 29.3, 30.0, 38.0])  # J/(mol K), the flowsheet's own method
HF = np.array([-110500.0, -241800.0, -393500.0, 0.0, 0.0, -20600.0])
NU = len(C)


def _model(u):
    """The closed form. u = (n_in[6], T, P, volume); answer (n_ret[6], T, P, n_perm[6], T, P)."""
    n, t, p, v = u[:NU], u[NU], u[NU + 1], u[NU + 2]
    total = ca.sum1(n)
    da = 8.0 * ca.exp(-6000.0 * (1.0 / t - 1.0 / 650.0)) * v / total
    q = 3.0 * (p / 20e5) * v / total

    def through(n0, made, s):  # dn/dz = made Da exp(-Da z) - s n
        return n0 * ca.exp(-s) + made * da * (ca.exp(-da) - ca.exp(-s)) / (s - da)

    xi = n[0] * (1.0 - ca.exp(-da))
    ret = ca.vertcat(
        n[0] - xi,
        n[1] - xi,
        through(n[2], n[0], q / 50.0),
        through(n[3], n[0], q),
        n[4] * ca.exp(-q / 200.0),
        n[5],
    )
    made = ca.vertcat(0, 0, xi, xi, 0, 0)
    rest = ca.vertcat(0, 0, n[2] + made[2] - ret[2], n[3] + made[3] - ret[3], n[4] - ret[4], 0)
    hot = t + 41200.0 * xi / (33.0 * total)  # adiabatic on the model's own enthalpy
    return ca.vertcat(ret, hot, p - 3000.0 * total**2 * v, rest, hot, 1e5)


_U = ca.SX.sym("u", NU + 3)
_F = ca.Function("f", [_U], [_model(_U)])
_J = ca.Function("j", [_U], [ca.jacobian(_model(_U), _U)])


@dataclass
class External:
    """The external model behind an exact-input cache, with its derivative method."""

    eps: float = 0.0
    method: str = "exact"  # exact | fd | secant | secant0
    delta: float = 2e-3
    floor: float = 1e-1  # typical flow of a component over the total flow
    project: bool = True
    calls: int = 0
    ratio: float = 1.02  # the callable range: H2O over CO in the feed
    salt: int = 0  # another draw of the repeatability error
    cache: dict = field(default_factory=dict)
    defect: float = 0.0
    _last: tuple | None = None

    def raw(self, u):
        u = np.asarray(u, dtype=float)
        key = u.tobytes()
        if key not in self.cache:
            n = u[:NU]
            if (
                (n < 0).any()
                or not 500.0 <= u[NU] <= 1000.0
                or n[1] < self.ratio * n[0]
                or u[NU + 2] <= 0
            ):
                raise DomainError("outside the callable range")
            self.calls += 1
            y = np.array(_F(u)).ravel()
            if self.eps:
                seed = struct.unpack("<Q", hashlib.sha256(key + bytes([self.salt])).digest()[:8])[0]
                y = y * (1.0 + self.eps * np.random.default_rng(seed).uniform(-1, 1, y.size))
            self.cache[key] = y
        return self.cache[key]

    def _fd(self, u):
        base, total = self.raw(u), u[:NU].sum()
        typical = np.r_[np.full(NU, self.floor * total), 300.0, 1e5, 0.1]
        columns = []
        for i in range(u.size):
            moved = u.copy()
            moved[i] += self.delta * max(abs(u[i]), typical[i])
            columns.append((self.raw(moved) - base) / (moved[i] - u[i]))
        return np.array(columns).T

    def raw_jacobian(self, u):
        u = np.asarray(u, dtype=float)
        if self.method == "exact":
            return np.array(_J(u))
        if self.method == "fd":
            return self._fd(u)
        # Broyden's good update of the block's own Jacobian, in scaled inputs and outputs
        su = np.r_[np.ones(NU), 100.0, 1e5, 1.0]
        y = self.raw(u)
        if self._last is None:
            b = self._fd(u) if self.method == "secant" else np.zeros((y.size, u.size))
        else:
            u0, y0, b = self._last
            s = (u - u0) / su
            if s @ s > 0:
                b = b + np.outer(y - y0 - b @ (u - u0), s / su) / (s @ s)
        self._last = (u.copy(), y, b)
        return b

    # -- the projection: n_jc = f_jc (1 + a_c . lambda), sum_j A n_j = A n_in exactly --------
    def _lambda(self, f, n_in):
        flow = f[:NU] + f[NU + 2 : 2 * NU + 2]
        m = (A * flow) @ A.T
        b = A @ n_in
        scale = np.sqrt(np.where(np.diag(m) > 0, np.diag(m), 1.0))
        lam = (
            np.linalg.lstsq(m / np.outer(scale, scale), (b - A @ flow) / scale, rcond=1e-13)[0]
            / scale
        )
        self.defect = float(np.max(np.abs(b - A @ flow) / np.where(b > 0, b, 1.0)))
        return lam, m, scale

    def values(self, u):
        f = self.raw(u).copy()
        if self.project:
            lam, _, _ = self._lambda(f, u[:NU])
            factor = 1.0 + A.T @ lam
            f[:NU] *= factor
            f[NU + 2 : 2 * NU + 2] *= factor
        return f

    def jacobian(self, u):
        j = self.raw_jacobian(u)
        if not self.project:
            return j
        f = self.raw(u)
        lam, m, scale = self._lambda(f, u[:NU])
        factor = 1.0 + A.T @ lam
        one, two = slice(0, NU), slice(NU + 2, 2 * NU + 2)
        right = -(A * factor) @ (j[one] + j[two])
        right[:, :NU] += A
        dlam = np.linalg.lstsq(m / np.outer(scale, scale), (right.T / scale).T, rcond=1e-13)[0]
        dlam = (dlam.T / scale).T
        out = j.copy()
        for part in (one, two):
            out[part] = factor[:, None] * j[part] + f[part, None] * (A.T @ dlam)
        return out


NAMES = [
    *(f"m.{c}" for c in C),
    "m.T",
    *(f"r.{c}" for c in C),
    "r.T",
    "r.P",
    *(f"p.{c}" for c in C),
    "p.T",
    "p.P",
    *(f"y.{c}" for c in C),
    "closing",
    "V",
]
IX = {name: at for at, name in enumerate(NAMES)}
R0, P0 = IX["r.CO"], IX["p.CO"]
KEEP = np.array([1.0, 0.5, 0.1, 1.0, 1.0, 1.0])  # half of the water and most CO2 leave the recycle


def flowsheet(
    ext: External,
    purge: float,
    *,
    energy: str,
    balances: bool,
    tau: float,
    target=None,
    passes=3,
    allow=False,
    weigh=True,
):
    """Rows over `NAMES`. `energy`: `T` (the model's T, the duty Q is free) or `Q` (adiabatic: the
    duty is 0 and a common shift of the outlet temperatures is free). `balances`: the element rows
    in place of the model rows of five pivot components of the first outlet."""
    x, g = ca.SX.sym("x", len(NAMES)), ca.SX.sym("g", 2 * NU + 4)
    m, r, p, y = (x[IX[f"{s}.CO"] : IX[f"{s}.CO"] + NU] for s in "mrpy")
    tm, tr, tp, closing, v = (x[IX[s]] for s in ("m.T", "r.T", "p.T", "closing", "V"))

    def h(n, t):
        return ca.dot(n, HF + CP * (t - 298.15))

    shift, duty = (0.0, closing) if energy == "T" else (closing, 0.0)
    ty = 600.0 + 0.3 * (tr - 600.0)
    rows, kinds, names = [], [], []

    def add(name, value, kind):
        rows.append(value)
        kinds.append(kind)
        names.append(name)

    for k, c in enumerate(C):
        add(f"mix.{c}", m[k] - FEED[k] - y[k], "flow")
        add(f"rec.{c}", y[k] - (1.0 - purge) * KEEP[k] * r[k], "flow")
    add("mix.H", h(m, tm) - h(ca.DM(FEED), T_FEED) - h(y, ty), "heat")
    pivots = (0, 1, 3, 4, 5) if balances else ()  # A[:, pivots] is invertible
    for k, c in enumerate(C):
        if k not in pivots:
            add(f"ext.r.{c}", r[k] - g[k], "model_flow")
        add(f"ext.p.{c}", p[k] - g[NU + 2 + k], "model_flow")
    if balances:
        for e in range(len(A)):
            add(f"element.{e}", ca.dot(ca.DM(A[e]), r + p - m), "flow")
    add("ext.r.T", tr - g[NU] - shift, "model_T")
    add("ext.p.T", tp - g[2 * NU + 2] - shift, "model_T")
    add("ext.r.P", x[IX["r.P"]] - g[NU + 1], "model_P")
    add("ext.p.P", x[IX["p.P"]] - g[2 * NU + 3], "model_P")
    add("ext.H", duty + h(m, tm) - h(r, tr) - h(p, tp), "heat")
    add("spec", v - 1.0 if target is None else p[3] - target, "flow")
    f = ca.Function("R", [x, g], [ca.vertcat(*rows)])
    fx = ca.Function("Rx", [x, g], [ca.jacobian(ca.vertcat(*rows), x)])
    fg = ca.Function("Rg", [x, g], [ca.jacobian(ca.vertcat(*rows), g)])
    nominal = {"flow": 3.0, "heat": 1e5, "model_flow": 3.0, "model_T": 100.0, "model_P": 1e5}
    tol = {
        "flow": 3.1e-8,
        "heat": 1.01e-3,
        "model_flow": max(3.1e-8, tau * 3.0),
        "model_T": max(1e-6, tau * 600.0),
        "model_P": max(1e-2, tau * 20e5),
    }
    if weigh:  # a model row's scale grows with its tolerance (the design); else `allow`
        nominal |= {
            k: nominal[k] * tol[k] / t
            for k, t in (("model_flow", 3.1e-8), ("model_T", 1e-6), ("model_P", 1e-2))
        }
    pick = [*(IX[f"m.{c}"] for c in C), IX["m.T"]]

    def inputs(z):
        return np.r_[z[pick], P_IN, z[IX["V"]]]

    def residual(z):
        try:
            return Evaluation("ok", tuple(np.array(f(z, ext.values(inputs(z)))).ravel()))
        except DomainError as error:
            return Evaluation("invalid_trial_state", message=str(error))

    def jacobian(z):
        u = inputs(z)
        out, j = ext.values(u), ext.jacobian(u)
        full = np.zeros((j.shape[0], len(NAMES)))
        full[:, pick], full[:, IX["V"]] = j[:, : NU + 1], j[:, NU + 2]
        return sp.csc_matrix(np.array(fx(z, out)) + np.array(fg(z, out)) @ full)

    column = {n: 100.0 if n.endswith(".T") else 1e5 if n.endswith(".P") else 3.0 for n in NAMES}
    column |= {"closing": 1e5 if energy == "T" else 100.0, "V": 1.0}
    problem = Problem(
        tuple(NAMES),
        tuple(names),
        residual,
        jacobian,
        Scaling(column=column, row=dict(zip(names, (nominal[k] for k in kinds), strict=True))),
        dict(zip(names, (tol[k] for k in kinds), strict=True)),
        {n: 0.0 for n in NAMES if n[2:] in C},
    )
    z = np.zeros(len(NAMES))  # the start: `passes` passes round the loop from no recycle
    z[: NU + 1], z[IX["V"]] = np.r_[FEED, T_FEED], 1.0
    back = slice(IX["y.CO"], IX["y.CO"] + NU)
    for at_pass in range(passes):
        out = ext.values(inputs(z))
        z[R0 : R0 + NU + 2], z[P0 : P0 + NU + 2] = out[: NU + 2], out[NU + 2 :]
        if at_pass < passes - 1:
            z[back] = (1.0 - purge) * KEEP * z[R0 : R0 + NU]
            z[:NU] = FEED + z[back]
    allowance = {
        n: tol[k] / nominal[k] for n, k in zip(names, kinds, strict=True) if k.startswith("model")
    }
    _ALLOWED[id(problem)] = 0.5 * sum(a * a for a in allowance.values()) if allow else 0.0
    return problem, z


POLICY = SolvePolicy(policy_id="x27-prototype", residual_tolerances={}, scales={})


def _rejection(self, evaluation, alpha, merit):
    """The core's Armijo test with an allowance for the repeatability of the model rows: the merit
    of     residuals that are all at their tolerances. 0 is the core's own test."""
    reason, values = _CORE(self, evaluation, alpha, merit)
    if reason == "armijo":
        trial = self.problem.scaling.merit(values, self.problem.row_ids)
        bound = (1.0 - 2.0 * self.policy.armijo_c * alpha) * merit + _ALLOWED[id(self.problem)]
        if trial <= bound:
            return None, values
    return reason, values


_ALLOWED: dict[int, float] = {}
_CORE = newton._NewtonRun._rejection
newton._NewtonRun._rejection = _rejection


def solve(ext, purge, *, energy="Q", balances=True, tau=0.0, target=None, **more):
    problem, z = flowsheet(
        ext, purge, energy=energy, balances=balances, tau=tau, target=target, **more
    )
    found = solve_newton(problem, z, POLICY, trace=Trace())
    return found, problem


def unit_defect(x):
    """The largest element defect of the unit at x, in mol/s, and relative to the element's feed."""
    into = A @ x[:NU]
    d = np.abs(A @ (x[R0 : R0 + NU] + x[P0 : P0 + NU]) - into)
    return d.max(), (d / into).max()


def flow_error(x, star):
    at = [IX[n] for n in NAMES if n[2:] in C]
    return np.abs(x[at] - star[at]).max() / star[:NU].sum()


def line(label, ext, found, star):
    t = abs(found.x[IX["r.T"]] - star[IX["r.T"]])
    worst, relative = unit_defect(found.x)
    print(
        f"{label:<44} {found.outcome:<22} it {found.iterations:>3} calls {ext.calls:>4} "
        f"flow {flow_error(found.x, star):.1e} T {t:.1e} K  "
        f"element {worst:.1e} mol/s ({relative:.0e}) "
        f"min {found.x[[IX[n] for n in NAMES if n[2:] in C]].min():.1e}"
    )


def exact(purge):
    """The solution with the exact model, to roundoff."""
    found, _ = solve(External(), purge)
    assert found.converged, (purge, found.outcome, found.message)
    best = found.x
    problem, _ = flowsheet(External(), purge, energy="Q", balances=True, tau=0.0)
    for _ in range(3):
        best = best - np.linalg.solve(
            problem.jacobian(best).toarray(), np.array(problem.residual(best).values)
        )
    return best


def draws(label, purge, star, eps, method, number=20, **options):
    """`number` draws of the repeatability error: how many converge, the worst of each measure."""
    its, calls, flows, temps, elements, failed = [], [], [], [], [], 0
    for salt in range(number):
        ext = External(
            eps=eps,
            method=method,
            salt=salt,
            delta=options.get("delta", 2e-3),
            floor=options.get("floor", 1e-1),
            project=options.get("project", True),
        )
        rest = {k: v for k, v in options.items() if k not in ("delta", "floor", "project")}
        found, _ = solve(ext, purge, **rest)
        failed += not found.converged
        its.append(found.iterations)
        calls.append(ext.calls)
        flows.append(flow_error(found.x, star))
        elements.append(unit_defect(found.x)[0])
        temps.append(abs(found.x[IX["r.T"]] - star[IX["r.T"]]))
    print(
        f"{label:<46} ok {number - failed:>2}/{number} "
        f"it {np.median(its):>4.0f} calls {np.median(calls):>4.0f} "
        f"(max {max(calls)}) flow {max(flows):.1e} T {max(temps):.1e} K "
        f"element {max(elements):.1e} mol/s"
    )


def main():
    for purge in (0.5, 0.05, 0.005):
        star = exact(purge)
        print(
            f"\npurge {purge}: reactor feed / fresh feed "
            f"{star[:NU].sum() / FEED.sum():.2f}, outlet "
            f"{star[IX['r.T']]:.1f} K, shift {star[IX['closing']]:.2f} K"
        )
        for method in ("exact", "fd", "secant", "secant0"):
            ext = External(method=method, delta=1e-6)
            found, _ = solve(ext, purge)
            line(f"no error, {method}", ext, found, star)
        ext = External()
        found, _ = solve(ext, purge, tau=1e-7)
        line("no error, exact, tau 1e-7", ext, found, star)
        for eps in (1e-8, 1e-6, 1e-4):
            for method in ("exact", "fd", "secant", "secant0"):
                step = 2.0 * float(np.sqrt(eps))
                draws(f"eps {eps:.0e} {method}", purge, star, eps, method, tau=10 * eps, delta=step)
        print("  at eps 1e-6, finite differences:")
        common = {"tau": 1e-5, "delta": 2e-3}
        for label, options in {
            "kind tolerances (tau 0)": {"tau": 0.0},
            "tau 1e-5, kind scales": {"weigh": False},
            "tau 1e-5, kind scales, line-search allowance": {"weigh": False, "allow": True},
            "no projection, no element rows": {"balances": False, "project": False},
            "projection, no element rows": {"balances": False},
            "start of 1 pass": {"passes": 1},
        }.items():
            draws(label, purge, star, 1e-6, "fd", **(common | options))
        ext = External(eps=1e-6, method="fd")
        found, _ = solve(ext, purge, tau=1e-5, energy="T")
        print(
            f"  with the model's T and a free duty the adiabatic unit has a duty of "
            f"{found.x[IX['closing']]:.0f} W; the outlet is "
            f"{found.x[IX['r.T']] - star[IX['r.T']]:+.1f} K off"
        )
        for method in ("exact", "fd"):
            ext = External(eps=1e-6, method=method)
            found, _ = solve(ext, purge, tau=1e-5, target=1.02 * star[IX["p.H2"]])
            miss = found.x[IX["p.H2"]] / star[IX["p.H2"]] - 1.02
            print(
                f"  volume from a specification of H2, {method}: {found.outcome}, "
                f"it {found.iterations}, "
                f"calls {ext.calls}, V {found.x[IX['V']]:.4f}, target missed by {miss:.1e}"
            )
    ext = External(ratio=2.5)
    found, _ = solve(ext, 0.05)
    at = found.x[1] / found.x[0]
    print(
        "\nthe solution at purge 0.05 outside the callable range (H2O/CO below 2.5): "
        f"{found.outcome}, "
        f"it {found.iterations}, stopped at H2O/CO {at:.3f}"
    )
    print(
        "\nstep of the finite differences at purge 0.05, eps 1e-6, tau 1e-5; J error is the largest"
        " scaled entry"
    )
    star = exact(0.05)
    u = np.r_[star[: NU + 1], P_IN, 1.0]
    su = np.r_[np.full(NU, 3.0), 100.0, 1e5, 1.0]
    sy = np.r_[np.full(NU, 3.0), 100.0, 1e5, np.full(NU, 3.0), 100.0, 1e5]
    true = np.array(_J(u))
    print(f"largest scaled entry of the exact J {np.abs(true * su / sy[:, None]).max():.2f}")
    for floor in (1e-3, 1e-1):
        for delta in (1e-5, 1e-4, 1e-3, 1e-2, 5e-2):
            ext = External(eps=1e-6, method="fd", delta=delta, floor=floor)
            err = np.abs((ext._fd(u) - true) * su / sy[:, None]).max()
            draws(
                f"delta {delta:.0e} floor {floor:.0e}, J error {err:.1e}",
                0.05,
                star,
                1e-6,
                "fd",
                tau=1e-5,
                delta=delta,
                floor=floor,
            )


if __name__ == "__main__":
    main()
