"""X01 selectability: a revision selects the unit model and the property method of an installed
plugin, `examples/plugins/units/`, through `LocalApplication` (validate, solve, reproduce).

The plugin is installed offline as `test_x01_example_plugin` installs one, and the process
registry is replaced, for one test, by one built from the built-in tables and that directory's
entry points. The flowsheet is FB-04 (feed, turbine, sink; `std.*`) with
`demo_units.pressure_drop` after the turbine. Its outlet has a closed form: P_out = P_in - dp,
h and n copied.

- Selected units and methods are `VERIFIED`, replay `MATCH`, and are in `extensions_used`.
- Without the plugin a replay is refused `extension_unavailable`, with edited code
  `extension_changed`; the edit moves the run's `model_version`.
- Trust: no revision causes code to be imported that no installed entry point declares. A package
  on the path without an entry point, and a quarantined one, are refused `model_unsupported`, and
  no implementation module of theirs is imported.
- An extension whose identity does not cover its factory's code is refused
  `factory_unavailable` (DECISION X01-SEL-2).
- An installed plugin a run does not select leaves the run's `model_version` unchanged.
"""

from __future__ import annotations

import copy
import json
import sys
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any, Final

import pytest
from conftest import REPO_ROOT

sys.path.insert(0, str(REPO_ROOT / "tests" / "f6"))

from template_support import fb04  # type: ignore[import-not-found]  # noqa: E402
from test_f8_v2_public import _bundle, _refusal  # noqa: E402
from test_template_run import _commit  # type: ignore[import-not-found]  # noqa: E402
from test_x01_example_plugin import _build, _install  # noqa: E402

import openflowsheet.registry as registry_module  # noqa: E402
from openflowsheet.application.local import LocalApplication  # noqa: E402
from openflowsheet.application.policy_types import ReplayPolicy  # noqa: E402
from openflowsheet.registry import Registry  # noqa: E402
from openflowsheet.run.bundle import MANIFEST_NAME, read_artifact  # noqa: E402

EXAMPLE: Final = REPO_ROOT / "examples" / "plugins" / "units"
MODULE: Final = "openflowsheet_demo_units"
UNIT: Final = "demo_units.pressure_drop"
METHOD: Final = "demo_units.water"
DP: Final = 25000.0


def _forget() -> None:
    for loaded in list(sys.modules):
        if loaded == MODULE or loaded.startswith(MODULE + "."):
            del sys.modules[loaded]


@pytest.fixture
def site(tmp_path: Path) -> Iterator[Path]:
    """A directory on `sys.path` with the example's files and metadata."""
    registry_module.default_registry()  # the real one, built before the example is on the path
    directory = tmp_path / "site"
    directory.mkdir()
    sys.path.insert(0, str(directory))
    try:
        _install(directory, example=EXAMPLE)
        yield directory
    finally:
        sys.path.remove(str(directory))
        _forget()


@pytest.fixture
def use(monkeypatch: pytest.MonkeyPatch) -> Callable[..., Registry]:
    """Makes the registry built from the given directories the process registry, as a new
    process that finds them on its path would."""

    def switch(*sites: Path) -> Registry:
        _forget()
        built = _build(*sites)
        monkeypatch.setattr(registry_module, "_process_registry", built)
        return built

    return switch


def _document(*, unit: bool = True, method: bool = False) -> dict[str, Any]:
    document: dict[str, Any] = copy.deepcopy(fb04())
    if method:
        document["property_methods"]["default"] = METHOD
    if not unit:
        return document
    (turbine,) = (i for i in document["instances"] if i["id"] == "turbine")
    drop = copy.deepcopy(turbine)
    drop |= {
        "id": "drop",
        "semantic_role": "valve",
        "model": {"id": UNIT, "version": "0.1.0", "artifact_ref": None},
        "parameters": {
            "dp": {**turbine["parameters"]["p_spec"], "value": DP, "meaning": "pressure drop"}
        },
    }
    document["instances"].append(drop)
    (last,) = (c for c in document["connections"] if c["id"] == "S2")
    product = {**copy.deepcopy(last), "id": "S3", "from": {"instance": "drop", "port": "outlet"}}
    last["to"] = {"instance": "drop", "port": "inlet"}
    document["connections"].append(product)
    return document


@pytest.fixture
def app(tmp_path: Path) -> Iterator[LocalApplication]:
    with LocalApplication.create(tmp_path / "p", project_id="x01-sel") as application:
        yield application


def _solved(app: LocalApplication, name: str, document: dict[str, Any]) -> tuple[Any, Path]:
    run = app.solve(_commit(app, document, name), "default").as_document()
    assert (run["outcome"], run["verification_status"]) == ("CONVERGED", "VERIFIED"), run
    assert run["solve_path"] == "v2_compiled"
    return run, _bundle(app, run["job_id"])


