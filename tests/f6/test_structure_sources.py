"""Gate G2 (ruling F6-S1 R2, `docs/derivations/F6-S1-rulings.md` §3 R2, §8): a v2-compiled spec
carries its structure sources, and the backend and the parametric twin compute the v2
`model_version` from the spec through one helper (`compile/structure_v2.spec_model_version`).

FB-04 (`benchmarks/f5/fb04/revision.json`, compiled as `test_std_turbine.compiled_fb04`): the
backend's version equals the compiler's, the twin's equals the base's, swapping two variable ids
moves it, and a spec with sources but label `"x"` is refused by `validate`. Every v1 spec has
`structure_sources is None`: the only `src` module that sets the field is the v2 compiler.
"""

from __future__ import annotations

import ast
from dataclasses import replace
from pathlib import Path
from typing import Final

import pytest
from test_std_turbine import compiled_fb04

from openflowsheet.compile.casadi_backend import compile_parametric_twin, compile_problem

SRC: Final = Path(__file__).resolve().parents[2] / "src" / "openflowsheet"


def test_g2_backend_and_twin_carry_the_compiler_version() -> None:
    compiled, _ = compiled_fb04()
    spec = compiled.spec
    assert spec.structure_sources is not None
    backend = compile_problem(spec).metadata.model_version
    twin = compile_parametric_twin(spec, spec.parameter_ids).model_version
    print(f"\nFB-04 compiler {compiled.model_version}\n backend {backend}\n twin {twin}")
    assert backend == compiled.model_version
    assert twin == backend
    assert compiled.model_version.startswith(spec.label + "@")


def test_g2_swapped_variable_ids_give_another_version() -> None:
    compiled, _ = compiled_fb04()
    spec = compiled.spec
    ids = list(spec.variable_ids)
    ids[0], ids[1] = ids[1], ids[0]
    swapped = compile_problem(replace(spec, variable_ids=tuple(ids))).metadata.model_version
    print(f"\nswapped {swapped}")
    assert swapped != compiled.model_version


def test_g2_validate_refuses_a_wrong_label_or_role_count() -> None:
    compiled, _ = compiled_fb04()
    spec = compiled.spec
    with pytest.raises(ValueError, match="labelled"):
        replace(spec, label="x").validate()
    sources = spec.structure_sources or ()
    without_lock = tuple(s for s in sources if s[0] != "data_lock")
    with pytest.raises(ValueError, match="'data_lock'"):
        replace(spec, structure_sources=without_lock).validate()
    twice = (*sources, ("compiler", "other", "0" * 64))
    with pytest.raises(ValueError, match="'compiler'"):
        replace(spec, structure_sources=twice).validate()


def test_g2_only_the_v2_compiler_sets_structure_sources() -> None:
    setters: list[str] = []
    for path in sorted(SRC.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and any(
                keyword.arg == "structure_sources" for keyword in node.keywords
            ):
                setters.append(path.relative_to(SRC).as_posix())
    assert setters == ["units_v2/compile.py"]
