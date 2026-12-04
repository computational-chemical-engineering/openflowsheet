"""F4-WO2, E-F4-1 (i) (ADR 0063 M2 (i)): over M6's request sets, every value and derivative of a
delegating composition equals the legacy provider's, bitwise.

M6's request sets are F0's committed sample (`benchmarks/f0/m6-requests.json`): for each of the
four delegated providers its `evaluate_phase` and `flash` requests. Each is sent as recorded and,
at the same state, widened to every property the provider offers in both phases with every
derivative it declares; each flash's outlet streams are evaluated the same way. The legacy
provider is a fresh one from the binder (`corpus_identity.m6_sample_provider`); the composition
is fresh from the legacy lock (`compose_support.composed`). A result is compared field by field,
floats by bit pattern; only `provider_id` differs (D2). The count of floats compared is printed.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from compose_support import METHODS, Bitwise, composed, results_equal
from s07_coolprop_support import require_coolprop

from openflowsheet.compiled import EvaluationContext
from openflowsheet.thermo import FlashRequest, PropertyRequest, StreamState

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))  # collection order must not decide this import

import corpus_identity  # noqa: E402

pytestmark = pytest.mark.filterwarnings("ignore::DeprecationWarning")

BY_PROVIDER = {provider_id: identifier for identifier, (provider_id, _, _) in METHODS.items()}


def _entries() -> dict[str, list[dict[str, Any]]]:
    sample = json.loads(corpus_identity.M6_SAMPLE.read_text(encoding="utf-8"))["entries"]
    found: dict[str, list[dict[str, Any]]] = {}
    for name, entry in sorted(sample.items()):
        if entry["provider_id"] in BY_PROVIDER:
            found.setdefault(entry["provider_id"], []).append(entry | {"name": name})
    return found


def _requests(entry: dict[str, Any], provider: Any) -> Iterator[Any]:
    """The recorded request, then the widened ones at its state."""
    state = StreamState(
        n=tuple(entry["state"]["n"]),
        temperature=entry["state"]["temperature"],
        pressure=entry["state"]["pressure"],
    )
    derivatives = tuple(entry["derivatives"])
    if entry["kind"] == "flash":
        yield FlashRequest(state, entry["specification"], derivatives)
    else:
        yield PropertyRequest(state, entry["phase"], tuple(entry["properties"]), derivatives)
    yield from _widened(state, provider)


def _widened(state: StreamState, provider: Any) -> Iterator[PropertyRequest]:
    described = provider.describe()
    for phase in ("LIQUID", "VAPOR"):
        yield PropertyRequest(state, phase, described.properties, tuple(described.derivative_order))


@pytest.mark.parametrize("provider_id", sorted(BY_PROVIDER))
def test_m2_i_values_and_derivatives_are_bitwise_the_legacy_providers(provider_id: str) -> None:
    if provider_id == "coolprop-heos-v1":
        require_coolprop()  # the coolprop extra (S07 spec §17.4); CI installs it on Linux only
    identifier = BY_PROVIDER[provider_id]
    entries = _entries()[provider_id]
    assert len(entries) == 2, entries
    check = Bitwise()
    compared = ok = 0
    for entry in entries:
        legacy = corpus_identity.m6_sample_provider(provider_id, entry["components"])
        provider = composed(identifier)
        context = EvaluationContext(**entry["context"])
        for request in _requests(entry, legacy):
            expected: Any
            found: Any
            if isinstance(request, FlashRequest):
                expected = legacy.flash(request, context)
                found = provider.flash(request, context)
                outlets = [s for s in (expected.vapor, expected.liquid) if s is not None]
                extra = [r for s in outlets if s.total_flow > 0.0 for r in _widened(s, legacy)]
            else:
                expected = legacy.evaluate_phase(request, context)
                found = provider.evaluate_phase(request, context)
                extra = []
            results_equal(check, found, expected, identifier, f"{entry['name']}:{request}")
            compared += 1
            ok += expected.status == "ok"
            for more in extra:
                results_equal(
                    check,
                    provider.evaluate_phase(more, context),
                    legacy.evaluate_phase(more, context),
                    identifier,
                    f"{entry['name']}:outlet:{more}",
                )
                compared += 1
                ok += legacy.evaluate_phase(more, context).status == "ok"
    print(f"M2 (i) {identifier}: {compared} results ({ok} ok), {check.floats} floats bitwise equal")
    assert ok >= 1 and check.floats >= 1
