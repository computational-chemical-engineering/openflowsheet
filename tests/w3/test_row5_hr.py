"""W3-WO9 (W3.1b panel `docs/derivations/W3-row5-panel.md` §4, §6, §9 row 10): the hard recycle
(HR), R5.A11 to A17.

The case is `benchmarks/w3/panel/hr/changeset.json` (its revision
`benchmarks/w3/panel/hr/revision.json`, the state φ = 0.1): `std.feed` F (HCl 20, VC 50, EDC 30
mol/s, C2H4 = Cl2 = 0; 400 K; 486360 Pa) -> `h1` -> `std.mixer` M (inlets `h1`, `h5`) -> `h2` ->
`std.flash` D (T_D = 330 K on its routed point through `h3`, `pressure_drop` 0) -> `h3` (vapour,
product sink) and `h4` (liquid) -> `std.splitter` S (`split_fraction` 1 − φ to its first `outlet`
connection `h5`, the recycle into M; `h6` the purge sink). φ is one parameter: the other two
states are the same revision with that one value replaced (`case_revision(phi)`, DECISION
W3-WO9-1). The tear `h5` carries the registered hint (W3-cycle-start W4-D1): pure EDC 30 mol/s,
325 K, 486360 Pa, the other amounts omitted. Records and method as W3-WO5
(`tests/w3/test_w3_pr_states.py`): the five W3 records of profile `w3`, `cubic.pr-v1`.

Each state is committed to an empty project and solved under `default` through the CLI's `api`
operations (as W3-WO5); the route's run is spied (returned unchanged) and `_start` is wrapped to
read x0. Reference values: `benchmarks/w3/panel/reference.json` (`hard_recycle`). Run with `-s`
for the measured differences, iterations, attempts, wall and the molar-flow row residuals (Q2).
"""

from __future__ import annotations

import contextlib
import copy
import io
import json
import time
from collections.abc import Mapping
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Final

import numpy as np
import pytest

from openflowsheet.application import v2_compiled_run
from openflowsheet.application.cli import main
from openflowsheet.compile.spec import DomainError
from openflowsheet.numerics import newton

ROOT: Final = Path(__file__).resolve().parents[2]
HR_DIR: Final = ROOT / "benchmarks/w3/panel/hr"
REF: Final[dict[str, Any]] = json.loads(
    (ROOT / "benchmarks/w3/panel/reference.json").read_text(encoding="utf-8")
)
HR: Final = REF["hard_recycle"]
STATES: Final = {s["phi"]: s for s in HR["states"]}
PHIS: Final = ("0.1", "0.01", "0.001")
IDS: Final = ("C2H4", "Cl2", "EDC", "VC", "HCl")
FED: Final = ("EDC", "VC", "HCl")
ZERO: Final = ("C2H4", "Cl2")
#: The five component records of profile `w3` (`records/legacy_index.json`), as W3-WO5.
RECORDS: Final = {
    "C2H4": "e0deaeb69b2227639dd4718aaa46f6cd26246323d6310735680386df4c197353",
    "Cl2": "a1cd2c3ec28e4880e7d056751a99e99f8979fe7bc6cf858b1d785588096e993e",
    "EDC": "55dbd8e0343bbc76c255ec0181d3c59fc53e4790ce9055ae51438a0ce0464acc",
    "VC": "609b5cfe65f773cb429ee6d81f0ac8df028e3127d1d30a6ec70e0f7b398116b0",
    "HCl": "fb2c3a0ef7910631371aa531a1ff864fef100ee1cdcb8a0dc38c68ceac97a12a",
}
DEFINITION: Final = "vcm"
SUBSTREAM: Final = "mixed"
T_F: Final = float(HR["T_F_K"])
T_D: Final = float(HR["T_D_K"])
P: Final = float(HR["P_D_Pa"])
#: §4 "Start": the tear `h5`'s hint, pure EDC 30 mol/s, 325 K, 486360 Pa.
HINT_EDC: Final = 30.0
HINT_T: Final = 325.0
#: §6's tolerances.
FLOW_REL: Final = Decimal("1e-6")
X_ABS: Final = Decimal("1e-8")
BETA_REL: Final = Decimal("1e-6")
DUTY_REL: Final = Decimal("1e-6")
SPEC_REL: Final = Decimal("1e-9")
#: §4 "Budget": 60 s wall per run.
WALL_S: Final = 60.0
#: §4's predictions (reduced Newton from the seed; substitution passes to 1e-10).
PREDICTED: Final = {
    phi: (s["predicted_reduced_newton_iterations"], s["predicted_substitution_passes"])
    for phi, s in STATES.items()
}
#: W3-R1-1 (`docs/derivations/W3-round1-rulings.md` §1, §9; G1): the drum's start duty and the bar
#: on the X-form row at x0. W3-D2-1 (W3-R1-1-F1's predicted move): Q0 is the 50-digit PR's at the
#: two-phase x0 drum (β0 0.351408505705; Ḣ_out −2179512.43625403 W, Ḣ_in = F at 400 K plus the
#: hint at 325 K −361908.561308675 W; `docs/W3_DECISIONS.md` W3-D2-1). It was −2.599196e6 W,
#: the one-phase liquid drum's (50-digit −2599195.740 W), while the flash missed the split.
Q0_W: Final = -1817603.87494535
Q0_ABS_W: Final = 1.0
XFORM_REL: Final = 1e-9


