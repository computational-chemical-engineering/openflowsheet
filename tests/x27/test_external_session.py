"""X27-WO4: the session with an external model, gates G8 and G9 of
`docs/design/X27-external-models.md` (section 12), and the two lines "WO4" of its section 13.

G9: each fault gives its code within the time limit and 5 s, and no child is left; the fixture
`children` checks the latter after every test of this file. G8: one child per unit and run, one
more for the verifier, and the time of an exchange. Everything here runs on every platform but
what is marked; no test depends on a margin of less than some seconds, but G8's, which is a tenth
percentile.
"""

from __future__ import annotations

import errno
import io
import json
import os
import statistics
import subprocess
import sys
import threading
import time
from collections.abc import Iterator
from dataclasses import replace
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
for entry in ("tests/x27", "tests"):
    sys.path.insert(0, str(ROOT / entry))

import external_children as kids  # type: ignore[import-not-found]  # noqa: E402
from m02_child_support import KILL, ended  # type: ignore[import-not-found]  # noqa: E402

from openflowsheet.adapters.external import (  # noqa: E402
    child_process,
    error_output,
    launcher,
    session,
)
from openflowsheet.adapters.external.child_process import ChildProcess  # noqa: E402
from openflowsheet.adapters.external.session import (  # noqa: E402
    CallBudget,
    ExternalSession,
    SessionLimits,
)
from openflowsheet.application.jobs.interrupt import JobInterrupted, interruptible  # noqa: E402
from openflowsheet.compile.casadi_backend import compile_problem  # noqa: E402
from openflowsheet.compile.spec import EquationSpec, ProblemSpec  # noqa: E402
from openflowsheet.compiled import EvaluationContext  # noqa: E402
from openflowsheet.units_v2.external_block import (  # noqa: E402
    ExternalBlock,
    ExternalCalls,
    ExternalFault,
    ExternalRefusal,
)

WINDOWS: Final = sys.platform == "win32"
#: G9: the time beyond a limit, seconds.
SPARE_S: Final = 5.0
#: G8: the time of one exchange beyond the model's, seconds.
OVERHEAD_S: Final = 1e-3


@pytest.fixture(autouse=True)
def children(monkeypatch: pytest.MonkeyPatch) -> Iterator[list[ChildProcess]]:
    """Every child started in the test, in order. Afterwards none is left."""
    started: list[ChildProcess] = []
    start = ChildProcess.start

    def recorded(*given: Any) -> ChildProcess:
        started.append(start(*given))
        return started[-1]

    monkeypatch.setattr(ChildProcess, "start", recorded)
    yield started
    for child in started:
        assert child.process.returncode is not None
        assert ended(child.process.pid)


def _block(model: ExternalSession, calls: ExternalCalls | None = None) -> ExternalBlock:
    unit = kids.interface(model.program, model.unit)
    return ExternalBlock(f"{model.unit}#ext", unit, calls or ExternalCalls(model))


def _code(error: pytest.ExceptionInfo[ExternalFault]) -> tuple[str, dict[str, str]]:
    return error.value.coded.code, dict(error.value.coded.params)


# -- answers --------------------------------------------------------------------------------------


def test_answers_are_the_models_own_bit_for_bit(tmp_path: Path) -> None:
    with kids.session(kids.package(tmp_path / "p")) as model:
        found = model(kids.STATE, "trial")
        again = model(kids.STATE, "jacobian")
        assert model.fingerprint["python"].startswith("3.")
        assert len(model.seconds) == 2 and min(model.seconds) > 0.0
    law = kids.law(kids.SHIFT)
    u = dict(zip(model.opening.inputs, kids.STATE, strict=True))
    y, reports, slopes = law.ShiftReactor(model.opening).linearize(u)
    assert found.status == again.status == "ok"
    assert found.y == again.y == tuple(y[name] for name in model.opening.outputs)
    assert found.reports == reports and found.jacobian is None
    assert again.jacobian == tuple(
        tuple(slopes[i][o] for i in model.opening.inputs) for o in model.opening.outputs
    )


def test_a_checkout_with_crlf_has_the_same_digest(tmp_path: Path) -> None:
    """N3: the child reads line ends as the registration does."""
    place = kids.package(tmp_path / "p")
    plain = kids.program(place).description
    for name in ("external-unit.json", *plain.files):
        data = (place / name).read_bytes()
        assert b"\r\n" not in data
        (place / name).write_bytes(data.replace(b"\n", b"\r\n"))
    assert b"\r\n" in (place / "external-unit.json").read_bytes()
    with kids.session(place) as model:
        assert model.program.description.sha256 == plain.sha256
        assert model(kids.STATE, "trial").status == "ok"


