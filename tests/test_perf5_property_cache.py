"""PERF-5 (PERF-plan §5 P1-6, codex PERF-5a-RES): the exact property cache on the delegated
IAPWS-95 composition of the v2-compiled route (PERF-5b-1: IAPWS only).

`_Material.fresh` wraps a `composed.iapws95-v1` composition in its own `_CachedComposition`, an
`ExactPropertyCache(ok_only=True, isolate=True)` behind the `ComposedProvider` type. What is proved
here, each against a call-counting spy rather than the cache's own counters:

- (i) I6: a caller that mutates a result (values, derivatives outer and inner, `k_values`), the
  first one or a later one, cannot change what the next hit returns, and the hit makes no call;
- (ii) I5: a repeated refusal and a repeated exception reach the provider every time;
- (iii) I1: a one-ulp change of an input misses;
- (iv) I2: the solver's and the verifiers' fresh compositions hold distinct caches;
- (v) dispatch and descriptions: the wrapped provider is a `ComposedProvider`, its `describe()`
  and `describe_method()` are the unwrapped ones, and the delegated face still builds;
- (vi) PR-C1, Wilson, CoolProp-HEOS and the native method are not wrapped (the mechanism tests
  on PR-C1 and Wilson build a `_CachedComposition` themselves);
- (vii) the byte image of every result FB-04's route is handed is the same cached and uncached
  (supplementary to (i), codex 5a-3), and no consumer mutates one;
- (viii) FB-04's IAPWS-95 provider is called once per distinct `ok` request in each instance, and
  for every refusal; the run's artifacts are equal cached and uncached.
"""

from __future__ import annotations

import importlib.util
import json
import math
import struct
import sys
from collections.abc import Callable, Iterator, Mapping
from dataclasses import fields, is_dataclass
from enum import Enum
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent / "f4"))

from compose_support import SUBSTREAM, legacy_lock, method, stack  # noqa: E402

import openflowsheet.application.v2_compiled_run as route  # noqa: E402
from openflowsheet.compiled import EvaluationContext  # noqa: E402
from openflowsheet.material.state import EvaluationState  # noqa: E402
from openflowsheet.methods.compose import ComposedProvider, compose  # noqa: E402
from openflowsheet.methods.delegated_face import delegated_face  # noqa: E402
from openflowsheet.methods.native import NativeProvider  # noqa: E402
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1  # noqa: E402
from openflowsheet.phase.reuse import exact_reuse_disabled  # noqa: E402
from openflowsheet.thermo import (  # noqa: E402
    FlashRequest,
    FlashResult,
    PropertyCapabilities,
    PropertyRequest,
    PropertyResult,
    StreamState,
)
from openflowsheet.thermo.cache import ExactPropertyCache  # noqa: E402
from openflowsheet.thermo.iapws95 import Iapws95Provider  # noqa: E402
from openflowsheet.thermo.syn001 import P_REF, Syn001Provider  # noqa: E402

ROOT: Final = Path(__file__).resolve().parents[1]
FB04: Final = ROOT / "benchmarks/f5/fb04/revision.json"
CONTEXT: Final = EvaluationContext(model_version="perf5", constants_sha256="0" * 64)
STATE: Final = StreamState(n=(1.0, 1.0, 1.0), temperature=360.0, pressure=P_REF)
WRAPPED: Final = ("composed.iapws95-v1",)


def image(value: object) -> bytes:
    """PERF-5a's framed byte image: a float by its IEEE-754 bits, a mapping in its order with its
    type name, a dataclass by class name and every field."""
    if isinstance(value, bool) or value is None:
        return repr(value).encode()
    if isinstance(value, float):
        return b"f" + struct.pack("<d", value)
    if isinstance(value, int):
        return b"i" + str(value).encode()
    if isinstance(value, str):
        return b"s" + value.encode() + b"\0"
    if isinstance(value, Enum):
        return b"e" + image(value.value)
    if isinstance(value, Mapping):
        items = b"".join(image(k) + image(v) for k, v in value.items())
        return b"m" + type(value).__name__.encode() + b"(" + items + b")"
    if isinstance(value, tuple | list):
        return b"t" + type(value).__name__.encode() + b"(" + b"".join(map(image, value)) + b")"
    if is_dataclass(value) and not isinstance(value, type):
        body = b"".join(image(getattr(value, f.name)) for f in fields(value))
        return b"d" + type(value).__name__.encode() + b"(" + body + b")"
    raise TypeError(f"no byte image for {type(value).__name__}")


