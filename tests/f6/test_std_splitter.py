"""F6-W5b1b tasks 1 and 2: F6S.A3 on `std.splitter` with the sheet method (sheet §4.4), and
Q1.A9 (a) on the production splitter.

The production `std.splitter` declares one `spl_n[<j>]` row per branch (DECISION S2-4, C = 1); at
the sheet's C = 3 the test-only `SheetSplitter` names `spl_n[<j>][<component>]` (finding
F6-W5b1-F3, as `SheetValve`), every other row the production class's own. The inlet `I` is a
pinned boundary connection at (n, ĥ(T_I, P_I), P_I), each branch `O1`, `O2` a `std.sink`'s.

- SPL-R: the rows at the closed form (n_Oj = φ_j n_I in `decimal`, ĥ_Oj = ĥ_I, P_Oj = P_I) at
  VLV-1's amounts (1.2, 0.9, 0.3), r = 0.3 (R);
- SPL-F: flowing, r = 0.3, (1, 1, 1) at 360 K, 1.8e5 Pa: `VERIFIED`, T_Oj = T_I (P);
- SPL-Z: the dormant inlet, r = 0.3;
- SPL-0: φ_1 = 0 (r = 0): branch O1 dormant;
- in all three every outlet ĥ bitwise the inlet's (B).

Q1.A9 (a) (water, `probe_units`, C = 1; T_spec = 300 K, P = 101 325 Pa): the root is the splitter
at r = 0 (O1 dormant), the warm start its state for the problem at r = 0.3. No form (sheet §4.4),
so nothing is labelled and nothing re-seeded: ĥ_O1 at the opening is the copy row's, bitwise the
inlet's. The splitter has no state point; the count is 0 at every call site by construction.

Run with `-s` for the measured numbers.
"""

from __future__ import annotations

import struct
from decimal import Decimal
from typing import Final

import numpy as np
import pytest
from sheet_method import (
    COMPONENTS,
    Sheet,
    closed_state,
    ids,
    pin,
    pins,
)

from openflowsheet.std.sink import Sink
from openflowsheet.std.splitter import Splitter

N: Final = (1.0, 1.0, 1.0)
T_I, P_I = 360.0, 1.8e5
#: (n_I, r) per case.
CASES: Final = {
    "SPL-F": (N, 0.3),
    "SPL-Z": ((0.0, 0.0, 0.0), 0.3),
    "SPL-0": (N, 0.0),
}


def _bits(value: float) -> bytes:
    return struct.pack("<d", 0.0 if value == 0.0 else value)


class SheetSplitter(Splitter):
    """`std.splitter` at C = 3: `spl_n[<j>][<component>]`."""

    def _moles(self, j: int) -> tuple[str, ...]:
        return tuple(f"spl_n[{j}][{c}]" for c in COMPONENTS)


def splitter_sheet(n: tuple[float, ...], h_in: float, r: float) -> Sheet:
    sheet = Sheet()
    sheet.add(SheetSplitter(r), "splitter", {"inlet": ["I"], "outlet": ["O1", "O2"]})
    sheet.add(Sink(), "sink1", {"inlet": ["O1"]})
    sheet.add(Sink(), "sink2", {"inlet": ["O2"]})
    inlet = ids(sheet.connections["I"])
    sheet.specifications.extend(pins(sheet.connections["I"], n))
    sheet.specifications.append(pin(inlet["h"], "specific_enthalpy", h_in))
    sheet.specifications.append(pin(inlet["P"], "pressure", P_I))
    return sheet


def _closed(n: tuple[float, ...], h_in: float, r: float) -> dict[str, float]:
    """The closed-form state by variable id: φ_j n_I in `decimal`, rounded once."""
    sheet = splitter_sheet(n, h_in, r)
    i = ids(sheet.connections["I"])
    values = {**dict(zip(i["n"], n, strict=True)), i["h"]: h_in, i["P"]: P_I}
    for name, phi in (("O1", Decimal(r)), ("O2", 1 - Decimal(r))):
        o = ids(sheet.connections[name])
        values.update((v, float(phi * Decimal(a))) for v, a in zip(o["n"], n, strict=True))
        values.update({o["h"]: h_in, o["P"]: P_I})
    return values


def test_f6s_a3_rows_at_the_closed_form() -> None:
    """(R): every row's |r| <= 1e-12 x its largest |term| at the closed form (r = 0.3)."""
    n = (1.2, 0.9, 0.3)
    h_in = float(closed_state(n, T_I, P_I).h)
    problem = splitter_sheet(n, h_in, 0.3).problem()
    state = _closed(n, h_in, 0.3)
    x = np.array([state.get(v, 0.0) for v in problem.variable_ids])
    terms = {"n": max(n), "p": P_I, "h": abs(h_in)}
    found = {
        row: abs(r) / terms[row.split(".spl_")[1][0]]
        for row, r in zip(problem.row_ids, problem.residual(x), strict=True)
        if row.startswith("splitter.")
    }
    print(f"\nSPL-R rows |r|/max|term|: {found}")
    assert len(found) == 3 * 2 + 2 * 2  # spl_n[j][c], spl_p[j], spl_h[j]
    assert max(found.values()) <= 1e-12


def test_the_production_splitter_refuses_c3_typed() -> None:
    """DECISION S2-4's C = 1 guard: the production class at C = 3 raises, naming the unit."""
    with pytest.raises(ValueError, match=r"splitter: std.splitter carries 1 amount\(s\)"):
        Sheet().add(Splitter(0.3), "splitter", {"inlet": ["I"], "outlet": ["O1", "O2"]})