def test_a_refused_trial_goes_on(tmp_path: Path) -> None:
    """`out_of_range`, `not_converged` and `failed` are answers: the session stays."""
    body = """
import os
from ofs_unit import NotConverged, serve
from model import ShiftReactor

class Odd(ShiftReactor):
    def calculate(self, u):
        if u["volume"] == 2.0:
            raise NotConverged("residual \\x1b[31m0.5 \\u202e" + "x" * 1000)
        if u["volume"] == 3.0:
            return {"retentate.n.CO": 1.0}, {}
        print("text for a person")
        os.write(1, b"and of a compiled library")
        return super().calculate(u)

serve(Odd)
"""
    place = kids.package(
        tmp_path / "p", files={"odd.py": body}, change={"command": ["{python}", "odd.py"]}
    )
    with kids.session(place) as model:
        u = kids.STATE[:-1]
        cold = model((*u[:6], 10.0, *u[7:], 1.0), "trial")
        assert (cold.status, cold.quantity, cold.y) == ("out_of_range", "feed.T", None)
        slow = model((*u, 2.0), "trial")
        assert slow.status == "not_converged" and slow.message is not None
        assert slow.message.startswith("residual \\x1b[31m0.5 \\u202e")
        assert slow.message.isprintable() and len(slow.message) <= 303
        wrong = model((*u, 3.0), "trial")
        assert wrong.status == "failed" and "missing or unknown" in (wrong.message or "")
        assert model((*u, 1.0), "trial").status == "ok"
    log = (tmp_path / "p-R1" / "child.stderr").read_text("utf-8")
    assert "text for a person" in log and "and of a compiled library" in log


def test_numbers_of_numpy_are_numbers(tmp_path: Path) -> None:
    """Review 2, S4: in y, in the reports and in the derivatives; an array of two is none."""
    body = """
import numpy as np
from ofs_unit import serve
from model import ShiftReactor

class Typed(ShiftReactor):
    def calculate(self, u):
        y, reports = super().calculate(u)
        y = {name: np.array([value]) for name, value in y.items()}
        if u["volume"] == 2.0:
            y["retentate.T"] = np.array([1.0, 2.0])
        if u["volume"] == 3.0:
            y["retentate.T"] = "620"
        return y, {name: np.int64(1) for name in reports}

    def linearize(self, u):
        y, reports, slopes = super().linearize(u)
        slopes = {i: {o: np.float64(d) for o, d in column.items()} for i, column in slopes.items()}
        return {name: np.float32(value) for name, value in y.items()}, reports, slopes

serve(Typed)
"""
    change = {"command": ["{python}", "typed.py"]}
    place = kids.package(tmp_path / "p", files={"typed.py": body}, change=change)
    with kids.session(kids.package(tmp_path / "q")) as plain, kids.session(place) as model:
        expected, found = (m(kids.STATE, "jacobian") for m in (plain, model))
        assert found.y == tuple(float(np.float32(value)) for value in expected.y or ())
        assert found.jacobian == expected.jacobian
        found = model(kids.STATE, "trial")
        assert found.y == expected.y and set(found.reports.values()) == {1.0}
        for volume in (2.0, 3.0):
            assert model((*kids.STATE[:-1], volume), "trial").status == "failed"
        assert model.fault is None


def test_a_program_of_the_model_has_no_part_in_the_messages(tmp_path: Path) -> None:
    """Review 2, S5: it reads its standard input to the end, and so does the model itself; what it
    prints goes to the error output."""
    body = """
import subprocess, sys
from ofs_unit import serve
from model import ShiftReactor

READS = "import sys; print('read', repr(sys.stdin.read()), flush=True)"

class Starts(ShiftReactor):
    def calculate(self, u):
        subprocess.run([sys.executable, "-c", READS], check=True)
        print("the model read", repr(sys.stdin.read()))
        return super().calculate(u)

serve(Starts)
"""
    change = {"command": ["{python}", "starts.py"]}
    place = kids.package(tmp_path / "p", files={"starts.py": body}, change=change)
    with kids.session(place, limits=SessionLimits(call_s=60.0)) as model:
        for volume in (1.0, 2.0):
            assert model((*kids.STATE[:-1], volume), "trial").status == "ok"
    log = (tmp_path / "p-R1" / "child.stderr").read_text("utf-8").splitlines()
    assert sorted(log) == ["read ''"] * 2 + ["the model read ''"] * 2


def test_the_child_sees_the_allowlist_and_a_private_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("OFS_A_SECRET", "token")
    monkeypatch.setenv("PYTHONPATH", str(tmp_path / "elsewhere"))
    body = """
import json, os, sys
with open("seen.json", "w") as stream:
    json.dump({"environment": dict(os.environ), "path": sys.path, "cwd": os.getcwd()}, stream)
import model
from ofs_unit import serve
serve(model.ShiftReactor)
"""
    place = kids.package(
        tmp_path / "p", files={"seen.py": body}, change={"command": ["{python}", "seen.py"]}
    )
    before = sorted(path.name for path in place.iterdir())
    with kids.session(place) as model:
        directory = tmp_path / "p-R1"
        seen = json.loads((directory / "seen.json").read_text("utf-8"))
        allowed = launcher.scrubbed_environment(directory, directory)
        assert model(kids.STATE, "trial").status == "ok"
    added = {"LC_CTYPE", "__CF_USER_TEXT_ENCODING", "__PYVENV_LAUNCHER__"}  # the system's own
    assert {k.upper() for k in seen["environment"]} <= {k.upper() for k in allowed} | added
    assert Path(seen["cwd"]).samefile(directory)
    assert Path(seen["path"][0]).samefile(place)
    assert str(tmp_path / "elsewhere") not in seen["path"]
    assert sorted(path.name for path in place.iterdir()) == before  # no bytecode either


@pytest.mark.parametrize("command", [["{python}", "-m", "model"], [sys.executable, "./model.py"]])
def test_other_ways_to_name_the_program(tmp_path: Path, command: list[str]) -> None:
    with kids.session(kids.package(tmp_path / "p", change={"command": command})) as model:
        assert model(kids.STATE, "trial").status == "ok"


