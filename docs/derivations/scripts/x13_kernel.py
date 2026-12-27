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
#: Invented isomers C5H12 (round numbers): Tc, Pc, omega; cp/R = b0 + b1 T/1000; h, s.
SYNTHETIC = {
    "IsoA": (
        {"C": 5, "H": 12},
        0.072,
        470.0,
        3.4e6,
        0.25,
        [1.5, 45.0, 0.0, 0.0, 0.0],
        -147000.0,
        350.0,
    ),  # noqa: E501
    "IsoB": (
        {"C": 5, "H": 12},
        0.072,
        434.0,
        3.2e6,
        0.20,
        [1.5, 45.0, 0.0, 0.0, 0.0],
        -168000.0,
        306.0,
    ),  # noqa: E501
}


def record(c):
    """The registered record of c: b_k (cp_ig_poly4_theta), h (J/mol, 2 decimals; elements 0) and s
    (J/(mol K), 4 decimals) at (T0, P0), evaluated from a1..a7. b_k is the exact decimal
    a_(k+1) 1000^k, rounded once to binary64, as in M01, L01 and S10 (X13-spec 13.5)."""
    a = [mp.mpf(x) for x in DATA[c][5].split()]
    t = mp.mpf("298.15")
    r = mp.mpf("8.31446261815324")
    h = r * (sum(a[k] * t ** (k + 1) / (k + 1) for k in range(5)) + a[5])
    s = r * (a[0] * mp.log(t) + sum(a[k] * t**k / k for k in range(1, 5)) + a[6])
    b = [float(Fraction(x) * 1000**k) for k, x in enumerate(DATA[c][5].split()[:5])]
    return {
        "b": b,
        "h": 0.0 if c in ELEMENTAL else float(mp.nstr(mp.nint(h * 100) / 100, 17)),
        "s": float(mp.nstr(mp.nint(s * 10000) / 10000, 17)),
        "h_polynomial": h,
        "s_polynomial": s,
    }


RECORDS = {c: record(c) for c in DATA}
MODEL = {c: v[:5] for c, v in (DATA | SYNTHETIC).items()}  # elements, M, T_c, P_c, omega
RECORDS |= {c: {"b": v[5], "h": v[6], "s": v[7]} for c, v in SYNTHETIC.items()}


class Face:
    """h_ig, s_ig at P0, ln phi, departures of one fluid phase over `species`."""

    def __init__(self, species, ideal=False, num=MP, kij=None):
        """`kij`: {(i, j): k_ij} by component id, both orders; None is k_ij = 0."""
        self.species, self.ideal, self.n, self.kij = tuple(species), ideal, num, kij
        q = num.num
        self.m = [q(MODEL[c][1]) for c in species]
        self.tc = [q(MODEL[c][2]) for c in species]
        self.pc = [q(MODEL[c][3]) for c in species]
        w = [q(MODEL[c][4]) for c in species]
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
        am, tda, share = s * s, 2 * t * s * d, [2 * v / s for v in sq]
        if self.kij:
            one, sp = num.num(1), self.species
            w = [[one - num.num(self.kij.get((i, j), 0)) for j in sp] for i in sp]
            part = [_dot([x_ * u for x_, u in zip(x, sq, strict=True)], q) for q in w]
            dpart = [_dot([x_ * u for x_, u in zip(x, ds, strict=True)], q) for q in w]
            am = sum(x_ * u * v for x_, u, v in zip(x, sq, part, strict=True))
            tda = 2 * t * sum(x_ * u * v for x_, u, v in zip(x, sq, dpart, strict=True))
            share = [2 * u * v / am for u, v in zip(sq, part, strict=True)]
        aa, bb = am * p / (r * t) ** 2, b * p / (r * t)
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
        return sorted(z for z in zs if z > bb), share, am, tda, b, aa, bb

    def phase(self, t, p, n, root="min"):
        """(ln phi_i, h_dep J/mol, v m3/mol) at amounts n; root: 'min' (least Gibbs), 'low', 'high'."""  # noqa: E501
        num, r = self.n, self.r
        tot = sum(n)
        if self.ideal:
            return [0 * tot] * len(n), 0 * tot, r * t / p
        x = [a / tot for a in n]
        zs, share, am, tda, b, aa, bb = self.roots(t, p, x)
        w2 = num.sqrt(num.num(2))
        found = []
        for z in {"min": zs, "low": zs[:1], "high": zs[-1:]}[root]:
            lg = num.log((z + (1 + w2) * bb) / (z + (1 - w2) * bb))
            f = [
                bi / b * (z - 1) - num.log(z - bb) - aa / (2 * w2 * bb) * (si - bi / b) * lg
                for bi, si in zip(self.b, share, strict=False)
            ]
            h = r * t * (z - 1) + (tda - am) / (2 * w2 * b) * lg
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
    es = sorted({e for c in species for e in MODEL[c][0]})
    return es, [[MODEL[c][0].get(e, 0) for c in species] for e in es]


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
STEPS, OPENINGS = 400, 8  # one descent; one solve
WITNESS = -1e-9  # tm below which a trial is a witness
SPLIT, RESIDUAL = 1e-5, 1e-10  # section 2.4, "Stop": the largest last step, the largest affinity
JOINT = 1e-8  # section 2.5: the largest sigma at which the (h, P) system may stop
OWN = 1e-2  # the largest |s_p|, and the largest last step, at which a stop above 1e-12 is judged
SLACK = 1e-5  # section 2.5: how far, relative in T, the (h, P) system may leave the bracket
CLOSED = 1e-9  # section 2.5: the largest |H - wanted| over RT n_tot at which the search stops
TYPED = 6  # section 2.5: the solves at (T, P) without a state that one search survives
SHARE = 0.9  # section 2.4, the share test
SAME = 1e-3  # section 2.4 step 5: a witness this close to one left unopened is that one
DAMPED = (0.95, 0.8, 0.5)  # the fractions of Phi tried where Newton is barred
REACH = 100  # the largest max |dn/n| of a Newton step that is cut to 1 instead of refused
RESTORED = math.inf  # the same after a removal was undone, until the slots change
REOPENED = 1  # openings in place of a restoration, when the kept state had not converged
SPARED = 2  # steps after its opening in which a slot does not leave for being small
BARRED = 3  # steps in a row with an indefinite K_p after which the phase is tested at once