# -- the revision ----------------------------------------------------------------------------


def _quantity(
    kind: str, unit: str, value: float, dimension: list[int], meaning: str, role: str = "fixed"
) -> dict[str, Any]:
    return {
        "kind": kind,
        "unit": unit,
        "value": value,
        "dimension": dimension,
        "meaning": meaning,
        "role": role,
    }


_T_DIM: Final = [0, 0, 0, 1, 0, 0, 0]
_P_DIM: Final = [-1, 1, -2, 0, 0, 0, 0]
_N_DIM: Final = [0, 0, -1, 0, 1, 0, 0]


def _instance(ident: str, model: str, role: str, parameters: Mapping[str, Any]) -> dict:
    return {
        "id": ident,
        "model": {"id": model, "version": "1.0.0", "artifact_ref": None},
        "semantic_role": role,
        "parameters": dict(parameters),
        "policy": {"fidelity": "nominal", "validity": "declared"},
    }


def _connection(ident: str, source: tuple[str, str], target: tuple[str, str]) -> dict:
    return {
        "id": ident,
        "kind": "material",
        "from": {"instance": source[0], "port": source[1]},
        "to": {"instance": target[0], "port": target[1]},
        "definition": DEFINITION,
    }


def _hint() -> dict[str, Any]:
    """§4 "Start": the declared tear `h5`'s hint (W4-D1, W4-D2), C2H4, Cl2, VC, HCl omitted."""
    meaning = "W3.1b panel §4 HR start: the tear h5's hint (pure EDC, liquid)"
    return {
        f"h5@{SUBSTREAM}~n[EDC]": _quantity(
            "molar_flow", "mol/s", HINT_EDC, _N_DIM, meaning, "free"
        ),
        "h5~T": _quantity("temperature", "K", HINT_T, _T_DIM, meaning, "free"),
        "h5~P": _quantity("pressure", "Pa", P, _P_DIM, meaning, "free"),
    }


