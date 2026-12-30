"""The registered set (`docs/derivations/TX-registration.md` section 1, without TX-8) and its runs,
each made once."""

from __future__ import annotations

import functools
import json
from collections.abc import Callable
from typing import Any

from cases import (  # type: ignore[import-not-found]
    REFERENCE,
    SCRIPTS,
    Case,
    Chosen,
    chosen,
    dimer,
    heated,
)
from event_cases import (  # type: ignore[import-not-found]
    drum,
    drum_with_loop,
    level_loop,
    robertson_recorded,
    two_tanks,
    vessel,
)

IDAS = json.loads((SCRIPTS / "tx_idas_probe.json").read_text(encoding="utf-8"))
#: The maker and the horizon.
CASES: dict[str, tuple[Callable[[], Case], float]] = {
    "TX-1": (heated, 2000.0),
    "TX-2": (two_tanks, 1000.0),
    "TX-3": (dimer, 200.0),
    "TX-4": (drum, 4000.0),
    "TX-5": (vessel, 200.0),
    "TX-6": (robertson_recorded, 4e10),
    "TX-7B": (level_loop, 1000.0),
    "TX-9B": (drum_with_loop, 4000.0),
}
#: Accepted steps and E/rtol of the design's probe (TX-design section 1).
PROBE = {
    "TX-1": {1e-4: (54, 1.12), 1e-6: (99, 0.43), 1e-8: (171, 3.54)},
    "TX-2": {1e-4: (66, 1.92), 1e-6: (126, 2.03), 1e-8: (225, 10.8)},
    "TX-3": {1e-4: (33, 4.70), 1e-6: (64, 7.36), 1e-8: (123, 5.23)},
    "TX-4": {1e-4: (149, 2.64), 1e-6: (290, 5.54), 1e-8: (534, 11.4)},
    "TX-5": {1e-4: (22, 1.03), 1e-6: (38, 3.76), 1e-8: (67, 3.98)},
    "TX-6": {1e-4: (267, 1.56), 1e-6: (444, 1.35), 1e-8: (869, 3.19)},
    "TX-7B": {1e-4: (119, 1.61), 1e-6: (217, 1.11), 1e-8: (363, 8.04)},
    "TX-8": {1e-4: (1000, 0.004), 1e-6: (1262, 0.30), 1e-8: (2135, 5.61)},
    "TX-9B": {1e-4: (168, 5.36), 1e-6: (332, 4.47), 1e-8: (624, 7.29)},
}


@functools.cache
def registered(case_id: str, rtol: float) -> Chosen:
    case, t_end = CASES[case_id]
    return chosen(case(), t_end, rtol)


def events_of(case_id: str) -> list[Any]:
    """The registered events, TX-7S's under back-calculation."""
    reference = REFERENCE["cases"][case_id]
    found: list[Any] = reference.get("back_calculation", reference)["events"]
    return found
