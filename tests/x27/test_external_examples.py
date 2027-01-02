"""X27-WO4: the two packages under `examples/external/`, which an author of a model copies: they are
valid, need only the standard library, and compute what they say."""

from __future__ import annotations

import ast
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Final

import numpy as np
import pytest

ROOT: Final = Path(__file__).resolve().parents[2]
for entry in ("tests/x27", "tests"):
    sys.path.insert(0, str(ROOT / entry))

import external_children as kids  # type: ignore[import-not-found]  # noqa: E402

from openflowsheet.units import KIND_SI_UNITS  # noqa: E402
from openflowsheet.units_v2.external_block import ExternalBlock, ExternalCalls  # noqa: E402

PACKAGES: Final = (kids.TEMPLATE, kids.SHIFT)
TEMPLATE_STATE: Final = (1.0, 0.1, 0.2, 450.0, 10e5, 0.5)


def test_the_message_loop_is_one_file() -> None:
    loops = {(place / "ofs_unit.py").read_bytes() for place in PACKAGES}
    assert len(loops) == 1


@pytest.mark.parametrize("place", PACKAGES, ids=lambda place: place.name)
def test_a_package_needs_the_standard_library_only(place: Path) -> None:
    found = kids.program(place)
    assert set(found.description.files) == {path.name for path in place.glob("*.py")}
    for name in found.description.files:
        for node in ast.walk(ast.parse((place / name).read_text("utf-8"))):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else []
            names += [str(node.module)] if isinstance(node, ast.ImportFrom) else []
            assert {n.partition(".")[0] for n in names} <= sys.stdlib_module_names | {"ofs_unit"}


@pytest.mark.parametrize("place", PACKAGES, ids=lambda place: place.name)
def test_the_exchange_in_its_readme(place: Path) -> None:
    """The commands that the page lets a reader type, and the answers that it shows."""
    page = (place / "README.md").read_text("utf-8")
    blocks = [part.split("```")[0] for part in page.split("```json\n")[1:]]
    asked = [json.loads(line) for line in blocks[0].splitlines()]
    shown = [json.loads(line) for line in blocks[1].splitlines()]
    text = "".join(json.dumps(message) + "\n" for message in asked)
    run = subprocess.run(
        [sys.executable, "-B", "model.py"], input=text, capture_output=True, text=True, cwd=place
    )
    assert (run.returncode, run.stderr) == (0, "")
    answers = [json.loads(line) for line in run.stdout.splitlines()]
    assert len(answers) == len(shown) == len(asked) - 1  # `close` has no answer
    answers[0]["fingerprint"] = shown[0]["fingerprint"]
    for answer, expected in zip(answers, shown, strict=True):
        assert answer.keys() == expected.keys()
        for member, value in expected.items():
            if member == "y":
                assert answer["y"] == pytest.approx(value, rel=1e-12)
            elif member == "reports":
                assert answer["reports"] == pytest.approx(value, rel=1e-12)
            else:
                assert answer[member] == value


def test_the_page_of_the_template_says_what_there_is() -> None:
    """Review 2, S6: every member of a description, the kinds with their units, and the names that
    the page imports."""
    page = (kids.TEMPLATE / "README.md").read_text("utf-8")
    schema = json.loads((ROOT / "schemas/external-unit.schema.json").read_text("utf-8"))
    members = schema["properties"].keys() | schema["$defs"]["parameter"]["properties"].keys()
    assert {name for name in members if f"`{name}" not in page} == {"name"}
    (row,) = [line for line in page.splitlines() if line.startswith("| `quantity_kind`")]
    kinds = dict(re.findall(r"`([a-z_]+)` \(([^`]+)\)[,.]", row))
    assert len(kinds) == 16
    assert not {"length", "area", "mass"} & KIND_SI_UNITS.keys()  # else the page is wrong
    assert kinds == {name: KIND_SI_UNITS[name] for name in kinds}
    (line,) = [line for line in page.splitlines() if line.startswith("from ofs_unit import ")]
    source = ast.parse((kids.TEMPLATE / "ofs_unit.py").read_text("utf-8"))
    defined = {n.name for n in source.body if isinstance(n, ast.FunctionDef | ast.ClassDef)}
    assert set(line.removeprefix("from ofs_unit import ").split(", ")) <= defined
    (opened,) = [n for n in source.body if isinstance(n, ast.ClassDef) and n.name == "Opened"]
    given = {n.attr for n in ast.walk(opened) if isinstance(n, ast.Attribute)}
    assert set(re.findall(r"`opened\.([a-z_]+)`", page)) <= given


