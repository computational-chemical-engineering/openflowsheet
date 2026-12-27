"""Runs the registered dynamic cases on IDAS and measures its distance from the references.

IDAS is reached through CasADi (`casadi.integrator("...", "idas", ...)`), the project's pinned
backend: nothing to install. It reads `tx_reference.json` (the expectations) and `tx_cases.py` (the
rows) and writes `tx_idas_probe.json`, the measured floors that `TX-registration.md` quotes. The
numbers are one platform's (R3): `--check` re-measures and asserts the registered inequalities, it
does not compare bytes.

    python3 docs/derivations/scripts/tx_idas_probe.py          # measure and write
    python3 docs/derivations/scripts/tx_idas_probe.py --check  # measure and judge; 1 on a miss

How a case runs: one integrator per segment between discontinuities, restarted from the consistent
state after each; columns weighted with reltol = rtol and abstol_q = rtol s_q; an event is the root
of g(y_IDAS(T)) in the segment's end time T, so CasADi's own event option is not used.
"""

from __future__ import annotations

import json
import math
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import casadi as ca
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import tx_cases as tx  # noqa: E402

REF = json.loads((HERE / "tx_reference.json").read_text(encoding="utf-8"))
OUT = HERE / "tx_idas_probe.json"
RTOLS = (1e-4, 1e-6, 1e-8, 1e-10)
C_TOL = float(REF["criterion"]["C"])
CLOSURE = 1e-10
RESTART_AT = {
    "TX-1": 1000.0,
    "TX-2": 500.0,
    "TX-3": 100.0,
    "TX-4": 1000.0,
    "TX-6": 400.0,
    "TX-7": 100.0,
    "TX-9": 1000.0,
    "TX-7B": 100.0,
    "TX-9B": 1000.0,
}


def _exp(x: Any) -> Any:
    return ca.exp(x) if isinstance(x, ca.SX) else math.exp(x)


OPS = tx.Ops(n=float, exp=_exp)


