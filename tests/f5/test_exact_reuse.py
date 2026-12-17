"""PERF-2 (PERF-plan §5 P1-1, P1-2, P1-5; §0.1 A5): exact reuse is a proved no-op.

P1-2 (`phase.reuse.ExactEvaluate`, one store per native flash call) on the PR-VLLE drum's face
(`cubic.pr-v1`, X08's water and hexane): a repeat at equal bytes returns the stored, read-only
values and computes nothing; a one-ulp change, a signed zero and another phase miss; a refusal is
never stored; a face without `pure_evaluate = True` is not wrapped; the switch off wraps nothing.
`CubicPR`'s constructor arrays are read-only and unchanged by a flash.

P1-1 (`MaterialModel._flash`, one entry per point) on Q9's turbine outlet (PS on X08's water): an
exact repeat runs no flash and the caller's bookkeeping runs on the stored answer; a one-ulp
change misses, A, B, A misses on the return to A (A5), a re-registered point misses, another
model (another provider) misses, a failure recomputes, the switch off computes every time, the
stored arrays are read-only and a detached model starts empty.

Poison (d) and A/B (a) on Q9's v2-compiled run (FB-04's flowsheet on X08's W): the solver's
stored face replaced by a perturbed copy and made the solver's judged values by a store hit, check
(2) fails (the verifier never reads a solver store), and both verifier models are born with an
empty store; with reuse off and on, `x`, the certificate document and the bundle's structural
digest are bitwise equal. F5's exact counts and A/B are `tests/x08/test_exact_reuse_decanter.py`.
"""

from __future__ import annotations

import dataclasses
import hashlib
import math
import struct
import sys
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "f4"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from test_flash_wiring import _drum  # noqa: E402
from test_settle import _q9_outlet  # noqa: E402

import openflowsheet.material.model as material  # noqa: E402
from benchmarks.perf.run import certificate_sha256, digest, x_sha256  # noqa: E402
from openflowsheet.material.model import DomainError  # noqa: E402
from openflowsheet.methods.cubic_pr import CubicPR  # noqa: E402
from openflowsheet.phase.flash import FlashError  # noqa: E402
from openflowsheet.phase.reuse import (  # noqa: E402
    EXACT_REUSE,
    ExactEvaluate,
    exact_reuse_disabled,
    reusing_face,
)

T: Final = np.array([350.0])
P: Final = np.array([101325.0])
N: Final = np.array([[40.0, 60.0]])
ARRAYS: Final = ("_tc", "_kappa", "_sqrt_ac", "_b", "_one_minus_k", "_cp", "_mass")


class _Counting:
    """A pure face that counts the evaluations that reach it."""

    pure_evaluate = True

    def __init__(self, face: CubicPR) -> None:
        self.face = face
        self.calls = 0

    def evaluate(self, *arguments: Any) -> Any:
        self.calls += 1
        return self.face.evaluate(*arguments)


def _face() -> CubicPR:
    _, provider, _ = _drum()
    face = provider.face
    assert isinstance(face, CubicPR)
    return face


def _arrays(value: Any) -> list[np.ndarray]:
    """Every ndarray reachable from `value` (dataclass fields, tuples, lists, dict values)."""
    if isinstance(value, np.ndarray):
        return [value]
    if isinstance(value, tuple | list):
        return [a for item in value for a in _arrays(item)]
    if isinstance(value, dict):
        return [a for item in value.values() for a in _arrays(item)]
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return [a for f in dataclasses.fields(value) for a in _arrays(getattr(value, f.name))]
    return []


# -- P1-2: one native flash call's store ------------------------------------------------------


def test_p1_2_only_a_pure_face_is_wrapped_and_only_while_reuse_is_on() -> None:
    face = _face()
    assert CubicPR.pure_evaluate is True
    assert isinstance(reusing_face(face), ExactEvaluate)
    with exact_reuse_disabled():
        assert EXACT_REUSE.get() is False
        assert reusing_face(face) is face
    assert EXACT_REUSE.get() is True

    class Impure:
        def evaluate(self, *arguments: Any) -> Any: ...

    class Truthy(Impure):
        pure_evaluate = 1  # only `True` opts in

    for other in (Impure(), Truthy()):
        assert reusing_face(other) is other  # type: ignore[arg-type]


