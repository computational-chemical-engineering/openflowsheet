"""F6-W5b6a task 4 (ADR 0065 D2, D16; E-F6-4's case half): the coverage matrix's generated cases.

- `--check` on the built-in registry regenerates the committed table (`-v2`, its cases included)
  exactly, re-measures every bases state's phase set, and finds no untyped refusal; its one other
  problem is the misses, which are exactly the committed table's admitted rows not `VERIFIED`.
  E-F6-4's case half (every admitted case `VERIFIED`) is met since X08-DA (DECISION X08-DA-3):
  pr-c1's three `liquid` triples are refused at admission, so the 50 admitted cases are all
  `VERIFIED`.
- One case by hand: `std.turbine` on `composed.iapws95-v1` built from FB-04's revision with the
  bases entry's `vapour` state and the turbine's `coverage` numbers written out, run through
  `run_v2_compiled`, gives the generator's outcome (status, solve outcome, attempts, failing
  checks) and the same W and outlet ĥ bitwise.
- D2's rule: a v2 `unit_model` at `implemented` or above without `coverage` is named by the
  coverage check (`coverage_matrix.uncovered`); with it, or at `declared`, it is not. The registry
  refuses it too (`extension_invalid` at `/payload/coverage`; ruling LINE07-W5b6a-Q2 (a), DECISION
  F6-W5b6b-4): the rule moved `compiler_sha256` b877dd33 -> ff426b42.
"""

from __future__ import annotations

import copy
import json
import struct
import sys
from pathlib import Path
from typing import Any, Final

import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests" / "f4"))

import coverage_matrix as cm  # type: ignore[import-not-found]  # noqa: E402
from compose_support import stack  # type: ignore[import-not-found]  # noqa: E402
from s07_coolprop_support import require_coolprop  # noqa: E402

from openflowsheet.application.v2_compiled_run import run_v2_compiled  # noqa: E402
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1  # noqa: E402
from openflowsheet.registry import (  # noqa: E402
    Coded,
    ExtensionPackage,
    Registry,
    discovery,
)
from openflowsheet.std.machines import TURBINE_DESCRIPTOR  # noqa: E402

TABLE: Final[dict[str, Any]] = json.loads(cm.TABLE.read_text(encoding="utf-8"))
ADMITTED: Final = [row for row in TABLE["rows"] if row["admitted"]]
MISSES: Final = [
    f"{row['unit']}@{row['method']}"
    for row in ADMITTED
    if row["case"]["status"] not in ("VERIFIED", cm.NO_MATERIAL_CASE, cm.NO_STEADY_CASE)
]