class NotConverged(ArithmeticError):  # noqa: N818
    """The typed outcome `reaction_equilibrium_not_converged(<stage>)`: no state is returned."""


def slot_sum(num, lns):
    """ln sum_p n_ip per species, without forming a product that can underflow."""
    if len(lns) == 1:
        return list(lns[0])
    top = [max(c) for c in zip(*lns, strict=True)]
    return [
        m + num.log(sum(num.exp(v - m) for v in c))
        for m, c in zip(top, zip(*lns, strict=True), strict=True)
    ]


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
        self.greedy, self.count, self.steps, self.most, self.span = greedy, 0, 0, 0, 0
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

    def rebase(self, size):
        """`size`: any increasing function of the current amounts (the amounts or their ln)."""
        order = sorted(range(len(size)), key=lambda i: (-size[i], i))
        self.exact, self.piv = rref(self.all, order)
        self.rows = [[self.num.num(x) for x in r] for r in self.exact]
        self.rhs = [
            self.num.num(sum((x * a for x, a in zip(r, self.fed, strict=True)), Fraction(0)))
            for r in self.exact
        ]
        self.count += 1

    def at(self, ln):
        """(B, b), re-chosen when the current amounts exp(ln) no longer support the basis."""
        slack = self.num.log(self.num.num(BASIS_SLACK))
        if self.greedy and any(
            x and ln[i] > slack + ln[e]
            for r, e in zip(self.rows, self.piv, strict=True)
            for i, x in enumerate(r)
        ):
            self.rebase(ln)
        return self.rows, self.rhs

    def project(self, lns):
        """ln n of the point n_ip = a_ip exp(sum_e B_ei v_e) with sum_p B n_p = b: the minimiser of
        the strictly convex sum a exp(B'v) - v.b, by Newton with the closed-form step length
        1/max(1, max t) of section 2.4 (every species' term then decreases by itself). Row e is
        divided by its basis amount N_e, so amounts enter as ratios only: nothing underflows."""
        num, nc = self.num, len(self.act)
        lns = [list(q) for q in lns]
        over = max((q[i] - num.log(self.cap[i])) / self.weight[i] for q in lns for i in range(nc))
        if over > 0:
            lns = [[v - over * w for v, w in zip(q, self.weight, strict=True)] for q in lns]
        small = num.sqrt(num.eps()) / 100
        ln = slot_sum(num, lns)
        self.at(ln)
        far = [abs(num.log(b) - ln[e]) for e, b in zip(self.piv, self.rhs, strict=True) if b > 0]
        limit = 100 + 4 * int(max(ln) - min(ln) + max(far, default=0))
        for it in range(1, limit + 1):
            ln = slot_sum(num, lns)
            rows, rhs = self.at(ln)
            lift = [num.log(abs(b)) - ln[e] if b else 0 for e, b in zip(self.piv, rhs, strict=True)]
            much = max(0, max(lift) - 600)
            unit = num.exp(-num.num(much))  # 1 unless some b_e/N_e exceeds e^600
            mat, res = [], []
            for r, e, b, up in zip(rows, self.piv, rhs, lift, strict=True):
                a = [x * num.exp(v - ln[e]) if x else x for x, v in zip(r, ln, strict=True)]
                have = num.exp(up - much) * (1 if b > 0 else -1) if b else 0
                mat.append([_dot(a, q) for q in rows])
                res.append(have - unit * sum(a))
            v = linsolve(mat, res, num)
            t = [sum(r[i] * a for r, a in zip(rows, v, strict=True)) for i in range(nc)]
            w = 1 / max(unit, max(t))
            lns = [[a + w * b for a, b in zip(q, t, strict=True)] for q in lns]
            if max(abs(x) for x in t) <= small * unit:
                self.steps, self.most = it, max(self.most, it)
                self.span = max(self.span, it / limit)
                return lns
        raise NotConverged("balance")


