"""X13: the reference model of `x13_reference.py` (docs/derivations/X13-spec.md sections 2 to 5).

Two faces over the same component data: the ideal gas (`ideal=True`) and Peng-Robinson with the
constants of X08 registration section 2 (k_ij = 0). Everything is generic in the arithmetic (`Num`):
`MP` is mpmath at the caller's precision, `FL` binary64, so the algorithm the specification
prescribes is run in both and its double-precision floor is measured, not assumed. Nothing here
imports `openflowsheet`.
"""

from __future__ import annotations

import math
from fractions import Fraction
from types import SimpleNamespace

import mpmath as mp

MP = SimpleNamespace(
    num=lambda x: mp.mpf(x.numerator) / x.denominator if isinstance(x, Fraction) else mp.mpf(x),
    exp=mp.exp,
    log=mp.log,
    sqrt=mp.sqrt,
    cos=mp.cos,
    acos=mp.acos,
    eps=lambda: mp.mpf(10) ** (8 - mp.mp.dps),
    pi=lambda: +mp.pi,
    step=lambda: mp.mpf(10) ** (-mp.mp.dps // 2),
    cbrt=mp.cbrt,
)
FL = SimpleNamespace(
    num=float,
    exp=math.exp,
    log=math.log,
    sqrt=math.sqrt,
    cos=math.cos,
    acos=math.acos,
    eps=lambda: 1e-12,
    pi=lambda: math.pi,
    step=lambda: 1e-6,
    cbrt=lambda x: x ** (1 / 3),
)

R, T0, P0 = 8.31446261815324, 298.15, 1.0e5
OMEGA_A, OMEGA_B, KAPPA = 0.45724, 0.07780, (0.37464, 1.54226, 0.26992)

#: id: elements, M kg/mol, T_c K, P_c Pa, omega, NASA TM-4513 low range a1..a7 (the literals of
#: Cantera 3.2.0 nasa_gas.yaml, sha256 4de6199d...67e4db). T_c, P_c, omega, M: benchmarks/l01 and m01;  # noqa: E501
#: CO: Lemmon and Span (2006), J. Chem. Eng. Data 51, 785.
DATA = {
    "H2": (
        {"H": 2},
        0.00201588,
        33.145,
        1296400.0,
        -0.219,
        "2.34433112 7.98052075e-03 -1.9478151e-05 2.01572094e-08 -7.37611761e-12 -917.935173 0.683010238",  # noqa: E501
    ),
    "N2": (
        {"N": 2},
        0.0280134,
        126.192,
        3395800.0,
        0.0372,
        "3.53100528 -1.23660987e-04 -5.02999437e-07 2.43530612e-09 -1.40881235e-12 -1046.97628 2.96747468",  # noqa: E501
    ),
    "NH3": (
        {"N": 1, "H": 3},
        0.01703052,
        405.56,
        11363400.0,
        0.256,
        "4.30177808 -4.7712733e-03 2.19341619e-05 -2.29856489e-08 8.28992268e-12 -6748.06394 -0.690644393",  # noqa: E501
    ),
    "CO": (
        {"C": 1, "O": 1},
        0.0280101,
        132.86,
        3494000.0,
        0.0497,
        "3.57953347 -6.1035368e-04 1.01681433e-06 9.07005884e-10 -9.04424499e-13 -1.4344086e+04 3.50840928",  # noqa: E501
    ),
    "CO2": (
        {"C": 1, "O": 2},
        0.0440095,
        304.1282,
        7377300.0,
        0.22394,
        "2.35677352 8.98459677e-03 -7.12356269e-06 2.45919022e-09 -1.43699548e-13 -4.83719697e+04 9.90105222",  # noqa: E501
    ),
    "H2O": (
        {"H": 2, "O": 1},
        0.01801528,
        647.096,
        22064000.0,
        0.3443,
        "4.19864056 -2.0364341e-03 6.52040211e-06 -5.48797062e-09 1.77197817e-12 -3.02937267e+04 -0.849032208",  # noqa: E501
    ),
    "CH4": (
        {"C": 1, "H": 4},
        0.01604246,
        190.564,
        4599200.0,
        0.01142,
        "5.14987613 -0.0136709788 4.91800599e-05 -4.84743026e-08 1.66693956e-11 -1.02466476e+04 -4.64130376",  # noqa: E501
    ),
    "O2": (
        {"O": 2},
        0.0319988,
        154.581,
        5043000.0,
        0.0222,
        "3.78245636 -2.99673415e-03 9.847302e-06 -9.68129508e-09 3.24372836e-12 -1063.94356 3.65767573",  # noqa: E501
    ),
    "Ar": (
        {"Ar": 1},
        0.039948,
        150.687,
        4863000.0,
        -0.00219,
        "2.5 0.0 0.0 0.0 0.0 -745.375 4.37967491",
    ),
}
ELEMENTAL = ("H2", "N2", "O2", "Ar")


def record(c):
    """The registered record of c: b_k (cp_ig_poly4_theta), h (J/mol, 2 decimals; elements 0) and s
    (J/(mol K), 4 decimals) at (T0, P0), evaluated from a1..a7."""
    a = [mp.mpf(x) for x in DATA[c][5].split()]
    t = mp.mpf("298.15")
    r = mp.mpf("8.31446261815324")
    h = r * (sum(a[k] * t ** (k + 1) / (k + 1) for k in range(5)) + a[5])
    s = r * (a[0] * mp.log(t) + sum(a[k] * t**k / k for k in range(1, 5)) + a[6])
    b = [float(mp.nstr(a[k] * mp.mpf(1000) ** k, 17)) for k in range(5)]
    return {
        "b": b,
        "h": 0.0 if c in ELEMENTAL else float(mp.nstr(mp.nint(h * 100) / 100, 17)),
        "s": float(mp.nstr(mp.nint(s * 10000) / 10000, 17)),
        "h_polynomial": h,
        "s_polynomial": s,
    }


RECORDS = {c: record(c) for c in DATA}


class Face:
    """h_ig, s_ig at P0, ln phi, departures of one fluid phase over `species`."""

    def __init__(self, species, ideal=False, num=MP):
        self.species, self.ideal, self.n = tuple(species), ideal, num
        q = num.num
        self.m = [q(DATA[c][1]) for c in species]
        self.tc = [q(DATA[c][2]) for c in species]
        self.pc = [q(DATA[c][3]) for c in species]
        w = [q(DATA[c][4]) for c in species]
        self.k = [q(KAPPA[0]) + q(KAPPA[1]) * x - q(KAPPA[2]) * x * x for x in w]
        self.r = q(R)
        self.ra = [
            num.sqrt(q(OMEGA_A) * self.r**2 * t * t / p)
            for t, p in zip(self.tc, self.pc, strict=False)
        ]  # noqa: E501
        self.b = [q(OMEGA_B) * self.r * t / p for t, p in zip(self.tc, self.pc, strict=False)]
        self.rec = [RECORDS[c] for c in species]

    def pure(self, t):
        """[(h_i, s_i, cp_i)] of the ideal gases on ELEMENTAL-ref-v1, J/mol and J/(mol K), at P0."""
        q, out = self.n.num, []
        th, th0 = t / q(1000.0), q(T0) / q(1000.0)
        for rec in self.rec:
            b = [q(x) for x in rec["b"]]
            h = sum(b[k] * (th ** (k + 1) - th0 ** (k + 1)) / (k + 1) for k in range(5))
            s = b[0] * self.n.log(t / q(T0)) + sum(b[k] * (th**k - th0**k) / k for k in range(1, 5))
            cp = sum(b[k] * th**k for k in range(5))
            out.append((q(rec["h"]) + 1000 * self.r * h, q(rec["s"]) + self.r * s, self.r * cp))
        return out

    def g0(self, t):
        """g_i(T, P0)/RT of the ideal gases."""
        return [(h - t * s) / (self.r * t) for h, s, _ in self.pure(t)]

    def roots(self, t, p, x):
        num, r = self.n, self.r
        sq = [
            a * (1 + k * (1 - num.sqrt(t / tc)))
            for a, k, tc in zip(self.ra, self.k, self.tc, strict=False)
        ]  # noqa: E501
        ds = [
            -a * k / (2 * num.sqrt(t * tc))
            for a, k, tc in zip(self.ra, self.k, self.tc, strict=False)
        ]  # noqa: E501
        s, d, b = (sum(u * v for u, v in zip(x, w, strict=False)) for w in (sq, ds, self.b))
        aa, bb = s * s * p / (r * t) ** 2, b * p / (r * t)
        c2, c1, c0 = bb - 1, aa - 3 * bb * bb - 2 * bb, -(aa * bb - bb * bb - bb**3)
        q_, m = (c2 * c2 - 3 * c1) / 9, (2 * c2**3 - 9 * c2 * c1 + 27 * c0) / 54
        if m * m < q_**3:
            th = num.acos(m / num.sqrt(q_**3))
            zs = [
                -2 * num.sqrt(q_) * num.cos((th + 2 * k * num.pi()) / 3) - c2 / 3 for k in range(3)
            ]
        else:
            e = num.cbrt(abs(m) + num.sqrt(m * m - q_**3))
            e = -e if m > 0 else e
            zs = [e + (q_ / e if e else 0) - c2 / 3]
        for _ in range(3):
            zs = [z - (((z + c2) * z + c1) * z + c0) / ((3 * z + 2 * c2) * z + c1) for z in zs]
        return sorted(z for z in zs if z > bb), sq, s, d, b, aa, bb

    def phase(self, t, p, n, root="min"):
        """(ln phi_i, h_dep J/mol, v m3/mol) at amounts n; root: 'min' (least Gibbs), 'low', 'high'."""  # noqa: E501
        num, r = self.n, self.r
        tot = sum(n)
        if self.ideal:
            return [0 * tot] * len(n), 0 * tot, r * t / p
        x = [a / tot for a in n]
        zs, sq, s, d, b, aa, bb = self.roots(t, p, x)
        w2 = num.sqrt(num.num(2))
        found = []
        for z in {"min": zs, "low": zs[:1], "high": zs[-1:]}[root]:
            lg = num.log((z + (1 + w2) * bb) / (z + (1 - w2) * bb))
            f = [
                bi / b * (z - 1) - num.log(z - bb) - aa / (2 * w2 * bb) * (2 * si / s - bi / b) * lg
                for bi, si in zip(self.b, sq, strict=False)
            ]
            h = r * t * (z - 1) + (2 * t * s * d - s * s) / (2 * w2 * b) * lg
            found.append((sum(a * g for a, g in zip(x, f, strict=False)), f, h, z * r * t / p))
        _, f, h, v = min(found, key=lambda e: e[0])
        return f, h, v

    def enthalpy(self, t, p, n, root="min"):
        return (
            sum(a * h for a, (h, _, _) in zip(n, self.pure(t), strict=False))
            + sum(n) * self.phase(t, p, n, root)[1]
        )

    def solve_t(self, p, n, h_flow, guess):
        """T of the single phase n at (H, P): Newton with the ideal-gas cp plus a secant tail."""
        t = guess
        c = sum(a * e[2] for a, e in zip(n, self.pure(t), strict=False))
        prev = None
        for _ in range(200):
            f = self.enthalpy(t, p, n) - h_flow
            if prev and prev[0] != t and prev[1] != f:
                c = (f - prev[1]) / (t - prev[0])
            prev, dt = (t, f), -f / c
            t = t + dt
            if abs(dt) <= self.n.eps() * t:
                return t
        raise ArithmeticError("solve_t")


# -- exact structure (rational arithmetic) ----------------------------------------------------------  # noqa: E501


def rref(rows, order):
    """(rows, pivots): the reduced row echelon form of rational `rows`, pivots taken in `order`."""
    m, piv = [[Fraction(x) for x in r] for r in rows], []
    for c in order:
        k = next((i for i in range(len(piv), len(m)) if m[i][c]), None)
        if k is None:
            continue
        i = len(piv)
        m[i], m[k] = m[k], m[i]
        m[i] = [x / m[i][c] for x in m[i]]
        for j in range(len(m)):
            if j != i and m[j][c]:
                m[j] = [a - m[j][c] * b for a, b in zip(m[j], m[i], strict=False)]
        piv.append(c)
    return m[: len(piv)], piv


def null_space(rows, width):
    m, piv = rref(rows, range(width))
    out = []
    for free in (c for c in range(width) if c not in piv):
        v = [Fraction(0)] * width
        v[free] = Fraction(1)
        for r, c in zip(m, piv, strict=False):
            v[c] = -r[free]
        out.append(v)
    return out


def element_matrix(species):
    es = sorted({e for c in species for e in DATA[c][0]})
    return es, [[DATA[c][0].get(e, 0) for c in species] for e in es]


def reachable(reactions, support, width):
    """Section 2.3's set S+: i in the support, or some v in span R has v_i > 0 and v_j >= 0 for every
    j outside the support (Fourier-Motzkin elimination over the extents, exact)."""  # noqa: E501
    out = set(support)
    for i in (c for c in range(width) if c not in support):
        # rows (a, c): a.y + c >= 0
        rows = [([r[j] for r in reactions], Fraction(0)) for j in range(width) if j not in support]
        rows.append(([r[i] for r in reactions], Fraction(-1)))
        for k in range(len(reactions)):
            pos, neg = [r for r in rows if r[0][k] > 0], [r for r in rows if r[0][k] < 0]
            rows = [r for r in rows if r[0][k] == 0] + [
                (
                    [a / p[0][k] - b / q[0][k] for a, b in zip(p[0], q[0], strict=False)],
                    p[1] / p[0][k] - q[1] / q[0][k],
                )
                for p in pos
                for q in neg
            ]
        if all(c >= 0 for _, c in rows):
            out.add(i)
    return sorted(out)


# -- the equilibrium at a fixed phase set (section 2.4) -----------------------------------------------  # noqa: E501


def linsolve(a, y, num):
    """Gaussian elimination, partial pivoting, after row and column equilibration."""
    n = len(y)
    rs = [max(abs(x) for x in r) for r in a]
    m = [[x / s for x in r] + [v / s] for r, v, s in zip(a, y, rs, strict=False)]
    cs = [max(abs(m[i][j]) for i in range(n)) for j in range(n)]
    m = [[r[j] / cs[j] for j in range(n)] + [r[n]] for r in m]
    for k in range(n):
        p = max(range(k, n), key=lambda i: abs(m[i][k]))
        m[k], m[p] = m[p], m[k]
        for i in range(k + 1, n):
            f = m[i][k] / m[k][k]
            m[i] = [u - f * v for u, v in zip(m[i], m[k], strict=False)]
    x = [num.num(0)] * n
    for k in reversed(range(n)):
        x[k] = (m[k][n] - sum(m[k][j] * x[j] for j in range(k + 1, n))) / m[k][k] if k < n else 0
    return [v / c for v, c in zip(x, cs, strict=False)]


#: Steps without d ln phi / dn before Newton (section 2.4): the step matrix is then positive definite.  # noqa: E501
SUBSTITUTIONS = 8


def _element_bounds(rows, feed, num):
    return [
        (
            r,
            num.num(
                sum((Fraction(x) * Fraction(a) for x, a in zip(r, feed, strict=False)), Fraction(0))
            ),
        )  # noqa: E501
        for r in rows
    ]


def equilibrium(face, feed, t, p, conserved=None, phases=("min",), start=None, plain=False):
    """Minimum Gibbs energy at (T, P) of `feed` (doubles, mol/s) over the reactions that conserve
    `conserved` (rows over the species; default the element matrix). Returns amounts per phase, the
    component potentials, S+, the basis and iteration counts. `plain`: the element rows themselves
    with b summed in the working arithmetic (the control the specification rejects)."""
    num, width = face.n, len(face.species)
    rows = conserved or element_matrix(face.species)[1]
    sup = [i for i, a in enumerate(feed) if a > 0]
    act = reachable(null_space(rows, width), sup, width)
    order = sorted(act, key=lambda i: (-feed[i], i))
    basis, piv = rref([[r[i] if i in act else 0 for i in range(width)] for r in rows], order)
    if plain:
        basis = [r for r in rows if any(r[i] for i in act)]
        b = [sum(num.num(r[i]) * num.num(feed[i]) for i in range(width)) for r in basis]
    else:
        b = [
            num.num(sum((r[i] * Fraction(feed[i]) for i in range(width)), Fraction(0)))
            for r in basis
        ]
    bm = [[num.num(r[i]) for i in act] for r in basis]
    g = [v + num.log(p / num.num(P0)) for v in face.g0(t)]
    g = [g[i] for i in act]
    ne, nc, tot = len(basis), len(act), num.num(sum(feed))
    if start:
        ln = [list(q) for q in start]
    else:
        # each species starts at its attainable bound over nc: a row with no negative entry over S+
        # bounds n_i <= b_e / B_ei. From tot/nc a trace element costs one step per e-fold.
        cap = [tot] * nc
        for r, v in (
            [] if plain else [*zip(basis, b, strict=False), *_element_bounds(rows, feed, num)]
        ):  # noqa: E501
            if all(r[i] >= 0 for i in act):
                cap = [
                    min(c, v / num.num(r[i])) if r[i] else c for c, i in zip(cap, act, strict=False)
                ]  # noqa: E501
        ln = [[num.log(c / nc) for c in cap] for _ in phases]
    counts = {"ideal": 0, "substitution": 0, "newton": 0}
    for stage in ("substitution", "newton") if start else ("ideal", "substitution", "newton"):
        for _ in range(SUBSTITUTIONS if stage == "substitution" else 200):
            amounts, minv, mu = [], [], []
            for q, root in zip(ln, phases, strict=False):
                n = [num.exp(v) for v in q]
                s = sum(n)
                full = [num.num(0)] * width
                for i, v in zip(act, n, strict=False):
                    full[i] = v
                f, _, _ = (
                    face.phase(t, p, full, root)
                    if stage != "ideal"
                    else ([num.num(0)] * width, 0, 0)
                )
                mu.append([a + v - num.log(s) + f[i] for a, v, i in zip(g, q, act, strict=False)])
                if stage != "newton" or face.ideal:
                    minv.append(
                        [[n[i] if i == j else num.num(0) for j in range(nc)] for i in range(nc)]
                    )
                else:  # M-hat = diag(1/n) + d ln phi / dn, by a forward difference
                    d, m = num.step() * s, [[num.num(0)] * nc for _ in range(nc)]
                    for j in range(nc):
                        up = list(full)
                        up[act[j]] = up[act[j]] + d
                        fj = face.phase(t, p, up, root)[0]
                        for i in range(nc):
                            # scaled by n: symmetric, bounded for traces
                            m[i][j] = (1 if i == j else 0) + n[j] * (fj[act[i]] - f[act[i]]) / d
                    inv = [
                        linsolve(m, [num.num(1 if i == j else 0) for i in range(nc)], num)
                        for j in range(nc)
                    ]
                    minv.append([[n[i] * inv[j][i] for j in range(nc)] for i in range(nc)])
                amounts.append(n)
            np_ = len(phases)
            a = [[num.num(0)] * (ne + np_) for _ in range(ne + np_)]
            y = [num.num(0)] * (ne + np_)
            for e in range(ne):
                y[e] = b[e] - sum(bm[e][i] * n[i] for n in amounts for i in range(nc))
            half = [
                [
                    [sum(mv[i][j] * bm[e][j] for j in range(nc)) for i in range(nc)]
                    for e in range(ne)
                ]
                for mv in minv
            ]
            for k, n in enumerate(amounts):
                mm = [sum(minv[k][i][j] * mu[k][j] for j in range(nc)) for i in range(nc)]
                for e in range(ne):
                    for f_ in range(ne):
                        a[e][f_] += sum(bm[e][i] * half[k][f_][i] for i in range(nc))
                    a[e][ne + k] = a[ne + k][e] = sum(bm[e][i] * n[i] for i in range(nc))
                    y[e] += sum(bm[e][i] * mm[i] for i in range(nc))
                y[ne + k] = sum(n[i] * mu[k][i] for i in range(nc))
            z = linsolve(a, y, num)
            lam, worst, cut = z[:ne], 0, num.num(1)
            steps = []
            for k, n in enumerate(amounts):
                r_ = [sum(bm[e][i] * lam[e] for e in range(ne)) - mu[k][i] for i in range(nc)]
                dl = [
                    z[ne + k] + sum(minv[k][i][j] * r_[j] for j in range(nc)) / n[i]
                    for i in range(nc)
                ]
                steps.append(dl)
                lt = num.log(sum(n))
                for v, q in zip(dl, ln[k], strict=False):
                    worst = max(worst, abs(v))
                    if q - lt > -18.420681:  # NASA RP-1311 eq. 3.1
                        cut = min(cut, 2 / max(5 * abs(z[ne + k]), abs(v), num.num(2)))
                    elif v > 0 and v != z[ne + k]:  # eq. 3.2: a trace species may grow to x = 1e-4
                        cut = min(cut, abs((lt - q - num.num(9.2103404)) / (v - z[ne + k])))
            ln = [
                [q + cut * v for q, v in zip(qs, dl, strict=False)]
                for qs, dl in zip(ln, steps, strict=False)
            ]  # noqa: E501
            counts[stage] += 1
            if worst <= (num.eps() if stage == "newton" else num.num(1e-3)):
                break
        else:
            if stage == "substitution":
                continue
            raise ArithmeticError("equilibrium did not converge")
    out = []
    for q in ln:
        full = [num.num(0)] * width
        for i, v in zip(act, q, strict=False):
            full[i] = num.exp(v)
        out.append(full)
    return SimpleNamespace(
        phases=out, ln=ln, active=act, basis=piv, rows=basis, b=b, lam=lam, counts=counts
    )


def total(eq):
    return [sum(c) for c in zip(*eq.phases, strict=False)]


def affinities(face, n, t, p, reactions, root="min"):
    """ln(Q/K) per reaction, exact where every species of the reaction is present."""
    num = face.n
    f = face.phase(t, p, n, root)[0]
    s = sum(n)
    g = face.g0(t)
    mu = [
        None if a <= 0 else gi + num.log(a / s) + fi + num.log(p / num.num(P0))
        for a, gi, fi in zip(n, g, f, strict=False)
    ]
    return [sum(num.num(v) * mu[i] for i, v in enumerate(r) if v) for r in reactions]


def tm_min(face, n, t, p, root="min"):
    """The least non-trivial tm* over the F5 starts (Wilson both ways, near-pure), by successive
    substitution on the least-Gibbs root (binary64 is enough for a sign); None: all trivial."""
    act = [i for i, a in enumerate(n) if a > 0]
    s = sum(n)
    x = [a / s for a in n]
    fx = face.phase(t, p, n, root)[0]
    v0 = face.phase(t, p, n, root)[2]
    d = {i: face.n.log(x[i]) + fx[i] for i in act}
    k = {
        i: face.pc[i]
        / p
        * face.n.exp(
            face.n.num(5.373) * (1 + face.n.num(DATA[face.species[i]][4])) * (1 - face.tc[i] / t)
        )
        for i in act
    }
    starts = [
        [x[i] * k[i] if i in k else 0 for i in range(len(n))],
        [x[i] / k[i] if i in k else 0 for i in range(len(n))],
    ]
    starts += [
        [(1 if i == j else face.n.num(1e-10)) if i in k else 0 for i in range(len(n))] for j in act
    ]
    best = None
    for w in starts:
        for _ in range(3000):
            f = face.phase(t, p, w)[0]
            new = [face.n.exp(d[i] - f[i]) if i in k else 0 for i in range(len(n))]
            gap = max(abs(a / b - 1) for a, b in zip(new, w, strict=False) if b)
            w = new
            if gap < 1e-13 or gap < 100 * face.n.eps():
                break
        sw = sum(w)
        far = (
            max(abs(a / sw - b) for a, b in zip(w, x, strict=False)) > 1e-5
            or abs(face.phase(t, p, w)[2] / v0 - 1) > 1e-5
        )
        tm = 1 - sw
        if far and (best is None or tm < best[0]):
            best = (tm, [a / sw for a in w])
    return best
