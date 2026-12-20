"""F6GAP-S probes (diagnostics, not gate evidence): the facts of F6GAP-rulings.md section 1.

Run from the worktree root, serial, thread pins 1 (sys.path gets src, tests/f4, tests/f5, scripts):
    LINE07_CORES=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
    PATH=<main>/.venv/bin:$PATH PYTHONPATH=src .claude/skills/line07/run.sh f6gap-probe2 \
    python docs/derivations/scripts/f6gap_probe.py

GAP-1: the delegating pure-fluid methods' own `Tsat`(P) and dTsat/dP, both phases at (Tsat, P),
against the S05 and S07 references; the provider's answer outside its Tsat domain; central
differences of Tsat(P) and of the lever point's enthalpy flow. GAP-2: wilson-ig-v2's `s` with
present-component n-derivatives at a zero amount (refused today); PS round trips at a trace
amount; the FD floor of the PS rows there. Prints one line per fact and a final SUMMARY line.
Imports `src` (it measures the implementation).
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [
    str(ROOT / "src"),
    str(ROOT / "tests" / "f4"),
    str(ROOT / "tests" / "f5"),
    str(ROOT / "scripts"),
]

from compose_support import composed  # noqa: E402

from openflowsheet.compiled import EvaluationContext  # noqa: E402
from openflowsheet.material.point_eval import evaluate_state  # noqa: E402
from openflowsheet.material.state import EvaluationState  # noqa: E402
from openflowsheet.methods.delegated_face import DelegatedProvider, delegated_face  # noqa: E402
from openflowsheet.phase.flash import delegated_flash, flash  # noqa: E402
from openflowsheet.phase.types import FlashBasis  # noqa: E402
from openflowsheet.thermo import PropertyRequest  # noqa: E402

S05 = json.loads((ROOT / "docs/derivations/scripts/s05_reference.json").read_text())
S07 = json.loads((ROOT / "docs/derivations/scripts/s07_reference.json").read_text())
TP = (("T", "temperature"), ("P", "pressure"))
PS = (("s", "entropy_flow"), ("P", "pressure"))


def ctx(provider, identifier):
    return EvaluationContext(identifier, provider.describe().data_sha256)


def tsat(provider, identifier, p):
    lo = provider.describe().domain["T"][0]
    found = evaluate_state(provider, "LIQUID", (1.0,), lo, p, ("Tsat",), ctx(provider, identifier))
    if isinstance(found, str):
        return None, None, found
    return float(found.values["Tsat"]), float(found.derivatives["Tsat"]["P"]), None


def phases(provider, identifier, t, p, comp):
    out = {}
    for fam in ("LIQUID", "VAPOR"):
        f = evaluate_state(
            provider, fam, (1.0,), t, p, ("h", "s", f"lnphi_{comp}"), ctx(provider, identifier)
        )
        if isinstance(f, str):
            f = evaluate_state(provider, fam, (1.0,), t, p, ("h", "s"), ctx(provider, identifier))
        if isinstance(f, str):
            out[fam] = f
            continue
        out[fam] = {k: float(v) for k, v in f.values.items()}
    return out


def gap1(identifier, comp, states, reference):
    provider = composed(identifier)
    print(
        f"GAP1 {identifier} components {provider.describe().components} T-domain {provider.describe().domain['T']}"  # noqa: E501
    )
    for p in states:
        t, slope, refused = tsat(provider, identifier, p)
        if refused:
            print(f"GAP1 {identifier} P {p!r}: Tsat refused: {refused[:160]}")
            continue
        ref = reference.get(p)
        rel = abs(t - ref[0]) / ref[0] if ref else None
        rel_s = abs(slope - ref[1]) / abs(ref[1]) if ref and ref[1] else None
        ph = phases(provider, identifier, t, p, comp)
        line = f"GAP1 {identifier} P {p!r}: Tsat {t!r} K dTsat/dP {slope!r}"
        if ref:
            line += f" | ref {ref[0]!r} rel {rel:.3e}" + (
                f" slope rel {rel_s:.3e}" if rel_s is not None else ""
            )
        print(line)
        if all(isinstance(v, dict) for v in ph.values()):
            liq, vap = ph["LIQUID"], ph["VAPOR"]
            lat = vap["h"] - liq["h"]
            dg = (lat - t * (vap["s"] - liq["s"])) / (8.314462618 * t)
            k = f"lnphi_{comp}"
            dl = vap[k] - liq[k] if k in liq and k in vap else float("nan")
            print(
                f"GAP1   h_L {liq['h']!r} h_V {vap['h']!r} J/mol latent {lat!r}; (g_V-g_L)/RT {dg:.3e}; "  # noqa: E501
                f"lnphi_V-lnphi_L {dl:.3e}"
            )
        else:
            print(f"GAP1   phases at Tsat: {ph}")
        # central differences of Tsat(P), relative steps 1e-4..1e-7
        for r in (1e-4, 1e-5, 1e-6, 1e-7):
            hi, _, e1 = tsat(provider, identifier, p * (1 + r))
            lo, _, e2 = tsat(provider, identifier, p * (1 - r))
            if e1 or e2:
                print(f"GAP1   FD r {r:g}: refused")
                continue
            fd = (hi - lo) / (2 * p * r)
            print(f"GAP1   FD dTsat/dP r {r:g}: {fd!r} rel {abs(fd - slope) / abs(slope):.3e}")


def wilson():
    identifier = "composed.wilson-ig-v2"
    provider = composed(identifier)
    comps = provider.describe().components
    basis = FlashBasis((0.03204, 0.04607, 0.018015))
    face = delegated_face(provider)
    c = ctx(provider, identifier)
    print(f"GAP2 components {comps}")
    z0 = (0.4, 0.0, 0.6)
    state = EvaluationState(z0, 380.0, 5e4)
    for derivs in (("T", "P", "n_CH3OH", "n_H2O"), ("T", "P", "n_C2H5OH"), ("T", "P")):
        r = provider.evaluate_phase(PropertyRequest(state, "VAPOR", ("s",), derivs), c)
        print(
            f"GAP2 s at z {z0} 380 K 5e4 Pa VAPOR derivs {derivs}: {r.status} {(r.message or '')[:80]}"  # noqa: E501
        )
    description = provider.describe_method()

    def total_s(z, t, p):
        _, found = delegated_flash((*z, t, p), TP, "method", DelegatedProvider(face), basis)
        s_total = 0.0
        for slot in found.slots:
            req = PropertyRequest(EvaluationState(slot.n, t, p), slot.model, ("s",), ("T", "P"))
            res = provider.evaluate_phase(req, c)
            assert res.status == "ok", res.message
            s_total += sum(slot.n) * res.values["s"]
            for a, comp in zip(slot.n, comps, strict=True):
                s_total += a * description.entropy_shifts.get(comp, 0.0)
        return s_total, [s.model for s in found.slots], [tuple(s.n) for s in found.slots]

    for label, t0, p in (
        ("Z1 vapour", 380.0, 5e4),
        ("Z2 two-phase", 360.0, 9e4),
        ("Z2b", 357.0, 9e4),
    ):
        s0, models, amounts = total_s(z0, t0, p)
        print(f"GAP2 {label}: TP at z {z0} {t0} K {p} Pa: phases {models} S {s0!r} W/K")
        for trace in (1e-12, 1e-300):
            zt = (0.4, trace, 0.6)
            try:
                res = flash((*zt, s0, p), PS, "method", provider, basis)
            except Exception as error:  # noqa: BLE001
                print(f"GAP2   PS at trace {trace:g}: {type(error).__name__}: {str(error)[:120]}")
                continue
            print(
                f"GAP2   PS at trace {trace:g} with the zero state's S: T {res.temperature!r} "
                f"rel to T0 {abs(res.temperature - t0) / t0:.3e}; signature {[x.family for x in res.signature]}; "  # noqa: E501
                f"dT row {[f'{v:.6e}' for v in res.temperature_row]}"
            )
            if trace == 1e-300:
                fd_floor(res, zt, s0, p, provider, basis)
        try:
            flash((*z0, s0, p), PS, "method", provider, basis)
            print(f"GAP2   PS at z {z0}: served")
        except Exception as error:  # noqa: BLE001
            print(f"GAP2   PS at z {z0}: {type(error).__name__} {getattr(error, 'coded', '')}")
    for label, t_in, p_in, p_out in (("GP-M1", 370.0, 4e4, 5e4), ("GP-M2", 375.0, 1.5e5, 9e4)):
        s_in, models, _ = total_s(z0, t_in, p_in)
        try:
            res = flash((0.4, 1e-300, 0.6, s_in, p_out), PS, "method", provider, basis)
            print(
                f"GAP2 {label} isentropic outlet (trace 1e-300): T {res.temperature!r} K signature "
                f"{[x.family for x in res.signature]} amounts {[tuple(x.n) for x in res.phases]}"
            )
        except Exception as error:  # noqa: BLE001
            print(f"GAP2 {label} isentropic outlet: {type(error).__name__}: {str(error)[:120]}")


def fd_floor(res, z, s, p, provider, basis):
    inputs = [*z, s, p]
    names = ["n_CH3OH", "n_C2H5OH", "n_H2O", "S", "P"]
    for j in (0, 2, 3, 4):
        for r in (1e-5, 1e-6):
            step = abs(inputs[j]) * r
            up, dn = list(inputs), list(inputs)
            up[j] += step
            dn[j] -= step
            hi = flash(tuple(up), PS, "method", provider, basis)
            lo = flash(tuple(dn), PS, "method", provider, basis)
            fd = (hi.temperature - lo.temperature) / (2 * step)
            an = res.temperature_row[j]
            print(
                f"GAP2     FD dT/d{names[j]} r {r:g}: fd {fd:.9e} analytic {an:.9e} "
                f"rel {abs(fd - an) / abs(an) if an else math.nan:.3e}"
            )


def gap1_columns(identifier, p, beta):
    """The P column of the C = 1 lever point's enthalpy flow at fixed beta and n = 1: analytic
    n[(1-b)(h_L,T t' + h_L,P) + b(h_V,T t' + h_V,P)] against central differences of re-evaluated points."""  # noqa: E501
    provider = composed(identifier)
    c = ctx(provider, identifier)

    def flow(pp):
        t, slope, _ = tsat(provider, identifier, pp)
        out, d = 0.0, 0.0
        for fam, w in (("LIQUID", 1.0 - beta), ("VAPOR", beta)):
            f = evaluate_state(provider, fam, (1.0,), t, pp, ("h",), c)
            out += w * float(f.values["h"])
            d += w * (float(f.derivatives["h"]["T"]) * slope + float(f.derivatives["h"]["P"]))
        return out, d

    h0, an = flow(p)
    for r in (1e-4, 1e-5, 1e-6):
        fd = (flow(p * (1 + r))[0] - flow(p * (1 - r))[0]) / (2 * p * r)
        print(
            f"GAP1 {identifier} P {p!r} beta {beta}: dH/dP analytic {an!r} FD r {r:g} {fd!r} rel {abs(fd - an) / abs(an):.3e}"  # noqa: E501
        )


def gap2_amounts():
    identifier = "composed.wilson-ig-v2"
    provider = composed(identifier)
    basis = FlashBasis((0.03204, 0.04607, 0.018015))
    for z0, t0, p in (((0.4, 0.0, 0.6), 357.0, 9e4), ((0.4, 0.0, 0.6), 355.0, 9e4)):
        tp = flash((*z0, t0, p), TP, "method", provider, basis)
        face = delegated_face(provider)
        cc = ctx(provider, identifier)
        description = provider.describe_method()
        s_total = 0.0
        _, found = delegated_flash((*z0, t0, p), TP, "method", DelegatedProvider(face), basis)
        for slot in found.slots:
            res = provider.evaluate_phase(
                PropertyRequest(EvaluationState(slot.n, t0, p), slot.model, ("s",), ("T", "P")), cc
            )
            s_total += sum(slot.n) * res.values["s"]
            for a, comp in zip(slot.n, provider.describe().components, strict=True):
                s_total += a * description.entropy_shifts.get(comp, 0.0)
        ps = flash((0.4, 1e-300, 0.6, s_total, p), PS, "method", provider, basis)
        worst = 0.0
        for a, b in zip(tp.phases, ps.phases, strict=True):
            for x, y in zip(a.n, b.n, strict=True):
                worst = max(worst, abs(x - y))
        print(
            f"GAP2 two-phase round trip at {t0} K {p} Pa: TP signature {[x.family for x in tp.signature]} "  # noqa: E501
            f"PS signature {[x.family for x in ps.signature]} T rel {abs(ps.temperature - t0) / t0:.3e} "  # noqa: E501
            f"worst |dn_p,c| {worst:.3e} mol/s; TP amounts {[tuple(x.n) for x in tp.phases]}"
        )


if __name__ == "__main__":
    water_ref = {
        101325.0: (float(S05["tsat"]["101325"]["Tsat"]), float(S05["tsat"]["101325"]["dTsat_dP"])),
        1.0e6: (float(S05["tsat"]["1.0e6"]["Tsat"]), float(S05["tsat"]["1.0e6"]["dTsat_dP"])),
        932203.5636282015: (450.0, 1.0 / float(S05["saturation"]["450"]["dPsat_dT"])),
    }
    gap1(
        "composed.iapws95-v1",
        "H2O",
        (1.0e4, 101325.0, 1.0e6, 932203.5636282015, 500.0, 22050000.0, 22064000.0, 2.3e7),
        water_ref,
    )
    r134a = S07["fluids"]["R134a"]["tsat"]["tsat_mid"]
    try:
        gap1(
            "composed.coolprop-heos-v1",
            "R134a",
            (2.0e5, 327353.0, 1.0e6, 4.2e6),
            {327353.0: (float(r134a["Tsat"]), None)},
        )
    except Exception as error:  # noqa: BLE001
        print(f"GAP1 coolprop: {type(error).__name__}: {str(error)[:160]}")
    wilson()
    for ident, pp in (
        ("composed.iapws95-v1", 101325.0),
        ("composed.iapws95-v1", 1.0e4),
        ("composed.coolprop-heos-v1", 2.0e5),
    ):
        for b in (0.0, 0.25, 1.0):
            gap1_columns(ident, pp, b)
    gap2_amounts()
    print("SUMMARY f6gap_probe done")
