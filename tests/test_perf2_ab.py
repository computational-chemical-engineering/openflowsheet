"""PERF-2 (PERF-plan §5 P1-1 (a), (e); P1-2; §8 PERF-2's row): same-process A/B on the public
route, reuse off (`exact_reuse_disabled()`) then on, and F5's exact counts.

Each row's change set is PERF-1's (`benchmarks/perf/fixtures.py`, the P0 fixtures F1, F2, F5)
committed with `api commit_change` and solved with `api solve` (`default`) twice in one project:
the bundle's `solution-state.json` and `solution-certificate.json` bytes and the response's
`structural_sha256` are equal off and on, and the solve is the P0 outcome.

On F5 (X08's decanter, 446 s off) the counts are read by spies outside the code under test: per
material model in creation order (M0 the solver's, M1 `compiled_checks`' fresh model, M2
`point_checks`'), each `_flash` call and each native flash it runs. A `_flash` that runs no
native flash on a native point is a hit. Expected (§5 P1-1 (e), P1-5): drum hits 4 on M0, 1 on
M1, 0 on M2; off, no hit; P1-2: every drum flash makes 5 628 face evaluations on, 14 937 off
(PERF-1 count-run1, `CubicPR.evaluate` calls per PH flash).
"""

from __future__ import annotations

import contextlib
import io
import json
import sys
from collections import Counter
from collections.abc import Iterator, Mapping
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Final

import pytest

ROOT: Final = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from m04_schema_fixtures import machine_class  # noqa: E402

import openflowsheet.application.v2_compiled_run as route  # noqa: E402
from benchmarks.perf.fixtures import BUILDERS  # noqa: E402
from openflowsheet.application.cli import main  # noqa: E402
from openflowsheet.material import model as material  # noqa: E402
from openflowsheet.methods.cubic_pr import CubicPR  # noqa: E402
from openflowsheet.phase.reuse import exact_reuse_disabled  # noqa: E402
from openflowsheet.thermo.iapws95 import Iapws95Provider  # noqa: E402

DRUM: Final = "decanter#drum"
#: `CubicPR.evaluate` calls per drum PH flash, all / distinct. PERF-1 count-run1 (P0 SHA 8e405f27):
#: 14 937 / 5 628. Re-taken on wp/STAB1 (ADR 0080 D4), measured per step: RR's stop rule 8 685 /
#: 4 272 (wp/RR f713c95d, not re-pinned there), STAB1's F5-trials-v2 8 997 / 4 575 (e94c384f),
#: FL1's early union (ADR 0064 Amendment 4; FL1.A13, drum `solve_set` 219 -> 13) 640 / 415
#: (abf7b5d8), unchanged by VS1. W3-D2-1 (83cc2c19, W3 rulings §13.1): `_born` evaluates the
#: face once at W per staged witness, 4 on the drum, all exact-reuse hits: 644 / 415
#: (DECISION W3-CI1-perf2-1). PERF-VCM-a (DECISION PERF-VCM-2): the P1-2 store is the provider's,
#: so the drum flash reads the keys the run's earlier flashes on that provider stored: on 415 -> 333
#: (off unchanged). SCALE-B2 (`docs/PERF_DECISIONS.md` "SCALE-B2-PIN"): on, the trial jobs of a
#: stability test advance together, one call for the points of a round: 333 -> 139 calls (off
#: unchanged: without the store each job runs alone).
PR_CALLS: Final = 644
PR_DISTINCT: Final = 139
#: The machine class (`m04_schema_fixtures.machine_class()`, CPU architecture and OpenBLAS kernel)
#: the counts were measured on: TR09 and CI's Haswell-kernel x86-64 runners. The OpenBLAS kernel
#: is chosen at load time from the CPU; another kernel moves the drum flash's iterates and so its
#: evaluation counts (DECISION PERF-pins-1: 6 691 / 35 889 on SkylakeX, 6 375 / 73 319 on
#: Sandybridge, under unchanged hits, outcome and A/B equality).
PINNED_ON: Final = "x86_64/Haswell"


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