def _manifest(bundle: Path) -> dict[str, Any]:
    document: dict[str, Any] = json.loads((bundle / MANIFEST_NAME).read_text(encoding="utf-8"))
    return document


def _used(bundle: Path) -> dict[str, list[str]]:
    rows = _manifest(bundle)["extensions_used"]
    return {row[1]: row[2:] for row in rows if row[1].startswith("demo_units.")}


def _reproduced(app: LocalApplication, bundle: Path) -> Any:
    return app.reproduce(bundle, ReplayPolicy(rerun=True))


def _imported() -> set[str]:
    return {name for name in sys.modules if name.startswith(MODULE + ".")}


def _refused(app: LocalApplication, document: dict[str, Any]) -> str:
    """The text of the refusal `validate` and `solve` both give for `document`."""
    revision = _commit(app, document, "refused")
    report = app.validate(revision, "simulation").as_document()
    assert report["status"] == "INVALID", report
    error = _refusal(lambda: app.solve(revision, "default"))
    assert error["code"] == "revision_not_ready", error
    assert not app.list_jobs().items
    message = report["checks"][0]["message"]
    assert message in json.dumps(error)
    return str(message)


# -- selection -----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("unit", "method"), [(True, False), (False, True), (True, True)], ids=["unit", "method", "both"]
)
def test_a_plugin_unit_and_method_are_verified_and_replay(
    site: Path, use: Callable[..., Registry], app: LocalApplication, unit: bool, method: bool
) -> None:
    registry = use(site)
    assert registry.quarantined == ()
    _, bundle = _solved(app, "r", _document(unit=unit, method=method))
    chosen = {
        name: registry.resolve(kind, name)
        for kind, name, on in (("unit_model", UNIT, unit), ("property_method", METHOD, method))
        if on
    }
    assert _used(bundle) == {
        name: [e.version, e.descriptor_sha256, e.self_sha256] for name, e in chosen.items()
    }
    evidence = json.dumps(read_artifact(bundle, "run-evidence.json"))
    assert all(name in evidence for name in chosen) and "extension_unreviewed" in evidence
    report = _reproduced(app, bundle)
    assert (report.mode, report.verdict) == ("exact_replay", "MATCH"), report
    assert report.differences == ()


def test_the_plugin_units_outlet_is_its_closed_form(
    site: Path, use: Callable[..., Registry], app: LocalApplication
) -> None:
    """P_S3 = 75000 - 25000 Pa (FB-04's outlet pressure less dp); n and h are S2's."""
    use(site)
    _, bundle = _solved(app, "r", _document())
    values = read_artifact(bundle, "solution-state.json")["variables"]
    assert values["S3~P"] == pytest.approx(75000.0 - DP, rel=1e-12)
    assert values["S3~h"] == pytest.approx(values["S2~h"], rel=1e-12)
    assert values["S3@mixed~n[H2O]"] == pytest.approx(100.0, rel=1e-12)


def test_an_unselected_plugin_moves_no_model_version(
    site: Path, use: Callable[..., Registry], app: LocalApplication, tmp_path: Path
) -> None:
    versions = []
    for index, sites in enumerate(((), (site,))):
        use(*sites)
        _, bundle = _solved(app, f"r{index}", _document(unit=False))
        assert _used(bundle) == {}
        versions.append(_manifest(bundle)["model_version"])
    assert versions[0] == versions[1]


# -- replay without the plugin, and with a changed one ---------------------------------------------


@pytest.mark.parametrize(("unit", "name"), [(True, UNIT), (False, METHOD)], ids=["unit", "method"])
def test_a_replay_without_the_plugin_or_with_changed_code_is_refused(
    site: Path, use: Callable[..., Registry], app: LocalApplication, unit: bool, name: str
) -> None:
    kind = "unit_model" if unit else "property_method"
    document = _document(unit=unit, method=not unit)
    use(site)
    _, bundle = _solved(app, "r", document)
    use()
    absent = _reproduced(app, bundle)
    assert (absent.mode, absent.verdict) == ("inspected_archived_results", "NOT_RUN")
    assert any(f"extension_unavailable({kind}, {name}, 0.1.0)" in r for r in absent.reasons), absent
    source = site / MODULE / ("pressure_drop.py" if unit else "water.py")
    source.write_text(source.read_text(encoding="utf-8") + "\n# edited\n", encoding="utf-8")
    use(site)
    changed = _reproduced(app, bundle)
    assert (changed.mode, changed.verdict) == ("inspected_archived_results", "NOT_RUN")
    assert any(f"extension_changed({kind}, {name}, 0.1.0)" in r for r in changed.reasons), changed
    _, edited = _solved(app, "edited", document)
    assert _used(edited)[name][2] != _used(bundle)[name][2]
    assert _manifest(edited)["model_version"] != _manifest(bundle)["model_version"]


