"""F5-W2a4: Q4.A11's family scan and Q4.A7's pointer (`docs/roadmap/foundation-rulings.md` Q4.A7,
Q4.A11, Q4.R6).

**Q4.A11** (F5 R0 scan). The v2 records scanned: every JSON artifact and the manifest of two real
v2-compiled bundles, FB-04 (the slice's revision `benchmarks/f5/fb04/revision.json`) on
`composed.iapws95-v1` (`split`) and Q9's FB-04 on X08's W on `cubic.pr-v1` (`single`,
`tests/f4/test_q9_route.py`'s session), and the attempt records of `test_fluid_roots`'s one-point
run on `cubic.pr-v1`. The registry snapshot is not scanned: it is the registry's vocabulary (every
family by name), not a run's record. Each method's fluid model is its own
(`describe_method().fluid_model`). No record of a `single` method has a VAPOR or LIQUID phase;
none of a `split` method has FLUID; no `character` value (`liquid_like`, `vapour_like`) or key
sits in an id (a string naming a phase) or under a signature, label or fingerprint key. The scan
is not vacuous: the bundles carry phase ids (counted), and the same flashes report characters
(`test_fluid_labels`). The legacy half ("legacy-provider records are unchanged") is
`scripts/records_legacy_index.py --check` clean, run in the gate, not here. `scan_bundle` also
reads a bundle directory on its own (`python tests/f5/test_family_scan.py <bundle> <fluid model>`).

**Q4.A7** (*Legacy*: F5's decision equivalence holds with two-candidate rendering) is E-F5-1's test,
`tests/f5/test_dispatch.py::test_e_f5_1_the_corpus_decides_identically_under_v3`: F0's corpus
(two-candidate VAPOR/LIQUID points rendered `LIQUID`, `VAPOR`, `VAPOR+LIQUID`, Q4.R7) solved under
its registered policy and under `F5-phase-contract-v3` decides bit for bit alike. It is not copied
here.
"""

from __future__ import annotations

import json
import re
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any, Final, Literal

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "f4"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

#: A phase id in a string: family, optional qualifier, optional ordinal (`FLUID.2`, `LIQUID(w).2`).
FAMILY: Final = re.compile(r"(?<![A-Za-z_])(VAPOR|LIQUID|FLUID|SOLID)(?:\([^)]*\))?(?:\.\d+)?")
CHARACTERS: Final = ("liquid_like", "vapour_like", "character")
#: Keys whose values are ids or fingerprints.
ID_KEYS: Final = ("signature", "label", "fingerprint", "phase_set")
FORBIDDEN: Final = {"single": frozenset({"VAPOR", "LIQUID"}), "split": frozenset({"FLUID"})}
#: Not a run's record: the registry's vocabulary names every family.
NOT_RECORDS: Final = frozenset({"registry-snapshot.json"})

ROOT: Final = Path(__file__).resolve().parents[2]

type FluidModel = Literal["single", "split"]


def scan(document: Any, fluid_model: FluidModel, where: str) -> tuple[int, list[str]]:
    """Q4.A11 over one record: (the strings naming a phase, the problems)."""
    forbidden = FORBIDDEN[fluid_model]
    problems: list[str] = []
    named = 0

    def walk(value: Any, path: str, in_id: bool) -> None:
        nonlocal named
        if isinstance(value, dict):
            for key, item in value.items():
                under = in_id or any(k in key for k in ID_KEYS)
                if under and any(c in key for c in CHARACTERS):
                    problems.append(f"{where}{path}/{key}: a character key under an id")
                walk(item, f"{path}/{key}", under)
        elif isinstance(value, list):
            for k, item in enumerate(value):
                walk(item, f"{path}[{k}]", in_id)
        elif isinstance(value, str):
            families = set(FAMILY.findall(value))
            named += bool(families)
            if families & forbidden:
                problems.append(f"{where}{path}: {sorted(families & forbidden)} ({fluid_model})")
            if (families or in_id) and any(c in value for c in CHARACTERS):
                problems.append(f"{where}{path}: a character in an id: {value!r}")

    walk(document, "", False)
    return named, problems


def scan_bundle(bundle: Path, fluid_model: FluidModel) -> tuple[int, int, list[str]]:
    """Every JSON record of a bundle: (records, strings naming a phase, problems)."""
    records = named = 0
    problems: list[str] = []
    for path in sorted(bundle.rglob("*.json")):
        if path.name in NOT_RECORDS:
            continue
        found, wrong = scan(json.loads(path.read_text("utf-8")), fluid_model, f"{path.name}:")
        records += 1
        named += found
        problems += wrong
    return records, named, problems