def look(face, bal, t, p, lns, g, ideal, roots=None):
    """Per phase n, n_tot, mu-bar, v; and G/RT on the least-Gibbs root of every phase (`roots`: the
    branch each slot is held on, for the (h, P) system only)."""
    num, out, gibbs, size = face.n, [], num0(face), num0(face)
    for k, q in enumerate(lns):
        n = [num.exp(v) for v in q]
        tot = sum(n)
        full = [num0(face)] * bal.width
        for i, v in zip(bal.act, n, strict=True):
            full[i] = v
        f, _, vol = (
            (full, 0, None) if ideal else face.phase(t, p, full, roots[k] if roots else "min")
        )
        lt = num.log(tot)
        mu = [a + v - lt + (0 if ideal else f[i]) for a, v, i in zip(g, q, bal.act, strict=True)]
        gibbs += sum(a * m for a, m in zip(n, mu, strict=True))
        size += sum(a * abs(m) for a, m in zip(n, mu, strict=True))
        out.append(SimpleNamespace(ln=q, n=n, tot=tot, mu=mu, v=vol, full=full, f=f))
        if vol is not None:  # the branch of the least root, held while Phi is differenced
            low = face.phase(t, p, full, "low")[2]
            out[-1].root = "low" if low == vol else "high"
    return SimpleNamespace(
        phases=out, G=gibbs, floor=num.res() * size, ask=None, leave=None, accuracy=None
    )


def num0(face):
    return face.n.num(0)


def kernels(face, bal, t, p, z, ideal, force=False, part=1):
    """Per phase (q, Phi, solve): q = sqrt(n), Phi = d ln phi/dn (forward difference), `solve` with
    K = I + q Phi q by its Cholesky factor. None when some K is not positive definite, unless
    `force` (the control: Newton's direction where section 2.4 forbids it). `part`: the fraction
    alpha of Phi that is kept (the damped step)."""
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
            phi = [[part * (phi[i][j] + phi[j][i]) / 2 for j in range(nc)] for i in range(nc)]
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
    rows, b = bal.at(slot_sum(num, [ph.ln for ph in z.phases]))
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
    try:
        x = linsolve(a, y, num)
    except ZeroDivisionError:  # (2.2) is singular: an infinite step, which is refused
        return None, [num.num(0)] * np_, [[num.num("inf")] * nc for _ in z.phases]
    us = []
    for k, (ph, ker) in enumerate(zip(z.phases, kers, strict=True)):
        r = [sum(rows[e][i] * x[e] for e in range(ne)) - ph.mu[i] for i in range(nc)]
        us.append([x[ne + k] + v for v in weighted(ker, r)])
    return x[:ne], x[ne:], us


def slope(z, us, rows=(), lam=()):
    """dG/RT along dn = n u: at a feasible point it is - sum_p dn' H dn for a Newton direction.
    With (B, lambda) it is formed as sum dn (mu-bar - B' lambda): the same number, without the
    rounding of B dn = 0 times mu-bar."""
    base = [
        sum(r[i] * v for r, v in zip(rows, lam, strict=True)) for i in range(len(z.phases[0].n))
    ]
    return sum(
        n * u * (m - b)
        for ph, uu in zip(z.phases, us, strict=True)
        for n, u, m, b in zip(ph.n, uu, ph.mu, base, strict=True)
    )


def substitution(bal, z):
    """The minimiser n-bar of section 2.4's convex model at z, and D = sum n ln(n/n-bar) - n + n-bar
    >= 0, the model's decrease; the start of the inner solve keeps the basis species."""
    n = slot_sum(bal.num, [ph.ln for ph in z.phases])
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


def settled(bal, z, y, us, away, last):
    """Section 2.4, stop (ii): the Newton step is small where it matters (a slot's own scale s_p
    counts by its share of the matter) and the conditions hold at z within RESIDUAL. lambda is read
    from the basis species of the largest slot: Newton's carries the condition of its matrix."""
    rows, _ = bal.at(slot_sum(bal.num, [ph.ln for ph in z.phases]))
    big = max(z.phases, key=lambda ph: ph.tot)
    lam = [big.mu[e] for e in bal.piv]
    whole = sum(ph.tot for ph in z.phases)
    size = 0
    for ph, q, a in zip(z.phases, us, away, strict=True):
        size = max(size, abs(a) * ph.tot / whole, *(abs(u - a) for u in q))
    y.accuracy = size
    return (
        size <= SPLIT
        and max(abs(a) for a in away) <= 1e-2
        and last <= 1e-2
        and all(
            abs(m - sum(r[i] * v for r, v in zip(rows, lam, strict=True))) <= RESIDUAL
            for ph in z.phases
            for i, m in enumerate(ph.mu)
        )
    )


def shares(last, top, num):
    """The share test of section 2.4: a slot that Newton wants at the share 1 - `last` of itself is
    moved by exp(-last), so the next step is not half of this one although the steps converge."""
    return 1 < 2 * last < 2 and 1 - top >= num.num(SHARE) * (1 - last) * num.exp(last)