class Runner:
    def __init__(self, case: tx.Case, rtol: float, ledger: bool = False) -> None:
        self.case, self.rtol, self.ledger = case, rtol, ledger
        self.n, self.nd = len(case.columns), case.nd
        self.scale = np.array([float(case.scales[c]) for c in case.columns])
        self.steps = 0
        y = ca.SX.sym("v", self.n)
        terms = tx.fluxes(case.id, OPS, 0.0, [y[i] for i in range(self.n)], dict(case.reg0))
        self.terms = [c for c, _ in terms] if ledger else []

    def symbols(self, reg: dict[str, int]) -> tuple[ca.SX, ca.SX, ca.SX]:
        t, v = ca.SX.sym("t"), ca.SX.sym("v", self.n)
        return t, v, ca.vertcat(*self.case.rows(OPS, t, [v[i] for i in range(self.n)], reg))

    def consistent(self, t0: float, v: np.ndarray, reg: dict[str, int]) -> np.ndarray:
        v, nd = np.array(v, float), self.nd
        if nd == self.n:
            return v
        t, y, f = self.symbols(reg)
        newton = ca.Function("g", [t, y], [f[nd:], ca.jacobian(f[nd:], y[nd:])])
        for _ in range(50):
            r, j = newton(t0, v)
            dz = np.linalg.solve(np.array(j), -np.array(r).ravel())
            v[nd:] += dz
            if np.max(np.abs(dz) / self.scale[nd:]) < 1e-13:
                break
        return v

    def advance(
        self,
        ta: float,
        v: np.ndarray,
        led: np.ndarray,
        touts: list[float],
        reg: dict[str, int],
        count: bool = True,
    ) -> tuple[np.ndarray, np.ndarray]:
        """Columns and ledger integrals at `touts`, starting afresh (order 1) at (ta, v)."""
        t, y, f = self.symbols(reg)
        nd, k = self.nd, len(self.terms)
        extra = ca.SX.sym("i", k)
        flux = (
            [w for _, w in tx.fluxes(self.case.id, OPS, t, [y[i] for i in range(self.n)], reg)]
            if k
            else []
        )
        ode = ca.vertcat(f[:nd], *flux)
        dae = {"t": t, "x": ca.vertcat(y[:nd], extra), "ode": ode}
        if nd < self.n:
            dae |= {"z": y[nd:], "alg": f[nd:]}
        slope = np.array(ca.Function("f", [t, y], [ode])(ta, v)).ravel()
        weights = [*self.scale[:nd], *(self.scale[c] for c in self.terms), *self.scale[nd:]]
        opts = {
            "reltol": self.rtol,
            "abstolv": [self.rtol * float(w) for w in weights],
            "max_num_steps": 200000,
            # IDACalcIC re-solves z at fixed x; an empty volume (TX-5) has no equation for T
            "calc_ic": bool(nd == self.n or v[0] != 0.0),
            "init_xdot": [float(x) for x in slope],
        }
        if not opts["calc_ic"]:
            opts["step0"] = 1e-3  # s; dg/dT is proportional to the content, zero at the start
        run = ca.integrator("idas_run", "idas", dae, ta, touts, opts)
        x0 = np.concatenate([v[:nd], led])
        try:
            res = run(x0=x0, z0=v[nd:]) if nd < self.n else run(x0=x0)
        except RuntimeError as exc:
            where = f"{self.case.id} rtol {self.rtol:g} from t = {ta}"
            raise SystemExit(
                f"tx_idas_probe: IDAS failed, {where}: {str(exc).splitlines()[-1]}"
            ) from exc
        if count:
            self.steps += int(run.stats()["nsteps"])
        x = np.array(res["xf"])
        z = np.array(res["zf"]) if nd < self.n else np.zeros((0, len(touts)))
        return np.vstack([x[:nd], z]), x[nd:]

    def run(self, restart_at: float | None = None) -> dict[str, Any]:
        case, ref = self.case, REF["cases"][self.case.id]
        reg, t = dict(case.reg0), 0.0
        v = self.consistent(0.0, np.array([float(ref["grid"]["0"][c]) for c in case.columns]), reg)
        led, start = np.zeros(len(self.terms)), v.copy()
        out, times = {0.0: v}, []
        stops = sorted(float(x) for x in ref["grid"])
        breaks = {float(b): a for b, a in case.breaks} | ({restart_at: {}} if restart_at else {})
        due = [(e["id"], float(e["t"])) for e in ref["events"]]
        while t < stops[-1]:
            end = min(x for x in [*breaks, stops[-1]] if x > t)
            if due and due[0][1] < end:
                eid, t_ref = due.pop(0)
                event = next(x for x in case.events if x.id == eid)
                pts = [x for x in stops if t < x < t_ref]
                hit, y, led = self.locate(event, t, v, led, pts, t_ref, end, reg)
                out |= {x: y[:, i] for i, x in enumerate(pts)}
                t, v = hit, y[:, -1]
                times.append(hit)
                reg |= event.assign
                if event.empty:  # Q1.R8: dormant until the refill, which starts from the seed
                    t = max(breaks)
                    out |= {x: np.array([0.0, 0.0, np.nan]) for x in stops if hit < x <= t}
                    reg |= breaks[t]
                    v = np.array([0.0, 0.0, 420.0])
                else:
                    v = self.consistent(t, v, reg)
                continue
            pts = [x for x in stops if t < x <= end]
            pts += [] if pts and pts[-1] == end else [end]
            y, i_all = self.advance(t, v, led, pts, reg)
            out |= {x: y[:, i] for i, x in enumerate(pts)}
            t, v, led = end, y[:, -1], i_all[:, -1]
            if t in breaks and t < stops[-1]:
                reg |= breaks[t]
                v = self.consistent(t, v, reg)
        res = {"grid": {x: out[x] for x in stops}, "events": times, "steps": self.steps}
        if self.terms:
            net, gross = np.zeros(self.nd), np.abs(start[: self.nd]) + np.abs(v[: self.nd])
            for c, w in zip(self.terms, led, strict=True):
                net[c] += w
                gross[c] += abs(w)
            res["closure"] = max(abs(v[c] - start[c] - net[c]) / gross[c] for c in set(self.terms))
        return res

    def locate(
        self,
        event: tx.Event,
        t: float,
        v: np.ndarray,
        led: np.ndarray,
        pts: list[float],
        t_ref: float,
        end: float,
        reg: dict[str, int],
    ) -> tuple[float, np.ndarray, np.ndarray]:
        """Illinois on the end time in a bracket of half a per cent of the segment around t_ref."""

        def g(x: float) -> float:
            y = self.advance(t, v, led, [x], reg, count=False)[0][:, 0]
            val = float(self.case.g(OPS, x, list(y), reg, event.id))  # type: ignore[misc]
            return val if event.direction == "rising" else -val

        lo, hi = t_ref - 0.005 * (t_ref - t), min(t_ref + 0.005 * (t_ref - t), end)
        glo, ghi, side = g(lo), g(hi), 0
        if not glo < 0 < ghi:
            raise SystemExit(
                f"{self.case.id} {event.id}: IDAS has no crossing within 0.5 % of the segment"
            )
        mid = hi
        for _ in range(80):
            mid = hi - ghi * (hi - lo) / (ghi - glo)
            gm = g(mid)
            if gm == 0 or hi - lo < 1e-13 * hi:
                break
            if gm < 0:
                lo, glo, ghi, side = mid, gm, ghi / 2 if side == 1 else ghi, 1
            else:
                hi, ghi, glo, side = mid, gm, glo / 2 if side == -1 else glo, -1
        y, i_all = self.advance(t, v, led, [*pts, mid], reg)
        return mid, y, i_all[:, -1]


def errors(case: tx.Case, res: dict[str, Any], other: Callable[[float], np.ndarray]) -> float:
    scale = np.array([float(case.scales[c]) for c in case.columns])
    return max(float(np.nanmax(np.abs(y - other(t)) / scale)) for t, y in res["grid"].items())


def reference(case: tx.Case) -> Callable[[float], np.ndarray]:
    grid = {float(t): row for t, row in REF["cases"][case.id]["grid"].items()}
    return lambda t: np.array(
        [np.nan if grid[t][c] is None else float(grid[t][c]) for c in case.columns]
    )


