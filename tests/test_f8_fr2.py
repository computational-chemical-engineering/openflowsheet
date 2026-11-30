"""LINE07-F6F8-FR2: the v2 identity moves the SL-20 review's F-3 and F-6 decide, and F-7.

F-3 (item 1): the v2 certificate's `unit_checks` carry v1's `bounds_and_domain.<unit>.efficiency`
(`0 < eta <= 1`, judged exactly, v1's `outside`; `verify/thermal.py` `_machine_bounds`), so a
turbine at `eta` 1.5 or 0.0 is graded `FAILED` at that check, where it was `VERIFIED` before.
FB-04's R0 move is pinned and decomposed in `tests/test_f8_v2_route.py`
(`test_fr2_f3_r0_moves_only_by_the_efficiency_row`).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from test_f8_fr1 import _parameter, _public_solve
from test_f8_v2_public import _bundle

from openflowsheet.run.bundle import read_artifact

# -- F-3 -----------------------------------------------------------------------------------------


@pytest.mark.parametrize(("eta", "value"), [(1.5, -0.5), (0.0, 1.0)])
def test_f3_a_turbine_efficiency_outside_0_1_fails_its_check(
    tmp_path: Path, eta: float, value: float
) -> None:
    """Measured before: `eta` 1.5 ended `completed`, `VERIFIED`, with no efficiency row."""
    app, run = _public_solve(tmp_path, _parameter("turbine", "eta", eta), f"fr2-eta-{eta}")
    with app:
        assert (run["job_status"], run["solve_path"]) == ("completed", "v2_compiled")
        assert run["verification_status"] == "FAILED"
        certificate: dict[str, Any] = read_artifact(
            _bundle(app, run["job_id"]), "solution-certificate.json"
        )
    (row,) = [c for c in certificate["checks"] if c["id"] == "bounds_and_domain.turbine.efficiency"]
    assert (row["result"], row["value"], row["tolerance"]) == ("fail", value, 0.0)