def damped(face, bal, t, p, z, g, ideal, far=REACH):
    """The step where Newton is barred: (2.2) with alpha Phi for the first alpha of DAMPED at which
    every K_p has a Cholesky factor, cut to max |dn/n| = 1. (state, step) or None."""
    num = face.n
    for part in DAMPED:
        if kers := kernels(face, bal, t, p, z, ideal, part=num.num(part)):
            break
    else:
        return None
    lam, away, us = rand_step(bal, z, kers, num)
    top = reach(us, away)
    if not top < far:
        return None
    drop, w = -slope(z, us, bal.rows, lam), 1 / max(1, top)
    for _ in range(4):
        if not w * drop > z.floor:
            return None
        y = look(face, bal, t, p, bal.project(moved(z, us, away, w, num)), g, ideal)
        if y.G <= z.G - num.num(ARMIJO) * w * drop:
            return y, w * top
        w = w / 4
    return None


def moved(z, us, away, w, num):
    """ln n after w times the Newton step: the slot's own part s_p acts on the amount as a factor
    1 + w s_p when it grows, exp(w s_p) when it shrinks; the rest changes ln n."""
    grow = [num.log(1 + w * a) if a > 0 else w * a for a in away]
    return [
        [a + r + w * (u - v) for a, u in zip(ph.ln, q, strict=True)]
        for ph, q, v, r in zip(z.phases, us, away, grow, strict=True)
    ]


def reach(us, away):
    """What limits a Newton step: a slot's shrinking and every change of composition, not growth."""
    return max(max(-a, *(abs(u - a) for u in q)) for q, a in zip(us, away, strict=True))


def drop_slots(bal, z, log, least=REMOVE, spare=None):
    """The slots of z after rule (a) of section 2.4 step 4: a slot below tau_beta n_tot leaves, two
    slots of one composition and volume become one. None when nothing changes. `spare`: the slot
    opened last, in the first SPARED steps after its opening."""
    whole = sum(ph.tot for ph in z.phases)
    keep = [ph for ph in z.phases if ph.tot > least * whole or ph is spare]
    if len(keep) < len(z.phases):
        log.append(("slot removed", z.G, z.floor, 0, 0))
        return [ph.ln for ph in keep]
    for j, b in enumerate(z.phases):
        for i, a in enumerate(z.phases[:j]):
            gap = max(abs(x / a.tot - y / b.tot) for x, y in zip(a.n, b.n, strict=True))
            if gap < 1e-6 and abs(a.v / b.v - 1) < 1e-6:
                log.append(("slot merged", z.G, z.floor, 0, 0))
                rest = [ph.ln for q, ph in enumerate(z.phases) if q not in (i, j)]
                return [slot_sum(bal.num, [a.ln, b.ln]), *rest]
    return None


def descend(
    face, bal, t, p, lns, tol, ideal=False, newton=True, log=None, hold=None, opened=None,
    far=REACH, limit=STEPS, least=REMOVE,
):  # fmt: skip
    """Section 2.4's safeguarded iteration at a fixed number of slots, from any amounts > 0. Returns
    the state and its log: per step (kind, G/RT, floor of G, max |d ln n|, step length). `hold`:
    None never asks for a change of slots; a number asks after so many steps, by returning the
    current state with `ask` = "leave" and `leave` the slot that Newton empties (s_p <= -1), with
    `ask` = "miss" and `leave` the least slot at the fourth miss, or
    `ask` = "test" when some K_p was indefinite at BARRED iterates in a row. `opened`: the place of
    the slot opened last; the log says "slot faded" when that slot leaves by step 4 (a). `far`: the
    m from which a Newton step is refused (none after a restoration). `limit`: the steps left.
    `least`: tau_beta, 0 for the judge."""
    num = face.n
    g = [face.g0(t)[i] + num.log(p / num.num(P0)) for i in bal.act]
    log = [] if log is None else log
    z = look(face, bal, t, p, bal.project(lns), g, ideal)
    since, last, strikes, kers, barred = SPACER, None, 0, True, 0
    for step in range(limit):
        spare = z.phases[opened] if opened is not None and step < SPARED else None
        if len(z.phases) > 1 and (kept := drop_slots(bal, z, log, least, spare)):
            if opened is not None:  # where that slot is now, or that it is gone
                own = z.phases[opened].ln
                opened = next((q for q, ln in enumerate(kept) if ln is own), None)
                if opened is None and log[-1][0] == "slot removed":
                    log[-1] = ("slot faded", *log[-1][1:])
            z = look(face, bal, t, p, bal.project(kept), g, ideal)
            since, last, kers = SPACER, None, True  # K_p of the slots that stay is not known yet
        since, tried = since + 1, False
        if newton and since <= SPACER and (kers := kernels(face, bal, t, p, z, ideal)):
            tried = True
            lam, away, us = rand_step(bal, z, kers, num)
            rows = bal.rows  # the basis lam belongs to: the inner solve may change it
            if len(z.phases) > 1 and hold is not None and step >= hold and min(away) <= -1:
                z.ask, z.leave, z.log, z.stable = "leave", away.index(min(away)), log, True
                return z
            top = max(abs(u) for q in us for u in q)
            cut = reach(us, away)
            if cut < far:
                w, fall = 1 if cut <= 1 else 1 / cut, -slope(z, us, rows, lam)
                for _ in range(4):  # cut to max |dn/n| = 1, then by 4 while G refuses
                    y = look(face, bal, t, p, bal.project(moved(z, us, away, w, num)), g, ideal)
                    if w * fall > z.floor:
                        good = y.G <= z.G - num.num(ARMIJO) * w * fall + z.floor
                    else:  # G does not resolve it; every K_p is positive definite
                        good = y.G <= z.G + z.floor
                    if good or not fall > z.floor:
                        break
                    w = w / 4
                log.append(("newton", y.G, y.floor, top, w))
                if top <= tol:
                    y.lam, y.log, y.stable, y.accuracy = lam, log, True, top
                    return y
                if w < 1:
                    last = None
                elif not fall > z.floor:  # the step itself must contract
                    good = last is None or top <= last / 2 or shares(last, top, num)
                    if not good and settled(bal, z, y, us, away, last):
                        y.lam, y.log, y.stable = lam, log, True
                        return y  # the floor of the split: the conditions hold, the steps are noise
                    last = top
                    strikes += not good
                    if strikes > 3 and len(z.phases) > 1 and hold is not None:  # step 4 (d)
                        z.ask, z.log, z.stable = "miss", log, True
                        z.leave = min(range(len(z.phases)), key=lambda q: z.phases[q].tot)
                        return z
                    if strikes > 3:
                        raise NotConverged("newton")
                if good:
                    z = y
                    continue
                log[-1] = ("newton refused", z.G, z.floor, top, 0)
        barred = 0 if kers else barred + 1
        if hold is not None and step >= hold and barred >= BARRED:
            z.ask, z.log, z.stable = "test", log, False
            return z
        if not kers and since <= SPACER and (got := damped(face, bal, t, p, z, g, ideal, far)):
            z = got[0]
            log.append(("damped", z.G, z.floor, got[1], 1))
            continue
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
        if w == 1 and (tried or not kers):  # Newton refused or barred: stretch along ln n-bar/n
            m = 2
            while m * top <= 40:
                long = bal.project(
                    [
                        [a + m * (b - a) for a, b in zip(ph.ln, q, strict=True)]
                        for ph, q in zip(z.phases, new, strict=True)
                    ]
                )
                x = look(face, bal, t, p, long, g, ideal)
                if not x.G < y.G - z.floor:
                    break
                y, w, m = x, m, 2 * m
        log.append(("substitution", y.G, y.floor, top, w))
        z, since = y, 0
        if top <= (tol if not newton else 1000 * tol) and not (newton and kers):
            # stationary with Newton barred: a phase that is not locally stable (section 2.4 step 5)
            z.log, z.lam, z.stable, z.accuracy = log, None, not newton, top
            return z
    raise NotConverged("steps")


