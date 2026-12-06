"""LINE07-F6F8-FR1: the SL-20 review's must-fixes (`docs/reviews/F6F8-slice-review.md`).

F-2: a v2 construct nothing on the v2-compiled route reads is refused by the compiler's
admission with the lowering's own code (`units_v2.binding._unbuilt`): FB-04 with a LIQUID-only
`phase_assertion` on its two-phase outlet, with instance `references`, or with a `sections` entry
is refused at step 2 of the public `solve`, and no job exists. The parity test: every construct
kind `revision_v2.lower._unclassified` and `_structure` refuse is refused by `admit` or listed as
honoured by the route (`HONOURED`), so a construct the lowering refuses cannot again be compiled
and ignored. A reaction set whose kinetics is not an expression is refused
`reaction_set:<id>, F6` (DECISION F8-FR1-1).

F-4: no public `solve` of a v2-compiled revision ends `internal_error`. A feed at 200 K (below
IAPWS-95's range) is refused typed with the provider's own `out_of_domain` text, the state point
in the detail (DECISION F8-FR1-2); a turbine at `p_spec = 1 Pa`, whose `turbine#isen` never
opens, writes its bundle with its outcome and grade, the unopened point absent from
`state_points` (DECISION F8-FR1-3).

F-8: while `std.turbine` raises `ValueError` on more than one carried amount
(`std/machines.py`, F6 decision S2-4), the run's C > 1 guard (`v2_compiled_run._topology`,
DECISION F8-SL18e-7) must refuse the multicomponent variant typed first; the coupling is a carry
of F5-WO2 (`docs/F5_DECISIONS.md`).

SL18c-2 (ruling 6): a model or version the registry does not hold is an `AssertionError` in
`v2_compiled_run._builder`, no longer `construct_unavailable(v2_unit:<model>, F6-WO5)` (F2 refuses
it before a run); no factory stays that refusal.
"""

from __future__ import annotations

import ast
import copy
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any, Final

import pytest
from f8_bundle_v2_support import gate
from test_f8_v2_public import _bundle, _jobs, _multicomponent, _refusal, _variant

from openflowsheet.application.local import LocalApplication
from openflowsheet.application.revision_run import RunUnsupportedError, run_v2_compiled_session
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1
from openflowsheet.records.importers.legacy import available_records
from openflowsheet.records.stack import LegacyStore, StoreStack
from openflowsheet.records.store import RecordStore
from openflowsheet.revision_v2 import parse
from openflowsheet.run.bundle import read_artifact
from openflowsheet.units_v2.binding import admit
from openflowsheet.verify.verdict import CheckPolicy

ROOT: Final = Path(__file__).resolve().parents[1]
FB04: Final = ROOT / "benchmarks/f5/fb04"


def _fb04() -> dict[str, Any]:
    document: dict[str, Any] = json.loads((FB04 / "revision.json").read_text(encoding="utf-8"))
    return document


def _rendered(document: dict[str, Any]) -> list[str]:
    return [
        f"{coded.code}({coded.params['construct']}, {coded.params['foundation']})"
        for coded in admit(parse(document))
        if coded.code == "construct_unavailable"
    ]


# -- F-2 -----------------------------------------------------------------------------------------


def _liquid_outlet(document: dict[str, Any]) -> None:
    (outlet,) = (c for c in document["connections"] if c["id"] == "S2")
    outlet["phase_assertion"] = {"phases": ["LIQUID"]}


def _references(document: dict[str, Any]) -> None:
    (turbine,) = (i for i in document["instances"] if i["id"] == "turbine")
    turbine["references"] = ["datasheet-7"]


def _section(document: dict[str, Any]) -> None:
    document["sections"]["ext.notes"] = {"schema": "ext.notes-v1", "body": {"text": "x"}}


#: F-2's three constructs, each with the construct string `admit` refuses it with.
F2_CONSTRUCTS: Final[dict[str, tuple[Callable[[dict[str, Any]], None], str]]] = {
    "phase_assertion": (_liquid_outlet, "construct_unavailable(phase_assertion:S2, F5)"),
    "references": (_references, "construct_unavailable(references:turbine, F6)"),
    "section": (_section, "construct_unavailable(section:ext.notes, F6)"),
}


