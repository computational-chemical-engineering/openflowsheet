"""D08 WO-B (`docs/design/D08-scale.md` §5.2, gates B1 and B3): the trial jobs of a stability test
in lockstep.

- **The declaration** `batch_exact`: every class of the package that declares it has a face here,
  and a call at N points equals N one-point calls bitwise on every field and mask, at points inside
  the domain and at its edge (absent and trace components, no present root, NaN and overflowing
  amounts, extreme T and P), batches 1 to 64. At a NaN amount only the NaN's own sign bit may
  differ. The check catches a face that lies.
- **The drivers**: lockstep and job by job give the same `TrialRun` and the verifier's search the
  same `SearchResult`, with a witness, with a refused job, with job 2 skipped, merged and reversed;
  an exception inside a batch is the one, with the message, that job by job meets first.
"""

from __future__ import annotations

import importlib
import inspect
import pkgutil
import warnings
from collections.abc import Callable, Iterator
from dataclasses import fields
from typing import Any, Final

import numpy as np
import pytest

import openflowsheet.methods
from openflowsheet.methods.cubic_pr import CubicParameters, CubicPR
from openflowsheet.methods.phase_model import Field, PhaseModelValues
from openflowsheet.phase.reuse import ExactEvaluate
from openflowsheet.phase.trials import (
    IDEAL_VAPOUR,
    TRIAL_SET_V1,
    TRIAL_SET_V2,
    TrialRun,
    evaluate_point,
    run_trial_set,
)
from openflowsheet.verify.tpd_search import ClaimedPhase, SearchResult, tpd_search

BATCHES: Final = (1, 2, 5, 7, 13, 14, 64)
#: Points per component count: 1540 at C = 2 and at C = 10 (B1 asks at least 2000 in all).
POINTS: Final = 1540


def _parameters(count: int) -> CubicParameters:
    """Made-up components from light to heavy, with k_ij large enough for liquid splits."""
    at = np.linspace(0.0, 1.0, count)
    kij = 0.25 * np.abs(at[:, None] - at[None, :])
    return CubicParameters(
        components=tuple(f"c{i}" for i in range(count)),
        critical_temperature=tuple(190.0 + 420.0 * at),
        critical_pressure=tuple(4.6e6 - 1.4e6 * at),
        acentric_factor=tuple(0.01 + 0.4 * at),
        molar_mass=tuple(0.016 + 0.1 * at),
        cp_coefficients=tuple((3.5 + 4.0 * a, 1.0 + 9.0 * a, 2.0 * a, -a, 0.1 * a) for a in at),
        kij=tuple(tuple(float(k) for k in row) for row in kij),
    )


#: Every declaring class of the package, with the faces the check runs on.
DECLARED: Final[dict[type, Callable[[], list[Any]]]] = {
    CubicPR: lambda: [CubicPR(_parameters(count)) for count in (2, 10)],
}


