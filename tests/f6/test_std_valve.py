"""F6-W5b1 task 3 (C3): F6S.A5 on `std.valve` with the sheet method (sheet §4.6).

The production `std.valve` declares ruling S2-4's `mole[<component>]` rows at every C, named by
D1's carried index (F5-WO2a; finding F6-W5b1-F3); `SheetValve` is the production class. The inlet is
a pinned boundary connection at the case's (n, ĥ(T_I, P_I), P_I), the outlet a `std.sink`'s.

- VLV-1: (1.2, 0.9, 0.3), 300 K, 1.8e5 Pa -> P_r: T_O = 300.08 K (P);
- VLV-2: (1, 1, 1), 360 K, 1.8e5 Pa -> P_r: T_O = 348.499 864 419 208 926 K and
  β = 0.042 984 057 662 572 83 (P);
- VLV-3: (1, 1, 1), 420 K, 1.5e5 -> 6e4 Pa: T_O = 420 K (P);
- in all three ĥ_O bitwise ĥ_I (B) and the run `VERIFIED` (S).

Run with `-s` for T, β and the residual decades.
"""

from __future__ import annotations

import json
import math
import struct
from decimal import Decimal
from typing import Any, Final

import numpy as np
import pytest
from sheet_method import (
    COMPONENTS,
    ROOT,
    STARTS,
    Sheet,
    certified,
    closed_state,
    ids,
    pin,
    pins,
    solve_from,
    start,
    start_h,
)

from openflowsheet.std.sink import Sink
from openflowsheet.std.valve import Valve

REFERENCE: Final = json.loads(
    (ROOT / "docs/derivations/scripts/f6_std_seed_reference.json").read_text(encoding="utf-8")
)["cases"]
#: (n, T_I, P_I, P_O) per case (sheet §4.6).
CASES: Final = {
    "VLV-1": ((1.2, 0.9, 0.3), 300.0, 1.8e5, 1e5),
    "VLV-2": ((1.0, 1.0, 1.0), 360.0, 1.8e5, 1e5),
    "VLV-3": ((1.0, 1.0, 1.0), 420.0, 1.5e5, 6e4),
}


def _bits(value: float) -> bytes:
    return struct.pack("<d", value)


class SheetValve(Valve):
    """`std.valve` at C = 3: ruling S2-4's `mole[<component>]` rows (since F5-WO2a the production
    rows, named by the binding's carried index)."""


def valve_sheet(n: tuple[float, ...], h_in: float, p_in: float, p_out: float) -> Sheet:
    sheet = Sheet()
    sheet.add(SheetValve(p_out), "valve", {"inlet": ["I"], "outlet": ["O"]}, {"p_spec": p_out})
    sheet.add(Sink(), "sink", {"inlet": ["O"]})
    inlet = ids(sheet.connections["I"])
    sheet.specifications.extend(pins(sheet.connections["I"], n))
    sheet.specifications.append(pin(inlet["h"], "specific_enthalpy", h_in))
    sheet.specifications.append(pin(inlet["P"], "pressure", p_in))
    return sheet


def run_valve(n: tuple[float, ...], h_in: float, p_in: float, p_out: float, h0: float = 0.0) -> Any:
    sheet = valve_sheet(n, h_in, p_in, p_out)
    problem = sheet.problem()
    i, o = (ids(problem.topology.layouts[c]) for c in ("I", "O"))
    values = {**dict(zip(i["n"], n, strict=True)), i["h"]: h_in, i["P"]: p_in}
    values.update({**dict(zip(o["n"], n, strict=True)), o["h"]: h0, o["P"]: 1e5})
    result = solve_from(problem, start(problem, values))
    return sheet, problem, result


def decades(problem: Any, x: np.ndarray) -> float:
    """The fewest decades any row's |r| sits below its tolerance (inf when every row is 0)."""
    ratios = [
        abs(r) / problem.row_tolerance[row]
        for row, r in zip(problem.row_ids, problem.residual(x), strict=True)
    ]
    worst = max(ratios)
    return math.inf if worst == 0.0 else -math.log10(worst)