def test_f2_fb04_itself_is_admitted() -> None:
    assert admit(parse(_fb04())) == ()


@pytest.mark.parametrize("name", sorted(F2_CONSTRUCTS))
def test_f2_admit_refuses_each_construct_with_the_lowering_s_code(name: str) -> None:
    change, string = F2_CONSTRUCTS[name]
    document = copy.deepcopy(_fb04())
    change(document)
    assert _rendered(document) == [string]


@pytest.mark.parametrize("name", sorted(F2_CONSTRUCTS))
def test_f2_the_public_solve_refuses_each_construct_at_step_2_and_runs_no_job(
    tmp_path: Path, name: str
) -> None:
    """The LIQUID-only assertion on FB-04's two-phase outlet was `completed`, `VERIFIED` before."""
    change, string = F2_CONSTRUCTS[name]
    with LocalApplication.create(tmp_path / "p", project_id="f8-fr1-f2") as app:
        revision_id = _variant(app, change, f"fr1-{name.replace('_', '-')}")
        error = _refusal(lambda: app.solve(revision_id, "default"))
        assert error["code"] == "revision_not_ready"
        failed = [
            check["message"]
            for check in error["detail"]["report"]["checks"]
            if check["result"] == "FAIL"
        ]
        assert any(string in message for message in failed), (string, failed)
        assert _jobs(app) == []


# -- F-2 parity with the lowering ----------------------------------------------------------------


LOWER: Final = ROOT / "src/openflowsheet/revision_v2/lower.py"
#: The lowering's construct kinds, by the leading text of each `_refused` construct string in
#: `_unclassified` and `_structure`; `{key}` and `{kind}` are the two loops' kinds.
LOWERING_PREFIXES: Final = {
    "thermal_coordinate": ("thermal_coordinate",),
    "semantic_role": ("semantic_role",),
    "{key}": ("template", "references"),
    "phase_assertion": ("phase_assertion",),
    "reaction_set": ("reaction_set",),
    "section": ("section",),
    "{kind}": ("energy", "signal"),
    "definition": ("definition",),
    "probe": ("probe",),
    "parameter": ("parameter",),
    "derived": ("derived",),
    "target": ("target",),
}


def _lowering_prefixes() -> list[str]:
    module = ast.parse(LOWER.read_text(encoding="utf-8"))
    found: list[str] = []
    for function in module.body:
        if not (
            isinstance(function, ast.FunctionDef)
            and function.name in ("_unclassified", "_structure")
        ):
            continue
        for node in ast.walk(function):
            if not (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "_refused"
            ):
                continue
            construct = node.args[0]
            assert isinstance(construct, ast.JoinedStr), ast.unparse(construct)
            head = construct.values[0]
            if isinstance(head, ast.Constant):
                found.append(str(head.value).split(":")[0])
            else:
                assert isinstance(head, ast.FormattedValue)
                found.append(f"{{{ast.unparse(head.value)}}}")
    return found


def _reaction_set(document: dict[str, Any]) -> None:
    document["reaction_sets"] = [
        {"id": "rs", "reactions": [], "kinetics": {"kind": "power_law", "version": "1.0.0"}}
    ]


def _template(document: dict[str, Any]) -> None:
    (turbine,) = (i for i in document["instances"] if i["id"] == "turbine")
    turbine["template"] = {}


def _work(document: dict[str, Any]) -> None:
    document["connections"].append(
        {
            "id": "W1",
            "kind": "energy",
            "from": {"instance": "sink", "port": "work"},
            "to": {"instance": "turbine", "port": "work"},
            "definition": "work-v1",
        }
    )