def cap_start(bal):
    """Section 2.4's start: every species at its attainable bound over the number of species."""
    return [bal.num.log(c / len(bal.act)) for c in bal.cap]


def equilibrium(face, inlets, t, p, conserved=None, starts=None, reach=None, tol=None, slots=None):
    """Section 2.4's algorithm: the state of least Gibbs energy at (T, P). `inlets`: one list of
    doubles, or a list of them. `starts`: ln n over S+ per phase (default: `cap_start`, one phase);
    two phases skip the ideal stage. `slots` = 1 gives the one-phase state without a stability test
    (metastable references). Phases are returned in the order of decreasing volume."""
    num = face.n
    bal = Balance(face, inlets, conserved, reach)
    starts, log = starts or [cap_start(bal)], []
    tol, limit, g = tol or num.eps(), slots or len(bal.piv), _g(face, bal, t, p)
    saved, openings, z = None, 0, None  # saved: the state before the first removal in a row
    # asked: (W, G/RT, place in the log) of the last opening, `place` that slot's; unopened: the
    # (W, G/RT) whose slot is below tau_beta; far: the m from which a Newton step is refused
    asked, place, unopened, far, missed, again = None, None, [], REACH, False, 0
    lns, hold = starts, None if slots == 1 or face.ideal else 0
    if len(starts) == 1:  # step 1
        z = descend(face, bal, t, p, starts, tol if face.ideal else num.num(1e-3), True, log=log)
        lns = [ph.ln for ph in z.phases]
        if not face.ideal:
            z = look(face, bal, t, p, lns, g, False)
            log.append(("stage", z.G, z.floor, 0, 0))
            if limit > 1 and (w := witness(face, z, t, p)):  # step 2
                openings, asked, place = 1, (w, z.G, len(log)), 1
                lns = open_slot(face, bal, t, p, z, w)
                log.append(("slot opened", z.G, z.floor, 0, 0))
    while not (face.ideal and z):
        left = STEPS - sum(not e[0].startswith(("slot", "stage", "newton ref")) for e in log)
        z = descend(
            face, bal, t, p, lns, tol, face.ideal, log=log, hold=hold, opened=place, far=far,
            limit=left,
        )  # fmt: skip
        place = None
        if z.ask in ("leave", "miss"):  # step 4 (b), (d)
            saved, far, missed = saved or z, REACH, missed or z.ask == "miss"
            log.append(("slot removed", z.G, z.floor, 0, 0))
            lns, hold = [ph.ln for q, ph in enumerate(z.phases) if q != z.leave], 0
            continue
        if asked and any(e[0] == "slot faded" for e in log[asked[2] :]):  # the band of step 5
            unopened, asked = [*unopened, asked[:2]], None
        unopened = [(a, b) for a, b in unopened if z.G >= b - z.floor]
        w = None  # step 5
        if slots != 1 and not face.ideal:
            w = witness(face, z, t, p, [a for a, _ in unopened])
        if z.ask == "test" and (w is None or len(z.phases) >= limit):
            lns, hold = [ph.ln for ph in z.phases], SPACER  # nothing to open: descend on
            continue
        if saved and z.G > saved.G + (z.floor if w is None else -z.floor):  # the removal was wrong
            if missed and (w is None or again >= REOPENED):
                raise NotConverged("newton")
            if not missed:
                log.append(("slot restored", saved.G, saved.floor, 0, 0))
                lns, hold, saved = [ph.ln for ph in saved.phases], SPACER, None
                far = RESTORED  # the slots stay, so Newton is cut, however far it reaches
                continue
            again += 1  # the kept state did not converge: W is opened at its own size instead
        if w is None:
            if not z.stable and slots != 1:
                raise NotConverged("stability")
            break
        openings += 1
        if openings > OPENINGS:
            raise NotConverged("phases")
        full = len(z.phases) >= limit
        asked, place = (w, z.G, len(log)), 0 if full else 1
        log.append(("slot replaced" if full else "slot opened", z.G, z.floor, 0, 0))
        lns = (replace_slot if full else open_slot)(face, bal, t, p, z, w)
        saved, hold, far, missed = None, 0, REACH, False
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
        near_threshold=bool(unopened or (saved and z.G >= saved.G - z.floor)),
    )