@pytest.mark.parametrize("case", sorted(CASES))
def test_f6s_a5_valve(case: str) -> None:
    n, t_in, p_in, p_out = CASES[case]
    h_in = float(closed_state(n, t_in, p_in).h)
    assert abs(Decimal(h_in) - Decimal(REFERENCE[case]["h"])) <= Decimal("1e-16") * abs(
        Decimal(h_in)
    )
    sheet, problem, result = run_valve(n, h_in, p_in, p_out)
    assert result.outcome == "CONVERGED", result.message
    i, o = (ids(problem.topology.layouts[c]) for c in ("I", "O"))
    h_out = problem.at(o["h"], result.x)
    certificate = certified(sheet, problem, result)
    points = {p.connection: p for p in certificate.stream_points}
    out = points["O"]
    beta = dict(out.amounts).get("VAPOR", 0.0) / math.fsum(n)
    t_ref = Decimal(REFERENCE[case]["T_out"])
    beta_ref = Decimal(REFERENCE[case].get("beta", "1" if out.signature == ("VAPOR",) else "0"))
    print(
        f"\n{case}: {result.outcome} in {len(result.attempts)} attempt(s); "
        f"{certificate.certificate.verification_status}; T_O {out.temperature!r} K "
        f"(|d| {abs(Decimal(out.temperature) - t_ref):.2e}) beta {beta!r} "
        f"(|d| {abs(Decimal(beta) - beta_ref):.2e}) {out.signature}; h_O {h_out!r} "
        f"h_I {h_in!r}; residual decades below tolerance {decades(problem, result.x):.1f}"
    )
    assert _bits(h_out) == _bits(problem.at(i["h"], result.x)) == _bits(h_in)
    assert certificate.certificate.verification_status == "VERIFIED"
    assert abs(Decimal(out.temperature) - t_ref) <= Decimal("3e-9")
    assert abs(Decimal(beta) - beta_ref) <= Decimal("1e-10")
    assert (
        out.signature
        == {
            "VLV-1": ("LIQUID",),
            "VLV-2": ("VAPOR", "LIQUID"),
            "VLV-3": ("VAPOR",),
        }[case]
    )


@pytest.mark.parametrize("at", STARTS)
@pytest.mark.parametrize("case", sorted(CASES))
def test_f6s_a5_bitwise_from_every_start(case: str, at: str) -> None:
    """(B) ĥ_O bitwise ĥ_I from each measured outlet ĥ (LINE07-X08 ruling 11)."""
    n, t_in, p_in, p_out = CASES[case]
    h_in = float(closed_state(n, t_in, p_in).h)
    _, problem, result = run_valve(n, h_in, p_in, p_out, h0=start_h(at, h_in))
    assert result.outcome == "CONVERGED", result.message
    h_out = problem.at(ids(problem.topology.layouts["O"])["h"], result.x)
    assert _bits(h_out) == _bits(h_in), (h_out, h_in)


def test_the_production_valve_names_its_c3_rows_by_the_carried_index() -> None:
    """F5-WO2a (F5-WO2b Q5 (a)): DECISION S2-4's C = 1 guard is gone; the production class at
    C = 3 declares and builds one `mole[<component>]` row per carried amount, in the outlet's
    carried order (the sheet's `COMPONENTS`)."""
    sheet = Sheet()
    sheet.add(Valve(1e5), "valve", {"inlet": ["I"], "outlet": ["O"]}, {"p_spec": 1e5})
    ((unit, _),) = sheet.units
    rows = unit.model.declare(unit.binding).rows
    assert unit.binding.ports["outlet"][0].carried == COMPONENTS
    assert rows == (*(f"mole[{c}]" for c in COMPONENTS), "vlv_p", "vlv_h")