class Scripted:
    """A provider whose answers a test scripts, counting every call that reaches it."""

    def __init__(self, answer: Callable[[object], PropertyResult | FlashResult]) -> None:
        self.answer = answer
        self.calls = 0

    def describe(self) -> PropertyCapabilities:
        return Syn001Provider().describe()

    def evaluate_phase(
        self, request: PropertyRequest, context: EvaluationContext
    ) -> PropertyResult:
        self.calls += 1
        found = self.answer(request)
        assert isinstance(found, PropertyResult)
        return found

    def flash(self, request: FlashRequest, context: EvaluationContext) -> FlashResult:
        self.calls += 1
        found = self.answer(request)
        assert isinstance(found, FlashResult)
        return found


def _phase_ok(_: object) -> PropertyResult:
    return PropertyResult(
        status="ok",
        phase_signature="LIQUID",
        values={"h": 1.25, "g": -3.5},
        derivatives={"h": {"T": 2.0, "P": 1e-6}, "g": {"T": -0.5}},
    )


def _flash_ok(_: object) -> FlashResult:
    return FlashResult(
        status="ok",
        phase_signature="TWO_PHASE",
        vapor_fraction=0.25,
        vapor=StreamState(n=(0.1, 0.1, 0.05), temperature=360.0, pressure=P_REF),
        liquid=StreamState(n=(0.9, 0.9, 0.95), temperature=360.0, pressure=P_REF),
        k_values={"a": 3.0, "b": 0.5, "c": 1.5},
    )


def _phase_request(state: StreamState = STATE) -> PropertyRequest:
    return PropertyRequest(state=state, phase="LIQUID", properties=("h", "g"), derivatives=("T",))


def _isolated(answer: Callable[[object], PropertyResult | FlashResult]) -> Any:
    spy = Scripted(answer)
    return spy, ExactPropertyCache(spy, ok_only=True, isolate=True)


def _mutate_phase(result: PropertyResult) -> None:
    result.values["h"] = 999.0  # type: ignore[index]
    result.values["new"] = 1.0  # type: ignore[index]
    result.derivatives["h"]["T"] = 999.0  # type: ignore[index]
    result.derivatives["g"] = {}  # type: ignore[index]
    result.derivatives["x"] = {"T": 7.0}  # type: ignore[index]


def _mutate_flash(result: FlashResult) -> None:
    result.k_values["a"] = 999.0  # type: ignore[index]
    del result.k_values["b"]  # type: ignore[attr-defined]


# -- (i) I6: mutation of the first return and of a later return --------------------------------


def test_i_a_mutated_phase_result_never_reaches_the_next_hit() -> None:
    spy, cache = _isolated(_phase_ok)
    pristine = image(_phase_ok(None))
    first = cache.evaluate_phase(_phase_request(), CONTEXT)
    assert image(first) == pristine
    _mutate_phase(first)
    second = cache.evaluate_phase(_phase_request(), CONTEXT)
    assert image(second) == pristine
    _mutate_phase(second)
    third = cache.evaluate_phase(_phase_request(), CONTEXT)
    assert image(third) == pristine
    assert spy.calls == 1
    assert len({id(first), id(second), id(third)}) == 3
    assert first.derivatives["h"] is not second.derivatives["h"]


def test_i_a_mutated_flash_k_values_never_reach_the_next_hit() -> None:
    spy, cache = _isolated(_flash_ok)
    pristine = image(_flash_ok(None))
    request = FlashRequest(state=STATE)
    first = cache.flash(request, CONTEXT)
    _mutate_flash(first)
    second = cache.flash(request, CONTEXT)
    assert image(second) == pristine
    _mutate_flash(second)
    assert image(cache.flash(request, CONTEXT)) == pristine
    assert spy.calls == 1


def test_i_the_provider_keeping_and_mutating_its_own_result_does_not_reach_a_hit() -> None:
    """The snapshot is taken at insertion: the object the provider returned is not stored."""
    returned: list[PropertyResult] = []

    def answer(request: object) -> PropertyResult:
        returned.append(_phase_ok(request))
        return returned[-1]

    spy, cache = _isolated(answer)
    cache.evaluate_phase(_phase_request(), CONTEXT)
    _mutate_phase(returned[0])
    assert image(cache.evaluate_phase(_phase_request(), CONTEXT)) == image(_phase_ok(None))
    assert spy.calls == 1