def test_a_file_in_an_option_is_found(tmp_path: Path) -> None:
    """The working directory is the session's, so `--data=table.csv` becomes an absolute path; a
    value that is no file of the package stays as it is."""
    body = """
import sys
from ofs_unit import serve
from model import ShiftReactor

class Reads(ShiftReactor):
    def __init__(self, opened):
        super().__init__(opened)
        data, mode = sys.argv[1:]
        assert mode == "--mode=table"
        with open(data.removeprefix("--data=")) as stream:
            self.pressure = float(stream.read())

    def calculate(self, u):
        y, reports = super().calculate(u)
        return {**y, "permeate.P": self.pressure}, reports

serve(Reads)
"""
    change = {"command": ["{python}", "reads.py", "--data=table.csv", "--mode=table"]}
    files = {"reads.py": body, "table.csv": "123456.0\n"}
    with kids.session(kids.package(tmp_path / "p", files=files, change=change)) as model:
        answer = model(kids.STATE, "trial")
        assert 123456.0 in (answer.y or ())


def test_the_numba_cache_is_the_environments(tmp_path: Path) -> None:
    """It outlives the session, so compiled code is there for the next run; without an environment
    it is in the session's directory."""
    body = """
import os
from ofs_unit import NotConverged, serve
from model import ShiftReactor

class Says(ShiftReactor):
    def calculate(self, u):
        raise NotConverged(os.path.basename(os.path.dirname(os.environ["NUMBA_CACHE_DIR"])))

serve(Says)
"""
    change = {"command": ["{python}", "says.py"]}
    found = kids.program(kids.package(tmp_path / "p", files={"says.py": body}, change=change))
    for k, root in enumerate((None, tmp_path / "environment")):
        given = replace(found, environment_root=root)
        directory = tmp_path / f"d-{k}"
        with ExternalSession("R1", given, kids.opening(given), directory) as model:
            assert model(kids.STATE, "trial").message == (root or directory).name


# -- G9 -------------------------------------------------------------------------------------------

INVALID: Final = "external_answer_invalid"


@pytest.mark.parametrize(
    ("fault", "code", "reason", "words"),
    [
        ("exit_calculate", "external_crashed", None, r"exit code 3; .*no licence\\x1b\[31m for"),
        ("half_calculate", "external_crashed", None, "exit code 0"),
        ("abort_calculate", "external_crashed", None, "exit code" if WINDOWS else "signal 6"),
        ("text_calculate", INVALID, "not_json", "iteration 1: residual 0.5"),
        ("nan", INVALID, "not_finite", "NaN"),
        ("infinity", INVALID, "not_finite", "not finite"),
        ("flag", INVALID, "not_finite", "something else than numbers"),
        ("null_flow", INVALID, "y_not_finite", "retentate.n.CO is not a finite number"),
        ("short", INVALID, "y_length", "15 numbers in place of 16"),
        ("other_id", INVALID, "id", "another question than number 1"),
        ("member", INVALID, "members", "unknown members: report"),
        ("report", INVALID, "reports", "does not name: peak"),
    ],
)
def test_g9_a_fault_ends_the_run_with_its_code(
    tmp_path: Path, fault: str, code: str, reason: str | None, words: str
) -> None:
    limits = SessionLimits(end_s=30.0)  # a loaded machine may be slow to say how a child ended
    with kids.session(kids.faulty(tmp_path / "p", fault), limits=limits) as model:
        block, begun = _block(model), time.monotonic()
        with pytest.raises(ExternalFault, match=words) as found:
            block.values(kids.STATE)
        assert time.monotonic() - begun <= 10.0 + SPARE_S  # the example's `limit_s` is 10
        assert _code(found) == (code, {"unit": "R1"} | ({"reason": reason} if reason else {}))


@pytest.mark.parametrize("fault", ["negative", "defect"])
def test_g9_a_wrong_number_is_a_refused_trial(tmp_path: Path, fault: str) -> None:
    with kids.session(kids.faulty(tmp_path / "p", fault)) as model:
        with pytest.raises(ExternalRefusal) as found:
            _block(model).values(kids.STATE)
        assert found.value.coded is not None
        code = {"negative": "external_negative_flow", "defect": "external_balance_defect"}[fault]
        assert found.value.coded.code == code
        assert model.fault is None  # the child goes on


def test_g9_a_call_that_hangs(tmp_path: Path, children: list[ChildProcess]) -> None:
    limits = SessionLimits(call_s=2.0)
    with kids.session(kids.faulty(tmp_path / "p", "hang_calculate"), limits=limits) as model:
        begun = time.monotonic()
        with pytest.raises(ExternalFault, match="no answer within") as found:
            model(kids.STATE, "trial")
        took = time.monotonic() - begun
        assert 2.0 <= took <= 2.0 + SPARE_S
        assert _code(found) == ("external_timeout", {"unit": "R1"})
        assert children[0].process.returncode is not None  # gone before the fault is told
        for purpose in ("trial", "jacobian"):  # the first fault stays, and nothing starts again
            with pytest.raises(ExternalFault) as again:
                model((*kids.STATE[:-1], 2.0), purpose)
            assert again.value is found.value is model.fault
        assert len(children) == 1