def reference(face, inlets, t, p, conserved=None, reach=None, start=None, slots=None):
    """The state at the working precision of `face`, from the binary64 solution (or `start`)."""
    if start is None:
        f64 = Face(face.species, face.ideal, FL, face.kij)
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


def witness(face, z, t, p, unopened=()):
    """The W of least tm over F5's starts from every slot of z if tm < -1e-9, else None. The W in
    `unopened` do not count: their slot is below tau_beta (section 2.4 step 5)."""
    best = None
    for ph in z.phases:
        b = tm_min(face, ph.full, t, p, near_pure=ph is z.phases[0], but=unopened)
        if b and (best is None or b[0] < best[0]):
            best = b
    return best[1] if best and best[0] < WITNESS else None


def open_slot(face, bal, t, p, z, w):
    """A feasible split that lowers G: n_p - e W, e W, from the slot p that can give most, with e
    halved from half of that until dG/de <= 0 and G has not risen. Only a slot whose own tangent
    plane W lies below (dG/de < 0 at e = 0) is asked, so the halving ends."""
    num, g, w = face.n, _g(face, bal, t, p), [w[i] for i in bal.act]
    mu = look(face, bal, t, p, [[num.log(b) for b in w]], g, False).phases[0].mu
    room = [
        min(a / b for a, b in zip(ph.n, w, strict=True) if b) if _dot(w, mu) < _dot(w, ph.mu) else 0
        for ph in z.phases
    ]
    q = room.index(max(room))
    ph, e = z.phases[q], room[q] / 2
    rest = [x.ln for i, x in enumerate(z.phases) if i != q]
    for _ in range(200):
        cut = [num.log(a - e * b) for a, b in zip(ph.n, w, strict=True)]
        two = look(face, bal, t, p, [cut, [num.log(e * b) for b in w], *rest], g, False)
        a, b = two.phases[:2]
        if two.G <= z.G + z.floor and _dot(w, b.mu) <= _dot(w, a.mu):
            return [x.ln for x in two.phases]
        e = e / 2
    raise NotConverged("split")


def replace_slot(face, bal, t, p, z, w):
    """At the slot limit pi = E: W enters with the amount e and the slots are scaled by 1 + e c_p,
    [B n_1 ... B n_pi] c = -B W, up to the e at which the first slot is empty; that slot leaves. At
    a stationary point G falls by exactly e |tm| (G is linear in amounts at fixed compositions)."""
    num, w = face.n, [w[i] for i in bal.act]
    rows, _ = bal.at(slot_sum(num, [ph.ln for ph in z.phases]))
    c = linsolve(
        [[_dot(r, ph.n) for ph in z.phases] for r in rows], [-_dot(r, w) for r in rows], num
    )
    q = c.index(min(c))
    e = -1 / c[q]
    keep = [
        [v + num.log(1 + e * a) for v in ph.ln]
        for i, (ph, a) in enumerate(zip(z.phases, c, strict=True))
        if i != q and 1 + e * a > 0
    ]
    return [[num.log(e * b) for b in w], *keep]


# -- specified enthalpy and derivatives (section 2.5) ----------------------------------------------


def flow_enthalpy(face, z, t, p):
    return sum(face.enthalpy(t, p, ph.full) for ph in z.phases)