#: The prototype's own closed form: states in, f and its Jacobian out. It runs in a process of its
#: own, since `recycle.py` changes the package's Newton core where it is imported.
PROTOTYPE: Final = """
import json, sys
import numpy as np
import recycle
states = [np.array(u) for u in json.load(sys.stdin)]
found = [[np.array(recycle._F(u)).tolist(), np.array(recycle._J(u)).tolist()] for u in states]
json.dump(found, sys.stdout)
"""
GASES: Final = ("CO", "H2O", "CO2", "H2", "N2", "H2S")
FEED: Final = np.array(kids.FEED)


def _prototype(states: list[tuple[float, ...]]) -> Any:
    places = [str(ROOT / "src"), str(ROOT / "docs/design/prototypes/x27")]
    run = subprocess.run(
        [sys.executable, "-B", "-c", PROTOTYPE],
        input=json.dumps(states),
        capture_output=True,
        text=True,
        check=True,
        cwd=ROOT,
        env={**os.environ, "PYTHONPATH": os.pathsep.join(places)},
    )
    return json.loads(run.stdout)


def _ordered(answer: Any, outputs: tuple[str, ...]) -> Any:
    """Rows in the prototype's order, put in that of `outputs`."""
    names = [f"{port}.{what}" for port in ("retentate", "permeate") for what in _stream()]
    return np.array(answer)[[names.index(name) for name in outputs]]


def _stream() -> list[str]:
    return [*(f"n.{c}" for c in GASES), "T", "P"]


def _states(count: int) -> Any:
    random = np.random.default_rng(1)
    while count:
        n = FEED * random.uniform(0.5, 2.0, len(GASES))
        t, p = random.uniform(500.0, 1000.0), random.uniform(1e6, 4e6)
        volume = 10.0 ** random.uniform(-3.0, 0.3)
        if n[0] <= 0.97 * n[1] and p > 4000.0 * n.sum() ** 2 * volume:
            count -= 1
            yield (*n.tolist(), t, p, volume)


def test_the_shift_reactor_is_the_prototypes(tmp_path: Path) -> None:
    """Values and derivatives against the CasADi model of the prototype, scaled by the total flow,
    T and P. The prototype divides by s - Da, which costs it some digits of the derivative."""
    with kids.session(kids.package(tmp_path / "p")) as model:
        outputs = model.opening.outputs
        scale = np.array([1.0 if ".n." in o else 650.0 if o[-1] == "T" else 20e5 for o in outputs])
        typical = np.array([1.0] * 6 + [650.0, 20e5, 1.0])
        states = list(_states(100))
        for u, (values, slopes) in zip(states, _prototype(states), strict=True):
            answer = model(u, "jacobian")
            exact = _ordered(values, outputs).ravel()
            assert np.abs((np.array(answer.y) - exact) / scale).max() <= 1e-13
            slope = _ordered(slopes, outputs)
            error = np.abs(np.array(answer.jacobian) - slope) * typical / scale[:, None]
            assert error.max() <= 1e-10


def test_the_shift_reactor_where_both_rates_are_equal(tmp_path: Path) -> None:
    """The removable singularity s = Da, and no CO in the feed."""
    law = kids.law(kids.SHIFT)
    assert law.decayed(0.0) == 1.0
    for x in (0.4999999, 0.5000001, -0.5000001, 1e-9):
        assert complex(law.decayed(x)).real == pytest.approx(-np.expm1(-x) / x, rel=1e-15)
    with kids.session(kids.package(tmp_path / "p")) as model:
        u = (0.0, *kids.STATE[1:])
        answer = dict(zip(model.opening.outputs, model(u, "trial").y or (), strict=True))
        assert answer["retentate.n.CO"] == answer["permeate.n.CO"] == 0.0
        assert answer["retentate.T"] == 620.0


def test_the_template_in_the_block(tmp_path: Path) -> None:
    """The flowsheet takes differences of a model without derivatives; C and H are conserved, and a
    very large reactor reaches the equilibrium of the model."""
    with kids.session(kids.package(tmp_path / "p", kids.TEMPLATE)) as model:
        block = ExternalBlock("R1#ext", kids.interface(model.program), ExternalCalls(model))
        y = block.values(TEMPLATE_STATE)
        assert y[0] + y[1] == pytest.approx(1.1, rel=1e-14) and y[2] == 0.2
        slope = {(i, j): d for i, j, d in block.jacobian(TEMPLATE_STATE)}
        assert slope[0, 5] < 0.0 < slope[1, 5]  # more volume, more isobutane
        assert slope[0, 5] + slope[1, 5] == pytest.approx(0.0, abs=1e-12)
        hot = block.values((*TEMPLATE_STATE[:3], 600.0, 10e5, 10.0))
        assert hot[1] / hot[0] == pytest.approx(np.exp(900.0 / 600.0 - 1.6), rel=1e-9)