def test_the_limit_is_the_descriptions(tmp_path: Path) -> None:
    place = kids.faulty(tmp_path / "p", "hang_calculate")
    path = place / "external-unit.json"
    document = json.loads(path.read_text("utf-8"))
    path.write_text(json.dumps({**document, "time": {"limit_s": 1.5}}), encoding="utf-8")
    with kids.session(place) as model:
        begun = time.monotonic()
        with pytest.raises(ExternalFault, match=r"external_timeout\(R1\)"):
            model(kids.STATE, "trial")
        assert 1.5 <= time.monotonic() - begun <= 1.5 + SPARE_S
    assert session.CALL_LIMIT_S == 60.0 and SessionLimits().start_s == 120.0
    assert kids.program(kids.package(tmp_path / "q", change={"time": {}})).limit_s(60.0) == 60.0


@pytest.mark.parametrize(
    ("fault", "code", "words"),
    [
        ("exit_hello", "external_crashed", "exit code 3"),
        ("text_hello", INVALID, "not a JSON message"),
        ("digest", "external_environment_changed", "another description"),
        ("protocol", "external_environment_changed", r"speaks ofs-unit-v2, not ofs-unit-v1$"),
        ("names", INVALID, "the inputs are not feed.n.CO"),
        ("exit_open", "external_crashed", "exit code 3"),
    ],
)
def test_g9_a_fault_at_the_start(
    tmp_path: Path, children: list[ChildProcess], fault: str, code: str, words: str
) -> None:
    with pytest.raises(ExternalFault, match=words) as found:
        kids.session(kids.faulty(tmp_path / "p", fault))
    assert _code(found)[0] == code
    assert len(children) == 1


@pytest.mark.parametrize("kind", ["hello", "open"])
def test_g9_a_start_that_hangs(tmp_path: Path, kind: str) -> None:
    place, begun = kids.faulty(tmp_path / "p", f"hang_{kind}"), time.monotonic()
    with pytest.raises(ExternalFault, match=r"external_timeout\(R1\)"):
        kids.session(place, limits=SessionLimits(start_s=3.0))
    assert 3.0 <= time.monotonic() - begun <= 3.0 + SPARE_S


def test_hello_and_open_have_one_limit_together(tmp_path: Path) -> None:
    """Each takes 2 s of the 3 s (X27-WO4-5)."""
    with pytest.raises(ExternalFault, match=r"external_timeout\(R1\)"):
        kids.session(kids.faulty(tmp_path / "p", "slow"), limits=SessionLimits(start_s=3.0))


def test_a_derivative_without_a_row(tmp_path: Path) -> None:
    with kids.session(kids.faulty(tmp_path / "p", "matrix")) as model:
        with pytest.raises(ExternalFault, match="J does not have 16 rows") as found:
            _block(model).jacobian(kids.STATE)
        assert _code(found)[1]["reason"] == "J_length"


def test_a_child_that_ignores_close_and_term_is_killed(
    tmp_path: Path, children: list[ChildProcess]
) -> None:
    """The kill chain of the launcher: `close`, then TERM, then KILL."""
    limits = SessionLimits(end_s=0.5, kill_grace_s=0.5)
    model = kids.session(kids.faulty(tmp_path / "p", "deaf"), limits=limits)
    assert model(kids.STATE, "trial").status == "ok"
    begun = time.monotonic()
    model.close()
    assert time.monotonic() - begun <= 1.0 + SPARE_S
    killed = children[0].process.returncode
    assert killed == (child_process.KILLED_EXIT_CODE if WINDOWS else -KILL)
    assert model.fault is None


def test_a_crash_is_seen_although_a_process_holds_the_output(tmp_path: Path) -> None:
    """A child that dies and leaves a process behind: the crash is told, not the time limit."""
    place = kids.faulty(tmp_path / "p", "child_of_child")
    with kids.session(place, limits=SessionLimits(call_s=40.0)) as model:
        try:
            with pytest.raises(ExternalFault, match=r"external_crashed\(R1\): exit code 4"):
                model(kids.STATE, "trial")
        finally:
            left = int((tmp_path / "p-R1" / "left.pid").read_text())
            if WINDOWS:  # the job of the child ends it
                _until(lambda: ended(left), SPARE_S)
            elif not ended(left):
                os.kill(left, KILL)


EMPTIES: Final = """
import os, sys
from ofs_unit import serve
from model import ShiftReactor

class Empties(ShiftReactor):
    def calculate(self, u):
        for name in os.listdir():
            try:
                os.remove(name)
            except OSError:
                pass  # Windows keeps a file that is open
        sys.stderr.flush()
        os._exit(3)

serve(Empties)
"""


def test_a_crash_in_an_emptied_directory_is_a_crash(tmp_path: Path) -> None:
    """Review 2, M1: the error output is gone with the directory's files. The compiled problem
    raises the fault; its status `error` would be a refused trial."""
    change = {"command": ["{python}", "empties.py"]}
    place = kids.package(tmp_path / "p", files={"empties.py": EMPTIES}, change=change)
    with kids.session(place, limits=SessionLimits(end_s=30.0)) as model:
        problem, context = _problem(_block(model))
        for _ in range(2):
            with pytest.raises(ExternalFault, match=r"external_crashed\(R1\): exit code 3"):
                problem.residual(np.array([*kids.STATE, *([0.0] * 16)]), context)


