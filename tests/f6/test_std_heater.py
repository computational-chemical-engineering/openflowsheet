"""F6-W5b2 task 3: F6S.A4 on `std.heater` in duty mode with the sheet method (sheet §4.5).

The production `std.heater` declares one `mole` row (DECISION S2-4, C = 1); at the sheet's C = 3
the test-only `SheetHeater` names `mole[<component>]` (finding F6-W5b1-F3), every other row the
production class's own. The inlet `I` is a pinned boundary connection at FEED-1's (n, ĥ(300 K,
P_r), P_r), the outlet `O` a `std.sink`'s. The duty specification Q - Q_spec = 0 is a `fixed`
pin on `Q[duty]`, hand-assembled (`sheet_method`): an `{energy}` target is F6-WO7's, so no case
runs through the route (DECISION F6-W5b2-6).

- HTR-R: the rows at HTR-T's closed form (ĥ_O at 350 K, Q registered) (R);
- HTR-Q: Q_spec = 23 237.850 393 069 45 W: T_O = 350 K, β = 0.101 368 723 426 727 76 (P, S);
- HTR-L6000 / L3000 / L0: T_O = 300 K + Q/(300 W/K) = 320, 310, 300 K (P, S);
- the dormant inlet, Q_spec = 0: `heater_dormant` opens, ĥ_O bitwise ĥ_I (B); Q_spec != 0:
  `SPECIFICATION_CONFLICT`, `zero_flow_conflict(heater.htr_energy)`;
- the dropped-latent mutation: HTR-Q's ĥ_O read without L_c puts T_O at ≈ 377.5 K.

Run with `-s` for the measured numbers.
"""

from __future__ import annotations

import struct
from decimal import Decimal
from typing import Any, Final

import numpy as np
import pytest
from sheet_method import (
    COMPONENTS,
    CP,
    M,
    Sheet,
    certified,
    closed_state,
    ids,
    pin,
    pins,
    solve_from,
    start,
    tau_e,
)

from openflowsheet.std import owned_id
from openflowsheet.std.heater import Heater
from openflowsheet.std.sink import Sink

P_R: Final = 1.0e5
N1: Final = (1.0, 1.0, 1.0)
ZERO: Final = (0.0, 0.0, 0.0)
T_I: Final = 300.0
#: Sheet §4.5's HTR-T registration: Q (W), ĥ_O (J/kg), β.
Q_HTR: Final = 23237.85039306945
H_HTR: Final = Decimal("-220690.49868976845")
BETA_HTR: Final = Decimal("0.10136872342672776")
DUTY: Final = owned_id("heater", "Q", "duty")


def _bits(value: float) -> bytes:
    return struct.pack("<d", 0.0 if value == 0.0 else value)


class SheetHeater(Heater):
    """`std.heater` at C = 3: `mole[<component>]`."""

    def _moles(self) -> tuple[str, ...]:
        return tuple(f"mole[{c}]" for c in COMPONENTS)


def _h_in() -> float:
    return float(closed_state(N1, T_I, P_R).h)


def heater_sheet(n: tuple[float, ...], q_spec: float) -> Sheet:
    sheet = Sheet()
    sheet.add(SheetHeater(0.0), "heater", {"inlet": ["I"], "outlet": ["O"]})
    sheet.add(Sink(), "sink", {"inlet": ["O"]})
    inlet = ids(sheet.connections["I"])
    sheet.specifications.extend(pins(sheet.connections["I"], n))
    sheet.specifications.append(pin(inlet["h"], "specific_enthalpy", _h_in()))
    sheet.specifications.append(pin(inlet["P"], "pressure", P_R))
    sheet.specifications.append(pin(DUTY, "heat_rate", q_spec))
    return sheet


def _state(problem: Any, n: tuple[float, ...], h_out: float, q: float) -> dict[str, float]:
    i, o = (ids(problem.topology.layouts[c]) for c in ("I", "O"))
    return {
        **dict(zip(i["n"], n, strict=True)), i["h"]: _h_in(), i["P"]: P_R,
        **dict(zip(o["n"], n, strict=True)), o["h"]: h_out, o["P"]: P_R, DUTY: q,
    }  # fmt: skip


def test_f6s_a4_rows_at_the_closed_form() -> None:
    """(R): every heater row's |r| <= 1e-12 x its largest |term| at HTR-T's closed form."""
    problem = heater_sheet(N1, Q_HTR).problem()
    values = _state(problem, N1, float(H_HTR), Q_HTR)
    x = np.array([values.get(v, 0.0) for v in problem.variable_ids])
    terms = {"mole": 1.0, "htr_p": P_R, "htr_energy": abs(M * 3 * float(H_HTR))}
    found = {
        row: abs(r) / terms[row.split(".")[1].split("[")[0]]
        for row, r in zip(problem.row_ids, problem.residual(x), strict=True)
        if row.startswith("heater.")
    }
    print(f"\nHTR-R rows |r|/max|term|: {found}")
    assert len(found) == 3 + 1 + 1
    assert max(found.values()) <= 1e-12


