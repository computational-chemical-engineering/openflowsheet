"""Reference values for `docs/derivations/L07-SPEC1-rulings.md` section 1 (S1, energy sign).

Every value is a closed form of SYN-001's potentials on the sheet method of
`docs/derivations/F6-std-seed.md`, taken from `f6_std_seed_reference.py` (imported unchanged:
`h_vap`, `h_liq`, `liquid`, `vapour` and its claim helper). Nothing here calls OpenFlowsheet
code. The registered states are:

- the sign table sigma(end, port direction) of ruling S1-R2 and its conservation claim over
  all four spellings;
- HD-a's by-port mutation (the reading S1 rejects): what a run would show if both inlet ports
  read +Q;
- CR-1, a phase-changing condenser-reboiler pair joined by `heat-v1` (vapour 430 K -> liquid
  330 K donor; liquid 300 K -> vapour receiver), its reversed declaration and its by-port
  mutation;
- SP-1, HD-a with the donor's temperature specification replaced by `{energy: Q1}`;
- PR-1, a probe of `{energy: Q1}` driving a third heater's duty specification through a
  specification sink.

The script refuses to emit when a claim about its own states fails (phase, domain,
distinctness).

    python3 -I docs/derivations/scripts/l07_spec1_reference.py          # write the JSON
    python3 -I docs/derivations/scripts/l07_spec1_reference.py --check  # byte-compare; 1 on drift
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import f6_std_seed_reference as seed  # noqa: E402  (the sheet's potentials and claim helper, unchanged)
from mpmath import mpf  # noqa: E402

OUT = HERE / "l07_spec1_reference.json"
N = (mpf(1), mpf(1), mpf(1))  # mol/s of A, B, C on every side (the sheet's HD-* flows)
MCP = sum(N, mpf(0)) * seed.CP  # 300 W/K: m-dot c_p of one side, both phases
LATENT = sum((n * seed.LAT[c] for n, c in zip(N, seed.COMPONENTS, strict=True)), mpf(0))  # W
CLAIMS = seed.CLAIMS  # the helper appends here; empty at import (seed.build() is not called)
claim, s = seed.claim, seed.s


def sigma(end: str, direction: str) -> int:
    """S1-R2: +1 where the port's positive direction is the connection's (from -> to)."""
    return 1 if (end, direction) in (("to", "inlet"), ("from", "outlet")) else -1


def d41_input(end: str, direction: str, q: Any) -> Any:
    """The unit's ADR 0001 D4.1 heat input when the connection carries q from `from` to `to`."""
    port_quantity = sigma(end, direction) * q  # in the port's own convention
    return port_quantity if direction == "inlet" else -port_quantity


def sign_table() -> dict[str, Any]:
    table = {f"{end}/{d}": sigma(end, d) for end in ("from", "to") for d in ("inlet", "outlet")}
    q = mpf(6000)
    for d_from in ("inlet", "outlet"):
        for d_to in ("inlet", "outlet"):
            a, b = d41_input("from", d_from, q), d41_input("to", d_to, q)
            claim(a == -q and b == q, f"sigma: from {d_from}, to {d_to}: D4.1 inputs (-Q, +Q)")
    return table


def hd_a_by_port() -> dict[str, Any]:
    """HD-a (donor 340 -> 320 K specified, receiver fed 300 K) read by port: both read +Q."""
    q_by_port = MCP * (320 - 340)  # the donor's D4.1 input under its T specification: -6000 W
    r_out = 300 + q_by_port / MCP  # the receiver then also gets -6000 W
    seed.liquid(N, r_out, seed.P_R, "HD-a by-port receiver outlet")
    claim(abs(r_out - 320) > 10, "HD-a by-port: receiver outlet off 320 K by more than 10 K")
    return {
        "Q_connection": s(q_by_port),
        "receiver_out": s(r_out),
        "sum_D41_inputs": s(2 * q_by_port),
    }