def tangent(face, bal, z, t, p, force=False):
    """(2.4): the derivative of the state z in its inputs. Returns f(dn_I, dH, dP) -> (dn per
    phase over S+, dT); with dH None the temperature is held (the system at T, P). With `newton`
    the right-hand side is (2.5)'s: Newton's step of the (h, P) system, dH the missing enthalpy."""
    num, nc = face.n, len(bal.act)
    rows, rhs = bal.at(slot_sum(num, [ph.ln for ph in z.phases]))
    ne, np_, rt = len(rows), len(z.phases), face.r * t
    size = ne + np_ + 1
    a = [[num.num(0)] * size for _ in range(size)]
    parts, cp, hp = [], num.num(0), num.num(0)
    for k, (ph, ker) in enumerate(
        zip(z.phases, kernels(face, bal, t, p, z, False, force), strict=True)
    ):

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

    def solve(dn, dh, dp=0, newton=False):
        if newton:
            y = [b - sum(_dot(r, ph.n) for ph in z.phases) for r, b in zip(rows, rhs, strict=True)]
        else:
            y = [_dot(r, [dn[i] for i in bal.act]) for r in rows]
        y += [_dot(ph.n, vb) * dp for ph, _, _, vb in parts]
        y.append(num.num(0) if dh is None else hp * dp - dh)
        for _, inv, hb, vb in parts:
            mv = inv([v * dp for v in vb])
            y = [u + _dot(r, mv) for u, r in zip(y, rows, strict=False)] + y[ne:]
            y[-1] -= _dot(hb, mv)
        if newton:
            for k, (ph, inv, hb, _) in enumerate(parts):
                mm = inv(ph.mu)
                y = [u + _dot(r, mm) for u, r in zip(y, rows, strict=False)] + y[ne:]
                y[ne + k] += _dot(ph.n, ph.mu)
                y[-1] -= _dot(hb, mm)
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
            if newton:
                src = [v - m for v, m in zip(src, ph.mu, strict=True)]
            out.append([x[ne + k] * m + v for m, v in zip(ph.n, inv(src), strict=True)])
        return out, -rt * t * x[-1]

    return solve


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b, strict=True))


def union(num, a, b, w, add=True):
    """(ln n, branch) of the slots of w a + (1 - w) b: a slot of a and one of b that are the same
    phase at slightly different T (volumes within 20 %, mole fractions within 0.1) are added,
    unless `add` is False: near a critical point two phases are as close as that."""
    out, left = [], list(b)
    for x in a:
        same = [
            y
            for y in left
            if add
            and abs(num.log(x.v / y.v)) < 0.2
            and max(abs(u / x.tot - v / y.tot) for u, v in zip(x.n, y.n, strict=True)) < 0.1
        ]
        part = [num.log(w) + v for v in x.ln]
        if same:
            left.remove(same[0])
            part = slot_sum(num, [part, [num.log(1 - w) + v for v in same[0].ln]])
        out.append((part, x.root))
    return out + [([num.log(1 - w) + v for v in y.ln], y.root) for y in left]


def joint(face, bal, t, p, h, slots, lo, hi, tol=None, least=REMOVE):
    """The (h, P) system of section 2.5 by Newton in (ln n, T) at a fixed number of slots, each on
    its own branch, d ln n clipped to [-1, 1] and balanced by the inner solve. None when it does not
    converge inside [lo, hi], widened by SLACK, a slot empties, or some K_p is not positive definite
    at the end. It stops when both measures of the step are at rest: M = max(|d ln n|, |dT|/T), and
    sigma of section 2.4, where a slot's own scale s_p counts by its share of all matter."""
    num, last, rest, away = face.n, None, None, 0
    lo, hi = lo - num.num(SLACK) * lo, hi + num.num(SLACK) * hi
    tol, lns, roots = tol or num.eps(), [q for q, _ in slots], [r for _, r in slots]
    for it in range(1, 41):
        z = look(face, bal, t, p, bal.project(lns), _g(face, bal, t, p), False, roots)
        if min(ph.tot for ph in z.phases) <= least * sum(ph.tot for ph in z.phases):
            return None
        for ph, r in zip(z.phases, roots, strict=True):
            ph.root = r
        gap = h - sum(face.enthalpy(t, p, ph.full, ph.root) for ph in z.phases)
        dn, dt = tangent(face, bal, z, t, p, force=True)(None, gap, newton=True)
        us = [[a / b for a, b in zip(q, ph.n, strict=True)] for q, ph in zip(dn, z.phases)]  # noqa: B905
        top = max(max(abs(u) for q in us for u in q), abs(dt) / t)
        away = away + 1 if any(sum(q) <= -ph.tot for q, ph in zip(dn, z.phases)) else 0  # noqa: B905
        if away > 2 or not lo <= t <= hi:
            return None
        whole, size = sum(ph.tot for ph in z.phases), abs(dt) / t
        own = [sum(q) / ph.tot for q, ph in zip(dn, z.phases)]  # noqa: B905
        for q, ph, a in zip(us, z.phases, own, strict=True):
            size = max(size, abs(a) * ph.tot / whole, *(abs(u - a) for u in q))
        still = last and last <= OWN and last / 2 < top and max(abs(a) for a in own) <= OWN
        if top <= tol or (still and size <= JOINT and (size <= tol or rest / 2 < size)):
            z.accuracy, z.steps = size, it
            return (t, z) if kernels(face, bal, t, p, z, False) is not None else None
        last, rest = top, size
        lns = [
            [a + max(-1, min(1, u)) for a, u in zip(ph.ln, q, strict=True)]
            for ph, q in zip(z.phases, us, strict=True)
        ]
        t = t + max(-t / 50, min(t / 50, dt))
    return None