# -- the bundles ---------------------------------------------------------------------------------


@pytest.fixture(scope="module")
def bundles(tmp_path_factory: pytest.TempPathFactory) -> Iterator[list[tuple[Path, FluidModel]]]:
    from compose_support import SUBSTREAM, legacy_lock, method
    from f8_bundle_v2_support import gate
    from test_q9_route import session, x08_w

    from openflowsheet.application.revision_run import run_v2_compiled_session
    from openflowsheet.methods.compose import compose
    from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1
    from openflowsheet.records.importers.legacy import available_records
    from openflowsheet.records.stack import LegacyStore, StoreStack
    from openflowsheet.records.store import RecordStore
    from openflowsheet.verify.verdict import CheckPolicy

    work = tmp_path_factory.mktemp("q4a11")
    q9 = session(x08_w(), work / "q9")
    assert isinstance(q9, Path)
    fb04 = work / "fb04"
    document = json.loads((ROOT / "benchmarks/f5/fb04/revision.json").read_text("utf-8"))
    with gate.pinned_threads():
        run_v2_compiled_session(
            document, fb04, run_id="q4a11-fb04",
            store=StoreStack(RecordStore.in_memory(), LegacyStore(available_records)),
            policy=F6_COMPILED_V1, check_policy=CheckPolicy(),
            policy_requested=F6_COMPILED_V1.policy_id,
        )  # fmt: skip
    identifier = document["property_methods"]["default"]
    provider = compose(method(identifier), legacy_lock(identifier), SUBSTREAM)
    split = provider.describe_method().fluid_model
    yield [(q9, _fluid_model_of_q9()), (fb04, split)]


def _fluid_model_of_q9() -> FluidModel:
    from test_fluid_roots import _model

    _, provider = _model()
    fluid_model: FluidModel = provider.describe_method().fluid_model
    return fluid_model


def test_q4_a11_the_family_scan_over_the_v2_records(
    bundles: list[tuple[Path, FluidModel]],
) -> None:
    from test_fluid_roots import CONTRACT_POLICY, T_HELD, T_OPEN, N, RootToy, _model

    from openflowsheet.numerics.solve_record import Trace
    from openflowsheet.phase.contract import solve

    assert [fluid_model for _, fluid_model in bundles] == ["single", "split"]
    total = 0
    problems: list[str] = []
    lines = []
    for bundle, fluid_model in bundles:
        records, named, wrong = scan_bundle(bundle, fluid_model)
        assert records >= 8 and named > 0, (bundle, records, named)
        total += records
        problems += wrong
        lines.append(f"{bundle.name} ({fluid_model}): {records} records, {named} phase strings")
    model, provider = _model()
    result = solve(RootToy(model, T_HELD), (T_OPEN, N), CONTRACT_POLICY, trace=Trace())
    attempts = [
        {"signature": [list(entry) for entry in record.signature], "render": record.render()}
        for record in result.attempts
    ]
    named, wrong = scan(attempts, provider.describe_method().fluid_model, "attempts:")
    assert len(attempts) > 0 and named == 2 * len(attempts)  # the signature and its rendering
    total += len(attempts)
    problems += wrong
    lines.append(f"attempts (single): {len(attempts)} records, {named} phase strings")
    print("\nQ4.A11: " + "; ".join(lines) + f"; {total} records, {len(problems)} problems")
    assert problems == []


def test_q4_a11_the_scan_catches_each_wrong_record() -> None:
    """Mutation controls: each rule rejects the record built to break it."""
    assert scan({"signature": "FLUID+FLUID.2"}, "single", "")[1] == []
    assert scan({"signature": "VAPOR+LIQUID"}, "split", "")[1] == []
    assert scan({"signature": "LIQUID"}, "single", "")[1] != []
    assert scan({"labels": ["FLUID"]}, "split", "")[1] != []
    assert scan({"signature": "FLUID(liquid_like)"}, "single", "")[1] != []
    assert scan({"root_fingerprint": {"character": "vapour_like"}}, "single", "")[1] != []
    assert scan({"reason": "a liquid_like phase"}, "single", "") == (0, [])


if __name__ == "__main__":
    found_records, found_named, found = scan_bundle(Path(sys.argv[1]), sys.argv[2])  # type: ignore[arg-type]
    verdict = "PASS" if not found and found_named else "FAIL"
    print(f"Q4.A11 {verdict}: {found_records} records, {found_named} phase strings, {found}")
    sys.exit(verdict != "PASS")