def test_p1_2_a_repeat_at_equal_bytes_is_stored_and_read_only() -> None:
    counting = _Counting(_face())
    proxy = reusing_face(counting)  # type: ignore[arg-type]
    first = proxy.evaluate("FLUID", T, P, N)
    again = proxy.evaluate("FLUID", T.copy(), P.copy(), N.copy())  # equal bytes, new arrays
    assert again is first and counting.calls == 1
    assert digest(first) == digest(counting.face.evaluate("FLUID", T, P, N))  # bitwise
    assert all(not a.flags.writeable for a in _arrays(first))  # I6
    with pytest.raises(ValueError, match="read-only"):
        first.h.value[0, 0] = 0.0
    assert all(a.flags.writeable for a in _arrays(counting.face.evaluate("FLUID", T, P, N)))


def test_p1_2_one_ulp_a_signed_zero_and_a_failure_miss() -> None:
    counting = _Counting(_face())
    proxy = reusing_face(counting)  # type: ignore[arg-type]
    proxy.evaluate("FLUID", T, P, np.array([[40.0, 0.0]]))
    proxy.evaluate("FLUID", T, P, np.array([[40.0, -0.0]]))  # +0.0 and -0.0 differ (I1)
    assert counting.calls == 2
    proxy.evaluate("FLUID", np.nextafter(T, 400.0), P, N)
    proxy.evaluate("FLUID", T, P, N)
    assert counting.calls == 4
    for _ in range(2):  # a refusal is raised each time, never stored (I5)
        with pytest.raises(ValueError, match="one phase model"):
            proxy.evaluate("VAPOR", T, P, N)
    assert counting.calls == 6
    proxy.evaluate("FLUID", T, P, N)
    assert counting.calls == 6


def test_p1_2_the_face_arrays_are_read_only_and_a_flash_leaves_them_unchanged() -> None:
    model, point, inputs = _q9_outlet()
    face = model._points[point].composition.provider.face
    assert isinstance(face, CubicPR)
    assert all(not getattr(face, name).flags.writeable for name in ARRAYS)
    before = [hashlib.sha256(getattr(face, name).tobytes()).hexdigest() for name in ARRAYS]
    model.open(point, inputs)
    after = [hashlib.sha256(getattr(face, name).tobytes()).hexdigest() for name in ARRAYS]
    assert before == after


# -- P1-1: one entry per point of one material model ------------------------------------------


