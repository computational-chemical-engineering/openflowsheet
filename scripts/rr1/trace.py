# ruff: noqa: E731  (RR1 diagnosis tool, run once; not product code)
"""RR1: the pass-by-pass state (β, E, g, q, singular values, F) of one recorded call.

python trace.py <pkl> <call>
"""

import pickle
import sys

import numpy as np

d = pickle.load(open(sys.argv[1], "rb"))
c = d["calls"][int(sys.argv[2])]
ln_phi, z = c["ln_phi"], c["z"]
np.set_printoptions(precision=17, linewidth=150)
print("ln_phi", repr(ln_phi))
print("z", repr(z), "sum", z.sum())
pi, S = ln_phi.shape
eps = np.finfo(float).eps
tau = 2 * (pi + S) * eps
a = np.exp(-ln_phi - np.max(-ln_phi, axis=0))
print("a", a)
beta = np.full(pi, z.sum() / pi)
F = lambda b: float(b.sum() - z @ np.log(b @ a))
for it in range(500):
    e = beta @ a
    r = a @ (z / e)
    g = 1 - r
    h = (a * (z / e**2)) @ a.T
    dd = np.diag(h)
    sc = 1 / np.sqrt(dd)
    sol, res, rank, sv = np.linalg.lstsq(h * np.outer(sc, sc), -g * sc, rcond=1e-14)
    s = sc * sol
    q = h @ s
    if it < 6 or it % 100 == 0 or it > 496:
        print(it, "beta", beta, "E", e, "g", g, "q", q, "sv", sv, "F", F(beta), "g.s", g @ s)
    beta = np.maximum(beta + s, 0.0)
