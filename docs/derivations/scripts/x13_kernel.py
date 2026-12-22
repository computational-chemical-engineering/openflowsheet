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
from functools import partial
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
    res=lambda: mp.mpf(10) ** (2 - mp.mp.dps),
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
    res=lambda: 1e-14,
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


# -- exact structure (rational arithmetic) ---------------------------------------------------------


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
    """Section 2.3's set S+: i in the support, or some v in span R has v_i > 0 and v_j >= 0 for every  # noqa: E501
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


# -- the equilibrium at fixed (T, P) (section 2.4) -------------------------------------------------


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
        x[k] = (m[k][n] - sum(m[k][j] * x[j] for j in range(k + 1, n))) / m[k][k]
    return [v / c for v, c in zip(x, cs, strict=False)]


def cholesky(a, num):
    """The lower factor of a symmetric matrix, or None when it is not positive definite."""
    low = []
    for i, r in enumerate(a):
        row = []
        for j in range(i):
            row.append((r[j] - sum(x * y for x, y in zip(row, low[j], strict=False))) / low[j][j])
        d = r[i] - sum(x * x for x in row)
        if not d > 0:
            return None
        low.append([*row, num.sqrt(d)])
    return low


def chol_solve(low, y):
    x = []
    for r, v in zip(low, y, strict=True):
        x.append((v - sum(a * b for a, b in zip(r, x, strict=False))) / r[-1])
    for i in reversed(range(len(x))):
        x[i] = (x[i] - sum(low[j][i] * x[j] for j in range(i + 1, len(x)))) / low[i][i]
    return x


BASIS_SLACK = 10  # section 2.2: a basis is kept while n_i <= 10 n_e wherever B_ei is not zero
SPACER = 10  # section 2.4: a substitution step at least every tenth step
ARMIJO, REMOVE = 1e-4, 1e-12  # sufficient decrease; tau_beta of ADR 0064 D1


class NotConverged(ArithmeticError):  # noqa: N818
    """The typed outcome `reaction_equilibrium_not_converged(<stage>)`: no state is returned."""


class Balance:
    """The conserved amounts of one point: S+, and (B, b) for the basis of the largest current
    amounts, both exact. `inlets`: one list of doubles per inlet, summed as rationals. `reach`
    overrides S+ (derivatives with the zero pattern held)."""

    def __init__(self, face, inlets, conserved=None, reach=None, greedy=True):
        self.num, self.width = face.n, len(face.species)
        inlets = inlets if isinstance(inlets[0], list | tuple) else [inlets]
        self.feed = [sum((Fraction(q[i]) for q in inlets), Fraction(0)) for i in range(self.width)]
        rows = conserved or element_matrix(face.species)[1]
        sup = [i for i, a in enumerate(self.feed) if a > 0]
        self.act = reach or reachable(null_space(rows, self.width), sup, self.width)
        self.all = [[Fraction(r[i]) for i in self.act] for r in rows]
        self.fed = [self.feed[i] for i in self.act]
        self.atoms = element_matrix(face.species)[1]
        self.weight = [self.num.num(sum(r[i] for r in self.atoms)) for i in self.act]
        self.greedy, self.count = greedy, 0
        self.rebase([self.num.num(a) for a in self.fed])
        # the attainable bound of each species: a row with no negative entry bounds n_i <= b_e/B_ei
        self.cap = [self.num.num(sum(self.feed))] * len(self.act)
        for r in [*self.all, *self.exact]:
            if all(x >= 0 for x in r):
                v = self.num.num(
                    sum((x * a for x, a in zip(r, self.fed, strict=True)), Fraction(0))
                )
                self.cap = [
                    min(c, v / self.num.num(x)) if x else c
                    for c, x in zip(self.cap, r, strict=True)
                ]

    def rebase(self, n):
        order = sorted(range(len(n)), key=lambda i: (-n[i], i))
        self.exact, self.piv = rref(self.all, order)
        self.rows = [[self.num.num(x) for x in r] for r in self.exact]
        self.rhs = [
            self.num.num(sum((x * a for x, a in zip(r, self.fed, strict=True)), Fraction(0)))
            for r in self.exact
        ]
        self.count += 1

    def at(self, n):
        """(B, b), re-chosen when the current amounts no longer support the basis."""
        if self.greedy and any(
            x and n[i] > BASIS_SLACK * n[e]
            for r, e in zip(self.rows, self.piv, strict=True)
            for i, x in enumerate(r)
        ):
            self.rebase(n)
        return self.rows, self.rhs

    def project(self, lns, warm=None):
        """ln n of the point n_ip = a_ip exp(sum_e B_ei v_e) with sum_p B n_p = b: the minimiser of
        the strictly convex sum a exp(B'v) - v.b, by Newton with the closed-form step length
        min(1, 1/max t) of section 2.4 (every species' term then decreases by itself)."""
        num, nc = self.num, len(self.act)
        lns = [list(q) for q in lns]
        over = max((q[i] - num.log(self.cap[i])) / self.weight[i] for q in lns for i in range(nc))
        if over > 0:
            lns = [[v - over * w for v, w in zip(q, self.weight, strict=True)] for q in lns]
        small = num.sqrt(num.eps()) / 100
        for it in range(1, 2001):
            n = [sum(c) for c in zip(*([num.exp(v) for v in q] for q in lns), strict=True)]
            rows, rhs = self.at(n)
            res = [
                b - sum(x * a for x, a in zip(r, n, strict=True))
                for r, b in zip(rows, rhs, strict=True)
            ]
            mat = [
                [sum(x * y * a for x, y, a in zip(r, q, n, strict=True)) for q in rows]
                for r in rows
            ]
            v = linsolve(mat, res, num)
            t = [sum(r[i] * a for r, a in zip(rows, v, strict=True)) for i in range(nc)]
            top = max(t)
            w = 1 / top if top > 1 else 1
            lns = [[a + w * b for a, b in zip(q, t, strict=True)] for q in lns]
            if max(abs(x) for x in t) <= small:
                self.steps = it
                return lns
        raise NotConverged("balance")


def look(face, bal, t, p, lns, g, ideal):
    """Per phase n, n_tot, mu-bar, v; and G/RT on the least-Gibbs root of every phase."""
    num, out, gibbs, size = face.n, [], num0(face), num0(face)
    for q in lns:
        n = [num.exp(v) for v in q]
        tot = sum(n)
        full = [num0(face)] * bal.width
        for i, v in zip(bal.act, n, strict=True):
            full[i] = v
        f, _, vol = face.phase(t, p, full) if not ideal else (full, 0, None)
        lt = num.log(tot)
        mu = [a + v - lt + (0 if ideal else f[i]) for a, v, i in zip(g, q, bal.act, strict=True)]
        gibbs += sum(a * m for a, m in zip(n, mu, strict=True))
        size += sum(a * abs(m) for a, m in zip(n, mu, strict=True))
        out.append(SimpleNamespace(ln=q, n=n, tot=tot, mu=mu, v=vol, full=full, f=f))
        if vol is not None:  # the branch of the least root, held while Phi is differenced
            low = face.phase(t, p, full, "low")[2]
            out[-1].root = "low" if low == vol else "high"
    return SimpleNamespace(phases=out, G=gibbs, floor=num.res() * size)


def num0(face):
    return face.n.num(0)


def kernels(face, bal, t, p, z, ideal, force=False):
    """Per phase (q, Phi, solve): q = sqrt(n), Phi = d ln phi/dn (forward difference), `solve` with
    K = I + q Phi q by its Cholesky factor. None when some K is not positive definite, unless
    `force` (the control: Newton's direction where section 2.4 forbids it)."""
    num, out = face.n, []
    for ph in z.phases:
        nc = len(ph.n)
        q = [num.sqrt(a) for a in ph.n]
        phi = [[num.num(0)] * nc for _ in range(nc)]
        if not (ideal or face.ideal):
            d = num.step() * ph.tot
            for j in range(nc):
                up = list(ph.full)
                up[bal.act[j]] = up[bal.act[j]] + d
                fj = face.phase(t, p, up, ph.root)[0]
                for i in range(nc):
                    phi[i][j] = (fj[bal.act[i]] - ph.f[bal.act[i]]) / d
            phi = [[(phi[i][j] + phi[j][i]) / 2 for j in range(nc)] for i in range(nc)]
        mat = [
            [(1 if i == j else 0) + q[i] * phi[i][j] * q[j] for j in range(nc)] for i in range(nc)
        ]
        low = cholesky(mat, num)
        if low is None and not force:
            return None
        out.append((q, phi, partial(chol_solve, low) if low else partial(linsolve, mat, num=num)))
    return out


def weighted(ker, r):
    """(M-hat^-1 r)_i / n_i for M-hat = diag(1/n) + Phi: r_i - sum_j Phi_ij (M-hat^-1 r)_j."""
    q, phi, solve = ker
    y = solve([a * b for a, b in zip(q, r, strict=True)])
    dn = [a * b for a, b in zip(q, y, strict=True)]
    return [b - sum(x * v for x, v in zip(f, dn, strict=True)) for b, f in zip(r, phi, strict=True)]


def rand_step(bal, z, kers, num):
    """(2.2): (lambda, s, dn/n per phase)."""
    n = [sum(c) for c in zip(*(ph.n for ph in z.phases), strict=True)]
    rows, b = bal.at(n)
    ne, np_, nc = len(rows), len(z.phases), len(n)
    a = [[num.num(0)] * (ne + np_) for _ in range(ne + np_)]
    y = [v - sum(x * m for x, m in zip(r, n, strict=True)) for r, v in zip(rows, b, strict=True)]
    y += [num.num(0)] * np_
    for k, (ph, ker) in enumerate(zip(z.phases, kers, strict=True)):
        col = [[u * m for u, m in zip(weighted(ker, r), ph.n, strict=True)] for r in rows]
        for e in range(ne):
            for f in range(ne):
                a[e][f] += sum(x * v for x, v in zip(rows[e], col[f], strict=True))
            a[e][ne + k] = a[ne + k][e] = sum(x * v for x, v in zip(rows[e], ph.n, strict=True))
            y[e] += sum(v * m for v, m in zip(col[e], ph.mu, strict=True))
        y[ne + k] = sum(v * m for v, m in zip(ph.n, ph.mu, strict=True))
    x = linsolve(a, y, num)
    us = []
    for k, (ph, ker) in enumerate(zip(z.phases, kers, strict=True)):
        r = [sum(rows[e][i] * x[e] for e in range(ne)) - ph.mu[i] for i in range(nc)]
        us.append([x[ne + k] + v for v in weighted(ker, r)])
    return x[:ne], x[ne:], us


def slope(z, us):
    """dG/RT along dn = n u: at a feasible point it is - sum_p dn' H dn for a Newton direction."""
    return sum(
        n * u * m
        for ph, uu in zip(z.phases, us, strict=True)
        for n, u, m in zip(ph.n, uu, ph.mu, strict=True)
    )


def substitution(bal, z):
    """The minimiser n-bar of section 2.4's convex model at z, and D = sum n ln(n/n-bar) - n + n-bar
    >= 0, the model's decrease; the start of the inner solve keeps the basis species."""
    n = [sum(c) for c in zip(*(ph.n for ph in z.phases), strict=True)]
    rows, _ = bal.at(n)
    big = max(z.phases, key=lambda ph: ph.tot)
    lam = [big.mu[e] for e in bal.piv]
    shift = [sum(r[i] * v for r, v in zip(rows, lam, strict=True)) for i in range(len(n))]
    new = bal.project(
        [[a - m + s for a, m, s in zip(ph.ln, ph.mu, shift, strict=True)] for ph in z.phases]
    )
    num = bal.num
    gain = sum(
        a * (x - y) - a + num.exp(y)
        for ph, q in zip(z.phases, new, strict=True)
        for a, x, y in zip(ph.n, ph.ln, q, strict=True)
    )
    return new, gain


def descend(face, bal, t, p, lns, tol, ideal=False, newton=True, log=None):
    """Section 2.4's safeguarded iteration at a fixed number of slots, from any amounts > 0. Returns
    the state and its log: per step (kind, G/RT, floor of G, max |d ln n|, step length)."""
    num = face.n
    g = [face.g0(t)[i] + num.log(p / num.num(P0)) for i in bal.act]
    log = [] if log is None else log
    z = look(face, bal, t, p, bal.project(lns), g, ideal)
    since, last, strikes, kers = SPACER, None, 0, True
    for _ in range(400):
        if len(z.phases) > 1:
            small = [ph for ph in z.phases if ph.tot > REMOVE * sum(q.tot for q in z.phases)]
            a, b = z.phases[0], z.phases[-1]
            same = max(abs(x / a.tot - y / b.tot) for x, y in zip(a.n, b.n, strict=True)) < 1e-6
            if len(small) < len(z.phases) or (same and abs(a.v / b.v - 1) < 1e-6):
                keep = small[:1] if len(small) < len(z.phases) else [a]
                log.append(("slot removed", z.G, z.floor, 0, 0))
                z = look(face, bal, t, p, bal.project([keep[0].ln]), g, ideal)
                since, last = SPACER, None
        since += 1
        if newton and since <= SPACER and (kers := kernels(face, bal, t, p, z, ideal)):
            lam, _, us = rand_step(bal, z, kers, num)
            top, drop = max(abs(u) for q in us for u in q), -slope(z, us)
            if top <= 1:
                new = bal.project(
                    [
                        [a + u for a, u in zip(ph.ln, q, strict=True)]
                        for ph, q in zip(z.phases, us, strict=True)
                    ]
                )
                y = look(face, bal, t, p, new, g, ideal)
                log.append(("newton", y.G, y.floor, top, 1))
                if top <= tol:
                    y.lam, y.log, y.stable = lam, log, True
                    return y
                if drop > z.floor:
                    good = y.G <= z.G - num.num(ARMIJO) * drop + z.floor
                else:  # G no longer resolves the step: the step itself must contract
                    good = last is None or top <= last / 2
                    last = top
                    strikes += not good
                    if strikes > 3:
                        raise NotConverged("newton")
                if good:
                    z = y
                    continue
                log[-1] = ("newton refused", z.G, z.floor, top, 0)
        new, gain = substitution(bal, z)
        w = num.num(1)
        top = max(
            abs(a - b)
            for ph, q in zip(z.phases, new, strict=True)
            for a, b in zip(ph.ln, q, strict=True)
        )
        while True:
            trial = (
                new
                if w == 1
                else [
                    [num.log(a + w * (num.exp(v) - a)) for a, v in zip(ph.n, q, strict=True)]
                    for ph, q in zip(z.phases, new, strict=True)
                ]
            )
            y = look(face, bal, t, p, trial, g, ideal)
            if y.G <= z.G - num.num(ARMIJO) * w * gain + z.floor:
                break
            w = w / 2
            if w < 1e-12:
                raise NotConverged("substitution")
        log.append(("substitution", y.G, y.floor, top, w))
        z, since = y, 0
        if top <= (tol if not newton else 1000 * tol) and not (newton and kers):
            # stationary with Newton barred: a phase that is not locally stable (section 2.4 step 5)
            z.log, z.lam, z.stable = log, None, not newton
            return z
    raise NotConverged("steps")


def cap_start(bal):
    """Section 2.4's start: every species at its attainable bound over the number of species."""
    return [bal.num.log(c / len(bal.act)) for c in bal.cap]


def equilibrium(face, inlets, t, p, conserved=None, starts=None, reach=None, tol=None, slots=2):
    """Section 2.4's algorithm: the state of least Gibbs energy at (T, P). `inlets`: one list of
    doubles, or a list of them. `starts`: ln n over S+ per phase (default: `cap_start`, one phase);
    two phases skip the ideal stage. Phases are returned in the order of decreasing volume."""
    num = face.n
    bal = Balance(face, inlets, conserved, reach)
    starts, log, found = starts or [cap_start(bal)], [], None
    tol = tol or num.eps()
    if len(starts) == 1:
        z = descend(face, bal, t, p, starts, tol if face.ideal else num.num(1e-3), True, log=log)
        if not face.ideal:
            log.append(("stage", z.G, z.floor, 0, 0))
            z = look(face, bal, t, p, [ph.ln for ph in z.phases], _g(face, bal, t, p), False)
    else:
        z = descend(face, bal, t, p, starts, tol, log=log)
        found = True
    for _ in range(8):
        if face.ideal:
            break
        low = None
        if len(z.phases) < min(slots, len(bal.piv)):
            low = tm_min(face, z.phases[0].full, t, p)
        elif found:
            break
        if low is not None and low[0] < -1e-9:
            log.append(("slot opened", z.G, z.floor, 0, 0))
            z = descend(face, bal, t, p, open_slot(face, bal, t, p, z, low[1]), tol, log=log)
        elif found and not z.stable and slots > 1:
            raise NotConverged("stability")
        elif found:
            break
        else:
            z = descend(face, bal, t, p, [ph.ln for ph in z.phases], tol, log=log)
        found = True
    else:
        raise NotConverged("phases")
    phases = sorted(z.phases, key=lambda ph: 0 if ph.v is None else -ph.v)
    counts = {}
    for e in log:
        counts[e[0]] = counts.get(e[0], 0) + 1
    return SimpleNamespace(
        phases=[ph.full for ph in phases],
        ln=[ph.ln for ph in phases],
        active=bal.act,
        basis=bal.piv,
        balance=bal,
        state=z,
        lam=z.lam,
        counts=counts,
        log=log,
    )


def reference(face, inlets, t, p, conserved=None, reach=None, start=None, slots=2):
    """The state at the working precision of `face`, from the binary64 solution (or `start`)."""
    if start is None:
        f64 = Face(face.species, face.ideal, FL)
        f64.rec = face.rec
        start = equilibrium(f64, inlets, float(t), float(p), conserved, reach=reach, slots=slots).ln
    bal = Balance(face, inlets, conserved, reach)
    lns = [[face.n.num(v) for v in q] for q in start]
    z = descend(face, bal, t, p, lns, face.n.eps(), face.ideal)
    return SimpleNamespace(
        phases=[ph.full for ph in z.phases],
        ln=[ph.ln for ph in z.phases],
        active=bal.act,
        balance=bal,
        state=z,
        lam=z.lam,
        log=z.log,
    )


def _g(face, bal, t, p):
    return [face.g0(t)[i] + face.n.log(p / face.n.num(P0)) for i in bal.act]


def open_slot(face, bal, t, p, z, w):
    """A feasible split of the one phase z that lowers G: z - e W, e W with e halved from half of
    the most that z can give; e exists because dG/de = RT tm(W) < 0 at e = 0."""
    num, ph = face.n, z.phases[0]
    w = [w[i] for i in bal.act]
    e = min(a / b for a, b in zip(ph.n, w, strict=True) if b) / 2
    for _ in range(60):
        two = [
            [num.log(a - e * b) for a, b in zip(ph.n, w, strict=True)],
            [num.log(e * b) for b in w],
        ]
        if look(face, bal, t, p, two, _g(face, bal, t, p), False).G < z.G:
            return two
        e = e / 2
    raise NotConverged("split")


# -- specified enthalpy and derivatives (section 2.5) ----------------------------------------------


def flow_enthalpy(face, z, t, p):
    return sum(face.enthalpy(t, p, ph.full) for ph in z.phases)


def tangent(face, bal, z, t, p):
    """(2.4): the derivative of the state z in its inputs. Returns f(dn_I, dH, dP) -> (dn per
    phase over S+, dT); with dH None the temperature is held (the system at T, P)."""
    num, nc = face.n, len(bal.act)
    rows, _ = bal.at([sum(c) for c in zip(*(ph.n for ph in z.phases), strict=True)])
    ne, np_, rt = len(rows), len(z.phases), face.r * t
    size = ne + np_ + 1
    a = [[num.num(0)] * size for _ in range(size)]
    parts, cp, hp = [], num.num(0), num.num(0)
    for k, (ph, ker) in enumerate(zip(z.phases, kernels(face, bal, t, p, z, False), strict=True)):

        def flow(t_, p_, n, root=ph.root):
            return face.enthalpy(t_, p_, n, root), sum(n) * face.phase(t_, p_, n, root)[2]

        h0, v0 = flow(t, p, ph.full)
        d, hb, vb = num.step() * ph.tot, [], []
        for j in bal.act:
            up = list(ph.full)
            up[j] = up[j] + d
            h1, v1 = flow(t, p, up)
            hb.append((h1 - h0) / d)
            vb.append((v1 - v0) / d / rt)
        cp += (flow(t * (1 + num.step()), p, ph.full)[0] - h0) / (t * num.step())
        hp += (flow(t, p * (1 + num.step()), ph.full)[0] - h0) / (p * num.step())
        inv = lambda r, ker=ker, ph=ph: [u * m for u, m in zip(weighted(ker, r), ph.n, strict=True)]  # noqa: E731
        col, mh = [inv(r) for r in rows], inv(hb)
        for e in range(ne):
            for f in range(ne):
                a[e][f] += _dot(rows[e], col[f])
            a[e][ne + k] = a[ne + k][e] = _dot(rows[e], ph.n)
            a[e][-1] -= _dot(rows[e], mh)
            a[-1][e] -= _dot(rows[e], mh)
        a[ne + k][-1] = a[-1][ne + k] = -_dot(ph.n, hb)
        a[-1][-1] += _dot(hb, mh)
        parts.append((ph, inv, hb, vb))
    a[-1][-1] += rt * t * cp

    def solve(dn, dh, dp=0):
        y = [_dot(r, [dn[i] for i in bal.act]) for r in rows]
        y += [_dot(ph.n, vb) * dp for ph, _, _, vb in parts]
        y.append(num.num(0) if dh is None else hp * dp - dh)
        for _, inv, hb, vb in parts:
            mv = inv([v * dp for v in vb])
            y = [u + _dot(r, mv) for u, r in zip(y, rows, strict=False)] + y[ne:]
            y[-1] -= _dot(hb, mv)
        if dh is None:
            x = [*linsolve([r[:-1] for r in a[:-1]], y[:-1], num), num.num(0)]
        else:
            x = linsolve(a, y, num)
        out = []
        for k, (ph, inv, hb, vb) in enumerate(parts):
            src = [
                sum(rows[e][i] * x[e] for e in range(ne)) - hb[i] * x[-1] - vb[i] * dp
                for i in range(nc)
            ]
            out.append([x[ne + k] * m + v for m, v in zip(ph.n, inv(src), strict=True)])
        return out, -rt * t * x[-1]

    return solve


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b, strict=True))