@pytest.fixture
def flashes(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """The native flashes `_flash` runs (`test_settle`'s counter)."""
    seen: list[str] = []
    real = material.native_flash

    def counted(*arguments: Any, **keywords: Any) -> Any:
        seen.append(str(keywords.get("point")))
        return real(*arguments, **keywords)

    monkeypatch.setattr(material, "native_flash", counted)
    return seen


def _ulp(inputs: tuple[float, ...]) -> tuple[float, ...]:
    return (*inputs[:-2], math.nextafter(inputs[-2], math.inf), inputs[-1])


def test_p1_1_an_exact_repeat_runs_no_flash_and_the_bookkeeping_runs(flashes: list[str]) -> None:
    model, point, inputs = _q9_outlet()
    flashes.clear()  # the builder's feed opening
    first = model.open(point, inputs)
    face = model._faces[point][1]
    signature = model.signature(point)
    second = model.open(point, list(inputs))  # equal bits, another sequence type
    assert flashes == [point]
    assert second is first and model._faces[point][1] is face
    assert model.signature(point) == signature
    assert model.discover(point, inputs) is first and flashes == [point]
    stored = model._native[point]
    assert stored[0] is model._points[point] and stored[2] == (first, face)
    assert all(not a.flags.writeable for a in _arrays(stored[2]))  # I6


def test_p1_1_one_ulp_and_a_b_a_miss(flashes: list[str]) -> None:
    model, point, a = _q9_outlet()
    b = _ulp(a)
    flashes.clear()
    for inputs in (a, b, a):  # one entry per point: the return to A misses (A5)
        model.open(point, inputs)
    assert flashes == [point] * 3


def test_p1_1_a_re_registered_point_and_another_model_miss(flashes: list[str]) -> None:
    model, point, inputs = _q9_outlet()
    model.open(point, inputs)
    # a registration is never repeated on one model (`state_point` refuses it), so the new
    # registration is an equal copy of the point: the identity, not the equality, decides
    model._points[point] = dataclasses.replace(model._points[point])
    flashes.clear()
    model.open(point, inputs)
    assert flashes == [point]
    other, _, _ = _q9_outlet()  # another model, another provider
    flashes.clear()
    other.open(point, inputs)
    assert flashes == [point]
    assert model.detached()._native == {}


def test_p1_1_off_computes_every_time_and_a_failure_is_not_stored(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    model, point, inputs = _q9_outlet()
    real = material.native_flash
    calls: list[int] = []

    def failing_once(*arguments: Any, **keywords: Any) -> Any:
        calls.append(1)
        if len(calls) == 1:
            raise FlashError("poisoned first flash")
        return real(*arguments, **keywords)

    monkeypatch.setattr(material, "native_flash", failing_once)
    with pytest.raises(DomainError, match="poisoned first flash"):
        model.open(point, inputs)
    assert point not in model._native
    model.open(point, inputs)
    model.open(point, inputs)
    assert len(calls) == 2  # the failure recomputed (I5), then one hit
    with exact_reuse_disabled():
        found = model.open(point, inputs)
        model.open(point, inputs)
    assert len(calls) == 4
    assert found is not model._native[point][2][0]  # computed, not the stored answer


# -- Q9's v2-compiled run: poison (d) and A/B (a) ---------------------------------------------


def _q9_run() -> Any:
    from f8_bundle_v2_support import gate
    from test_q9_route import project, revision, x08_w

    from openflowsheet.application.v2_compiled_run import run_v2_compiled
    from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1

    stack, (sha,) = project(x08_w())
    with gate.pinned_threads():
        return run_v2_compiled(revision(sha), stack, F6_COMPILED_V1)


def test_poison_the_solver_store_check_2_fails_and_the_verifier_starts_empty(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import openflowsheet.application.v2_compiled_run as route

    real = route.certify
    poisoned: list[str] = []
    born: list[dict[str, Any]] = []

    def certify(evidence: Any, policy: Any = None) -> Any:
        model = evidence.solver_model
        point = next(p for p, (_, _, (_, face)) in model._native.items() if face is not None)
        owner, bits, (result, face) = model._native[point]
        bad = dataclasses.replace(face, temperature=math.nextafter(face.temperature, math.inf))
        model._native[point] = (owner, bits, (result, bad))
        inputs = struct.unpack(f"<{len(bits) // 8}d", bits)
        model.settle(point, inputs)  # a hit: the poisoned face becomes the judged values
        assert model._faces[point][1] is bad
        poisoned.append(point)
        fresh = evidence.fresh_material

        def watched(*arguments: Any, **keywords: Any) -> Any:
            built = fresh(*arguments, **keywords)
            born.append(dict(built[0]._native))
            return built

        return real(dataclasses.replace(evidence, fresh_material=watched), policy)

    monkeypatch.setattr(route, "certify", certify)
    found = _q9_run()
    (point,) = poisoned
    checks = {c.id: c for c in found.certificate.checks}
    check = checks[f"state_point.{point}"]
    # ADR 0081 D1.1 (WO-VS1-2; E-VS1-9.3's seam class, re-taken on wp/STAB1): the poisoned face is
    # captured as the claim and its T refused by the binding, so the row fails unbound, no value
    assert (check.result, check.value, check.reason) == ("fail", None, "claim_unbound(T)"), check
    assert found.certificate.verification_status != "VERIFIED"
    assert len(born) >= 2 and all(entry == {} for entry in born)  # born empty, never the solver's


def test_q9_a_b_reuse_off_and_on_are_bitwise_equal(tmp_path: Path) -> None:
    from test_q9_route import session, x08_w

    from openflowsheet.run.bundle_v2 import read_manifest

    with exact_reuse_disabled():
        off = _q9_run()
        off_bundle = session(x08_w(), tmp_path / "off")
    on = _q9_run()
    on_bundle = session(x08_w(), tmp_path / "on")
    assert x_sha256(off.result.x) == x_sha256(on.result.x)
    assert certificate_sha256(off.certificate) == certificate_sha256(on.certificate)
    assert isinstance(off_bundle, Path) and isinstance(on_bundle, Path)
    assert (
        read_manifest(off_bundle)[0].structural_sha256
        == read_manifest(on_bundle)[0].structural_sha256
    )
