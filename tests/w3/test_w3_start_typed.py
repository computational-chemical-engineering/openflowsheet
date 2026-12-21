"""W3-RV3 (FINDING W3-RV2-F1 (b); DECISION W3-RV3-1): a `DomainError` at a unit's own start, typed.

`std.conversion_reactor` R-100 in T mode (`{derived: T}` on S3, Q free), key C2H4, X = 1, with Cl2
fed at 100.798304444444445 mol/s, short of the 201.59660888888888 mol/s the conversion consumes:
the start's outlet amounts are (0.0, -100.79830444444444, 201.59660888888888, 0.0, 0.0), and its
XP point `reactor_start:S3` refuses them. At a6155610 that `DomainError` left `run_v2_compiled`
untyped (`_reactor_start` -> `_target_flow`). Now the `_STARTS` seat ends the run as the
contract's first opening does (`contract.solve`, F8-FR1-3): `EVALUATION_ERROR`, no attempt, the
message naming the unit and the start, the run certified and not VERIFIED.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Final

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests" / "w3"))
sys.path.insert(0, str(ROOT / "tests" / "f4"))
sys.path.insert(0, str(ROOT / "tests"))

from compose_support import stack  # type: ignore[import-not-found]  # noqa: E402
from test_conversion_reactor import reactor_revision  # noqa: E402

from openflowsheet.application import v2_compiled_run as route  # noqa: E402
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1  # noqa: E402

#: W3-RV2 M1's half of the registered Cl2 feed (201.5966088888889 mol/s).
HALF_CL2: Final = float("100.798304444444445")
MESSAGE: Final = (
    "start: R-100: reactor_start:S3: amounts (0.0, -100.79830444444444, 201.59660888888888, "
    "0.0, 0.0) are not finite and non-negative"
)


def test_reactor_start_out_of_domain_ends_typed() -> None:
    document = reactor_revision("R-100")
    (fed,) = (s for s in document["specifications"] if s["id"] == "n_2_Cl2")
    fed["value"] = HALF_CL2
    run = route.run_v2_compiled(document, stack(), F6_COMPILED_V1)
    assert (run.result.outcome, run.result.message) == ("EVALUATION_ERROR", MESSAGE)
    assert (run.result.attempts, run.result.signature, run.result.closure) == ((), (), ())
    certificate = run.certificate
    assert (certificate.verification_status, certificate.false_success_detected) == (
        "FAILED",
        False,
    )
    # the state is the start's up to R-100 (the feeds' outlets), 0.0 where it did not reach
    state = run.state()
    assert state["S2@mixed~n[Cl2]"] == HALF_CL2
    assert state["S3@mixed~n[Cl2]"] == 0.0
    assert state["R-100~xi[r]"] == 0.0


def test_reactor_start_out_of_domain_on_the_job_route_completes_with_its_bundle(
    tmp_path: Path,
) -> None:
    """W3 review 2, RV3 S1: the same case through the public job route. Before (a6155610) the job
    failed `unsupported` (`_refused_typed`'s `DomainError` branch, `revision_run.py` ~1084); now it
    completes EVALUATION_ERROR, FAILED, with its bundle written."""
    from f8_bundle_v2_support import gate  # type: ignore[import-not-found]
    from test_f8_v2_public import _bundle, _jobs  # type: ignore[import-not-found]

    from openflowsheet.application.local import LocalApplication
    from openflowsheet.application.transaction_types import Change, Edit
    from openflowsheet.run.bundle import read_artifact

    document = reactor_revision("R-100")
    (fed,) = (s for s in document["specifications"] if s["id"] == "n_2_Cl2")
    fed["value"] = HALF_CL2
    with LocalApplication.create(tmp_path / "p", project_id="w3-rv3-s1") as app:
        committed = app.commit_change(
            Change(
                edits=tuple(
                    Edit("set", (key,), value)
                    for key, value in document.items()
                    if key not in ("revision_id", "parent_revision")
                ),
                new_revision_id="w3-rv3-s1-reactor-start",
            ),
            None,
            "w3-rv3-s1",
        )
        assert committed.status == "committed", committed
        assert committed.revision_id is not None
        with gate.pinned_threads():
            run = app.solve(committed.revision_id, "default").as_document()
        assert (run["job_status"], run["solve_path"]) == ("completed", "v2_compiled")
        assert (run["outcome"], run["verification_status"]) == ("EVALUATION_ERROR", "FAILED")
        (job,) = _jobs(app)
        assert _bundle(app, job.job_id).exists()
        # PERF-VCM review S1: the bundle holds the start's state, so this is R-100's start failing
        variables = read_artifact(_bundle(app, job.job_id), "solution-state.json")["variables"]
        assert variables["S2@mixed~n[Cl2]"] == HALF_CL2
        assert (variables["S3@mixed~n[Cl2]"], variables["R-100~xi[r]"]) == (0.0, 0.0)