def _states(comps: int, seed: int) -> tuple[Any, Any, Any]:
    """`POINTS` points (T, P, n): most inside the domain, every 4th at an edge of it."""
    rng = np.random.default_rng(seed)
    t = rng.uniform(150.0, 700.0, POINTS)
    p = 10.0 ** rng.uniform(2.0, 8.0, POINTS)
    n = rng.dirichlet(np.full(comps, 0.6), POINTS) * 10.0 ** rng.uniform(-3, 3, (POINTS, 1))
    for k in range(0, POINTS, 4):
        c = int(rng.integers(comps))
        edge = (k // 4) % 7
        if edge == 0:
            n[k, c] = 0.0
        elif edge == 1:
            n[k, c] = -0.0
        elif edge == 2:  # near-pure
            n[k] = 1e-10
            n[k, c] = 1.0
        elif edge == 3:
            n[k, c] = 1e-300
        elif edge == 4:  # no root is present
            n[k, c] = np.nan
        elif edge == 5:
            n[k, c] = 1e308
        else:
            t[k], p[k] = (5.0, 1e9) if k % 8 else (3000.0, 1e-6)
    return t, p, n


def _arrays(values: PhaseModelValues) -> Iterator[tuple[str, Any]]:
    for field in fields(values):
        part = getattr(values, field.name)
        if isinstance(part, Field):
            yield from ((f"{field.name}.{f.name}", getattr(part, f.name)) for f in fields(part))
        elif isinstance(part, np.ndarray):
            yield field.name, part


def _one_nan(part: Any) -> Any:
    """`part` with one NaN bit pattern: at a NaN amount (no present root, every field NaN) numpy's
    vector and scalar loops choose the NaN's sign bit differently (DECISION SCALE-B-2)."""
    return np.where(np.isnan(part), np.nan, part) if part.dtype.kind == "f" else part


def _differences(face: Any, t: Any, p: Any, n: Any) -> tuple[int, set[str]]:
    """Points compared over `BATCHES`, and the fields where a batch is not its single calls."""
    model = face.phase_models[0]
    singles = [
        face.evaluate(model, t[k : k + 1], p[k : k + 1], n[k : k + 1]) for k in range(len(t))
    ]
    unanswerable = np.isnan(n).any(axis=1)
    compared, wrong = 0, set()
    for size in BATCHES:
        for start in range(0, len(t) - size + 1, size * (1 if size > 7 else 4)):
            cut = slice(start, start + size)
            batch = face.evaluate(model, t[cut], p[cut], n[cut])
            for k in range(size):
                compared += 1
                for (name, a), (_, b) in zip(
                    _arrays(batch.point(k)), _arrays(singles[start + k]), strict=True
                ):
                    if a.shape != b.shape or a.dtype != b.dtype:
                        wrong.add(name)
                    if unanswerable[start + k]:
                        a, b = _one_nan(a), _one_nan(b)
                    if a.tobytes() != b.tobytes():
                        wrong.add(name)
    return compared, wrong


def _package_classes() -> Iterator[type]:
    for found in pkgutil.walk_packages(openflowsheet.methods.__path__, "openflowsheet.methods."):
        module = importlib.import_module(found.name)
        yield from (c for _, c in inspect.getmembers(module, inspect.isclass)
                    if c.__module__ == found.name)  # fmt: skip


def test_every_declaring_class_is_checked_here() -> None:
    declaring = {c for c in _package_classes() if getattr(c, "batch_exact", False)}
    assert declaring == set(DECLARED)


@pytest.mark.parametrize("declared", list(DECLARED), ids=lambda c: c.__name__)
def test_b1_a_batch_is_its_single_calls_bitwise(declared: type) -> None:
    total = 0
    for face in DECLARED[declared]():
        with warnings.catch_warnings(), np.errstate(all="ignore"):
            warnings.simplefilter("ignore", RuntimeWarning)
            compared, wrong = _differences(face, *_states(len(face.components), 20261222))
        assert wrong == set()
        total += compared
    assert total >= 2000


class _Lying(CubicPR):
    """Declares `batch_exact`, but its sum over the points moves the last bits of ln φ."""

    def evaluate(self, phase: str, temperature: Any, pressure: Any, n: Any) -> PhaseModelValues:
        values = super().evaluate(phase, temperature, pressure, n)
        if len(n) > 1:
            values.ln_phi.value[...] = np.nextafter(values.ln_phi.value, np.inf)
        return values


def test_b1_catches_a_false_declaration() -> None:
    face = _Lying(_parameters(2))
    t, p, n = (part[1:4] for part in _states(2, 7))
    single = face.evaluate("FLUID", t[:1], p[:1], n[:1])
    batch = face.evaluate("FLUID", t, p, n).point(0)
    assert single.ln_phi.value.tobytes() != batch.ln_phi.value.tobytes()
    states = _states(2, 7)
    with warnings.catch_warnings(), np.errstate(all="ignore"):
        warnings.simplefilter("ignore", RuntimeWarning)
        assert _differences(face, *states)[1] == {"ln_phi.value"}


# -- the drivers ----------------------------------------------------------------------------------


class _Alone(CubicPR):
    """The same arithmetic without the declaration: driven job by job."""

    batch_exact = False  # type: ignore[assignment, misc]


class _Counting(CubicPR):
    def __init__(self, parameters: CubicParameters) -> None:
        super().__init__(parameters)
        self.sizes: list[int] = []

    def evaluate(self, phase: str, temperature: Any, pressure: Any, n: Any) -> PhaseModelValues:
        self.sizes.append(len(n))
        return super().evaluate(phase, temperature, pressure, n)


def _refusing(base: type[CubicPR], raises: bool) -> type[CubicPR]:
    """`base` refusing every point with more than 90 % of c1 (a near-pure start) or of c3: no
    present root there, or an exception naming the point."""

    class Refusing(base):  # type: ignore[valid-type, misc]
        def evaluate(self, phase: str, temperature: Any, pressure: Any, n: Any) -> Any:
            values = super().evaluate(phase, temperature, pressure, n)
            share = np.asarray(n) / np.sum(n, axis=1, keepdims=True)
            for k in np.flatnonzero((share[:, 1] > 0.9) | (share[:, 3] > 0.9)):
                if raises:
                    raise ArithmeticError(f"refused at {share[k].tolist()!r}")
                values.present[:, k] = False
            return values

    return Refusing


#: (T, P): a feed that splits (a witness, job 2 skipped) and a stable vapour (job 2 runs).
UNSTABLE: Final = (300.0, 2.0e6)
STABLE: Final = (560.0, 1.0e5)
Z: Final = np.array([0.4, 0.1, 0.1, 0.1, 0.3])


def _run(face: CubicPR, state: tuple[float, float], **seams: Any) -> TrialRun:
    evaluator: Any = ExactEvaluate(face)
    at = evaluate_point(evaluator, "FLUID", *state, Z)
    return run_trial_set(
        evaluator, *state, Z, np.log(Z) + at.ln_phi, ("FLUID",), [("FLUID", Z, at.ln_v)], **seams
    )


@pytest.mark.parametrize("seams", [{}, {"reverse": True}, {"skip": False}, {"retain": False},
                                   {"trial_set": TRIAL_SET_V1}], ids=str)  # fmt: skip
@pytest.mark.parametrize("state", [UNSTABLE, STABLE], ids=["unstable", "stable"])
def test_b3_lockstep_is_job_by_job(state: tuple[float, float], seams: dict[str, Any]) -> None:
    counting = _Counting(_parameters(5))
    together, alone = _run(counting, state, **seams), _run(_Alone(_parameters(5)), state, **seams)
    assert repr(together) == repr(alone)
    assert max(counting.sizes) > 1
    if seams.get("trial_set", TRIAL_SET_V2) == TRIAL_SET_V2 and seams.get("retain", True):
        witnessed = any(w is not None for w in together.witnesses)
        assert witnessed == (state == UNSTABLE)
        assert together.skipped == (("FLUID",) if witnessed and seams.get("skip", True) else ())
        assert (together.outcomes[-1].trial == IDEAL_VAPOUR) == (not together.skipped)


def test_b3_a_refused_job_ends_alone() -> None:
    faces = [_refusing(base, raises=False)(_parameters(5)) for base in (CubicPR, _Alone)]
    together, alone = (_run(face, STABLE) for face in faces)
    assert repr(together) == repr(alone)
    ends = {o.trial: o.end for o in together.outcomes}
    assert ends["near_pure[c1]"] == ends["near_pure[c3]"] == "refused"
    assert ends["near_pure[c0]"] != "refused"
    assert [r for r in together.records if "near_pure[c1]" in r]


@pytest.mark.parametrize(("reverse", "first"), [(False, 1), (True, 3)])
def test_an_exception_in_a_batch_is_the_one_met_first_alone(reverse: bool, first: int) -> None:
    messages = []
    for base in (CubicPR, _Alone):
        with pytest.raises(ArithmeticError) as caught:
            _run(_refusing(base, raises=True)(_parameters(5)), STABLE, reverse=reverse)
        messages.append(str(caught.value))
    assert messages[0] == messages[1]
    shares = [float(part) for part in messages[0].split("[")[1].rstrip("]").split(",")]
    assert int(np.argmax(shares)) == first


def test_prefetch_stores_the_one_point_answers() -> None:
    face, amounts = _Counting(_parameters(5)), [Z, Z[::-1].copy(), Z.copy()]
    evaluator = ExactEvaluate(face)
    evaluator.prefetch("FLUID", *STABLE, [Z])
    assert face.sizes == []  # one missing point: the ordinary call makes it
    evaluator.prefetch("FLUID", *STABLE, amounts)
    assert face.sizes == [2]
    for n in amounts:
        arguments = ("FLUID", np.array([STABLE[0]]), np.array([STABLE[1]]), n[None])
        hit = evaluator.evaluate(*arguments)
        assert face.sizes == [2]
        fresh = CubicPR(_parameters(5)).evaluate(*arguments)
        for (_, a), (_, b) in zip(_arrays(hit), _arrays(fresh), strict=True):
            assert a.tobytes() == b.tobytes() and a.flags.c_contiguous and not a.flags.writeable


# -- the verifier's own driver --------------------------------------------------------------------


def _verified(face: CubicPR, state: tuple[float, float]) -> SearchResult:
    root = evaluate_point(face, "FLUID", *state, Z).root
    return tpd_search(face, *state, [ClaimedPhase("FLUID", "FLUID", root, tuple(Z))], 0)


@pytest.mark.parametrize("state", [UNSTABLE, STABLE], ids=["unstable", "stable"])
def test_b3_the_verifiers_search_is_job_by_job(state: tuple[float, float]) -> None:
    counting = _Counting(_parameters(5))
    together, alone = _verified(counting, state), _verified(_Alone(_parameters(5)), state)
    assert repr(together) == repr(alone)
    assert together.result == ("fail" if state == UNSTABLE else "pass")
    assert max(counting.sizes) > 1
    refusing = [_refusing(base, raises=False)(_parameters(5)) for base in (CubicPR, _Alone)]
    refused = [_verified(face, state) for face in refusing]
    assert repr(refused[0]) == repr(refused[1])
    assert "refused" in {end.end for end in refused[0].ends}


def test_an_exception_in_the_verifiers_batch_is_the_one_met_first_alone() -> None:
    messages = []
    for base in (CubicPR, _Alone):
        with pytest.raises(ArithmeticError) as caught:
            _verified(_refusing(base, raises=True)(_parameters(5)), STABLE)
        messages.append(str(caught.value))
    assert messages[0] == messages[1]