def run_heater(n: tuple[float, ...], q_spec: float, h0: float = 0.0) -> tuple[Sheet, Any, Any]:
    sheet = heater_sheet(n, q_spec)
    problem = sheet.problem()
    values = _state(problem, n, h0, 0.0)
    o = ids(problem.topology.layouts["O"])
    values.update({**dict.fromkeys(o["n"], 0.5), o["P"]: 1e5})
    return sheet, problem, solve_from(problem, start(problem, values))


def _solved(n: tuple[float, ...], q_spec: float) -> tuple[float, str, Any]:
    sheet, problem, result = run_heater(n, q_spec)
    assert result.outcome == "CONVERGED", result.message
    certificate = certified(sheet, problem, result)
    point = {p.connection: p for p in certificate.stream_points}["O"]
    h = problem.at(ids(problem.topology.layouts["O"])["h"], result.x)
    return h, certificate.certificate.verification_status, point


def _beta(point: Any) -> Decimal:
    vapour = sum(Decimal(a) for label, a in point.amounts if label == "VAPOR")
    return vapour / sum(Decimal(a) for _, a in point.amounts)


def test_f6s_a4_htr_q_duty_mode() -> None:
    """(S) VERIFIED, ĥ_O within τ_E/ṁ of HTR-T's; (P) T_O 350 K within 3e-9, β within 1e-10."""
    h, status, point = _solved(N1, Q_HTR)
    beta = _beta(point)
    bound = tau_e(N1, N1) / (M * 3.0)
    print(
        f"\nHTR-Q: {status}; ĥ_O {h!r} (|d| {abs(Decimal(h) - H_HTR):.3e}, bound {bound:.3e}); "
        f"T_O {point.temperature!r}; β {beta:.17f} (|d| {abs(beta - BETA_HTR):.2e}); "
        f"signature {point.signature}"
    )
    assert status == "VERIFIED"
    assert abs(Decimal(h) - H_HTR) <= Decimal(bound)
    assert abs(Decimal(point.temperature) - Decimal(350)) <= Decimal("3e-9")
    assert abs(beta - BETA_HTR) <= Decimal("1e-10")


@pytest.mark.parametrize(("q", "t_out"), [(6000.0, 320), (3000.0, 310), (0.0, 300)])
def test_f6s_a4_htr_l_liquid(q: float, t_out: int) -> None:
    """HTR-L<Q>: T_O = 300 K + Q/(300 W/K) (P), VERIFIED (S)."""
    h, status, point = _solved(N1, q)
    print(f"\nHTR-L{q:.0f}: {status}; ĥ_O {h!r}; T_O {point.temperature!r} {point.signature}")
    assert status == "VERIFIED"
    assert point.signature == ("LIQUID",)
    assert abs(Decimal(point.temperature) - t_out) <= Decimal("3e-9")


def test_f6s_a4_dormant_inlet_label_is_bitwise_the_inlet() -> None:
    """(B): Q_spec = 0 at a dormant inlet: `heater_dormant` opens, ĥ_O bitwise ĥ_I."""
    _, problem, result = run_heater(ZERO, 0.0, h0=1.0e6)
    assert result.outcome == "CONVERGED", result.message
    h = problem.at(ids(problem.topology.layouts["O"])["h"], result.x)
    print(f"\nHTR dormant: ĥ_O {h!r}, ĥ_I {_h_in()!r}; labelled {sorted(problem.labelled)}")
    assert _bits(h) == _bits(_h_in())
    assert problem.labelled == frozenset({ids(problem.topology.layouts["O"])["h"]})


def test_f6s_a4_duty_into_a_dormant_inlet_is_a_conflict() -> None:
    """Q_spec != 0 at a dormant inlet: the swapped `htr_energy` fails at closure."""
    _, _, result = run_heater(ZERO, Q_HTR)
    print(f"\nHTR dormant, Q {Q_HTR}: {result.outcome}: {result.message}")
    assert result.outcome == "SPECIFICATION_CONFLICT"
    assert "zero_flow_conflict(heater.htr_energy)" in result.message


def test_f6s_a4_dropped_latent_mutation() -> None:
    """HTR-Q's solved ĥ_O read on the sheet method without L_c (every phase h = c_p (T - T°)):
    T_O = T_I + (ĥ_O - ĥ_I) M / c_p ≈ 377.5 K, not 350 K (P fails by ~27 K)."""
    h, _, point = _solved(N1, Q_HTR)
    t_mutated = Decimal(T_I) + (Decimal(h) - Decimal(_h_in())) * Decimal(M) / CP
    print(f"\ndropped latent: T_O {t_mutated:.4f} K (the method's {point.temperature!r})")
    assert abs(t_mutated - Decimal("377.5")) <= Decimal("0.1")
    assert abs(t_mutated - Decimal(point.temperature)) > Decimal("3e-9")
