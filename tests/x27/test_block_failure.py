"""X27-WO4 (review X27-R1, N2): a block that can answer no more ends the run with its own
exception. Nothing between the block and the route takes it for a refused trial."""

from __future__ import annotations

import sys
import threading
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
for place in ("tests/x27",):
    sys.path.insert(0, str(ROOT / place))

import test_unit_block as sheets  # type: ignore[import-not-found]  # noqa: E402
import toy_sieve  # type: ignore[import-not-found]  # noqa: E402

from openflowsheet.application.jobs.interrupt import JobInterrupted, interruptible  # noqa: E402
from openflowsheet.compile.casadi_backend import compile_parametric_twin  # noqa: E402
from openflowsheet.compile.spec import BlockFailedError, DomainError  # noqa: E402
from openflowsheet.registry.tokens import Coded  # noqa: E402

toy = sheets.toy  # the registry of the toy unit, an automatic fixture


class Gone(BlockFailedError):  # noqa: N818 - a test's own
    """A typed failure, as an external unit's."""

    def __init__(self, code: str) -> None:
        super().__init__(Coded(code, {"unit": "A"}), f"{code}(A): a test")


def _fail_from(
    monkeypatch: pytest.MonkeyPatch, method: str, call: int, error: BaseException
) -> None:
    """The sieve's `method` raises `error` from its call number `call` on."""
    answer, asked = getattr(toy_sieve.SieveBlock, method), []

    def failing(self: Any, inputs: Any) -> Any:
        asked.append(inputs)
        if len(asked) >= call:
            raise error
        return answer(self, inputs)

    monkeypatch.setattr(toy_sieve.SieveBlock, method, failing)


@pytest.mark.parametrize("method", ["values", "jacobian"])
def test_the_failure_leaves_the_backend_as_it_is(
    monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str], method: str
) -> None:
    run = sheets._run(sheets._alone(sheets._sieve("A")))  # noqa: SLF001
    x = np.array(run.result.x)
    before = run.problem.residual(x)
    with monkeypatch.context() as patch:
        gone = Gone("external_timeout")
        _fail_from(patch, method, 1, gone)
        with pytest.raises(Gone) as found:
            run.problem.jacobian(x)
        assert found.value is gone
        if method == "values":
            with pytest.raises(Gone):
                run.problem.residual(x)
    assert capfd.readouterr().err == ""  # no traceback of CasADi
    assert run.problem.residual(x) == before  # nothing of the failure is kept


def test_a_failure_leaves_the_parametric_twin_as_it_is(monkeypatch: pytest.MonkeyPatch) -> None:
    run = sheets._run(sheets._alone(sheets._sieve("A")))  # noqa: SLF001
    spec = run.problem.compiled.spec
    name = spec.parameter_ids[0]
    twin = compile_parametric_twin(spec, [name])
    x = np.array(run.result.x)
    _fail_from(monkeypatch, "values", 1, Gone("external_crashed"))
    with pytest.raises(Gone):
        twin.residual(x, {name: float(spec.parameters[name])})


@pytest.mark.parametrize("method, call", [("values", 1), ("values", 4), ("jacobian", 2)])
def test_the_failure_ends_a_solve_in_its_first_call(
    monkeypatch: pytest.MonkeyPatch, method: str, call: int
) -> None:
    """In the recycle, in the first evaluation or within the Newton iteration: the route gets the
    exception itself and ends the run (review 2, ruling (a)). A `DomainError` in its place is a
    refused trial of the solver."""
    document = sheets._recycle(sheets._sieve("A"))  # noqa: SLF001
    gone = Gone("external_crashed")
    with monkeypatch.context() as patch:
        _fail_from(patch, method, call, gone)
        run = sheets._run(document)  # noqa: SLF001
        assert (run.result.outcome, run.result.message) == ("EVALUATION_ERROR", str(gone))
        assert gone.coded in run.notices
        assert run.certificate.as_document()["verification_status"] != "VERIFIED"
    with monkeypatch.context() as patch:
        _fail_from(patch, method, call, DomainError("outside"))
        assert not sheets._run(document).result.converged  # noqa: SLF001


@pytest.mark.parametrize("method, call", [("values", 1), ("values", 4), ("jacobian", 2)])
def test_ctrl_c_in_a_block_ends_the_run(
    monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str], method: str, call: int
) -> None:
    """Review 2, S1: while the model computes, in the recycle. It left the callback as CasADi's
    text, and the run ended `LINE_SEARCH_FAILED`; a job is `cancelled` by the exception itself."""
    pressed = KeyboardInterrupt()
    _fail_from(monkeypatch, method, call, pressed)
    with pytest.raises(KeyboardInterrupt) as found:
        sheets._run(sheets._recycle(sheets._sieve("A")))  # noqa: SLF001
    assert found.value is pressed
    assert capfd.readouterr().err == ""  # no traceback of CasADi


@pytest.mark.parametrize("call", [1, 4])
def test_a_cancelled_job_ends_as_cancelled(monkeypatch: pytest.MonkeyPatch, call: int) -> None:
    """A block hears the cancellation while it waits for its model. CasADi keeps the exception to
    itself; the solver's next event raises it, so the run does not end with an outcome."""
    cancel, answer, asked = threading.Event(), toy_sieve.SieveBlock.values, []

    def waiting(self: Any, inputs: Any) -> Any:
        asked.append(inputs)
        if len(asked) >= call:
            cancel.set()
            raise JobInterrupted("cancel_requested")
        return answer(self, inputs)

    monkeypatch.setattr(toy_sieve.SieveBlock, "values", waiting)
    with interruptible(cancel, None), pytest.raises(JobInterrupted):
        sheets._run(sheets._recycle(sheets._sieve("A")))  # noqa: SLF001