class _Spies:
    """Per material model (creation order) the `_flash` calls, the native flashes they run, and
    the face evaluations inside each native flash (`CubicPR.evaluate`, the class's own)."""

    def __init__(self) -> None:
        self.models: dict[int, str] = {}
        self.flashes: Counter[tuple[str, str]] = Counter()
        self.natives: Counter[tuple[str, str]] = Counter()
        self.pr: list[tuple[str, str, int]] = []
        self.current: list[list[Any]] = []

    @contextlib.contextmanager
    def installed(self) -> Iterator[None]:
        spies = self
        initial = material.MaterialModel.__init__
        flash = material.MaterialModel._flash
        native = material.native_flash
        evaluate = CubicPR.evaluate

        def init(model: Any, *arguments: Any, **keywords: Any) -> None:
            initial(model, *arguments, **keywords)
            spies.models[id(model)] = f"M{len(spies.models)}"

        def flashed(model: Any, point_id: str, inputs: Any) -> Any:
            spies.flashes[spies.models[id(model)], point_id] += 1
            spies.current.append([spies.models[id(model)], point_id, None])
            try:
                return flash(model, point_id, inputs)
            finally:
                spies.current.pop()

        def native_flashed(*arguments: Any, **keywords: Any) -> Any:
            frame = spies.current[-1]
            spies.natives[frame[0], frame[1]] += 1
            frame[2] = 0
            try:
                return native(*arguments, **keywords)
            finally:
                spies.pr.append((frame[0], frame[1], frame[2]))

        def evaluated(face: Any, *arguments: Any) -> Any:
            if spies.current and spies.current[-1][2] is not None:
                spies.current[-1][2] += 1
            return evaluate(face, *arguments)

        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(material.MaterialModel, "__init__", init)
            patch.setattr(material.MaterialModel, "_flash", flashed)
            patch.setattr(material, "native_flash", native_flashed)
            patch.setattr(CubicPR, "evaluate", evaluated)
            yield

    def hits(self, point: str) -> dict[str, int]:
        return {
            model: self.flashes[model, point] - self.natives[model, point]
            for model, p in sorted(self.flashes)
            if p == point
        }


def _solve(project: Path, revision_id: str, spies: _Spies | None = None) -> SimpleNamespace:
    with spies.installed() if spies is not None else contextlib.nullcontext():
        solved = _api(project, "solve", {"revision_id": revision_id, "policy_id": "default"})
    artifacts = project / "jobs" / solved["job_id"] / "bundle" / "artifacts"
    return SimpleNamespace(
        solved=solved,
        state=(artifacts / "solution-state.json").read_bytes(),
        certificate=(artifacts / "solution-certificate.json").read_bytes(),
    )


def _project(tmp_path: Path, row: str) -> tuple[Path, str]:
    project = tmp_path / "project"
    code, _ = _cli("project", "init", str(project), "--project-id", f"perf2-{row.lower()}")
    assert code == 0
    committed = _api(project, "commit_change", BUILDERS[row]())
    return project, committed["revision_id"]


def _equal(off: SimpleNamespace, on: SimpleNamespace) -> None:
    assert on.state == off.state
    assert on.certificate == off.certificate
    assert on.solved["structural_sha256"] == off.solved["structural_sha256"]
    assert (on.solved["outcome"], on.solved["verification_status"]) == (
        off.solved["outcome"],
        off.solved["verification_status"],
    )


@contextlib.contextmanager
def _iapws_calls() -> Iterator[dict[str, int]]:
    """P1-6's counts in this process (PERF-R finding 3): requests the route makes of a wrapped
    composition, and every IAPWS-95 delegate call."""
    counts = {"wrapped": 0, "delegate": 0}
    with pytest.MonkeyPatch.context() as patch:
        for name in ("evaluate_phase", "flash"):
            delegate = getattr(Iapws95Provider, name)
            cached = getattr(route._CachedComposition, name)

            def at_delegate(self: Any, request: Any, context: Any, _f: Any = delegate) -> Any:
                counts["delegate"] += 1
                return _f(self, request, context)

            def at_wrapper(self: Any, request: Any, context: Any, _f: Any = cached) -> Any:
                counts["wrapped"] += 1
                return _f(self, request, context)

            patch.setattr(Iapws95Provider, name, at_delegate)
            patch.setattr(route._CachedComposition, name, at_wrapper)
        yield counts


