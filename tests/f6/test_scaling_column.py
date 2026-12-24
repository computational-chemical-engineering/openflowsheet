"""E-F6-15's column (`scripts/f6_scaling.py`, LINE07 F6-WO8b) at 5 and 10 stages: one stage
template, N instances of the registered slot shape, is the flowsheet written flat by hand. No
time is asserted here; the slopes are the script's measurement."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts")]

import f6_scaling as scaling  # noqa: E402

from openflowsheet.application import v2_compiled_run as route  # noqa: E402
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1  # noqa: E402
from openflowsheet.revision_v2 import RevisionV2, parse  # noqa: E402
from openflowsheet.units_v2.templates import flatten  # noqa: E402

COMPONENTS: Final = ("N2", "CH4", "CO2", "C2H6", "C3H8", "C2H4", "HCl", "Cl2", "VC", "EDC")
SIZES: Final = (5, 10)


class _Reached(Exception):  # noqa: N818 - not an error: the run is stopped where the test wants
    pass


def _until(
    monkeypatch: pytest.MonkeyPatch, name: str, document: Any, library: dict[str, Any]
) -> Any:
    """The first argument `route.<name>` is called with in a run of `document`."""

    def reached(first: Any, *_: Any, **__: Any) -> Any:
        raise _Reached(first)

    with monkeypatch.context() as patch, pytest.raises(_Reached) as found:
        patch.setattr(route, name, reached)
        route.run_v2_compiled(document, scaling.stack(library), F6_COMPILED_V1)
    return found.value.args[0]


def _connection(ident: str) -> set[str]:
    amounts = {f"{ident}@mixed~n[{c}]" for c in COMPONENTS}
    return amounts | {f"{ident}~h", f"{ident}~P"}


@pytest.mark.parametrize("stages", SIZES)
def test_the_column_is_one_template_and_flattens_to_the_flat_document(stages: int) -> None:
    document, library = scaling.column(stages)
    parse(document)  # the registered slot shape: the v2 schema closes it
    (sha,) = library
    slots = [i["template"] for i in document["instances"] if "template" in i]
    assert [s["revision"] for s in slots] == [sha] * stages
    flat = flatten(document, library.get, "root")
    assert flat.document == scaling.flat_column(stages)
    assert flat.sources == tuple(sorted((f"s{k}", sha) for k in range(1, stages + 1)))


@pytest.mark.parametrize("stages", SIZES)
def test_the_compiled_column_is_square_and_its_flat_twin(
    stages: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    ours = _until(monkeypatch, "_start", *scaling.column(stages))
    twin = _until(monkeypatch, "_start", RevisionV2(scaling.flat_column(stages)), {})
    numbers = range(1, stages + 1)
    connections = ["v_feed", "l_feed", *(f"{s}{k}" for s in "vl" for k in numbers)]
    connections += [f"s{k}/feed" for k in numbers]
    expected = set().union(*map(_connection, connections))
    expected |= {f"s{k}/drum~{name}" for k in numbers for name in ("x[h]", "Q[duty]")}
    expected |= {f"{feed}~x[feed_t]" for feed in ("gas", "liquid")}
    assert set(ours.variable_ids) == expected
    assert len(ours.row_ids) == len(ours.variable_ids) == len(expected)
    assert ours.variable_ids == twin.variable_ids
    assert ours.row_ids == twin.row_ids
    assert ours.backend.structural_pattern() == twin.backend.structural_pattern()
    metadata, other = ours.backend.metadata, twin.backend.metadata
    assert metadata.constants_sha256 == other.constants_sha256
    assert metadata.model_version != other.model_version  # the `template` rows (F6-WO8)


def test_the_solution_is_bitwise_the_flat_one(monkeypatch: pytest.MonkeyPatch) -> None:
    """Five stages, solved on both; the evidence `certify` receives holds the solution."""
    ours = _until(monkeypatch, "certify", *scaling.column(5))
    twin = _until(monkeypatch, "certify", RevisionV2(scaling.flat_column(5)), {})
    assert ours.outcome == twin.outcome == "CONVERGED"
    assert np.asarray(ours.x).tobytes() == np.asarray(twin.x).tobytes()
