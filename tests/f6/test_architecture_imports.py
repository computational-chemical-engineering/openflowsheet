"""E-F6-1 (ADR 0065 D16): an AST scan of `openflowsheet.std` and `openflowsheet.units_v2`.

No module there imports a property provider (`openflowsheet.thermo.<module>`; the package's own
protocol names are allowed), `openflowsheet.models` or `openflowsheet.application.revision_binding`;
the one exception is the v1 adapter, `units_v2/adapter_v1.py`. Every import statement counts,
inside a function or under `TYPE_CHECKING` too, and every `import_module`/`__import__` call; a call
whose module is not a literal is a finding, since the scan cannot read it.
"""

from __future__ import annotations

import ast
from collections.abc import Iterator
from importlib.util import resolve_name
from pathlib import Path
from typing import Final

import pytest

SRC: Final = Path(__file__).resolve().parents[2] / "src"
SCANNED: Final = ("std", "units_v2")
EXEMPT: Final = frozenset({"openflowsheet.units_v2.adapter_v1"})
THERMO: Final = SRC / "openflowsheet" / "thermo"
BANNED: Final = (
    "openflowsheet.models",
    "openflowsheet.application.revision_binding",
    *(
        f"openflowsheet.thermo.{p.stem}"
        for p in sorted(THERMO.glob("*.py"))
        if p.stem != "__init__"
    ),
)
DYNAMIC: Final = "<not a literal>"


def _called(node: ast.Call, package: str) -> Iterator[str]:
    """The module of an `import_module` or `__import__` call, by either spelling of the name."""
    name = node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, "id", "")
    if name not in ("import_module", "__import__"):
        return
    given = node.args[0] if node.args else None
    if isinstance(given, ast.Constant) and isinstance(given.value, str):
        yield resolve_name(given.value, package)
    else:
        yield DYNAMIC


def _imported(source: str, package: str) -> Iterator[str]:
    """Every dotted name the source of a module of `package` imports; `from m import n` gives
    `m` and `m.n` (`n` may be a submodule)."""
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            module = resolve_name("." * node.level + (node.module or ""), package)
            yield module
            yield from (f"{module}.{alias.name}" for alias in node.names)
        elif isinstance(node, ast.Call):
            yield from _called(node, package)


def _findings(source: str, package: str) -> list[str]:
    return sorted(
        {
            name
            for name in _imported(source, package)
            if name == DYNAMIC or any(name == b or name.startswith(f"{b}.") for b in BANNED)
        }
    )


def _modules() -> dict[str, Path]:
    paths = [p for part in SCANNED for p in sorted((SRC / "openflowsheet" / part).rglob("*.py"))]
    return {".".join(p.relative_to(SRC).with_suffix("").parts): p for p in paths}


def _package(name: str) -> str:
    return name.removesuffix(".__init__") if name.endswith("__init__") else name.rpartition(".")[0]


def test_e_f6_1_std_and_units_v2_import_no_provider_and_no_legacy_model() -> None:
    modules = _modules()
    assert {"openflowsheet.std.flash", "openflowsheet.units_v2.compile"} <= set(modules)
    assert "openflowsheet.thermo.iapws95" in BANNED
    found = {n: _findings(p.read_text(encoding="utf-8"), _package(n)) for n, p in modules.items()}
    assert {n: f for n, f in found.items() if f and n not in EXEMPT} == {}
    # the exemption is in use: the scan sees the adapter's import
    assert {n for n in EXEMPT if found[n]} == EXEMPT


@pytest.mark.parametrize(
    "planted",
    [
        "from openflowsheet.thermo.iapws95 import Iapws95Provider",
        "from openflowsheet.thermo import syn001",
        "import openflowsheet.models as m",
        "from ..models import UnitModel",
        "from openflowsheet.application import revision_binding",
        "def f():\n    from openflowsheet.application.revision_binding import provider_for",
        "import importlib\ndef f():\n    importlib.import_module('openflowsheet.models.base')",
        "from importlib import import_module\nimport_module('..models', __package__)",
        "__import__('openflowsheet.thermo.pr_c1')",
        "import importlib\ndef f(name):\n    return importlib.import_module(name)",
    ],
)
def test_e_f6_1_control_a_planted_import_is_found(planted: str) -> None:
    source = (SRC / "openflowsheet" / "std" / "flash.py").read_text(encoding="utf-8")
    assert _findings(source, "openflowsheet.std") == []
    assert _findings(f"{source}\n{planted}\n", "openflowsheet.std") != []