def _signal(document: dict[str, Any]) -> None:
    """A probe on the turbine's work to its efficiency: probes and parameter endpoints exist only
    on signal connections (the schema, ADR 0062 D9)."""
    document["connections"].append(
        {
            "id": "C1",
            "kind": "signal",
            "from": {"probe": {"variable": "turbine~W[work]"}},
            "to": {"instance": "turbine", "parameter": "eta"},
            "definition": "signal-v1",
            "quantity_kind": "dimensionless",
        }
    )


def _derived(document: dict[str, Any]) -> None:
    # `T` and `vapor_fraction` are lowered since F6-W5b2b (sheet C3); ŝ stays refused
    document["specifications"][0]["target"] = {
        "derived": "s_mass",
        "version": "1.0.0",
        "stream": "S2",
    }


#: Each kind `admit` refuses: the FB-04 variant that carries it and the construct string.
REFUSED: Final[dict[str, tuple[Callable[[dict[str, Any]], None], str]]] = {
    **F2_CONSTRUCTS,
    "reaction_set": (_reaction_set, "construct_unavailable(reaction_set:rs, F6)"),
    "template": (_template, "construct_unavailable(template:turbine, F6-WO8)"),
    "energy": (_work, "construct_unavailable(energy:W1, F6-WO7)"),
    "signal": (_signal, "construct_unavailable(signal:C1, F6-WO7)"),
    "probe": (_signal, "construct_unavailable(signal:C1, F6-WO7)"),
    "parameter": (_signal, "construct_unavailable(signal:C1, F6-WO7)"),
    "derived": (_derived, "construct_unavailable(derived:s_mass, F6-WO5)"),
}
#: The kinds the v2-compiled route reads, and where.
HONOURED: Final = {
    "thermal_coordinate": "F2's validate checks it against each definition's, which"
    " material/layout.py reads (thermal_coordinate_mismatch)",
    "semantic_role": "descriptive; checked by units_v2.admission.role_refusal (ADR 0065 D15, A31)",
    "definition": "a revision-local mat-v1 definition is the route's material connection",
    "target": "a {variable} target is a units_v2.binding.specification_rows row",
}


def test_f2_parity_the_lowering_s_kinds_are_pinned() -> None:
    assert sorted(_lowering_prefixes()) == sorted(LOWERING_PREFIXES)


def test_f2_parity_every_lowering_kind_is_refused_or_honoured() -> None:
    kinds = {kind for kinds in LOWERING_PREFIXES.values() for kind in kinds}
    assert set(REFUSED).isdisjoint(HONOURED)
    assert set(REFUSED) | set(HONOURED) == kinds


@pytest.mark.parametrize("kind", sorted(REFUSED))
def test_f2_parity_admit_refuses_each_refused_kind(kind: str) -> None:
    change, string = REFUSED[kind]
    document = copy.deepcopy(_fb04())
    change(document)
    assert string in _rendered(document)


# -- F-4 -----------------------------------------------------------------------------------------


def _parameter(name: str, parameter: str, value: float) -> Callable[[dict[str, Any]], None]:
    def change(document: dict[str, Any]) -> None:
        (instance,) = (i for i in document["instances"] if i["id"] == name)
        instance["parameters"][parameter]["value"] = value

    return change


def _public_solve(tmp_path: Path, change: Callable[[dict[str, Any]], None], name: str) -> Any:
    app = LocalApplication.create(tmp_path / "p", project_id="f8-fr1-f4")
    revision_id = _variant(app, change, name)
    with gate.pinned_threads():
        run = app.solve(revision_id, "default").as_document()
    return app, run


def test_f4_a_feed_below_the_method_s_range_is_refused_typed(tmp_path: Path) -> None:
    """Measured before: `internal_error` ("the job runner raised DomainError")."""
    app, run = _public_solve(tmp_path, _parameter("feed", "t_spec", 200.0), "fr1-feed-200k")
    with app:
        assert (run["job_status"], run["solve_path"]) == ("failed", "v2_compiled")
        error = run["error"]
        assert error["code"] == "unsupported"
        assert error["message"] == "out_of_domain: temperature 200.0 K outside [273.16, 1273.15] K"
        assert error["detail"]["point"] == "feed#feed"
        (job,) = _jobs(app)
        assert app.store.artifact(f"{job.job_id}:bundle") is None