def test_i_the_real_wilson_composition_keeps_its_hits_pristine() -> None:
    """Through `_CachedComposition` on `composed.wilson-ig-v2` (three components: derivatives with
    inner maps, a two-phase flash with `k_values`), counted at the legacy provider."""
    composed = compose(
        method("composed.wilson-ig-v2"), legacy_lock("composed.wilson-ig-v2"), SUBSTREAM
    )
    calls = {"n": 0}
    inner_phase, inner_flash = composed.evaluate_phase, composed.flash

    def counted_phase(request: PropertyRequest, context: EvaluationContext) -> PropertyResult:
        calls["n"] += 1
        return inner_phase(request, context)

    def counted_flash(request: FlashRequest, context: EvaluationContext) -> FlashResult:
        calls["n"] += 1
        return inner_flash(request, context)

    composed.evaluate_phase = counted_phase  # type: ignore[method-assign]
    composed.flash = counted_flash  # type: ignore[method-assign]
    wrapped = route._CachedComposition(composed)
    components = composed.describe().components
    state = StreamState(n=tuple(1.0 for _ in components), temperature=330.0, pressure=101325.0)
    request = PropertyRequest(state=state, phase="VAPOR", properties=("h",), derivatives=("T", "P"))
    first = wrapped.evaluate_phase(request, CONTEXT)
    assert first.status == "ok" and first.derivatives
    pristine = image(first)
    _mutate_phase(first)
    later = wrapped.evaluate_phase(request, CONTEXT)
    assert image(later) == pristine
    _mutate_phase(later)
    assert image(wrapped.evaluate_phase(request, CONTEXT)) == pristine
    flash = FlashRequest(state=state)
    found = wrapped.flash(flash, CONTEXT)
    assert found.status == "ok"
    flashed = image(found)
    if found.k_values:
        found.k_values[next(iter(found.k_values))] = 999.0  # type: ignore[index]
    assert image(wrapped.flash(flash, CONTEXT)) == flashed
    assert calls["n"] == 2


# -- I6: a leaf other than a Python float is never stored (PERF-R finding 5, codex 3b) ------------


def test_i_an_ndarray_value_is_returned_uncached_and_never_a_mutated_hit() -> None:
    """Codex's case: the caller makes the returned array writeable and writes to it; the next
    request is a provider call, never a hit carrying the write."""

    def array(_: object) -> PropertyResult:
        return PropertyResult(status="ok", phase_signature="LIQUID", values={"x": np.array([1.0])})

    spy, cache = _isolated(array)
    first = cache.evaluate_phase(_phase_request(), CONTEXT)
    leaf = first.values["x"]
    leaf.setflags(write=True)  # type: ignore[attr-defined]
    leaf[0] = 42.0  # type: ignore[index]
    later = cache.evaluate_phase(_phase_request(), CONTEXT)
    assert spy.calls == 2 and later.values["x"][0] == 1.0  # type: ignore[index]
    assert cache.counters.entries == 0


@pytest.mark.parametrize(
    "result",
    [
        PropertyResult(status="ok", phase_signature="LIQUID", values={"h": [1.0]}),  # type: ignore[dict-item]
        PropertyResult(status="ok", phase_signature="LIQUID", values={"h": np.float64(1.0)}),
        PropertyResult(status="ok", phase_signature="LIQUID", values={"h": 1}),  # type: ignore[dict-item]
        PropertyResult(
            status="ok",
            phase_signature="LIQUID",
            values={"h": 1.0},
            derivatives={"h": {"T": np.array([2.0])}},  # type: ignore[dict-item]
        ),
        PropertyResult(
            status="ok",
            phase_signature="LIQUID",
            values={"h": 1.0},
            derivatives={"h": np.array([2.0])},  # type: ignore[dict-item]
        ),
        FlashResult(
            status="ok",
            phase_signature="TWO_PHASE",
            vapor_fraction=0.25,
            vapor=STATE,
            liquid=STATE,
            k_values={"a": np.array([3.0])},  # type: ignore[dict-item]
        ),
    ],
    ids=["list", "float64", "int", "inner-array", "outer-array", "k-values-array"],
)
def test_i_a_non_float_leaf_anywhere_is_never_stored(result: PropertyResult | FlashResult) -> None:
    spy, cache = _isolated(lambda _: result)
    call = cache.flash if isinstance(result, FlashResult) else cache.evaluate_phase
    request = FlashRequest(state=STATE) if isinstance(result, FlashResult) else _phase_request()
    for count in (1, 2, 3):
        assert call(request, CONTEXT) is result  # as the provider gave it
        assert spy.calls == count
    assert cache.counters.entries == 0