def case_revision(phi: str = "0.1", outlets: tuple[str, str] = ("h5", "h6")) -> dict[str, Any]:
    """§4's flowsheet at purge fraction `phi`, the splitter's `outlet` connections in the order
    `outlets` (A17's negative control swaps them)."""
    recycle = 1.0 - float(phi)
    feed = _instance(
        "F",
        "std.feed",
        "feed",
        {
            "t_spec": _quantity("temperature", "K", T_F, _T_DIM, "HR feed T (W3.1b panel §4)"),
            "p_spec": _quantity("pressure", "Pa", P, _P_DIM, "HR feed P, 4.8 atm (§4)"),
        },
    )
    drum = _instance(
        "D",
        "std.flash",
        "flash",
        {"pressure_drop": _quantity("pressure", "Pa", 0.0, _P_DIM, "HR drum ΔP 0 (§4)")},
    )
    splitter = _instance(
        "S",
        "std.splitter",
        "splitter",
        {
            "split_fraction": _quantity(
                "dimensionless", "1", recycle, [0] * 7, f"1 - φ to the first outlet, φ = {phi}"
            )
        },
    )
    split = {
        "h5": _connection("h5", ("S", "outlet"), ("M", "inlet")),
        "h6": _connection("h6", ("S", "outlet"), ("purge", "inlet")),
    }
    split["h5"]["initialization_hint"] = _hint()
    connections = [
        _connection("h1", ("F", "outlet"), ("M", "inlet")),
        _connection("h2", ("M", "outlet"), ("D", "inlet")),
        _connection("h3", ("D", "vapor"), ("product", "inlet")),
        _connection("h4", ("D", "liquid"), ("S", "inlet")),
        *(split[c] for c in outlets),
    ]
    amounts = [
        {
            "id": f"n_h1_{c}",
            "target": {"variable": f"h1@{SUBSTREAM}~n[{c}]"},
            "kind": "molar_flow",
            "unit": "mol/s",
            "value": float(HR["F_mol_s"].get(c, "0")),
            "tolerance": {"absolute": 1e-09},
            "role": "fixed",
            "provenance": "W3.1b panel §4, HR feed F (benchmarks/w3/panel/reference.json)",
        }
        for c in IDS
    ]
    t_drum = {
        "id": "t_drum",
        "target": {"derived": "T", "version": "1.0.0", "stream": "h3"},
        "kind": "temperature",
        "unit": "K",
        "value": T_D,
        "tolerance": {"absolute": 1e-09},
        "role": "fixed",
        "provenance": "W3.1b panel §4, T_D = 330 K on the drum (sheet C3)",
    }
    suffix = "" if outlets == ("h5", "h6") else "-" + "-".join(outlets)
    return {
        "schema_version": 2,
        "revision_id": f"w3-panel-hr-phi{phi}{suffix}",
        "parent_revision": None,
        "convention": "ELEMENTAL-ref-v1",
        "component_set": {
            "components": [{"id": c, "record": RECORDS[c]} for c in IDS],
            "parameter_sets": [],
        },
        "materials": {
            "thermal_coordinate": "h_mass",
            "definitions": [
                {
                    "id": DEFINITION,
                    "template": "mat-v1",
                    "thermal_coordinate": "h_mass",
                    "substreams": [
                        {
                            "id": SUBSTREAM,
                            "kind": "mixed",
                            "components": list(IDS),
                            "conserved_basis": {"preset": "true"},
                            "grids": [],
                            "attributes": [],
                        }
                    ],
                }
            ],
        },
        "reaction_sets": [],
        "property_methods": {"default": "cubic.pr-v1", "overrides": []},
        "instances": [
            feed,
            _instance("M", "std.mixer", "mixer", {}),
            drum,
            splitter,
            _instance("product", "std.sink", "product_sink", {}),
            _instance("purge", "std.sink", "product_sink", {}),
        ],
        "connections": connections,
        "specifications": [*amounts, t_drum],
        "sections": {},
        "provenance": {
            "actor": "W3-WO9",
            "operation": "create",
            "timestamp": "2026-12-11T00:00:00Z",
        },
    }