@pytest.mark.parametrize("removed", [False, True])
@pytest.mark.parametrize("answers", [False, True])
def test_the_error_output_has_a_limit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, answers: bool, removed: bool
) -> None:
    """Review 2, S3: a model that writes too much and then computes on, and one that answers. Also
    when it has removed the file, which Windows does not allow. The model writes 4 MB and no more,
    whatever the session does: an endless one filled a shared disk when a mutant ran."""
    assert session.STDERR_LIMIT == 64 * 1024 * 1024
    monkeypatch.setattr(session, "STDERR_LIMIT", 1_000_000)
    body = f"""
import os, sys, time
from ofs_unit import serve
from model import ShiftReactor

class Loud(ShiftReactor):

    def calculate(self, u):
        if {removed} and os.name == "posix" and os.path.exists("child.stderr"):
            os.remove("child.stderr")
        for _ in range(400):
            sys.stderr.write("residual\\n" * 1111)
        sys.stderr.flush()
        if not {answers}:
            time.sleep(60.0)
        return super().calculate(u)

serve(Loud)
"""
    change = {"command": ["{python}", "loud.py"]}
    place = kids.package(tmp_path / "p", files={"loud.py": body}, change=change)
    with kids.session(place, limits=SessionLimits(call_s=20.0)) as model:
        with pytest.raises(ExternalFault, match="more than 1000000 bytes of error") as found:
            model(kids.STATE, "trial")
        assert _code(found) == (INVALID, {"unit": "R1", "reason": "stderr_size"})


#: Writes `sys.argv[1]` bytes to its error output, in pieces, and ends by itself.
WRITES: Final = """
import sys
left = int(sys.argv[1])
while left > 0:
    piece = b"x" * min(left, 100_000)
    sys.stderr.buffer.write(piece)
    left -= len(piece)
"""


@pytest.mark.parametrize(
    ("written", "kept", "passed"),
    [(0, 0, False), (1_000_000, 1_000_000, False), (1_000_001, 1_000_000, True)]
    + [(50_000_000, 1_000_000, True)],
)
def test_the_file_never_passes_the_limit_and_the_writer_never_waits(
    tmp_path: Path, written: int, kept: int, passed: bool
) -> None:
    """The writer ends by itself, and only because its pipe is emptied to the end."""
    path = tmp_path / "child.stderr"
    command = [sys.executable, "-I", "-c", WRITES, str(written)]
    with subprocess.Popen(command, stderr=subprocess.PIPE) as child:
        assert child.stderr is not None
        errors = error_output.ErrorOutput(child.stderr, path, 1_000_000)
        assert child.wait(timeout=60.0) == 0
        errors.join(60.0)
    assert (path.stat().st_size, errors.passed) == (kept, passed)
    assert errors.tail == b"x" * min(written, 4096)