@pytest.mark.parametrize(("row", "outcome"), [("F1", "CONVERGED"), ("F2", "CONVERGED")])
def test_perf2_a_b_public_route(tmp_path: Path, row: str, outcome: str) -> None:
    """F1 is IAPWS-95, so its A/B also covers P1-6 (PERF-5b): off, no request reaches a wrapper
    and the delegate is called; on, every request goes through one and the delegate is called
    less often. The solve runs in this process (the counts would be zero otherwise)."""
    project, revision_id = _project(tmp_path, row)
    with exact_reuse_disabled(), _iapws_calls() as off_counts:
        off = _solve(project, revision_id)
    with _iapws_calls() as on_counts:
        on = _solve(project, revision_id)
    assert off.solved["outcome"] == outcome and off.solved["verification_status"] == "VERIFIED"
    _equal(off, on)
    if row == "F1":
        print(f"\nPERF-5b F1 IAPWS calls: off {off_counts}, on {on_counts}")
        assert off_counts["wrapped"] == 0 and off_counts["delegate"] > 0
        assert 0 < on_counts["delegate"] < on_counts["wrapped"]
    else:  # F2 is on the legacy route: IAPWS-95 is called, never through a wrapper
        print(f"\nPERF-5b {row} IAPWS calls: off {off_counts}, on {on_counts}")
        assert off_counts["wrapped"] == on_counts["wrapped"] == 0
        assert off_counts["delegate"] == on_counts["delegate"]


def test_perf2_a_b_and_exact_counts_on_f5(tmp_path: Path) -> None:
    project, revision_id = _project(tmp_path, "F5")
    off_spies, on_spies = _Spies(), _Spies()
    with exact_reuse_disabled():
        off = _solve(project, revision_id, off_spies)
    on = _solve(project, revision_id, on_spies)
    assert (off.solved["outcome"], off.solved["verification_status"]) == ("CONVERGED", "VERIFIED")
    _equal(off, on)
    points = sorted({p for _, p in on_spies.flashes})
    drum_on = [n for _, p, n in on_spies.pr if p.endswith(DRUM)]
    drum_off = [n for _, p, n in off_spies.pr if p.endswith(DRUM)]
    print(f"\nPERF-2 F5 hits by point and model: {[(p, on_spies.hits(p)) for p in points]}")
    print(f"PERF-2 F5 drum face evaluations per flash: on {drum_on}, off {drum_off}")
    assert all(n == 0 for p in points for n in off_spies.hits(p).values())
    # VS1 (ADR 0081 D3-D5; re-taken on wp/STAB1): the verifier judges the captured claim and
    # opens no point and re-flashes no F5 stream, so its models (M1 `hits` 1, `verify:` M2) flash
    # nothing; before, M0, M1 and M2 ran one drum flash each, off eight.
    assert points == [DRUM, "feed#feed"]
    assert on_spies.hits(DRUM) == {"M0": 4}
    # M0 runs one drum flash, off five (its four hits flash too); the same count on each.
    assert len(drum_on) == 1
    assert len(drum_off) == 5 and len(set(drum_off)) == 1
    assert drum_on[0] < drum_off[0]
    here = machine_class()
    if here != PINNED_ON:
        pytest.skip(
            f"exact counts judged on {PINNED_ON} only, this is {here}: on {drum_on[0]} "
            f"(pin {PR_DISTINCT}), off {drum_off[0]} (pin {PR_CALLS}) (DECISION PERF-pins-1)"
        )
    assert drum_on == [PR_DISTINCT]
    assert drum_off == [PR_CALLS] * 5


def test_perf2_the_session_switch_reaches_the_tests(request: pytest.FixtureRequest) -> None:
    """`--exact-reuse-off` (tests/conftest.py) is the A/B's off run over the native test sets."""
    from openflowsheet.phase.reuse import EXACT_REUSE

    assert EXACT_REUSE.get() is not request.config.getoption("--exact-reuse-off")
