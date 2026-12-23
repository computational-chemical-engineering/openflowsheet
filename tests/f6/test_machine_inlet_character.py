"""X08-WO5 / review X08 F-1: the machines' `phase_admissibility.<unit>.inlet` row per fluid model.

Sheet §4.8: under `split` a compressor or turbine inlet with LIQUID active (a pump inlet with
VAPOR) fails `inadmissible_phase(inlet, <phase>)`; under `single` there is no character test and
the row is `not_applicable` (batch ruling 12). One case per branch, on the verifier's own
`unit_checks` with the labels it would have opened.
"""

from __future__ import annotations

import dataclasses
from typing import Any

from sheet_method import evidence  # noqa: E402
from test_std_machines import TRB_1, SheetTurbine, run_machine

from openflowsheet.material.model import MaterialModel
from openflowsheet.verify.v2_certificate import _Verifier

ROW = "phase_admissibility.machine.inlet"


class _SingleProvider:
    """The sheet method's provider whose description says `single`."""

    def __init__(self, provider: Any) -> None:
        self._provider = provider

    def describe_method(self) -> Any:
        return dataclasses.replace(self._provider.describe_method(), fluid_model="single")


def _row(fluid_model: str, labels: tuple[str, ...]) -> Any:
    sheet, problem, result = run_machine(SheetTurbine, TRB_1)
    found = evidence(sheet, problem, result)
    if fluid_model == "single":
        original = found.fresh_material

        def single() -> Any:
            # the provider the verifier reads is the point's composition's (F4-BND §4.7)
            model, provider = original()
            compositions = [
                dataclasses.replace(c, provider=_SingleProvider(c.provider))
                for c in model._compositions.values()
            ]
            wrapped = MaterialModel(model._lock, compositions, model._scales)
            return wrapped, _SingleProvider(provider)

        found = dataclasses.replace(found, fresh_material=single)
    verifier = _Verifier(found)
    verifier.labels = {"machine#in": labels}
    (row,) = (c for c in verifier.unit_checks() if c.id == ROW)
    return row


def test_split_liquid_at_a_turbine_inlet_fails() -> None:
    row = _row("split", ("LIQUID",))
    assert row.result == "fail"
    assert row.reason == "inadmissible_phase(inlet, LIQUID)"


def test_single_gives_not_applicable() -> None:
    row = _row("single", ("FLUID",))
    assert row.result == "not_applicable"
    assert "§4.8" in row.reason
    # the same labels that fail under `split` are not tested under `single`
    assert _row("single", ("LIQUID",)).result == "not_applicable"


def test_split_without_the_phase_passes() -> None:
    row = _row("split", ("VAPOR",))
    assert row.result == "pass"