def test_a_full_disk_does_not_stop_the_reading(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    class Full(io.BytesIO):
        def write(self, data: Any) -> int:
            raise OSError(errno.ENOSPC, "No space left on device")

    monkeypatch.setattr(error_output, "open", lambda *given, **more: Full(), raising=False)
    command = [sys.executable, "-I", "-c", WRITES, "1000000"]
    with subprocess.Popen(command, stderr=subprocess.PIPE) as child:
        assert child.stderr is not None
        errors = error_output.ErrorOutput(child.stderr, tmp_path / "child.stderr", 2_000_000)
        assert child.wait(timeout=60.0) == 0
        errors.join(60.0)
    assert errors.tail == b"x" * 4096 and not errors.passed


@pytest.mark.parametrize("error", [RuntimeError, FileNotFoundError, MemoryError, RecursionError])
@pytest.mark.parametrize(
    "place", ["_interrupted", "written", "read_line", "read_answer", "take", "ask", "terminate"]
)
def test_whatever_fails_in_a_question_is_a_fault(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    children: list[ChildProcess],
    place: str,
    error: type[Exception],
) -> None:
    """Review 2, M1: the class is closed. Each step of a question fails in turn."""

    def failing(*given: Any) -> Any:
        if given == ({"message": "close"},):  # the thread's own, after the fault
            return b""
        raise error("no such thing")

    with kids.session(kids.package(tmp_path / "p")) as model:
        problem, context = _problem(_block(model))
        with monkeypatch.context() as patch:
            owner = {"take": model.limits.calls, "ask": model._exchange}.get(place, session)  # noqa: SLF001
            patch.setattr(ChildProcess if place == "terminate" else owner, place, failing)
            if place == "terminate":  # the first fault is told, although the end fails too
                patch.setattr(session, "read_line", lambda line: {})
            with pytest.raises(ExternalFault) as found:
                problem.residual(np.array([*kids.STATE, *([0.0] * 16)]), context)
        assert found.value is model.fault
        code, words = _code(found)[0], str(found.value)
        if place == "terminate":
            assert code == INVALID
        else:
            assert code == "external_crashed" and f"{error.__name__}: no such thing" in words
        assert children[0].process.returncode is not None


@pytest.mark.parametrize("kind", [KeyboardInterrupt, SystemExit])
def test_the_end_of_the_program_leaves_as_it_is(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, children: list[ChildProcess], kind: Any
) -> None:
    def failing(*given: Any) -> Any:
        raise kind

    with kids.session(kids.package(tmp_path / "p")) as model:
        monkeypatch.setattr(session, "read_line", failing)
        with pytest.raises(kind):
            model(kids.STATE, "trial")
        assert model.fault is None and children[0].process.returncode is not None


def test_whatever_fails_at_the_start_is_a_fault(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, children: list[ChildProcess]
) -> None:
    place = kids.package(tmp_path / "p")
    (tmp_path / "p-R2").write_text("a file, no directory")
    with pytest.raises(ExternalFault) as found:
        kids.session(place, "R2")
    assert _code(found)[0] == "external_start_failed" and children == []

    def failing(line: bytes) -> Any:
        raise RuntimeError("no such thing")

    monkeypatch.setattr(session, "read_line", failing)
    with pytest.raises(ExternalFault) as found:
        kids.session(place)
    reason = "RuntimeError: no such thing"
    assert _code(found) == ("external_start_failed", {"unit": "R1", "reason": reason})


# -- the ends of a session ------------------------------------------------------------------------


def test_an_error_of_the_caller_ends_the_child(
    tmp_path: Path, children: list[ChildProcess]
) -> None:
    """Within `with`, as the route holds a session: at once, not at some later call."""
    with pytest.raises(ZeroDivisionError):
        with kids.session(kids.package(tmp_path / "p")) as model:
            model(kids.STATE, "trial")
            raise ZeroDivisionError
    assert children[0].process.returncode is not None
    assert model.fault is None


def test_ctrl_c_twice_leaves_no_child(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, children: list[ChildProcess]
) -> None:
    """Review 2, N3: the second comes while the child has its time between TERM and KILL."""
    model = kids.session(kids.faulty(tmp_path / "p", "deaf"))
    process, wait = children[0].process, children[0].process.wait

    def interrupted(timeout: float | None = None) -> int:
        if timeout is not None:
            raise KeyboardInterrupt
        return wait()

    monkeypatch.setattr(process, "wait", interrupted)
    with pytest.raises(KeyboardInterrupt):
        model.close()
    assert process.returncode is not None


def test_an_orderly_end(tmp_path: Path, children: list[ChildProcess]) -> None:
    with kids.session(kids.package(tmp_path / "p"), limits=SessionLimits(end_s=60.0)) as model:
        model(kids.STATE, "trial")
    assert SessionLimits().end_s == 2.0
    assert children[0].process.returncode == 0  # by itself, not by a signal
    model.close()  # once more does nothing
    assert model.fault is None
    for _ in range(2):  # a question to a dead child is a fault, no refused trial
        with pytest.raises(ExternalFault, match="the session has ended") as found:
            model(kids.STATE, "trial")
        assert _code(found) == ("external_crashed", {"unit": "R1"})


def test_an_interrupt_ends_the_child(tmp_path: Path, children: list[ChildProcess]) -> None:
    """The cooperative check of a job is heard while the model computes."""
    cancel = threading.Event()
    limits = SessionLimits(call_s=60.0)
    with kids.session(kids.faulty(tmp_path / "p", "hang_calculate"), limits=limits) as model:
        timer = threading.Timer(0.5, cancel.set)
        timer.start()
        begun = time.monotonic()
        with interruptible(cancel, None):
            with pytest.raises(JobInterrupted):
                model(kids.STATE, "trial")
            assert time.monotonic() - begun <= 0.5 + SPARE_S
            assert children[0].process.returncode is not None
            with pytest.raises(JobInterrupted):  # and so is each question after it
                model(kids.STATE, "trial")
        timer.join()
        with pytest.raises(ExternalFault, match="the session has ended"):  # outside the job
            model(kids.STATE, "trial")


HOST: Final = """
import sys
sys.path[:0] = {places!r}
import external_children as kids
from pathlib import Path
model = kids.session(Path({place!r}))
print(model.pid, flush=True)
model(kids.STATE, "trial")
"""


@pytest.mark.parametrize("computing", [True, False])
def test_the_child_goes_when_the_program_is_killed(tmp_path: Path, computing: bool) -> None:
    """The lifeline: the end of the standard input, or on Windows the end of the job. The template
    stops a calculation that still runs."""
    busy = "while True:\n            pass" if computing else "input_never_read = u"
    body = f"""
from ofs_unit import serve
from model import ShiftReactor

class Busy(ShiftReactor):
    def calculate(self, u):
        open("asked", "w").close()
        {busy}
        return super().calculate(u)

serve(Busy)
"""
    place = kids.package(
        tmp_path / "p", files={"busy.py": body}, change={"command": ["{python}", "busy.py"]}
    )
    code = HOST.format(places=[str(ROOT / "tests/x27"), str(ROOT / "src")], place=str(place))
    if not computing:
        code += "import time\ntime.sleep(600)\n"
    host = subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE, text=True)
    try:
        assert host.stdout is not None
        pid = int(host.stdout.readline())
        _until(lambda: (tmp_path / "p-R1" / "asked").exists(), 60.0)
        assert not ended(pid)
    finally:
        host.kill()
        host.communicate()
    _until(lambda: ended(pid), 20.0)


HELPER: Final = """
import subprocess, sys
from ofs_unit import run, serve
from model import ShiftReactor

HELPER = "import os, time; open('helper.pid', 'w').write(f'{os.getpid()} '); time.sleep(600)"

class Helped(ShiftReactor):
    def calculate(self, u):
        if u["volume"] == 1.0:
            run([sys.executable, "-c", HELPER])
        done = run([sys.executable, "-c", "print(input())"], stderr=subprocess.DEVNULL)
        assert done.returncode == 1  # its input is empty
        done = run([sys.executable, "-c", "print(0.5)"], stdout=subprocess.PIPE, text=True)
        y, reports = super().calculate(u)
        return {**y, "retentate.T": float(done.stdout)}, reports

serve(Helped)
"""


def _helped(place: Path) -> Path:
    change = {"command": ["{python}", "helped.py"]}
    return kids.package(place, files={"helped.py": HELPER}, change=change)