def test_f4_b_a_turbine_point_that_never_opens_writes_its_bundle(tmp_path: Path) -> None:
    """Measured before: `internal_error` (`render_phase_set(())` raised `ValueError`)."""
    app, run = _public_solve(tmp_path, _parameter("turbine", "p_spec", 1.0), "fr1-turbine-1pa")
    with app:
        assert (run["job_status"], run["solve_path"]) == ("completed", "v2_compiled")
        assert (run["outcome"], run["verification_status"]) == ("EVALUATION_ERROR", "FAILED")
        state = read_artifact(_bundle(app, run["job_id"]), "solution-state.json")
        points = [entry["point"] for entry in state["state_points"]]
        assert "turbine#isen" not in points
        assert points  # the points that opened keep their phase sets


# -- F-8 -----------------------------------------------------------------------------------------


MACHINES: Final = ROOT / "src/openflowsheet/std/machines.py"


def _turbine_refuses_more_amounts() -> bool:
    """Whether `std.turbine`'s `contribute` still raises when its inlet carries more than one
    amount: the shared `Machine.contribute`'s `len(into.amounts) != len(names)` branch, with
    `Machine._moles` one row, `mole` (F6 decision S2-4; one class for the three machines since
    F6-W5b3, DECISION F6-W5b3-1)."""
    module = ast.parse(MACHINES.read_text(encoding="utf-8"))
    (machine,) = (n for n in module.body if isinstance(n, ast.ClassDef) and n.name == "Machine")
    methods = {n.name: n for n in machine.body if isinstance(n, ast.FunctionDef)}
    (moles,) = (n for n in ast.walk(methods["_moles"]) if isinstance(n, ast.Return))
    return ast.unparse(moles.value) == "('mole',)" and any(
        isinstance(node, ast.If)
        and ast.unparse(node.test) == "len(into.amounts) != len(names)"
        and any(isinstance(statement, ast.Raise) for statement in node.body)
        for node in ast.walk(methods["contribute"])
    )


def test_f8_the_c_gt_1_guard_stays_while_the_turbine_refuses_more_amounts(
    tmp_path: Path,
) -> None:
    """Removing the guard while the turbine still raises turns this typed refusal into an
    untyped `ValueError` (`internal_error` on the public route). When F5-WO2 lifts both, this
    test's first assertion tells it to replace the test."""
    assert _turbine_refuses_more_amounts(), "F5-WO2: the turbine builds C > 1; revisit F-8's test"
    document = copy.deepcopy(_fb04())
    _multicomponent(document)
    with pytest.raises(RunUnsupportedError) as refused, gate.pinned_threads():
        run_v2_compiled_session(
            document,
            tmp_path / "bundle",
            run_id="fr1-f8",
            store=StoreStack(RecordStore.in_memory(), LegacyStore(available_records)),
            policy=F6_COMPILED_V1,
            check_policy=CheckPolicy(),
            policy_requested=F6_COMPILED_V1.policy_id,
        )
    assert refused.value.code == "construct_unavailable(flash:multicomponent, F5-WO2)"


# -- SL18c-2 -------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("model_id", "version"), [("std.nothing", "1.0.0"), ("std.turbine", "9.9")]
)
def test_sl18c_2_a_model_the_registry_does_not_hold_is_an_assertion(
    model_id: str, version: str
) -> None:
    from openflowsheet.application.v2_compiled_run import _builder  # noqa: PLC0415
    from openflowsheet.registry import default_registry  # noqa: PLC0415

    with pytest.raises(AssertionError, match="F2 refuses it before a run"):
        _builder(default_registry(), model_id, version)


def test_sl18c_2_a_held_model_still_gets_its_factory() -> None:
    from openflowsheet.application.v2_compiled_run import _builder  # noqa: PLC0415
    from openflowsheet.registry import default_registry  # noqa: PLC0415

    assert callable(_builder(default_registry(), "std.turbine", "1.0.0"))