def accepted(face, bal, t, p, h, slots, lo, hi):
    """(T, amounts per phase) of the (h, P) system from `slots`, if it is the state (step 3)."""
    if len(slots) > len(bal.piv) + 1:
        return None
    try:
        got = joint(face, bal, t, p, h, slots, lo, hi)
    except ZeroDivisionError:  # singular: two slots of one composition
        return None
    if not got or witness(face, got[1], got[0], p):
        return None
    return got[0], [ph.full for ph in sorted(got[1].phases, key=lambda ph: -ph.v)]


def at_enthalpy(face, inlets, h, p, start, conserved=None, bounds=(200.0, 1000.0)):
    """The state at (H, P): the root of the non-decreasing H(T) of the least-Gibbs states, by
    Newton inside a bracket. When Newton leaves a bracket whose two ends are known, the union of the
    slots at the ends, weighted by the lever rule, starts the (h, P) system (`joint`); its solution
    is the state if it is stable (section 2.5). Returns (T, phases, evaluations, joint used)."""
    (lo, hi), t, ends, typed, moves = bounds, start, {}, 0, [math.inf, math.inf]
    for it in range(1, 201):
        try:
            eq = equilibrium(face, inlets, t, p, conserved)
        except NotConverged:  # no state at this T: the (h, P) system from the ends, or another T
            typed, eq, dt = typed + 1, None, math.inf
            if typed > TYPED:
                raise
        if eq:
            gap = flow_enthalpy(face, eq.state, t, p) - h
            lo, hi = (lo, t) if gap > 0 else (t, hi)
            ends[gap > 0] = (gap, eq, t)
            try:
                unit = tangent(face, eq.balance, eq.state, t, p)([0.0] * len(face.species), 1.0)
                dt = -gap * unit[1]
            except ZeroDivisionError:  # no slope here: the next T comes from the bracket
                dt = math.inf
            if abs(dt) <= 1e-12 * t:
                if abs(gap) <= CLOSED * face.r * t * sum(ph.tot for ph in eq.state.phases):
                    return t, eq.phases, it, False
                # a rise so steep that T does not fix the split: the (h, P) system from this state
                here = [(ph.ln, ph.root) for ph in eq.state.phases]
                if got := accepted(face, eq.balance, t, p, h, here, t, t):
                    return *got, it, True
                dt = math.inf
        inside = lo < t + dt < hi
        moves = [moves[1], abs(dt), moves[0]]  # Newton may not jump to and fro across a kink
        if inside and not (len(ends) == 2 and abs(dt) > moves[2] / 2):
            t = t + dt
            continue
        if len(ends) == 2 and not inside:
            (g1, a, t1), (g0, b, t0) = ends[True], ends[False]
            w = -g0 / (g1 - g0)
            if 0 < w < 1:
                mix = union(face.n, a.state.phases, b.state.phases, w)
                apart = union(face.n, a.state.phases, b.state.phases, w, add=False)
                for start in [mix, apart][: 1 + (len(mix) < len(apart))]:
                    mid = w * t1 + (1 - w) * t0
                    if got := accepted(face, a.balance, mid, p, h, start, lo, hi):
                        return *got, it, True
            if hi - lo <= 1e-12 * t:
                break
        # the middle; after a T without a state, the middle of the longer side of it
        t = (lo + hi) / 2 if eq else (t + (hi if hi - t > t - lo else lo)) / 2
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


def tm_min(face, n, t, p, root="min", near_pure=True, but=()):
    """The least non-trivial tm* over the F5 starts (Wilson both ways, near-pure), by successive
    substitution on the least-Gibbs root (binary64 is enough for a sign); None: all trivial. A
    trial that ends at a composition of `but` does not count."""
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
            face.n.num(5.373) * (1 + face.n.num(MODEL[face.species[i]][4])) * (1 - face.tc[i] / t)
        )
        for i in act
    }
    starts = [
        [x[i] * k[i] if i in k else 0 for i in range(len(n))],
        [x[i] / k[i] if i in k else 0 for i in range(len(n))],
    ]
    starts += [
        [(1 if i == j else face.n.num(1e-10)) if i in k else 0 for i in range(len(n))]
        for j in (act if near_pure else ())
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
        else:  # not converged: 1 - sum W is not tm, so take tm at the last composition itself
            sw = sum(w)
            w = [a / sw for a in w]
            f = face.phase(t, p, w)[0]
            off = sum(a * (face.n.log(a) + f[i] - d[i]) for i, a in enumerate(w) if a)
            w = [a * face.n.exp(-off) for a in w]  # so that 1 - sum W has the sign of tm
        sw = sum(w)
        far = (
            max(abs(a / sw - b) for a, b in zip(w, x, strict=False)) > 1e-5
            or abs(face.phase(t, p, w)[2] / v0 - 1) > 1e-5
        )
        tm = 1 - sw
        known = any(max(abs(a / sw - b) for a, b in zip(w, o, strict=True)) < SAME for o in but)
        if far and not known and (best is None or tm < best[0]):
            best = (tm, [a / sw for a in w])
    return best