def _helper(directory: Path) -> int:
    """The id of the program that the model waits for, once it runs."""
    place = directory / "helper.pid"
    _until(lambda: place.exists() and place.read_text().endswith(" "), 60.0)
    return int(place.read_text())


def test_a_program_of_the_model_ends_at_the_time_limit(tmp_path: Path) -> None:
    """Review 2, ruling (d). On Windows the job ends the program, on POSIX the model's `run`."""
    with kids.session(_helped(tmp_path / "p"), limits=SessionLimits(call_s=60.0)) as model:
        answer = model((*kids.STATE[:-1], 2.0), "trial")
        assert answer.status == "ok" and 0.5 in (answer.y or ())
    place = _helped(tmp_path / "q")
    with kids.session(place, limits=SessionLimits(call_s=2.0)) as model:
        with pytest.raises(ExternalFault, match=r"external_timeout\(R1\)"):
            model(kids.STATE, "trial")
        _until(lambda: ended(_helper(tmp_path / "q-R1")), 1.0)


def test_a_program_of_the_model_ends_when_the_host_is_killed(tmp_path: Path) -> None:
    place = _helped(tmp_path / "p")
    code = HOST.format(places=[str(ROOT / "tests/x27"), str(ROOT / "src")], place=str(place))
    host = subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE, text=True)
    try:
        helper = _helper(tmp_path / "p-R1")
        assert not ended(helper)
    finally:
        host.kill()
        host.communicate()
    _until(lambda: ended(helper), 1.0 + SPARE_S)  # the template waits 1 s for a late answer


def _until(holds: Any, limit_s: float) -> None:
    deadline = time.monotonic() + limit_s
    while not holds():
        assert time.monotonic() < deadline
        time.sleep(0.05)


# -- refused before or at the start ---------------------------------------------------------------


def test_the_model_refuses_a_setting(tmp_path: Path) -> None:
    place = kids.package(tmp_path / "p", kids.TEMPLATE)
    with pytest.raises(ExternalFault, match="did not open") as found:
        kids.session(place, settings={"activity": 2.0})
    problem = "activity = 2.0 is not in 0.0 to 1.0"
    assert _code(found) == ("external_open_refused", {"unit": "R1", "problem": problem})


@pytest.mark.parametrize(
    ("command", "reason"),
    [
        (["no-such-program"], "no program no-such-program"),
        (["{python}", "-c", "pass"], "external_description_invalid(/command/1)"),
        (["{python}"], "external_description_invalid(/command/1)"),
    ],
)
def test_a_program_that_cannot_start(
    tmp_path: Path, children: list[ChildProcess], command: list[str], reason: str
) -> None:
    with pytest.raises(ExternalFault) as found:
        kids.session(kids.package(tmp_path / "p", change={"command": command}))
    assert _code(found) == ("external_start_failed", {"unit": "R1", "reason": reason})
    assert children == []


def test_two_sessions_have_no_directory_together(
    tmp_path: Path, children: list[ChildProcess]
) -> None:
    """Review 2, S2: else the verifier's model can read what the solver's has written."""
    given = kids.program(kids.package(tmp_path / "p"))
    (tmp_path / "d").mkdir()  # an empty one is taken
    with ExternalSession("R1", given, kids.opening(given), tmp_path / "d"):
        with pytest.raises(ExternalFault) as found:
            ExternalSession("R1", given, kids.opening(given), tmp_path / "d")
    reason = "the directory of the session is not empty"
    assert _code(found) == ("external_start_failed", {"unit": "R1", "reason": reason})
    assert len(children) == 1


def test_an_environment_that_is_gone(tmp_path: Path, children: list[ChildProcess]) -> None:
    given = kids.program(kids.package(tmp_path / "p"), str(tmp_path / "gone" / "python"))
    with pytest.raises(ExternalFault, match="external_start_failed"):
        ExternalSession("R1", given, kids.opening(given), tmp_path / "d")
    assert children == []


def test_an_unregistered_platform(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, children: list[ChildProcess]
) -> None:
    monkeypatch.setattr(launcher, "is_windows", lambda: True)
    monkeypatch.setattr(launcher, "platform_id", lambda: None)
    with pytest.raises(ExternalFault, match="external_execution_unsupported_platform"):
        kids.session(kids.package(tmp_path / "p"))
    assert children == []


def test_a_file_that_changed_since_the_registration(
    tmp_path: Path, children: list[ChildProcess]
) -> None:
    given = kids.program(kids.package(tmp_path / "p"))
    with open(tmp_path / "p" / "model.py", "a", encoding="utf-8") as stream:
        stream.write("# a word more\n")
    with pytest.raises(ExternalFault, match=r"the file model\.py is not") as found:
        ExternalSession("R1", given, kids.opening(given), tmp_path / "d")
    assert _code(found) == ("external_environment_changed", {})
    assert children == []


# -- the budget, and G8 ---------------------------------------------------------------------------


def test_the_budget_is_of_the_run(tmp_path: Path) -> None:
    """Two units share it; a cached question costs nothing."""
    assert SessionLimits().calls.limit == 2000
    assert SessionLimits().calls is not SessionLimits().calls
    budget, place = CallBudget(3), kids.package(tmp_path / "p")
    limits = SessionLimits(calls=budget)
    with kids.session(place, "R1", limits=limits) as one:
        with kids.session(place, "R2", limits=SessionLimits(calls=budget)) as two:
            first, second = _block(one), _block(two)
            for _ in range(3):
                first.values(kids.STATE)
                second.values(kids.STATE)
            first.jacobian(kids.STATE)
            assert budget.used == 3
            with pytest.raises(ExternalFault) as found:
                second.jacobian(kids.STATE)
            assert _code(found) == ("external_call_limit", {"unit": "R2", "limit": "3"})
            first.values(kids.STATE)


