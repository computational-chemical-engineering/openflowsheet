"""F6-W5b2 task 2: F6S.A2 on `std.mixer` with the sheet method (sheet §4.3).

The production `std.mixer` declares one `mole` row (DECISION S2-4, C = 1); at the sheet's C = 3
the test-only `SheetMixer` names `mole[<component>]` (finding F6-W5b1-F3, as `SheetValve`), every
other row the production class's own. Each inlet `I1`, `I2` is a pinned boundary connection at
(n, ĥ(T_k, P_r), P_r); the outlet `O` a `std.sink`'s. Hand-assembled (`sheet_method`): the route
at C > 1 builds no mixer start (DECISION F6-W5b2-6).

- MIX-R: the rows at the closed form (ĥ_O = Σ ṁ_k ĥ_k / Σ ṁ_k in `decimal`) (R);
- MIX-1: (1, 1, 1) at 300 K with (0.2, 0.3, 0.5) at 340 K: `VERIFIED`, ĥ_O and T_O = 310 K
  (S, P);
- MIX-Z: the second inlet (0, 0, 0): ĥ_O within 1e-14 relative of ĥ_1, T_O = 300 K;
- all inlets dormant: `mixer_dormant` opens, ĥ_O bitwise ĥ_1 (B);
- mutations (R): a permuted inlet index and a mole-weighted molar ĥ (DECISION F6-W5b2-4) fail
  `mix_energy`.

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

from openflowsheet.std.mixer import Mixer
from openflowsheet.std.sink import Sink

P_R: Final = 1.0e5
N1: Final = (1.0, 1.0, 1.0)
N2: Final = (0.2, 0.3, 0.5)
T1, T2 = 300.0, 340.0
#: Sheet §4.3's registered ĥ_O of MIX-1 (J/kg).
H_MIX1: Final = Decimal("-291899.99999999996")
ZERO: Final = (0.0, 0.0, 0.0)


def _bits(value: float) -> bytes:
    return struct.pack("<d", 0.0 if value == 0.0 else value)


class SheetMixer(Mixer):
    """`std.mixer` at C = 3: `mole[<component>]`."""

    def _moles(self) -> tuple[str, ...]:
        return tuple(f"mole[{c}]" for c in COMPONENTS)


def _h(n: tuple[float, ...], t: float) -> float:
    return float(closed_state(n if any(n) else N1, t, P_R).h)


def mixer_sheet(inlets: list[tuple[tuple[float, ...], float]]) -> Sheet:
    """(n_k, ĥ_k) per inlet, every one at P_r."""
    sheet = Sheet()
    names = [f"I{k}" for k in range(1, len(inlets) + 1)]
    sheet.add(SheetMixer(), "mixer", {"inlet": names, "outlet": ["O"]})
    sheet.add(Sink(), "sink", {"inlet": ["O"]})
    for name, (n, h) in zip(names, inlets, strict=True):
        layout = ids(sheet.connections[name])
        sheet.specifications.extend(pins(sheet.connections[name], n))
        sheet.specifications.append(pin(layout["h"], "specific_enthalpy", h))
        sheet.specifications.append(pin(layout["P"], "pressure", P_R))
    return sheet


def _closed_h(inlets: list[tuple[tuple[float, ...], float]]) -> Decimal:
    """Σ_k ṁ_k ĥ_k / Σ_k ṁ_k in `decimal` (the inlets' ĥ as the doubles pinned)."""
    flows = [Decimal(M) * sum(Decimal(a) for a in n) for n, _ in inlets]
    return sum(m * Decimal(h) for m, (_, h) in zip(flows, inlets, strict=True)) / sum(flows)


def _state(sheet: Sheet, problem: Any, inlets: list[Any], h_out: float) -> dict[str, float]:
    values: dict[str, float] = {}
    total = [0.0, 0.0, 0.0]
    for k, (n, h) in enumerate(inlets, start=1):
        i = ids(problem.topology.layouts[f"I{k}"])
        values.update({**dict(zip(i["n"], n, strict=True)), i["h"]: h, i["P"]: P_R})
        total = [float(Decimal(a) + Decimal(b)) for a, b in zip(total, n, strict=True)]
    o = ids(problem.topology.layouts["O"])
    values.update({**dict(zip(o["n"], total, strict=True)), o["h"]: h_out, o["P"]: P_R})
    return values


def _rows(problem: Any, values: dict[str, float]) -> dict[str, float]:
    """The mixer's rows at `values`: |r| / the row's largest |term|."""
    x = np.array([values.get(v, 0.0) for v in problem.variable_ids])
    o = ids(problem.topology.layouts["O"])
    mass_out = M * sum(values[v] for v in o["n"])
    terms = {"mole": max(values[v] for v in o["n"]), "mix_p": P_R}
    terms["mix_energy"] = abs(mass_out * values[o["h"]])
    return {
        row: abs(r) / terms[row.split(".")[1].split("[")[0]]
        for row, r in zip(problem.row_ids, problem.residual(x), strict=True)
        if row.startswith("mixer.")
    }


def _mix1() -> list[tuple[tuple[float, ...], float]]:
    return [(N1, _h(N1, T1)), (N2, _h(N2, T2))]


def test_f6s_a2_registered_h_is_the_closed_form() -> None:
    found = _closed_h(_mix1())
    print(f"\nMIX-1 closed ĥ_O {found} (registered {H_MIX1})")
    assert float(found) == float(H_MIX1)


def test_f6s_a2_rows_at_the_closed_form() -> None:
    """(R): every mixer row's |r| <= 1e-12 x its largest |term| at MIX-1's closed form."""
    inlets = _mix1()
    sheet = mixer_sheet(inlets)
    problem = sheet.problem()
    found = _rows(problem, _state(sheet, problem, inlets, float(H_MIX1)))
    print(f"\nMIX-R rows |r|/max|term|: {found}")
    assert len(found) == 3 + 1 + 1  # mole[c], mix_p, mix_energy
    assert max(found.values()) <= 1e-12


def run_mixer(inlets: list[Any], h0: float = 0.0) -> tuple[Sheet, Any, Any]:
    """Solved from the inlets' pins, the outlet at ĥ `h0` and amounts 0.5."""
    sheet = mixer_sheet(inlets)
    problem = sheet.problem()
    values = _state(sheet, problem, inlets, h0)
    o = ids(problem.topology.layouts["O"])
    values.update({**dict.fromkeys(o["n"], 0.5), o["P"]: 1e5})
    return sheet, problem, solve_from(problem, start(problem, values))


def _outlet(sheet: Sheet, problem: Any, result: Any) -> tuple[float, Any, str]:
    h = problem.at(ids(problem.topology.layouts["O"])["h"], result.x)
    certificate = certified(sheet, problem, result)
    points = {p.connection: p for p in certificate.stream_points}
    return h, certificate, getattr(points.get("O"), "temperature", None)


def test_f6s_a2_mix1_solves_to_310_k() -> None:
    """(S) VERIFIED, ĥ_O within τ_E/ṁ_O of the closed form; (P) T_O within 3e-9 K of 310 K."""
    sheet, problem, result = run_mixer(_mix1())
    assert result.outcome == "CONVERGED", result.message
    h, certificate, t = _outlet(sheet, problem, result)
    status = certificate.certificate.verification_status
    bound = tau_e(N1, N2) / (M * 4.0)
    print(
        f"\nMIX-1: {result.outcome} in {len(result.attempts)} attempt(s); {status}; ĥ_O {h!r} "
        f"(|d| {abs(Decimal(h) - H_MIX1):.3e}, bound {bound:.3e}); T_O {t!r}"
    )
    assert status == "VERIFIED"
    assert abs(Decimal(h) - H_MIX1) <= Decimal(bound)
    assert abs(Decimal(t) - Decimal(310)) <= Decimal("3e-9")


def test_f6s_a2_mix_z_is_the_first_inlet() -> None:
    """MIX-Z: ĥ_O within 1e-14 relative of ĥ_1 (Q1.A5), T_O = 300 K."""
    h1 = _h(N1, T1)
    sheet, problem, result = run_mixer([(N1, h1), (ZERO, 0.0)])
    assert result.outcome == "CONVERGED", result.message
    h, certificate, t = _outlet(sheet, problem, result)
    status = certificate.certificate.verification_status
    print(f"\nMIX-Z: {status}; ĥ_O {h!r}, ĥ_1 {h1!r} (rel {abs(h - h1) / abs(h1):.2e}); T_O {t!r}")
    assert abs(h - h1) <= 1e-14 * abs(h1)
    assert abs(Decimal(t) - Decimal(T1)) <= Decimal("3e-9")


def test_f6s_a2_all_inlets_dormant_label_is_bitwise_the_first() -> None:
    """(B): `mixer_dormant` opens; ĥ_O bitwise ĥ_1 (the label of U)."""
    h1, h2 = _h(N1, T1), _h(N2, T2)
    _, problem, result = run_mixer([(ZERO, h1), (ZERO, h2)], h0=1.0e6)
    assert result.outcome == "CONVERGED", result.message
    h = problem.at(ids(problem.topology.layouts["O"])["h"], result.x)
    print(f"\nMIX all dormant: ĥ_O {h!r}, ĥ_1 {h1!r}; labelled {sorted(problem.labelled)}")
    assert _bits(h) == _bits(h1)
    assert problem.labelled == frozenset({ids(problem.topology.layouts["O"])["h"]})


@pytest.mark.parametrize("mutation", ["permuted_index", "mole_weighted"])
def test_f6s_a2_mutations_fail_mix_energy(mutation: str) -> None:
    """(R): ĥ_O with the inlets' ĥ swapped between their flows, or the molar mean Σ N_k (M ĥ_k)
    / Σ N_k (J/mol; equal M_c make the mole and mass weights coincide, DECISION F6-W5b2-4)."""
    inlets = _mix1()
    if mutation == "permuted_index":
        wrong = float(_closed_h([(N1, inlets[1][1]), (N2, inlets[0][1])]))
    else:
        wrong = float(Decimal(M) * _closed_h(inlets))
    sheet = mixer_sheet(inlets)
    problem = sheet.problem()
    found = _rows(problem, _state(sheet, problem, inlets, wrong))
    failing = sorted(row for row, ratio in found.items() if ratio > 1e-12)
    print(f"\n{mutation}: ĥ_O {wrong!r}: failing {failing} ({found['mixer.mix_energy']:.3e})")
    assert failing == ["mixer.mix_energy"]