def case_change_set(document: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """One `set` per top-level member of `document` (as X08's `changeset.json`)."""
    document = case_revision() if document is None else document
    return {
        "edits": [
            {"operation": "set", "path": [key], "value": copy.deepcopy(value)}
            for key, value in document.items()
            if key not in ("revision_id", "parent_revision")
        ],
        "expected_revision": None,
        "idempotency_key": f"{document['revision_id']}-changeset-1",
        "new_revision_id": document["revision_id"],
    }


# -- the public route --------------------------------------------------------------------------


def _cli(*argv: str) -> tuple[int, Any]:
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = main(list(argv))
    text = out.getvalue()
    return code, (json.loads(text) if text.strip().startswith("{") else text)


def _api(project: Path, operation: str, request: Mapping[str, Any]) -> dict[str, Any]:
    file = project.parent / f"{operation}.json"
    file.write_text(json.dumps(request), encoding="utf-8")
    code, document = _cli("api", operation, "--project", str(project), "--json-file", str(file))
    assert code == 0, (operation, document)
    assert isinstance(document, dict)
    return document


def solve(root: Path, document: Mapping[str, Any]) -> SimpleNamespace:
    """`document` committed to an empty project and solved under `default`; the route's run,
    x0 (`_start`, wrapped) and the first Newton step's (x, residual, direction, α_max, blockers)
    (`newton._bound_aware_step`, wrapped; W3-R1-1) read on the way, each returned unchanged."""
    project = root / "project"
    code, _ = _cli("project", "init", str(project), "--project-id", str(document["revision_id"]))
    assert code == 0
    committed = _api(project, "commit_change", case_change_set(document))
    runs: list[Any] = []
    starts: list[tuple[Any, np.ndarray]] = []
    steps: list[SimpleNamespace] = []
    original, original_start = v2_compiled_run.run_v2_compiled, v2_compiled_run._start  # noqa: SLF001
    original_step = newton._bound_aware_step  # noqa: SLF001

    def spy(*arguments: Any, **keywords: Any) -> Any:
        run = original(*arguments, **keywords)
        runs.append(run)
        return run

    def start(problem: Any) -> np.ndarray:
        x0 = original_start(problem)
        starts.append((problem, np.array(x0, copy=True)))
        return x0

    def step(x: Any, direction: Any, lower: Any, **keywords: Any) -> Any:
        found = original_step(x, direction, lower, **keywords)
        if not steps:
            steps.append(
                SimpleNamespace(
                    x=np.array(x, copy=True),
                    residual=tuple(keywords["residual"]),
                    direction=np.array(found[0], copy=True),
                    alpha_max=found[1],
                    blockers=found[2],
                )
            )
        return found

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(v2_compiled_run, "run_v2_compiled", spy)
        patch.setattr(v2_compiled_run, "_start", start)
        patch.setattr(newton, "_bound_aware_step", step)
        started = time.perf_counter()
        solved = _api(
            project, "solve", {"revision_id": committed["revision_id"], "policy_id": "default"}
        )
        wall = time.perf_counter() - started
    run = runs[0] if runs else None  # none: the route raised (the job's `error`)
    return SimpleNamespace(
        committed=committed, solved=solved, wall=wall, run=run, starts=starts, steps=steps
    )


#: The Q7 reading after W3-D4 (`docs/derivations/W3-round1-rulings.md` §15.3, §15.5;
#: `docs/W3_DECISIONS.md` W3-D4-1). On the enthalpy-flow trial path (W3-D4-1) HR converges as one
#: EO solve in one attempt at every φ, and φ = 0.1 and 0.01 verify: Q7 is closed for them (D4-1).
#: φ = 0.001 converges but K04's regularity screen reads it ill-conditioned (D4-2): a verifier
#: conditioning result, recorded `failed`; only A16 (`VERIFIED`) is a strict xfail there.
Q7: Final = (
    "W3 rulings §15.5 (D4-2): on the enthalpy-flow trial path HR phi 0.001 ends CONVERGED in one "
    "attempt (8 iterations) but UNVERIFIED: K04's regularity screen reads rcond_1 3.765e-10 < "
    "TAU_ILL 1e-8 at the converged state (rank_limitation ILL_CONDITIONED, kind-nominal scales), "
    "a conditioning result under K04-check-policy-v1, recorded failed; not a solver wall"
)
#: A16 at φ = 0.1 and 0.01 runs; φ = 0.001 is a strict xfail on §15.5's reading.
PHIS_A16: Final = (
    "0.1",
    "0.01",
    pytest.param("0.001", marks=pytest.mark.xfail(strict=True, reason=Q7)),
)
#: §15.7's W3-D4-1 numbers: one attempt and at most 7 iterations where HR verifies; φ = 0.001's
#: rcond_1 (K04) within 1e-2 relative of the falsifier's.
D4_ITERATIONS_MAX: Final = 7
D4_RCOND_0001: Final = 3.765e-10


@pytest.fixture(scope="module")
def hr(tmp_path_factory: pytest.TempPathFactory) -> dict[str, SimpleNamespace]:
    """The three registered states, φ = 0.1 first (§9 order), and A17's negative control."""
    found = {}
    for phi in PHIS:
        found[phi] = solve(tmp_path_factory.mktemp(f"w3-hr-{phi}"), case_revision(phi))
        _trace(phi, found[phi])
    found["nc"] = solve(tmp_path_factory.mktemp("w3-hr-nc"), case_revision("0.01", ("h6", "h5")))
    _trace("NC 0.01 h6,h5", found["nc"])
    return found


def _trace(label: str, case: SimpleNamespace) -> None:
    solved = case.solved
    head = f"\nHR {label}: {solved['job_status']} {solved.get('outcome')} "
    head += f"{solved.get('verification_status')} in {case.wall:.1f} s"
    if case.run is None:
        error = solved.get("error") or {}
        exception = (error.get("detail") or {}).get("exception")
        print(
            f"{head}; commit {case.committed['validation']['status']}; {error.get('code')}",
            exception,
        )
        return
    result = case.run.result
    iterations = sum(a.iterations for a in result.attempts)
    print(f"{head}; {len(result.attempts)} attempts, {iterations} iterations; {_rows(case)}")


def _rows(case: SimpleNamespace) -> str:
    """Q2's fact: the largest |r| of the molar-flow rows at the final x and its tolerance (an
    opened form's label rows are not compiled rows and are skipped; W3-R1-2: a FAILED run's
    final x may hold an open form)."""
    problem = case.run.problem
    try:
        residual = problem.residual(case.run.result.x)
    except DomainError as error:
        return f"molar-flow rows: not evaluated at the final x ({error})"
    compiled = problem.compiled.rows
    worst = max(
        (
            (abs(r) / problem.row_tolerance[row], row, abs(r), problem.row_tolerance[row])
            for row, r in zip(problem.row_ids, residual, strict=True)
            if row in compiled and compiled[row].quantity_kind == "molar_flow"
        ),
        default=(0.0, "-", 0.0, 0.0),
    )
    return f"molar-flow rows: max |r| {worst[2]:.3e} at {worst[1]} (tolerance {worst[3]:.1e})"


def _converged(case: SimpleNamespace) -> Any:
    """The route's run of a solved state; the assertion fails here when the route has none."""
    assert case.run is not None, case.solved.get("error")
    assert case.run.result.converged, case.run.result.message
    return case.run


def _amounts(case: SimpleNamespace, connection: str) -> dict[str, float]:
    run = _converged(case)
    return {c: run.problem.at(f"{connection}@{SUBSTREAM}~n[{c}]", run.result.x) for c in IDS}


def _expected(phi: str) -> dict[str, dict[str, str]]:
    """Each connection's registered amounts at `phi` (`hard_recycle.states`)."""
    state = STATES[phi]
    return {
        "h1": HR["F_mol_s"],
        "h2": state["drum_feed_mol_s"],
        "h3": state["vapor_mol_s"],
        "h4": state["drum_liquid_mol_s"],
        "h5": state["recycle_mol_s"],
        "h6": state["purge_mol_s"],
    }


def _flows_miss(case: SimpleNamespace, phi: str) -> list[str]:
    """A11's grading: every cell within 1e-6 x its stream's registered n_tot; zeros exact."""
    misses = []
    for connection, expected in _expected(phi).items():
        found = _amounts(case, connection)
        total = sum(Decimal(v) for v in expected.values())
        for c in IDS:
            value = found[c]
            if c in ZERO:
                if not (value == 0.0 and np.copysign(1.0, value) == 1.0):
                    misses.append(f"{connection} {c} {value!r} is not +0.0")
                continue
            difference = abs(Decimal(value) - Decimal(expected[c])) / total
            print(f"  A11 φ {phi} {connection} {c}: {value!r} (rel n_tot {difference:.2e})")
            if difference > FLOW_REL:
                misses.append(f"{connection} {c} {value!r} vs {expected[c]} ({difference:.2e})")
    return misses


def _rel(value: float, reference: str) -> Decimal:
    expected = Decimal(reference)
    return abs(Decimal(value) - expected) / abs(expected)


def test_the_committed_files_are_the_case() -> None:
    """`revision.json` is `case_revision()` (φ = 0.1), `changeset.json` is `case_change_set()`,
    and the change set commits READY to an empty project with the revision's content hash."""
    from openflowsheet.application.local import LocalApplication  # noqa: PLC0415
    from openflowsheet.application.transaction_types import Change  # noqa: PLC0415
    from openflowsheet.revision_v2 import content_hash  # noqa: PLC0415

    revision = json.loads((HR_DIR / "revision.json").read_text(encoding="utf-8"))
    change_set = json.loads((HR_DIR / "changeset.json").read_text(encoding="utf-8"))
    assert revision == case_revision()
    assert change_set == case_change_set()
    assert all(1.0 - float(phi) == float(Decimal(1) - Decimal(phi)) for phi in PHIS)
    change, expected, key = Change.from_change_set(change_set)
    with LocalApplication.in_memory() as app:
        committed = app.commit_change(change, expected, key)
        assert committed.status == "committed", committed
        assert committed.validation is not None
        assert committed.validation.status == "READY_FOR_SIMULATION"
        stored = app.get_revision(committed.revision_id).as_document()["value"]
    assert stored["content_hash"] == content_hash(revision)


@pytest.mark.parametrize("phi", PHIS)
def test_r1_1_the_drum_starts_at_its_target(hr: dict[str, SimpleNamespace], phi: str) -> None:
    """W3-R1-1 (G1): x0 opens the drum at its derived T target. Its X-form row `t_drum#xform` at
    the first Newton step is zero to 1e-9·|Ḣ*| (Ḣ* = ṁ_D ĥ_D at x0; the adiabatic start left
    2.599e6 W), its duty Q0 is the 50-digit −1817603.875 W ± 1 W (`Q0_W`), and that step is not
    blocked: α_max > 0 and the direction at `h5`'s VC and HCl (on their bound +0.0) is positive."""
    case = hr[phi]
    assert case.starts, case.solved.get("error")
    assert case.steps, case.solved.get("error")
    problem, x0 = case.starts[0]
    first = case.steps[0]
    ids = problem.variable_ids
    (decl,) = (d for d in problem.compiled.declarations if d.instance == "D")
    h_drum, duty = decl.owned_variables
    layout = problem.topology.layouts["h2"]
    carried = v2_compiled_run._carried(layout)  # noqa: SLF001
    amounts = [float(x0[ids.index(layout.variable_id(layout.slots[i]))]) for i in carried]
    flow = v2_compiled_run._mass(layout, amounts) * problem.at(h_drum, x0)  # noqa: SLF001
    xform = first.residual[problem.row_ids.index("t_drum#xform")]
    q0 = problem.at(duty, x0)
    direction = {c: float(first.direction[ids.index(f"h5@{SUBSTREAM}~n[{c}]")]) for c in IDS}
    print(
        f"\nR1-1 φ {phi}: x0 at the first step {np.array_equal(first.x, x0)}; Ḣ* {flow!r} W; "
        f"r(t_drum#xform) {xform!r} W (rel {abs(xform) / abs(flow):.2e}); Q0 {q0!r} W; "
        f"α_max {first.alpha_max!r}; h5 direction VC {direction['VC']!r} HCl {direction['HCl']!r}"
    )
    assert np.array_equal(first.x, x0)
    assert abs(xform) <= XFORM_REL * abs(flow)
    assert abs(q0 - Q0_W) <= Q0_ABS_W
    assert first.alpha_max > 0.0, [ids[i] for i in first.blockers]
    assert direction["VC"] > 0.0
    assert direction["HCl"] > 0.0


@pytest.mark.parametrize(
    ("derived", "stream", "refusal"),
    [
        ("T", "h3", None),
        ("vapor_fraction", "h3", None),
        ("T", "h9", "specification_target_unknown(t_drum)"),
    ],
)
def test_validation_admits_the_derived_targets_the_route_runs(
    derived: str, stream: str, refusal: str | None
) -> None:
    """W3-WO13 step 3 (DECISION W3-WO13-4): a `{derived}` target the route runs (T on a material
    connection, β at the edge 1.0 since its βP point, W3 rulings §17.4) commits READY; one the
    compile refuses from the revision alone (a stream that is no connection) is refused at
    validation with the compiler's own code (`units_v2.binding.derived_targets`), not at the
    solve."""
    from openflowsheet.application.local import LocalApplication  # noqa: PLC0415
    from openflowsheet.application.transaction_types import Change  # noqa: PLC0415
    from openflowsheet.revision_v2 import parse  # noqa: PLC0415
    from openflowsheet.units_v2.binding import admit  # noqa: PLC0415

    document = case_revision()
    spec = next(s for s in document["specifications"] if s["id"] == "t_drum")
    spec["target"] = {"derived": derived, "version": "1.0.0", "stream": stream}
    if derived == "vapor_fraction":
        spec.update(kind="dimensionless", unit="1", value=1.0)
    found = [f"{c.code}({', '.join(c.params.values())})" for c in admit(parse(document))]
    change, expected, key = Change.from_change_set(case_change_set(document))
    with LocalApplication.in_memory() as app:
        committed = app.commit_change(change, expected, key)
    assert committed.validation is not None
    status = committed.validation.status
    print(f"\n{{derived: {derived}, stream: {stream}}}: {status}; admit {found}")
    assert found == ([] if refusal is None else [refusal])
    assert status == ("READY_FOR_SIMULATION" if refusal is None else "INVALID")


@pytest.mark.parametrize("phi", PHIS)
def test_r1_2_a_typed_contract_outcome(hr: dict[str, SimpleNamespace], phi: str) -> None:
    """W3-R1-2 (rulings §1 (b), (d)): each φ ends in a typed contract outcome after at least one
    iteration, with its attempt records: the job completes, never `unsupported`."""
    case = hr[phi]
    assert case.run is not None, case.solved.get("error")
    result = case.run.result
    iterations = sum(a.iterations for a in result.attempts)
    print(f"\nR1-2 φ {phi}: {result.outcome}, {len(result.attempts)} attempts, {iterations} it.")
    assert case.solved["job_status"] == "completed"
    assert case.solved["outcome"] == result.outcome
    assert result.attempts and iterations >= 1


@pytest.mark.parametrize("phi", PHIS)
def test_r5_a11_every_component_flow(hr: dict[str, SimpleNamespace], phi: str) -> None:
    """R5.A11: the 30 cells of `h1`..`h6` at `phi` (12 exact `+0.0`) within 1e-6 x n_tot."""
    misses = _flows_miss(hr[phi], phi)
    assert not misses, misses


def test_r5_a12_closed_form(hr: dict[str, SimpleNamespace]) -> None:
    """R5.A12: recycle = (1 − φ)/φ·L_F, purge = L_F, product = V_F at the three φ, 1e-6 rel."""
    once = STATES["0.1"]
    worst = Decimal(0)
    for phi in PHIS:
        gain = (1 - Decimal(phi)) / Decimal(phi)
        for connection, expected in (
            ("h5", {c: gain * Decimal(once["purge_mol_s"][c]) for c in FED}),
            ("h6", {c: Decimal(once["purge_mol_s"][c]) for c in FED}),
            ("h3", {c: Decimal(once["vapor_mol_s"][c]) for c in FED}),
        ):
            found = _amounts(hr[phi], connection)
            for c in FED:
                difference = abs(Decimal(found[c]) - expected[c]) / expected[c]
                print(f"  A12 φ {phi} {connection} {c}: rel {difference:.2e}")
                worst = max(worst, difference)
    assert worst <= FLOW_REL, worst


def _drum(case: SimpleNamespace) -> tuple[dict[str, float], dict[str, float], float]:
    """The drum's x (liquid `h4`), y (vapour `h3`) and β = V/(V + L), from the routed outlets."""
    vapour, liquid = _amounts(case, "h3"), _amounts(case, "h4")
    v, lq = sum(vapour.values()), sum(liquid.values())
    return {c: liquid[c] / lq for c in IDS}, {c: vapour[c] / v for c in IDS}, v / (v + lq)


@pytest.mark.parametrize("phi", PHIS)
def test_r5_a13_drum_compositions_and_beta(hr: dict[str, SimpleNamespace], phi: str) -> None:
    """R5.A13: drum x = x_F, y = y_F (1e-8 abs), β the registered `drum_beta` (1e-6 rel)."""
    x, y, beta = _drum(hr[phi])
    once = HR["once_through"]
    dx = max(abs(Decimal(x[c]) - Decimal(once["x"][c])) for c in FED)
    dy = max(abs(Decimal(y[c]) - Decimal(once["y"][c])) for c in FED)
    db = _rel(beta, STATES[phi]["drum_beta"])
    print(f"\nA13 φ {phi}: |Δx| {dx:.2e}, |Δy| {dy:.2e}, β {beta!r} (rel {db:.2e})")
    assert all(x[c] == 0.0 and y[c] == 0.0 for c in ZERO)
    assert dx <= X_ABS
    assert dy <= X_ABS
    assert db <= BETA_REL


@pytest.mark.parametrize("phi", PHIS)
def test_r5_a14_drum_duty_and_specs(hr: dict[str, SimpleNamespace], phi: str) -> None:
    """R5.A14: the drum duty −1577539.472 W (1e-6 rel + τ_E); T_D and P_D the specs (1e-9 rel)."""
    case = hr[phi]
    run = _converged(case)
    duty = run.problem.at("D~Q[duty]", run.result.x)
    (check,) = (c for c in run.certificate.checks if c.id == "energy_balance.D")
    tau = Decimal(float(check.tolerance))
    expected = Decimal(HR["drum_duty_W"])
    difference = abs(Decimal(duty) - expected)
    points = {p.connection: p for p in run.certified.stream_points}
    t_d = points["h3"].temperature
    p_d = run.problem.at("h3~P", run.result.x)
    print(
        f"\nA14 φ {phi}: Q {duty!r} W (|Δ| {difference:.3e}, bar "
        f"{DUTY_REL * abs(expected) + tau:.3e}); T_D {t_d!r}; P_D {p_d!r}"
    )
    assert difference <= DUTY_REL * abs(expected) + tau
    assert _rel(t_d, HR["T_D_K"]) <= SPEC_REL
    assert _rel(p_d, HR["P_D_Pa"]) <= SPEC_REL


@pytest.mark.parametrize("phi", PHIS)
def test_r5_a15_start_is_the_hint(hr: dict[str, SimpleNamespace], phi: str) -> None:
    """R5.A15: x0 at `h5` is the hint bitwise (amounts and P; omitted amounts `+0.0`); the
    drum's first opening has two phases (`cubic.pr-v1` labels both FLUID, W3-WO5-F2)."""
    case = hr[phi]
    assert case.starts, case.solved.get("error")
    problem, x0 = case.starts[0]
    found = {c: problem.at(f"h5@{SUBSTREAM}~n[{c}]", x0) for c in IDS}
    assert found["EDC"] == HINT_EDC
    for c in ("C2H4", "Cl2", "VC", "HCl"):
        assert found[c] == 0.0 and np.copysign(1.0, found[c]) == 1.0, (c, found[c])
    assert problem.at("h5~P", x0) == P
    first = _converged(case).result.attempts[0].signature
    (drum,) = (e for e in first if e[0] == "phase_set" and e[1] == "D#drum")
    assert len(str(drum[2]).split("+")) == 2, drum


@pytest.mark.parametrize("phi", PHIS_A16)
def test_r5_a16_converged_within_the_budget(hr: dict[str, SimpleNamespace], phi: str) -> None:
    """R5.A16: verified within the caps and 60 s; iterations, attempts and wall beside §4's
    predictions (reduced Newton, substitution passes)."""
    case = hr[phi]
    run = _converged(case)
    iterations = sum(a.iterations for a in run.result.attempts)
    print(
        f"\nA16 φ {phi}: {iterations} iterations, {len(run.result.attempts)} attempts, "
        f"{case.wall:.1f} s; predicted {PREDICTED[phi]}"
    )
    assert case.solved["verification_status"] == "VERIFIED"
    assert case.wall <= WALL_S


def test_r5_a17_negative_control_is_graded_failed(hr: dict[str, SimpleNamespace]) -> None:
    """R5.A17: φ = 0.01 with the splitter's outlets `h6`, `h5` (0.99 to the purge) solves to
    another state, and A11's grading against `states[φ = 0.01]` fails it."""
    misses = _flows_miss(hr["nc"], "0.01")
    print(f"\nA17: {len(misses)} A11 cells miss; first {misses[:1]}")
    assert misses


# -- W3-D4-1 (rulings §15.4, §15.7): the enthalpy-flow trial path --


def test_d4_1_hr_takes_the_trial_path(hr: dict[str, SimpleNamespace]) -> None:
    """HR has a cycle (`h5` back into M): its problem carries the map, with a carrier for every
    connection's ĥ and the drum's owned ĥ `D~x[h]` (§15.4's gate and carriers)."""
    problem, _ = hr["0.01"].starts[0]
    assert problem.trial_map is not None
    found = [problem.variable_ids[at] for at, _, _ in problem._carriers]  # noqa: SLF001
    assert found == [*(f"h{k}~h" for k in range(1, 7)), "D~x[h]"]


@pytest.mark.parametrize("phi", ["0.1", "0.01"])
def test_d4_1_verified_in_one_attempt(hr: dict[str, SimpleNamespace], phi: str) -> None:
    """G-D4b: φ = 0.1 and 0.01 `VERIFIED` in one attempt, at most 7 iterations, within 60 s."""
    case = hr[phi]
    run = _converged(case)
    iterations = [a.iterations for a in run.result.attempts]
    print(f"\nD4-1 φ {phi}: iterations {iterations}, {case.wall:.1f} s (falsifier 4 / 5)")
    assert case.solved["verification_status"] == "VERIFIED"
    assert len(iterations) == 1 and iterations[0] <= D4_ITERATIONS_MAX
    assert case.wall <= WALL_S


def test_d4_2_phi_0001_is_unverified_by_conditioning_only(hr: dict[str, SimpleNamespace]) -> None:
    """G-D4b, ruling D4-2: φ = 0.001 `CONVERGED` in one attempt, `UNVERIFIED` with exactly one
    `rank_limitation` (`ILL_CONDITIONED`), rcond_1 within 1e-2 relative of 3.765e-10; every other
    limitation a passing `residual.` near entry, in any number (W3 rulings §24.3, F2-4 and F2-5:
    which rows land within 10x of their threshold is rounding, not a property of the case)."""
    case = hr["0.001"]
    run = _converged(case)
    limitations = [lim.as_document() for lim in run.certificate.limitations]
    rcond = run.certificate.regularity.rcond_1
    print(f"\nD4-2 φ 0.001: {len(run.result.attempts)} attempt(s), rcond_1 {rcond!r}")
    print(f"  limitations {limitations}")
    assert case.solved["outcome"] == "CONVERGED"
    assert len(run.result.attempts) == 1
    assert case.solved["verification_status"] == "UNVERIFIED"
    ranks = [lim for lim in limitations if lim["kind"] == "rank_limitation"]
    assert [lim["status"] for lim in ranks] == ["ILL_CONDITIONED"]
    # "Only": nothing else makes the verdict UNVERIFIED (review S2); which rows are near is
    # rounding (§24.3), so no count: each is a passing residual check's near flag.
    others = [lim for lim in limitations if lim["kind"] != "rank_limitation"]
    assert all(lim["kind"] == "near_threshold" for lim in others), others
    for lim in others:
        assert lim["check"].startswith("residual."), lim
        assert abs(lim["value"]) <= lim["threshold"], lim
    assert abs(rcond - D4_RCOND_0001) <= 1e-2 * D4_RCOND_0001