# -- (ii) I5: refusals and exceptions call through every time ----------------------------------


@pytest.mark.parametrize("status", ["unsupported", "out_of_domain", "not_converged", "error"])
def test_ii_a_repeated_refusal_calls_the_provider_each_time(status: str) -> None:
    def refuse(_: object) -> PropertyResult:
        return PropertyResult(status=status, phase_signature=None, values={})  # type: ignore[arg-type]

    spy, cache = _isolated(refuse)
    for _ in range(3):
        assert cache.evaluate_phase(_phase_request(), CONTEXT).status == status
    assert spy.calls == 3
    assert cache.counters.entries == 0


def test_ii_a_repeated_flash_refusal_calls_the_provider_each_time() -> None:
    def refuse(_: object) -> FlashResult:
        return FlashResult("unsupported", None, None, None, None)

    spy, cache = _isolated(refuse)
    for _ in range(3):
        cache.flash(FlashRequest(state=STATE), CONTEXT)
    assert spy.calls == 3


def test_ii_a_repeated_exception_calls_the_provider_each_time() -> None:
    def boom(_: object) -> PropertyResult:
        raise ValueError("provider failure")

    spy, cache = _isolated(boom)
    for _ in range(3):
        with pytest.raises(ValueError, match="provider failure"):
            cache.evaluate_phase(_phase_request(), CONTEXT)
    assert spy.calls == 3


def test_ii_the_default_cache_still_stores_deterministic_refusals() -> None:
    """The option changes nothing for existing callers (K02's behaviour)."""

    def refuse(_: object) -> PropertyResult:
        return PropertyResult(status="unsupported", phase_signature=None, values={})

    spy = Scripted(refuse)
    cache = ExactPropertyCache(spy)
    first = cache.evaluate_phase(_phase_request(), CONTEXT)
    assert cache.evaluate_phase(_phase_request(), CONTEXT) is first
    assert spy.calls == 1


