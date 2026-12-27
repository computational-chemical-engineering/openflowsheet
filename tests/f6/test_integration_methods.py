"""F6-INTEG: F4's per-instance methods reach what F6 and ST-V2 added on one method.

P' of `tests/f4/bnd_support.py` (two trains; the second, G -> S3 -> L, under an override) with a
signal from the derived T of S3 into the first train's heater specification: the probe's point,
its start, its row of the certificate and S3's row of the stream table are all the override's.
"""

from __future__ import annotations

import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

TESTS = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(TESTS / part) for part in ("f4", "w3")]

import bnd_support as bs  # noqa: E402
from test_w3_signals import _signal, stack  # noqa: E402

from openflowsheet.application import stream_table  # noqa: E402
from openflowsheet.application.revision_run import run_v2_compiled_session  # noqa: E402
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1  # noqa: E402
from openflowsheet.run import replay_v2  # noqa: E402
from openflowsheet.verify.method_assignment import MethodAssignment  # noqa: E402
from openflowsheet.verify.verdict import CheckPolicy  # noqa: E402

PROBE = {"derived": "T", "version": "1.0.0", "stream": "S3"}


def _document() -> dict[str, Any]:
    document = bs.revision_p(disjoint=True)
    document["connections"].append(_signal("C1", PROBE, {"specification": "T_out"}, "temperature"))
    return document


@pytest.fixture(scope="module")
def solved(tmp_path_factory: pytest.TempPathFactory) -> Iterator[tuple[Path, Any]]:
    """The run of `_document()` and its bundle directory, on the `t4` registry."""
    directory, runs = tmp_path_factory.mktemp("probe") / "bundle", []
    with pytest.MonkeyPatch.context() as patch:
        found = bs.registry()
        bs.serve(found, patch)
        patch.setattr(replay_v2, "default_registry", lambda: found)
        run_v2_compiled_session(
            _document(),
            directory,
            run_id="f6-integ",
            store=stack(),
            policy=F6_COMPILED_V1,
            check_policy=CheckPolicy(),
            policy_requested=F6_COMPILED_V1.policy_id,
            on_run=runs.append,
        )
        yield directory, runs[0]


def test_a_probe_reads_its_streams_method(solved: tuple[Path, Any]) -> None:
    """The probe's point is composed under S3's producer's override, and the certificate
    compares it with that method (`MethodAssignment`), so the run is VERIFIED."""
    _, run = solved
    model = run.problem.model
    assert model.point_composition("C1#xp").method == bs.IG_ID
    assert model.point_composition("T_out#xp").method != bs.IG_ID
    assert (run.result.outcome, run.certificate.verification_status) == ("CONVERGED", "VERIFIED")
    temperatures = {p.connection: p.temperature for p in run.certified.stream_points}
    assert temperatures["S2"] == pytest.approx(temperatures["S3"], abs=1e-6)


def test_the_assignment_reads_a_probe_and_no_signal_as_a_stream() -> None:
    document = _document()
    found = MethodAssignment.read(
        document["property_methods"], document["connections"], document["specifications"]
    )
    default = document["property_methods"]["default"]
    assert (found.of_point("C1#xp"), found.of_point("T_out#xp")) == (bs.IG_ID, default)
    assert (found.of_stream("S3"), found.of_stream("C1")) == (bs.IG_ID, None)


def test_the_stream_table_names_each_rows_method(solved: tuple[Path, Any]) -> None:
    directory, run = solved
    table = stream_table.from_bundle(directory, store=stack())
    methods = {s["id"]: s["substreams"][0]["property_method"] for s in table["streams"]}
    default = _document()["property_methods"]["default"]
    assert methods == {"S1": default, "S2": default, "S3": bs.IG_ID}
    temperatures = {p.connection: p.temperature for p in run.certified.stream_points}
    assert {s["id"]: s["T"] for s in table["streams"]} == temperatures


def test_transport_of_a_v2_run_is_refused(solved: tuple[Path, Any]) -> None:
    """DECISION F6-INTEG-2: no table without the transport cells that were asked for."""
    with pytest.raises(stream_table.StreamTableError) as caught:
        stream_table.from_bundle(solved[0], store=stack(), transport=True)
    message = "construct_unavailable(stream_table:transport, unassigned)"
    assert (caught.value.code, caught.value.message) == ("unsupported", message)