def at_enthalpy(face, inlets, h, p, start, conserved=None, bounds=(200.0, 1000.0)):
    """The state at (H, P): the root of the non-decreasing H(T) of the least-Gibbs states, by
    Newton inside a bracket. A bracket that closes on a jump gives the lever-rule mixture of the two
    states at its ends (section 2.5). Returns (T, phases, evaluations, jump)."""
    (lo, hi), t, ends = bounds, start, {}
    for it in range(1, 201):
        eq = equilibrium(face, inlets, t, p, conserved)
        gap = flow_enthalpy(face, eq.state, t, p) - h
        lo, hi = (lo, t) if gap > 0 else (t, hi)
        ends[gap > 0] = (gap, eq)
        dt = -gap * tangent(face, eq.balance, eq.state, t, p)([0.0] * len(face.species), 1.0)[1]
        if abs(dt) <= 1e-12 * t:
            return t, eq.phases, it, False
        if hi - lo <= 1e-12 * t and len(ends) == 2:
            (g1, a), (g0, b) = ends[True], ends[False]
            w = -g0 / (g1 - g0)
            mix = [[w * x for x in q] for q in a.phases] + [
                [(1 - w) * x for x in q] for q in b.phases
            ]
            return t, mix, it, True
        t = t + dt if lo < t + dt < hi else (lo + hi) / 2
    raise NotConverged("enthalpy")


def reference_at_enthalpy(face, inlets, h, p, t, start, reach=None, conserved=None):
    """`at_enthalpy` at the working precision, by Newton from a state near the solution."""
    bal, lns = Balance(face, inlets, conserved, reach), [[face.n.num(v) for v in q] for q in start]
    for _ in range(40):
        z = descend(face, bal, t, p, lns, face.n.eps())
        lns = [ph.ln for ph in z.phases]
        unit = tangent(face, bal, z, t, p)([face.n.num(0)] * bal.width, face.n.num(1))[1]
        dt = (h - flow_enthalpy(face, z, t, p)) * unit
        if abs(dt) <= 100 * face.n.eps() * t:
            return SimpleNamespace(
                t=t, phases=[q.full for q in z.phases], ln=lns, state=z, balance=bal
            )
        t = t + dt
    raise NotConverged("enthalpy")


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