def test_ii_the_real_iapws_refusal_reaches_the_provider_each_time(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """FB-04's refusal (`phase_not_stable`: liquid water at 623.15 K, 3 MPa) through the wrapper."""
    calls = {"n": 0}
    inner = Iapws95Provider.evaluate_phase

    def counted(self: Iapws95Provider, request: PropertyRequest, context: Any) -> PropertyResult:
        calls["n"] += 1
        return inner(self, request, context)

    monkeypatch.setattr(Iapws95Provider, "evaluate_phase", counted)
    material = _material_of("composed.iapws95-v1")
    _, provider = material.fresh()
    state = StreamState(n=(1.0,), temperature=623.15, pressure=3.0e6)
    request = PropertyRequest(state=state, phase="LIQUID", properties=("h",))
    statuses = [provider.evaluate_phase(request, CONTEXT).status for _ in range(3)]
    assert statuses == ["unsupported"] * 3
    assert calls["n"] == 3


# -- (iii) I1: a one-ulp change misses ----------------------------------------------------------


def test_iii_a_one_ulp_change_in_any_input_misses() -> None:
    spy, cache = _isolated(_phase_ok)
    cache.evaluate_phase(_phase_request(), CONTEXT)
    moved = (
        StreamState(STATE.n, math.nextafter(STATE.temperature, math.inf), STATE.pressure),
        StreamState(STATE.n, STATE.temperature, math.nextafter(STATE.pressure, 0.0)),
        StreamState((math.nextafter(1.0, 2.0), 1.0, 1.0), STATE.temperature, STATE.pressure),
    )
    for count, state in enumerate(moved, start=2):
        cache.evaluate_phase(_phase_request(state), CONTEXT)
        assert spy.calls == count
    cache.evaluate_phase(_phase_request(), CONTEXT)
    assert spy.calls == 4


# -- I1: the sign of zero (PERF-R finding 1, codex PERF-R-RES A) --------------------------------


def _counted(identifier: str) -> tuple[Any, dict[str, int], ComposedProvider]:
    """`_CachedComposition` directly over a fresh composition of `identifier`, its delegate calls
    counted, and a second, unwrapped composition of the same lock for the uncached bits."""
    composed = compose(method(identifier), legacy_lock(identifier), SUBSTREAM)
    calls = {"n": 0}
    inner_phase, inner_flash = composed.evaluate_phase, composed.flash

    def counted_phase(request: PropertyRequest, context: EvaluationContext) -> PropertyResult:
        calls["n"] += 1
        return inner_phase(request, context)

    def counted_flash(request: FlashRequest, context: EvaluationContext) -> FlashResult:
        calls["n"] += 1
        return inner_flash(request, context)

    composed.evaluate_phase = counted_phase  # type: ignore[method-assign]
    composed.flash = counted_flash  # type: ignore[method-assign]
    plain = compose(method(identifier), legacy_lock(identifier), SUBSTREAM)
    return route._CachedComposition(composed), calls, plain


def _zero_pair(sign: float, size: int) -> FlashRequest:
    n = (math.copysign(0.0, sign), *(1.0 for _ in range(size - 1)))
    return FlashRequest(state=StreamState(n=n, temperature=330.0, pressure=101325.0))


@pytest.mark.parametrize("first", [1.0, -1.0], ids=["plus-then-minus", "minus-then-plus"])
def test_i1_the_signed_zero_pair_returns_the_uncached_bits(first: float) -> None:
    """The reviewer's pair at the wrapper (n=(+-0.0,1,1,1,1), 330 K, 101325 Pa), both orders: each
    answer is bit-equal to the uncached provider's for the same request. A negative zero is
    neither looked up nor stored: it reaches the delegate every time, and the +0.0 request after
    it misses."""
    wrapped, calls, plain = _counted("composed.pr-c1-v1")
    size = len(plain.describe().components)
    order = [_zero_pair(first, size), _zero_pair(-first, size)]
    for count, request in enumerate(order, start=1):
        assert image(wrapped.flash(request, CONTEXT)) == image(plain.flash(request, CONTEXT))
        assert calls["n"] == count
    negative = _zero_pair(-1.0, size)
    assert image(wrapped.flash(negative, CONTEXT)) == image(plain.flash(negative, CONTEXT))
    assert calls["n"] == 3  # never a hit
    positive = _zero_pair(1.0, size)
    assert image(wrapped.flash(positive, CONTEXT)) == image(plain.flash(positive, CONTEXT))
    assert calls["n"] == 3  # the +0.0 entry is a hit
    # The pair's answers do differ in the sign of a zero: a hit across the pair would be caught.
    assert image(plain.flash(negative, CONTEXT)) != image(plain.flash(positive, CONTEXT))


@pytest.mark.parametrize("where", ["T", "P", "attribute"])
@pytest.mark.parametrize("first", [1.0, -1.0], ids=["plus-then-minus", "minus-then-plus"])
def test_i1_a_negative_zero_t_p_or_attribute_is_never_looked_up_or_stored(
    where: str, first: float
) -> None:
    """At the wrapper over the one wrapped method, `composed.iapws95-v1`, with a scripted delegate
    whose answer carries the request's own numbers by their bits (so a hit across the sign of
    zero would return the other request's bits)."""
    composed = compose(method("composed.iapws95-v1"), legacy_lock("composed.iapws95-v1"), SUBSTREAM)
    calls = {"n": 0}

    def echo(request: PropertyRequest, context: EvaluationContext) -> PropertyResult:
        calls["n"] += 1
        state = request.state
        found = [*state.n, state.temperature, state.pressure]
        found += [v for _, values in getattr(state, "attributes", ()) for v in values]
        return PropertyResult(
            status="ok", phase_signature="LIQUID", values={f"v{i}": v for i, v in enumerate(found)}
        )

    composed.evaluate_phase = echo  # type: ignore[method-assign]
    wrapped = route._CachedComposition(composed)

    def request(sign: float) -> PropertyRequest:
        zero = math.copysign(0.0, sign)
        state: Any
        if where == "attribute":
            state = EvaluationState((1.0,), 300.0, P_REF, (("a", (zero, 1.0)),))
        else:
            state = StreamState(
                (1.0,), zero if where == "T" else 300.0, zero if where == "P" else P_REF
            )
        return PropertyRequest(state=state, phase="LIQUID", properties=("h",))

    for count, sign in enumerate((first, -first, -1.0, 1.0), start=1):
        found = wrapped.evaluate_phase(request(sign), CONTEXT)
        assert image(found) == image(echo(request(sign), CONTEXT))
        calls["n"] -= 1  # the reference call above
        assert calls["n"] == (count if count < 4 else 3)  # the last (+0.0) is a hit


# -- the route's compositions -------------------------------------------------------------------


def _material_of(identifier: str) -> Any:
    import coverage_matrix as cm  # type: ignore[import-not-found]

    return cm._material_of(method(identifier), cm.load_bases()[identifier])


# -- (v) dispatch and descriptions --------------------------------------------------------------


@pytest.mark.parametrize("identifier", WRAPPED)
def test_v_the_wrapped_provider_dispatches_and_describes_as_the_unwrapped(
    identifier: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    material = _material_of(identifier)
    _, wrapped = material.fresh()
    monkeypatch.setattr(route, "_CACHED_METHODS", frozenset())
    _, plain = material.fresh()
    assert type(wrapped) is route._CachedComposition
    assert type(plain) is ComposedProvider
    assert isinstance(wrapped, ComposedProvider)
    assert wrapped.describe() == plain.describe()
    assert wrapped.describe_method() == plain.describe_method()
    assert not hasattr(wrapped, "face")
    assert (delegated_face(wrapped) is None) == (delegated_face(plain) is None)


def test_v_every_public_method_of_composed_provider_is_forwarded() -> None:
    """PERF-R finding 7: `_CachedComposition` skips `ComposedProvider.__init__`, so an inherited
    public method that read the composed provider's private fields would raise only in a wrapped
    run. Every public callable of `ComposedProvider` is defined on the wrapper itself."""
    public = {
        name
        for klass in ComposedProvider.__mro__[:-1]
        for name, value in vars(klass).items()
        if not name.startswith("_") and callable(value)
    }
    assert {"describe", "describe_method", "evaluate_phase", "flash"} <= public
    assert public <= set(vars(route._CachedComposition))


def test_v_the_wilson_composition_keeps_its_delegated_face() -> None:
    """The mechanism on a local wrapper (Wilson is not in `_CACHED_METHODS`, PERF-5b-1)."""
    composed = compose(
        method("composed.wilson-ig-v2"), legacy_lock("composed.wilson-ig-v2"), SUBSTREAM
    )
    assert delegated_face(route._CachedComposition(composed)) is not None


# -- (vi) out of scope: PR-C1, Wilson (PERF-5b-1), CoolProp-HEOS and native -------------------


@pytest.mark.parametrize(
    "identifier",
    [
        "composed.pr-c1-v1",
        "composed.wilson-ig-v2",
        pytest.param(
            "composed.coolprop-heos-v1",
            marks=pytest.mark.skipif(
                importlib.util.find_spec("CoolProp") is None,
                reason="the coolprop extra is not installed (CoolProp==8.0.0)",
            ),
        ),
        "cubic.pr-v1",
    ],
)
def test_vi_pr_c1_wilson_coolprop_and_native_are_not_wrapped(identifier: str) -> None:
    _, provider = _material_of(identifier).fresh()
    assert not isinstance(provider, route._CachedComposition)
    assert type(provider) in (ComposedProvider, NativeProvider)


# -- the switch: `exact_reuse_disabled()` reaches P1-6 (PERF-R finding 3, codex PERF-R-RES A) -----


def _iapws_delegate_calls(monkeypatch: pytest.MonkeyPatch) -> dict[str, int]:
    """Calls of `_CachedComposition` (the wrapper), of `ComposedProvider` (an unwrapped
    composition, or the one inside a wrapper) and of the IAPWS-95 delegate."""
    counts = {"wrapped": 0, "composed": 0, "delegate": 0}
    for name in ("evaluate_phase", "flash"):
        delegate = getattr(Iapws95Provider, name)
        composed = getattr(ComposedProvider, name)
        cached = getattr(route._CachedComposition, name)

        def at_delegate(self: Any, request: Any, context: Any, _f: Any = delegate) -> Any:
            counts["delegate"] += 1
            return _f(self, request, context)

        def at_composed(self: Any, request: Any, context: Any, _f: Any = composed) -> Any:
            counts["composed"] += 1
            return _f(self, request, context)

        def at_wrapper(self: Any, request: Any, context: Any, _f: Any = cached) -> Any:
            counts["wrapped"] += 1
            return _f(self, request, context)

        monkeypatch.setattr(Iapws95Provider, name, at_delegate)
        monkeypatch.setattr(ComposedProvider, name, at_composed)
        monkeypatch.setattr(route._CachedComposition, name, at_wrapper)
    return counts


def test_reuse_off_the_iapws_composition_is_not_wrapped_and_calls_the_delegate_each_time(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    counts = _iapws_delegate_calls(monkeypatch)
    material = _material_of("composed.iapws95-v1")
    state = StreamState(n=(1.0,), temperature=330.0, pressure=101325.0)
    request = PropertyRequest(state=state, phase="LIQUID", properties=("h",), derivatives=("T",))
    with exact_reuse_disabled():
        _, provider = material.fresh()
        assert type(provider) is ComposedProvider
        for _ in range(3):
            assert provider.evaluate_phase(request, CONTEXT).status == "ok"
    assert counts == {"wrapped": 0, "composed": 3, "delegate": 3}
    _, provider = material.fresh()  # the control: on, wrapped, one delegate call
    assert type(provider) is route._CachedComposition
    for _ in range(3):
        provider.evaluate_phase(request, CONTEXT)
    assert counts == {"wrapped": 3, "composed": 4, "delegate": 4}


def test_reuse_off_fb04_makes_one_delegate_call_per_request(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """FB-04 end to end under `exact_reuse_disabled()`: no wrapper, and the IAPWS-95 delegate call
    count equals the request count (the uncached run)."""
    counts = _iapws_delegate_calls(monkeypatch)
    document = json.loads(FB04.read_text(encoding="utf-8"))
    with exact_reuse_disabled():
        route.run_v2_compiled(document, stack(), F6_COMPILED_V1)
    print(f"\nPERF-5b FB-04 reuse off: {counts}")
    assert counts["wrapped"] == 0
    assert counts["composed"] == counts["delegate"] > 0


# -- (iv), (vii), (viii): FB-04, cached against uncached ----------------------------------------


class Recorder:
    """Every IAPWS-95 delegate call and every result the route is handed, per provider instance."""

    def __init__(self) -> None:
        self.instances: list[object] = []
        self.calls: dict[int, list[tuple[str, str]]] = {}
        self.handed: list[tuple[PropertyResult | FlashResult, bytes]] = []
        self.wrappers: list[Any] = []

    def call(self, owner: object, key: str, status: str) -> None:
        if id(owner) not in self.calls:
            self.instances.append(owner)
            self.calls[id(owner)] = []
        self.calls[id(owner)].append((key, status))

    def per_instance(self) -> list[list[tuple[str, str]]]:
        return [self.calls[id(owner)] for owner in self.instances]


def _key(kind: str, request: object, context: EvaluationContext) -> str:
    return f"{kind}|{request!r}|{context.accuracy_policy}|{context.phase_signature}"


def _fb04(monkeypatch: pytest.MonkeyPatch, cached: bool) -> tuple[Recorder, Any]:
    recorder = Recorder()
    with monkeypatch.context() as patch:
        phase, flash = Iapws95Provider.evaluate_phase, Iapws95Provider.flash

        def counted_phase(self: Iapws95Provider, request: Any, context: Any) -> PropertyResult:
            found = phase(self, request, context)
            recorder.call(self, _key("phase", request, context), found.status)
            return found

        def counted_flash(self: Iapws95Provider, request: Any, context: Any) -> FlashResult:
            found = flash(self, request, context)
            recorder.call(self, _key("flash", request, context), found.status)
            return found

        patch.setattr(Iapws95Provider, "evaluate_phase", counted_phase)
        patch.setattr(Iapws95Provider, "flash", counted_flash)
        # The results the route is handed: the outer provider's returns.
        outer = route._CachedComposition if cached else ComposedProvider
        outer_phase, outer_flash = outer.evaluate_phase, outer.flash

        def handed_phase(self: Any, request: Any, context: Any) -> PropertyResult:
            found = outer_phase(self, request, context)
            recorder.handed.append((found, image(found)))
            return found

        def handed_flash(self: Any, request: Any, context: Any) -> FlashResult:
            found = outer_flash(self, request, context)
            recorder.handed.append((found, image(found)))
            return found

        patch.setattr(outer, "evaluate_phase", handed_phase)
        patch.setattr(outer, "flash", handed_flash)
        init = route._CachedComposition.__init__

        def recorded_init(self: Any, composed: ComposedProvider) -> None:
            init(self, composed)
            recorder.wrappers.append(self)

        patch.setattr(route._CachedComposition, "__init__", recorded_init)
        if not cached:
            patch.setattr(route, "_CACHED_METHODS", frozenset())
        document = json.loads(FB04.read_text(encoding="utf-8"))
        run = route.run_v2_compiled(document, stack(), F6_COMPILED_V1)
    return recorder, run


@pytest.fixture(scope="module")
def fb04() -> Iterator[tuple[Recorder, Any, Recorder, Any]]:
    with pytest.MonkeyPatch.context() as patch:
        plain, plain_run = _fb04(patch, cached=False)
        cached, cached_run = _fb04(patch, cached=True)
    yield plain, plain_run, cached, cached_run


#: FB-04 per instance (solver, verifier fresh, verifier second fresh), PERF-5a (iv): distinct
#: delegate requests. Re-measured here (PERF-5 decisions): (40, 35, 48). Re-taken on wp/STAB1 (ADR
#: 0080 D4), bisected: WO-VS1-2 (dd6a8a9e; ADR 0081 D1-D4, the solver's claim captured, the
#: verifier opens on the claim) (44, 20, 33); WO-VS1-3 (1348f11f; D5, streams judged on their
#: sources, no re-flash) (44, 20, 18).
DISTINCT: Final = (44, 20, 18)


def test_iv_each_fresh_composition_holds_its_own_cache(fb04: Any) -> None:
    plain, _, cached, _ = fb04
    assert plain.wrappers == []
    # Four `fresh()` calls: the solver's, the verifier's two fresh compositions, and the one
    # `v2_certificate.py` builds to read `describe_method().fluid_model` (it evaluates nothing).
    wrappers = cached.wrappers
    assert len(wrappers) == 4
    caches = [w._cache for w in wrappers]
    assert len({id(c) for c in caches}) == 4
    assert len({id(c._entries) for c in caches}) == 4
    assert len({id(w._composed) for w in wrappers}) == 4
    stored = [{id(entry[0]) for entry in c._entries.values()} for c in caches]
    assert all(not (a & b) for i, a in enumerate(stored) for b in stored[i + 1 :])
    assert sorted(c.counters.requested_evaluations == 0 for c in caches) == [False] * 3 + [True]
    assert len(cached.instances) == 3


def test_vii_every_handed_result_has_the_uncached_byte_image(fb04: Any) -> None:
    plain, _, cached, _ = fb04
    assert len(cached.handed) == len(plain.handed)
    assert [b for _, b in cached.handed] == [b for _, b in plain.handed]
    # No consumer mutated what it was handed (image at return equals image after the run).
    assert all(image(found) == at for found, at in cached.handed)
    assert all(image(found) == at for found, at in plain.handed)


def test_viii_the_provider_is_called_once_per_distinct_ok_request(fb04: Any) -> None:
    plain, plain_run, cached, cached_run = fb04
    uncached_calls = plain.per_instance()
    cached_calls = cached.per_instance()
    assert len(uncached_calls) == len(cached_calls) == 3
    assert tuple(len({k for k, _ in calls}) for calls in uncached_calls) == DISTINCT
    for before, after in zip(uncached_calls, cached_calls, strict=True):
        ok_keys = [k for k, s in before if s == "ok"]
        refusals = [k for k, s in before if s != "ok"]
        assert [k for k, s in after if s == "ok"] == list(dict.fromkeys(ok_keys))
        assert [k for k, s in after if s != "ok"] == refusals
    assert plain_run.state() == cached_run.state()
    assert plain_run.certificate == cached_run.certificate
    assert json.dumps(plain_run.artifacts, sort_keys=True, default=repr) == json.dumps(
        cached_run.artifacts, sort_keys=True, default=repr
    )
