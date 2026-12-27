"""F6-W5b6b task 3 (ADR 0065 D14, D18; E-F6-13): modes and execution classes refused typed.

- `mode: dynamic` at the compiler: `mode_unsupported(dynamic)` (D18; was
  `construct_unavailable(mode:dynamic, F6-WO5)`).
- A `cosimulation` unit (`stateful: true`, `modes: [dynamic]`) in a steady run:
  `mode_unsupported(steady)` (D14), before its factory is resolved.
- A `cape_open` unit: `construct_unavailable(cape_open, X15)` (D14), before its factory.

The two units are FB-04's turbine descriptor re-declared under an extension package with the
execution class changed (and, for `cosimulation`, D14's `stateful` and `modes`), served to the
route by its registry; the revision is FB-04's with the turbine instance pointing at them.
"""

from __future__ import annotations

import copy
import json
import sys
from dataclasses import replace
from pathlib import Path
from typing import Any, Final

import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests" / "f4"))

from compose_support import stack  # type: ignore[import-not-found]  # noqa: E402

from openflowsheet.application import v2_compiled_run as route  # noqa: E402
from openflowsheet.application.v2_compiled_run import (  # noqa: E402
    V2RunRefusedError,
    run_v2_compiled,
)
from openflowsheet.messages.catalogue import CATALOGUE  # noqa: E402
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1  # noqa: E402
from openflowsheet.registry import (  # noqa: E402
    Coded,
    ExtensionPackage,
    Registry,
    discovery,
)
from openflowsheet.std.machines import TURBINE_DESCRIPTOR  # noqa: E402

FB04: Final[dict[str, Any]] = json.loads(
    (ROOT / "benchmarks/f5/fb04/revision.json").read_text(encoding="utf-8")
)


def _unit(model_id: str, execution: str, **members: Any) -> dict[str, Any]:
    document = copy.deepcopy(dict(TURBINE_DESCRIPTOR))
    document.update(id=model_id, implementation={"modules": [], "factory": None})
    document["payload"]["execution"]["class"] = execution
    document["payload"].update(members)
    return document


def _registry(descriptor: dict[str, Any]) -> Registry:
    package = ExtensionPackage(
        distribution="x-dist",
        distribution_version="1.0.0",
        entry_point="x",
        import_root=ROOT / "src",
        document={
            "package_format": "openflowsheet-extension-package-v1",
            "namespace": "x",
            "descriptors": [descriptor],
        },
    )
    registry = Registry.build(builtin_tables=discovery.builtin_tables(), packages=[package])
    assert registry.quarantined == (), registry.quarantined
    return registry


def _refusals(monkeypatch: pytest.MonkeyPatch, descriptor: dict[str, Any]) -> list[Coded]:
    registry = _registry(descriptor)
    monkeypatch.setattr(route, "default_registry", lambda: registry)
    document = copy.deepcopy(FB04)
    document["instances"][1]["model"]["id"] = descriptor["id"]
    with pytest.raises(V2RunRefusedError) as refused:
        run_v2_compiled(document, stack(), F6_COMPILED_V1)
    return list(refused.value.refusals)


def test_mode_unsupported_is_catalogued() -> None:
    entry = CATALOGUE.entry("mode_unsupported")
    assert entry is not None
    assert entry.family == "refusal"
    # F6-WO7b1 (ruling Q-F6-WO7b-C): `reason` joined, optional; `std.pid`'s `law: p` gives it.
    assert entry.args == ("mode", "reason", "instance")
    # F7-WO5 (ADR 0066 A-3b): `instance` joined, optional.
    optional = {"mode": False, "reason": True, "instance": True}
    assert {p.name: p.optional for p in entry.params.values()} == optional


def test_a_dynamic_mode_is_refused_mode_unsupported(monkeypatch: pytest.MonkeyPatch) -> None:
    """The route builds steady bindings only; the compiler's refusal of any other mode is the
    one E-F6-13 names, seen by binding FB-04's units `dynamic` at the compile."""
    compile_units = route.compile_units

    def dynamic(units: Any, *args: Any, **kwargs: Any) -> Any:
        units = [replace(u, binding=replace(u.binding, mode="dynamic")) for u in units]
        return compile_units(units, *args, **kwargs)

    monkeypatch.setattr(route, "compile_units", dynamic)
    with pytest.raises(V2RunRefusedError) as refused:
        run_v2_compiled(copy.deepcopy(FB04), stack(), F6_COMPILED_V1)
    assert list(refused.value.refusals) == [Coded("mode_unsupported", {"mode": "dynamic"})]


def test_a_cosimulation_unit_in_a_steady_run_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    unit = _unit("x.cosim", "cosimulation", stateful=True, modes=["dynamic"])
    assert _refusals(monkeypatch, unit) == [
        Coded("mode_unsupported", {"mode": "steady", "instance": "turbine"})
    ]


def test_a_cape_open_unit_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    unit = _unit("x.capeopen", "cape_open")
    unit["platforms"] = ["windows-x86_64"]
    expected = Coded("construct_unavailable", {"construct": "cape_open", "foundation": "X15"})
    assert _refusals(monkeypatch, unit) == [expected]
