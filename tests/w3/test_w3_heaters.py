"""W3-WO3b (ADR 0065 Amendment 9, row 5 item (5)): the heaters of the VCM case in T mode at the
registered inlets (W3 registration §2; sheet C3: the outlet T a `{derived: T}` specification on
the outlet connection, Q free).

Each case is a small revision on W3.1a's records and `cubic.pr-v1`
(`test_w3_pr_states.revision`), run through `run_v2_compiled` under F6-compiled-v1: feed `<in>`
at its registered (T, P) and amounts -> `std.heater` `<H>` (`pressure_drop` 0: every pair has
equal registered P) -> `<out>` -> sink, the specification `T_out` on `S<out>`.

Acceptance: VERIFIED; the outlet T within 1e-8 relative of its registered value; the duty within
1e-8 relative + τ_E (the certificate's) of VCM.A12's `duties_W` (VCM.A5, A12). Run with `-s` for
the numbers.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any, Final

import pytest
from test_component_separator import REF_DUTIES, _run, _spec, _within
from test_w3_pr_states import (
    STREAMS,
    _connection,
    _feed,
    _instance,
    _pressure,
    _sink,
    revision,
)

MODEL: Final = "std.heater"
#: The heaters: (inlet stream, outlet stream, the registered outlet T in K).
HEATERS: Final[dict[str, tuple[int, int, str]]] = {
    "E-101": (5, 6, "515.15"),
    "V-100": (7, 8, "443.15"),
    "E-103": (8, 9, "279.15"),
    "E-108": (15, 16, "363.15"),
}


def heater_revision(name: str) -> dict[str, Any]:
    """The heater `name` (module docstring) in T mode."""
    inlet, outlet, t_out = HEATERS[name]
    assert STREAMS[inlet]["P_Pa"] == STREAMS[outlet]["P_Pa"]
    assert STREAMS[outlet]["T_K"] == t_out
    feed, amounts = _feed(inlet)
    unit = _instance(name, MODEL, "heater", {"pressure_drop": _pressure(0.0, "W3.1a §2")})
    connections = [
        _connection(f"S{inlet}", (f"f{inlet}", "outlet"), (name, "inlet")),
        _connection(f"S{outlet}", (name, "outlet"), (f"k{outlet}", "inlet")),
    ]
    target = {"derived": "T", "version": "1.0.0", "stream": f"S{outlet}"}
    spec = _spec("T_out", target, "temperature", "K", float(t_out))
    return revision(f"w3-wo3b-{name}", [feed, unit, _sink(outlet)], connections, [*amounts, spec])


@pytest.mark.parametrize("name", list(HEATERS))
def test_5_the_heaters_in_t_mode(name: str) -> None:
    """Row 5 item (5): VERIFIED, T_out within 1e-8 relative, the duty within 1e-8 relative +
    τ_E of VCM.A12."""
    _, outlet, t_out = HEATERS[name]
    run = _run(heater_revision(name))
    certificate = run.certificate
    checks = {c.id: c for c in certificate.checks}
    tau_e = float(checks[f"energy_balance.{name}"].tolerance)
    duty = run.state()[f"{name}~Q[duty]"]
    expected = Decimal(REF_DUTIES[name])
    (t,) = [p.temperature for p in run.certified.stream_points if p.connection == f"S{outlet}"]
    print(
        f"\n{name}: {run.result.outcome} {certificate.verification_status}, regularity "
        f"{certificate.regularity.status}; Q {duty!r} W (VCM.A12 {expected}, rel "
        f"{abs(Decimal(duty) - expected) / abs(expected):.2e}, tau_E {tau_e!r}); T{outlet} {t!r}"
    )
    assert certificate.verification_status == "VERIFIED"
    assert _within(t, Decimal(t_out))
    assert _within(duty, expected, tau_e)