# -- trust -----------------------------------------------------------------------------------------


@pytest.mark.parametrize("reference", [None, f"{MODULE}.pressure_drop:build"])
def test_a_package_without_an_entry_point_is_never_imported(
    site: Path, use: Callable[..., Registry], app: LocalApplication, reference: str | None
) -> None:
    """On `sys.path`, importable, and named by the revision, but declaring nothing to
    OpenFlowsheet: the revision is refused and the package is not imported."""
    (points,) = site.glob("*.dist-info/entry_points.txt")
    points.unlink()
    registry = use(site)
    assert registry.quarantined == ()
    document = _document(method=True)
    document["instances"][-1]["model"]["artifact_ref"] = reference
    assert f"model_unsupported(drop, {UNIT})" in _refused(app, document)
    assert MODULE not in sys.modules and _imported() == set()


def test_a_parameter_the_plugin_unit_does_not_declare_is_refused(
    site: Path, use: Callable[..., Registry], app: LocalApplication
) -> None:
    """The plugin's manifest decides it (`dp` alone), as a `std.*` unit's does."""
    use(site)
    document = _document()
    parameters = document["instances"][-1]["parameters"]
    parameters["pressure_drop"] = dict(parameters["dp"])
    assert _refused(app, document) == "parameter_unsupported(drop, pressure_drop)"


def test_a_duplicate_id_quarantines_the_package_and_its_unit_is_refused(
    site: Path, use: Callable[..., Registry], app: LocalApplication
) -> None:
    init = site / MODULE / "__init__.py"
    text = init.read_text(encoding="utf-8")
    init.write_text(text.replace("[PRESSURE_DROP, WATER]", "[PRESSURE_DROP] * 2"), encoding="utf-8")
    registry = use(site)
    assert [row.reason.as_document() for row in registry.quarantined] == [
        {
            "code": "extension_invalid",
            "params": {"entry_point": "demo_units", "pointer": "/descriptors/1"},
        }
    ]
    assert f"model_unsupported(drop, {UNIT})" in _refused(app, _document())
    assert _imported() == set()


def test_two_distributions_of_one_namespace_are_both_refused(
    site: Path, use: Callable[..., Registry], app: LocalApplication, tmp_path: Path
) -> None:
    other = tmp_path / "other"
    other.mkdir()
    _install(other, name="other-demo-units", example=EXAMPLE)
    registry = use(site, other)
    assert [row.reason.code for row in registry.quarantined] == ["namespace_conflict"] * 2
    assert f"model_unsupported(drop, {UNIT})" in _refused(app, _document())
    assert _imported() == set() and MODULE not in sys.modules


# -- the identity covers the factory's code --------------------------------------------------------


@pytest.mark.parametrize("unit", [True, False], ids=["unit", "method"])
def test_a_factory_module_the_descriptor_does_not_hash_is_refused(
    site: Path, use: Callable[..., Registry], app: LocalApplication, unit: bool
) -> None:
    init = site / MODULE / "__init__.py"
    listed = '                f"openflowsheet_demo_units/{module}.py",\n'
    text = init.read_text(encoding="utf-8")
    assert listed in text
    init.write_text(text.replace(listed, ""), encoding="utf-8")
    assert use(site).quarantined == ()
    kind, name = ("unit_model", UNIT) if unit else ("property_method", METHOD)
    message = _refused(app, _document(unit=unit, method=not unit))
    assert f"factory_unavailable({kind}, {name})" in message
    assert _imported() == set()


def test_a_unit_that_misstates_its_digest_is_refused(
    site: Path, use: Callable[..., Registry], app: LocalApplication
) -> None:
    source = site / MODULE / "pressure_drop.py"
    text = source.read_text(encoding="utf-8")
    stated = "    self_sha256 = self_sha256(__file__, PRESSURE_DROP)\n"
    assert stated in text
    source.write_text(text.replace(stated, f'    self_sha256 = "{"0" * 64}"\n'), encoding="utf-8")
    use(site)
    run = app.solve(_commit(app, _document(), "r"), "default").as_document()
    assert (run["job_status"], run["outcome"], run["outputs"]) == ("failed", None, [])
    assert run["error"]["code"] == "unsupported"
    assert run["error"]["message"] == f"factory_unavailable(unit_model, {UNIT})"