def test_check_on_the_builtin_registry(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    require_coolprop()  # the builtin registry's cases include composed.coolprop-heos-v1 (S07 §17.4)
    code = cm.main(["--check", "--log", str(tmp_path / "coverage-matrix.log")])
    line = capsys.readouterr().out
    print(f"\n{line}")
    # X10G-WO1: `-v3`, rows gained `class` and, for `built_as`, `counterpart`.
    assert TABLE["table_format"] == "openflowsheet-coverage-matrix-v3"
    # 55 less pr-c1's compressor and turbine (F5-WO2b 5.6) and its pump, flash and decanter
    # (`liquid_components_excluded`, ADR 0065 D5 amendment; DECISION X08-DA-3); W3-WO2b adds
    # `std.conversion_reactor` on pr-c1-v1, wilson-ig-v2 and cubic.pr-v1 (X10G registration §5.4);
    # W3-WO3b `std.component_separator` on `cubic.pr-v1` (W3 rulings §21), and by GAP-1 (F6GAP
    # rulings §2.5, G1.11) on `composed.iapws95-v1` and `composed.coolprop-heos-v1` (its two
    # delegating mixture rows stay `limitation` on `flash:PBETA`): 50 + 3 + 1 + 2. F6-WO7b:
    # `std.pid` on `mat-v1` only, admitted on the five `built` methods, each without a material
    # case (DECISION F6-WO7b-6): + 5. X13-UNITS: `std.gibbs_reactor` and
    # `std.equilibrium_reactor` on `cubic.pr-v1`, the one method with `s_ig` (ADR 0082 D2): + 2;
    # `std.cstr` and `std.pfr` on the three mixture methods: + 3 each.
    # TX-WO4: `std.pid.dynamic` as `std.pid`, + 5, and `std.flash.dynamic` on the four methods that
    # `std.flash` runs on, + 4: no steady mode, so no case.
    assert len(ADMITTED) == 78
    assert sum(row["case"]["status"] == cm.NO_MATERIAL_CASE for row in ADMITTED) == 10
    assert sum(row["case"]["status"] == cm.NO_STEADY_CASE for row in ADMITTED) == 4
    if MISSES:
        expected = f"; 1 problems: {len(MISSES)} admitted cases not VERIFIED: {', '.join(MISSES)}; "
        assert code == 1
        assert expected in line, line
    else:
        assert code == 0
        assert ": clean, " in line


def test_e_f6_4_every_admitted_case_is_verified() -> None:
    # E-F6-4's case half, met since X08-DA (DECISION X08-DA-3): the strict xfail is gone.
    assert MISSES == []


def _bits(value: float) -> bytes:
    return struct.pack("<d", value)


def _turbine_by_hand() -> dict[str, Any]:
    """FB-04's revision at the bases entry's `vapour` state of `composed.iapws95-v1` (450 K,
    1e5 Pa, 1 mol/s of its water) into the turbine at `std.turbine`'s `coverage` (0.5 x 1e5 = 5e4
    Pa, η = 0.85)."""
    document = json.loads((ROOT / "benchmarks/f5/fb04/revision.json").read_text("utf-8"))
    feed, turbine, _ = document["instances"]
    feed["parameters"]["t_spec"]["value"] = 450.0
    feed["parameters"]["p_spec"]["value"] = 1.0e5
    turbine["parameters"]["p_spec"]["value"] = 5.0e4
    turbine["parameters"]["eta"]["value"] = 0.85
    (n_feed,) = document["specifications"]
    n_feed["value"] = 1.0
    return document


def test_one_case_by_hand_is_the_generators() -> None:
    registry = cm._builtin_registry()  # noqa: SLF001
    unit = registry.resolve("unit_model", "std.turbine")
    method = registry.resolve("property_method", "composed.iapws95-v1")
    entry = cm.load_bases()[method.id]
    assert entry["states"]["vapour"] | {"phase_set": None} == {
        "T": 450.0,
        "P": 100000.0,
        "z": [1.0],
        "phase_set": None,
    }
    assert unit.payload["coverage"]["parameters"] == {
        "p_spec": {"value": 0.5, "unit": "1", "of": "feed.P"},  # r x P_feed (X08-R11b)
        "eta": {"value": 0.85, "unit": "1"},
    }
    hand = run_v2_compiled(_turbine_by_hand(), stack(), F6_COMPILED_V1)
    generated = run_v2_compiled(cm.case_revision(unit, method, entry), stack(), F6_COMPILED_V1)
    outcome, _ = cm.run_case(unit, method, cm.load_bases())
    certificate = hand.certificate.as_document()
    by_hand = {
        "status": certificate["verification_status"],
        "outcome": hand.result.outcome,
        "attempts": len(hand.result.attempts),
        "failing": sorted(c["id"] for c in certificate["checks"] if c["result"] == "fail"),
    }
    (row,) = [r for r in ADMITTED if (r["unit"], r["method"]) == (unit.id, method.id)]
    print(f"\nby hand {by_hand}; generator {outcome}")
    assert by_hand == outcome == row["case"]
    assert by_hand["status"] == "VERIFIED"
    pairs = (("turbine~W[work]", "unit~W[work]"), ("S2~h", "O1~h"), ("S2~P", "O1~P"))
    hand_state, generated_state = hand.state(), generated.state()
    for mine, theirs in pairs:
        assert _bits(hand_state[mine]) == _bits(generated_state[theirs]), (mine, theirs)


def _package(descriptor: dict[str, Any]) -> ExtensionPackage:
    return ExtensionPackage(
        distribution="bad-dist",
        distribution_version="1.2.3",
        entry_point="bad",
        import_root=ROOT / "src",
        document={
            "package_format": "openflowsheet-extension-package-v1",
            "namespace": "bad",
            "descriptors": [descriptor],
        },
    )


def _turbine(status: str, *, coverage: bool) -> dict[str, Any]:
    document = copy.deepcopy(dict(TURBINE_DESCRIPTOR))
    document.update(
        id="bad.turbine", status=status, implementation={"modules": [], "factory": None}
    )
    if not coverage:
        del document["payload"]["coverage"]
    return document


CASES: Final = [
    ("implemented", False, True),
    ("tested", False, True),
    ("implemented", True, False),
    ("declared", False, False),
]


def _registry(status: str, coverage: bool) -> Registry:
    return Registry.build(
        builtin_tables=discovery.builtin_tables(),
        packages=[_package(_turbine(status, coverage=coverage))],
    )


@pytest.mark.parametrize(("status", "coverage", "refused"), CASES)
def test_the_registry_requires_coverage_at_implemented(
    status: str, coverage: bool, refused: bool
) -> None:
    """D2's rule in the registry (ruling LINE07-W5b6a-Q2 (a), DECISION F6-W5b6b-4): a v2 unit at
    `implemented` or above without `coverage` is quarantined `extension_invalid` at
    `/payload/coverage`; with it, or at `declared`, it registers. The coverage check
    (`coverage_matrix.uncovered`, DECISION F6-W5b6a-5) then never finds one; nor in the built-in
    registry."""
    registry = _registry(status, coverage)
    reasons = [record.reason for record in registry.quarantined]
    if refused:
        pointer = "/descriptors/0/payload/coverage"
        assert reasons == [Coded("extension_invalid", {"entry_point": "bad", "pointer": pointer})]
        with pytest.raises((KeyError, ValueError)):
            registry.resolve("unit_model", "bad.turbine")
    else:
        assert reasons == []
        assert registry.resolve("unit_model", "bad.turbine").status == status
    assert cm.uncovered(registry) == []
    assert cm.uncovered(cm._builtin_registry()) == []  # noqa: SLF001
