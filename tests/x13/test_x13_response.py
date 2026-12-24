"""The derivatives of the X13 kernel at (T, P) (X13.A11 on EQ3; the (h, P) cases are in
`test_x13_enthalpy.py`)."""

from __future__ import annotations

import numpy as np
from x13_support import RECORDS, REFERENCE, face, gibbs_system, solve

from openflowsheet.reaction import FormationDatum, derivatives

EQ3 = REFERENCE["equilibrium"]["EQ3"]


def test_eq3_columns_have_the_rank_of_the_conserved_rows() -> None:
    """At fixed (T, P) the inlets act through b alone (rank E = 3), the element balances of every
    column close, and T and P move no element."""
    names = tuple(EQ3["species"])
    h, s = (tuple(float(RECORDS[c][f"formation_ig_{q}"]) for c in names) for q in "hs")
    datum = FormationDatum(face(names), h, s)
    d = derivatives(gibbs_system(names), [EQ3["feed"]], solve(EQ3), datum, face(names))
    inlets = d.inlets.sum(axis=0)
    assert np.linalg.matrix_rank(inlets, tol=1e-9) == 3
    rows = np.array([[float(x) for x in row] for row in gibbs_system(names).conserved])
    assert np.abs(rows @ inlets - rows).max() <= 1e-12
    assert np.abs(rows @ d.level.sum(axis=0)).max() <= 1e-14
    assert np.abs(rows @ d.pressure.sum(axis=0)).max() <= 1e-18
    assert np.abs(d.level).min() > 0.0