def cosimulated(rtol: float) -> dict[str, Any]:
    """TX-8: IDAS integrates the tank between exchanges; the child is its closed form."""
    d = tx.numbers(tx.TX8_DATA, OPS)
    ref = REF["cases"]["TX-8"]["grid"]
    temp, jacket, steps, worst, t = d.T_0, d.T_j0, 0, 0.0, 0.0
    x, q = ca.SX.sym("U"), ca.SX.sym("q")
    dae = {"x": x, "p": q, "ode": d.Fc * (d.T_in - d.T_ref - x / d.mc) + q}
    run = ca.integrator(
        "tank", "idas", dae, 0.0, d.H, {"reltol": rtol, "abstol": rtol * 1e8, "calc_ic": True}
    )
    u = d.mc * (temp - d.T_ref)
    for i in range(int(d.t_end / d.H)):
        eq = temp + d.q_h / d.UA
        new = eq + (jacket - eq) * math.exp(-d.UA * d.H / d.C_j)
        mean = d.q_h - d.C_j * (new - jacket) / d.H
        u = float(run(x0=u, p=mean)["xf"])
        steps += int(run.stats()["nsteps"])
        temp, jacket, t = d.T_ref + u / d.mc, new, (i + 1) * d.H
        if f"{t:g}" in ref:
            row = ref[f"{t:g}"]
            worst = max(
                worst, abs(temp - float(row["T"])) / 100, abs(jacket - float(row["T_j"])) / 100
            )
    return {"E_over_rtol": round(worst / rtol, 3), "steps": steps}


def measure() -> dict[str, Any]:
    out: dict[str, Any] = {}
    for cid, case in tx.CASES.items():
        ref_events = REF["cases"][cid]["events"]
        rows = {}
        for rtol in RTOLS:
            has_ledger = cid in ("TX-1", "TX-4", "TX-6", "TX-9", "TX-9B")
            res = Runner(case, rtol).run()
            row = {
                "E_over_rtol": round(errors(case, res, reference(case)) / rtol, 3),
                "steps": res["steps"],
                "event_error_s": [
                    float(f"{t - float(e['t']):.2e}")
                    for t, e in zip(res["events"], ref_events, strict=True)
                ],
                "event_error_over_tau_e_rtol": [
                    round(abs(t - float(e["t"])) / float(e["tau_e"]) / rtol, 3)
                    for t, e in zip(res["events"], ref_events, strict=True)
                ],
            }
            if has_ledger:
                row["ledger_closure"] = float(
                    f"{Runner(case, rtol, ledger=True).run()['closure']:.2e}"
                )
            if cid in RESTART_AT:
                again = Runner(case, rtol).run(restart_at=RESTART_AT[cid])
                row["cold_restart_over_rtol"] = round(
                    errors(case, again, lambda t, base=res: base["grid"][t]) / rtol, 3
                )
            rows[f"{rtol:g}"] = row
        out[cid] = rows
    out["TX-8"] = {f"{rtol:g}": cosimulated(rtol) for rtol in RTOLS}
    return out


def judge(measured: dict[str, Any]) -> list[str]:
    misses = []
    for cid, rows in measured.items():
        for rtol, row in rows.items():
            if row["E_over_rtol"] > C_TOL:
                misses.append(f"{cid} rtol {rtol}: E = {row['E_over_rtol']} rtol")
            misses += [
                f"{cid} rtol {rtol}: event {i} off by {x} tau_e rtol"
                for i, x in enumerate(row.get("event_error_over_tau_e_rtol", []))
                if x > C_TOL
            ]
            if row.get("ledger_closure", 0.0) > CLOSURE:
                misses.append(f"{cid} rtol {rtol}: ledger closure {row['ledger_closure']}")
            if row.get("cold_restart_over_rtol", 0.0) > C_TOL:
                misses.append(
                    f"{cid} rtol {rtol}: cold restart {row['cold_restart_over_rtol']} rtol"
                )
    return misses


def main(argv: list[str]) -> int:
    measured = measure()
    misses = judge(measured)
    flat = [row for rows in measured.values() for row in rows.values()]
    worst = {
        "E_over_rtol": max(r["E_over_rtol"] for r in flat),
        "event_error_over_tau_e_rtol": max(
            x for r in flat for x in r.get("event_error_over_tau_e_rtol", [0.0])
        ),
        "ledger_closure": max(r.get("ledger_closure", 0.0) for r in flat),
        "cold_restart_over_rtol": max(r.get("cold_restart_over_rtol", 0.0) for r in flat),
    }
    print(f"tx_idas_probe: {'PASS' if not misses else 'FAIL'} worst {worst}")
    for m in misses:
        print("  " + m)
    if "--check" not in argv:
        doc = {
            "format": "tx-idas-probe-v1",
            "class": "R3: one platform's measurements, never expectations",
            "integrator": {
                "via": f"casadi {ca.__version__}",
                "solver": "idas",
                "sundials": "CasADi's vendored 2.6 line, patched",
            },
            "worst": worst,
            "cases": measured,
        }
        OUT.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    return 1 if misses else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