def _problem(block: ExternalBlock) -> tuple[Any, EvaluationContext]:
    """Rows u - given = 0 and y - f(u) = 0, compiled."""
    inputs = [f"u.{name}" for name in block.input_ids]
    outputs = [f"y.{name}" for name in block.output_ids]
    rows = [
        EquationSpec(f"given.{n}", lambda x, o, p, a, n=n, v=v: x[f"u.{n}"] - v, "algebraic")
        for n, v in zip(block.input_ids, kids.STATE, strict=True)
    ]
    rows += [
        EquationSpec(
            f"model.{n}",
            lambda x, o, p, a, n=n: x[f"y.{n}"] - o[f"{block.block_id}.{n}"],
            "algebraic",
        )
        for n in block.output_ids
    ]
    names = (*inputs, *outputs)
    found = compile_problem(
        ProblemSpec(
            label="external",
            variable_ids=names,
            equations=tuple(rows),
            parameter_ids=(),
            parameters={},
            column_scales=dict.fromkeys(names, 1.0),
            row_scales={row.equation_id: 1.0 for row in rows},
            blocks=(block,),
            block_inputs={block.block_id: tuple(inputs)},
        )
    )
    meta = found.metadata
    return found, EvaluationContext(meta.model_version, meta.constants_sha256)


def test_g8_one_child_per_unit_and_run_and_one_for_the_verifier(
    tmp_path: Path, children: list[ChildProcess]
) -> None:
    """Two compiles of a run share the unit's calls; the verifier has a child of its own."""
    place = kids.package(tmp_path / "p")
    with kids.session(place) as model:
        calls = ExternalCalls(model)
        for _ in range(2):
            problem, context = _problem(_block(model, calls))
            x = np.array([*kids.STATE, *([0.0] * 16)])
            values = problem.residual(x, context)
            assert values.status == "ok" and problem.jacobian(x, context).status == "ok"
        assert len(children) == 1 and [c.purpose for c in calls.made] == ["trial", "jacobian"]
        with kids.session(place, "R1-verifier") as fresh:
            problem, context = _problem(_block(fresh))
            again = problem.residual(x, context)
            assert again.values == values.values
        assert len(children) == 2


@pytest.mark.parametrize("fault", ["exit_calculate", "hang_calculate", "short"])
def test_g9_the_fault_leaves_the_compiled_problem_typed(tmp_path: Path, fault: str) -> None:
    limits = SessionLimits(call_s=2.0 if fault == "hang_calculate" else None)
    with kids.session(kids.faulty(tmp_path / "p", fault), limits=limits) as model:
        problem, context = _problem(_block(model))
        x = np.array([*kids.STATE, *([0.0] * 16)])
        for evaluate in (problem.residual, problem.jacobian):
            with pytest.raises(ExternalFault) as found:
                evaluate(x, context)
            assert found.value is model.fault


MIXER: Final = """
from ofs_unit import serve

class Mixer:
    def __init__(self, opened):
        self.names = opened.outputs

    def calculate(self, u):
        y = {name: u[name.replace("product", "a")] for name in self.names}
        return y, {}

serve(Mixer)
"""


def test_g8_the_time_of_an_exchange(tmp_path: Path) -> None:
    """24 inputs: three inlets of six components with T and P. The model only copies, so the time is
    the exchange's, the template's loop included. The tenth percentile is not moved by another
    process of a loaded machine."""
    port = {"kind": "material", "presence": "required", "zero_flow": "accepted"}
    change = {
        "command": ["{python}", "mixer.py"],
        "ports": [
            *({**port, "name": n, "direction": "inlet", "pressure": "given"} for n in "abc"),
            {**port, "name": "product", "direction": "outlet", "pressure": "returned"},
        ],
        "parameters": [],
        "ranges": {"data": [], "call": []},
        "nominal": {"n_total": dict.fromkeys(("a", "b", "c", "product"), 1.0)},
        "derivatives": {"method": "none"},
        "grid_error": None,
        "level": "connects",
        "reports": [],
    }
    place = kids.package(tmp_path / "p", files={"mixer.py": MIXER}, change=change)
    with kids.session(place) as model:
        assert len(model.opening.inputs) == 24
        for k in range(1000):
            u = [0.1234567890123456 * (i + 1) + k for i in range(24)]
            assert model(tuple(u), "trial").status == "ok"
        took = sorted(model.seconds)
    print(f"G8: median {1e3 * statistics.median(took):.3f} ms, 95 % {1e3 * took[950]:.3f} ms")
    assert took[100] <= OVERHEAD_S


def test_a_line_without_end_is_not_read_to_its_end(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(session, "LINE_LIMIT", 1500)
    with kids.session(kids.package(tmp_path / "p")) as model:
        assert model(kids.STATE, "trial").status == "ok"
        with pytest.raises(ExternalFault, match="a line of more than 1500 bytes") as found:
            model(kids.STATE, "jacobian")  # about 3 kB
        assert _code(found)[1]["reason"] == "line_length"