def cr_1() -> dict[str, Any]:
    """CR-1: condenser C (vapour 430 K -> liquid 330 K, T specified) -> reboiler R (300 K)."""
    c_in = seed.vapour(N, mpf(430), seed.P_R, "CR-1 condenser inlet")
    c_out = seed.liquid(N, mpf(330), seed.P_R, "CR-1 condenser outlet")
    r_in = seed.liquid(N, mpf(300), seed.P_R, "CR-1 reboiler inlet")
    duty_c = c_out["H"] - c_in["H"]  # C's D4.1 input
    q = -duty_c  # the connection's value, from C to R
    t_r = r_in["T"] + (q - LATENT) / MCP  # h_vap(T) - h_liq(300 K) = c_p (T - 300) + L each
    r_out = seed.vapour(N, t_r, seed.P_R, "CR-1 reboiler outlet")
    rise = r_out["H"] - r_in["H"]
    claim(abs(rise - q) < mpf("1e-40"), "CR-1: the reboiler's enthalpy rise equals Q")
    claim(q == 120000 and t_r == 400, "CR-1: Q = 120000 W and T_R,out = 400 K exactly")
    value = min(r_in["T"], t_r) - max(c_in["T"], c_out["T"])  # Q5.R10 with Q > 0 from C to R
    claim(value < 0, "CR-1: heat_direction passes (value < 0)")
    h_mut = r_in["H"] + duty_c  # by port: R also reads C's D4.1 input
    t_mut = 300 + (h_mut - r_in["H"]) / MCP  # as a liquid; below absolute zero, so no state exists
    claim(t_mut < seed.T_DOMAIN[0], "CR-1 by-port: the receiver has no in-domain liquid state")
    return {
        "Q_connection": s(q),
        "Q_connection_reversed": s(-q),
        "duty_condenser": s(duty_c),
        "duty_reboiler": s(q),
        "condenser_h_in": s(c_in["h"]),
        "condenser_h_out": s(c_out["h"]),
        "reboiler_h_in": s(r_in["h"]),
        "reboiler_h_out": s(r_out["h"]),
        "reboiler_T_out": s(t_r),
        "heat_direction_value": s(value),
        "by_port_receiver_T_as_liquid": s(t_mut),
    }


def sp_1() -> dict[str, Any]:
    """SP-1: HD-a with the donor T specification replaced by `{energy: Q1}` = 6000 W."""
    q = mpf(6000)
    d_out = 340 - q / MCP
    r_out = 300 + q / MCP
    for t, label in ((d_out, "donor outlet"), (r_out, "receiver outlet")):
        seed.liquid(N, t, seed.P_R, f"SP-1 {label}")
    claim(d_out == 320 and r_out == 320, "SP-1: both outlets at 320 K (HD-a's states)")
    return {
        "spec_value": s(q),
        "spec_value_reversed": s(-q),
        "donor_out": s(d_out),
        "receiver_out": s(r_out),
    }


def pr_1() -> dict[str, Any]:
    """PR-1: SP-1 plus a probe {energy: Q1} -> signal -> E-103 duty specification (300 K)."""
    q = mpf(6000)
    t3 = 300 + q / MCP
    t3_mut = 300 - q / MCP  # a probe that read -Q
    seed.liquid(N, t3, seed.P_R, "PR-1 E-103 outlet")
    seed.liquid(N, t3_mut, seed.P_R, "PR-1 E-103 outlet under a negated probe")
    claim(abs(t3 - t3_mut) == 40, "PR-1: a negated probe moves E-103's outlet by 40 K")
    return {"signal": s(q), "E-103_out": s(t3), "E-103_out_negated_probe": s(t3_mut)}


def build() -> dict[str, Any]:
    cases = {
        "sigma": sign_table(),
        "HD-a-by-port": hd_a_by_port(),
        "CR-1": cr_1(),
        "SP-1": sp_1(),
        "PR-1": pr_1(),
    }
    return {
        "generator": "docs/derivations/scripts/l07_spec1_reference.py",
        "ruling": "docs/derivations/L07-SPEC1-rulings.md",
        "sheet": "docs/derivations/F6-std-seed.md (sheet method test.syn001-elemental, P = P_r)",
        "units": {"h": "J/kg", "Q": "W", "T": "K", "n": "mol/s"},
        "flows": "(1, 1, 1) mol/s of (A, B, C) on every side",
        "cases": cases,
        "claims": list(CLAIMS),
    }


def encode(document: dict[str, Any]) -> bytes:
    return (json.dumps(document, indent=1, sort_keys=True, ensure_ascii=False) + "\n").encode()


def main(argv: list[str]) -> int:
    data = encode(build())
    if "--check" in argv:
        same = OUT.exists() and OUT.read_bytes() == data
        print(f"l07_spec1_reference: {'PASS' if same else 'FAIL'} ({len(CLAIMS)} claims)")
        return 0 if same else 1
    OUT.write_bytes(data)
    print(f"l07_spec1_reference: wrote {OUT.name} ({len(CLAIMS)} claims)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
