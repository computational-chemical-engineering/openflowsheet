"""F1-WO2, F1-WO3 (ADR 0060 D6, D7): the built-in tables, generated from the code they describe.

    python scripts/registry_builtin.py --write   # writes the tables and the two digests
    python scripts/registry_builtin.py --check   # regenerates them in memory and compares

The tables are package data under `src/openflowsheet/registry/builtin/`: `legacy.json` (D6),
`core.json` (D7: the E01 contributors), `records.json` (ADR 0061, F3-WO1), `material.json`
(ADR 0062, F2-WO2), `phase.json` (ADR 0064, F5-S2a), `units.json` (ADR 0065, F6-WO2) and
`std.json` (ADR 0065 D16, SL-18a). `--check` fails with the JSON pointers at which a committed
table differs from the regenerated one.

Two digests are written beside them and held by `--check`:

- `registry/builtin/tables.sha256`, each table's `discovery.table_sha256` (its name, its bytes and
  the descriptor schema's bytes; F1 review SF-8): the process registry skips the schema
  validation of a table that still has its recorded digest;
- `tests/fixtures/registry/builtin-sha256.txt`, E-F1-5's constant: `registry_sha256` of
  `Registry.build(builtin_tables=discovery.builtin_tables())` (review N-6; no extension enters),
  built with full validation. A changed table or implementation module moves it.

Each prints one summary line and exits 0 only on success. `--check` also builds a registry from
the committed tables, so a table the registry would refuse fails it. `--write` never builds the
process registry, so it runs with a stale or missing table (signatures come from the binder's
tables through `inspection_service._model_view`, the function `list_models` maps them with).

The table holds D6's 39 legacy descriptors: the connection definition `nTP-v1`, the 7 legacy
property methods and the 31 legacy units. What the generator reads:

- **methods**: a constructed provider's `describe()` (through the binder's `basis_provider` for
  each selectable basis, CoolProp once per fluid; `pr-lib-v1` and `wilson-ig-v1`, which no basis
  selects, by their own constructors), the provider module's `PROVIDER_ID`, `selectable_bases()`,
  the verifier's `FRESH_PROVIDERS`, and the extra in `pyproject.toml` that installs CoolProp;
- **units**: `list_models` (30 entries) plus `syn001.cascade`, which has no signature, and the
  legacy clause of `FAMILY_TABLE` below, a transcription of the design notes D6 cites;
- **implementation sets**: the files F0's M9 scan (`scripts/corpus_identity.py`) attributes to a
  provider module (its `implementation_sha256` hash set) or to a model id (the legacy unit modules
  declaring it as `MODEL_ID` or in `MODEL_IDS`, F0's own cross-check rule).

It never reads `MODEL_BASES`, so E-F1-1's comparison of the admitted set with it is independent.

`core.json` holds D1's three built-in `functional_contributor` descriptors, E01's `cost`, `lca` and
`derived` (ADR 0052): read from `CONTRIBUTOR_ORDER`, `CONTRIBUTOR_MODULES` and each module's
`register_contributor(<name>, <factory>)` call (by AST, so nothing is registered or constructed);
the implementation set is every `*.py` under the directory of the module defining the factory
(D6). They are listed only: the registry never calls `register_contributor` (D1, risk 4).

`records.json` holds ADR 0061's built-in `record_type` (D1: `component`, `parameter_set`, `assay`),
`correlation_form` (D4: the two forms) and `data_source` (D12: `legacy-yaml`, `user-file`)
descriptors, read from `openflowsheet.records.model`'s tables. A record type's and a form's modules
are empty (the descriptor is its whole content, ADR 0060 D9); a data source's are its importer
module (`DATA_SOURCE_MODULES`, F3 decision WO3-6, filled at F3-WO5b). Every one's status is
`implemented` until F3's close-out. A record type's `payload_schema` carries the SHA-256 of the
schema file's LF-normalised bytes (ADR 0061 review ruling WO1-11), so an edit of the record schema
moves the descriptor and fails `--check`.

`material.json` holds ADR 0062's built-in connection-definition templates (D3: `mat-v1`,
`heat-v1`, `work-v1`, `signal-v1`; `nTP-v1` stays in the legacy table) and phase families (D6:
`VAPOR`, `LIQUID`, `FLUID`, `SOLID`), read from `openflowsheet.material.definitions.TEMPLATES` and
`openflowsheet.material.phase_id.FAMILIES`. A template's payload names its instance grammar in
`connection-definition.schema.json` with that file's SHA-256 (as a record type's does), so an edit
of the grammar moves the template's descriptor and fails `--check`; a family's payload is empty.
Every one's modules are empty (the descriptor is its whole content) and its status `implemented`
until F2's close-out.

`phase.json` holds ADR 0064's built-in discrete coordinates (D3: `phase_set`), read from
`openflowsheet.orchestrator.contract_dispatch.DISCRETE_COORDINATES` (F5-S2a). The kind has no
payload schema yet ("per ADR-F5", ADR 0060 D1), so the payload is empty and the descriptor
`preview`; its modules are empty and its status `implemented` since F5-S2b built the controller
that reads it (`phase/contract.py`). Beside it, D2's trial sets (kind `stability_trial_set`):
`F5-trials-v1` (F5-W1) and the built-in `F5-trials-v2` (ADR 0064 Amendment 5, 64-l), their titles
and payloads `openflowsheet.phase.trials.TRIAL_SETS` (no payload schema yet, so `preview`), their
modules empty as `phase_set`'s (DECISION F5-W1-6), status `implemented`.

`units.json` holds ADR 0065 D15's 18 built-in `semantic_role` descriptors (ADR 0054's fourteen
values, then `utility`, `controller`, `shaft`, `relief_device`), read from
`openflowsheet.units_v2.manifest`'s `SEMANTIC_ROLES` and `SEMANTIC_ROLE_DESCRIPTIONS`; payload
`{description}`, no modules, no tokens, status `implemented` until F6's close-out. It also holds
ADR 0066 D3's five `holdup_kind` descriptors (F7-WO1), from `HOLDUP_KINDS` below.

`std.json` holds the `std.*` seed's `unit_model` descriptors (ADR 0065 D16; LINE07 slice SL-18a, F6
decisions S2-1, S18a-1 to S18a-3): `std.feed`, `std.sink`, `std.turbine`, `std.valve` (F6-W5b1),
`std.splitter` (F6-W5b1b), `std.mixer`, `std.heater` (F6-W5b2), `std.pump`, `std.compressor`
(F6-W5b3), `std.flash` (F6-W5b4a), `std.decanter` (X08-WO2), `std.conversion_reactor` (W3-WO2b),
`std.component_separator` (W3-WO3b), the dynamic `std.flash.dynamic` and `std.pid.dynamic`
(TX-WO4),
each read from its module's own descriptor constant (`STD_UNITS`), which the unit's declaration
hashes, so the registered entry and the declaration's `model` cannot differ. Status `implemented`
until F6's close-out; stability `preview` (the kind's v2 form while ADR 0065 is Proposed, ADR 0060
D1).

`methods.json` holds ADR 0063 D2's four delegating v2 property methods (F4-WO2), read from
`COMPOSED` below and each delegate's legacy descriptor. A method's factory is its legacy adapter
module's `DELEGATE`; its implementation set is ADR 0060 D3's: the intra-package import closure of
the factory module by F0's AST import scan (`corpus_identity._imported_modules`), which holds the
adapter, the composition modules (`methods/compose.py` and what it imports) and the delegated
legacy provider module, joined with the delegate's own legacy implementation set (ADR 0060 D6).
An edit of any module in it moves the method's `self_sha256`, and an import added to the closure
fails `--check`. Payload values D2 does not fix are DECISION F4-WO2-6 (`docs/F4_DECISIONS.md`);
each provides `conn:mat-v1` besides its `vocab` tokens (F4-WO2-6a); every one's status is
`implemented` until F4's close-out. Beside them, ADR 0063 Amendment X17-A2's `property_source`
descriptors (`SOURCES`, X17-WO2 on): payload `{phases, requires, options}`, read from the source
module, status `implemented` until X17's close-out.
"""

from __future__ import annotations

import argparse
import ast
import importlib
import importlib.util
import json
import re
import sys
import tomllib
from collections.abc import Callable, Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any, Final

ROOT: Final = Path(__file__).resolve().parent.parent
SOURCE: Final = ROOT / "src"
TABLE: Final = SOURCE / "openflowsheet" / "registry" / "builtin" / "legacy.json"
CORE_TABLE: Final = SOURCE / "openflowsheet" / "registry" / "builtin" / "core.json"
RECORDS_TABLE: Final = SOURCE / "openflowsheet" / "registry" / "builtin" / "records.json"
MATERIAL_TABLE: Final = SOURCE / "openflowsheet" / "registry" / "builtin" / "material.json"
PHASE_TABLE: Final = SOURCE / "openflowsheet" / "registry" / "builtin" / "phase.json"
METHODS_TABLE: Final = SOURCE / "openflowsheet" / "registry" / "builtin" / "methods.json"
UNITS_TABLE: Final = SOURCE / "openflowsheet" / "registry" / "builtin" / "units.json"
STD_TABLE: Final = SOURCE / "openflowsheet" / "registry" / "builtin" / "std.json"
RUNS_TABLE: Final = SOURCE / "openflowsheet" / "registry" / "builtin" / "runs.json"
#: SF-8: each table's `discovery.table_sha256`, package data beside the tables.
DIGEST_RECORD: Final = SOURCE / "openflowsheet" / "registry" / "builtin" / "tables.sha256"
#: E-F1-5: the built-in registry's `registry_sha256`.
CONSTANT: Final = ROOT / "tests" / "fixtures" / "registry" / "builtin-sha256.txt"

#: D6's connection definition, which every legacy method provides and every legacy unit requires.
CONNECTION: Final = "nTP-v1"
#: D6: every legacy descriptor's version and status.
VERSION: Final = "1.0.0"
STATUS: Final = "released"
#: D6's family table: (rule and source, units, legacy clause). A transcription of the design
#: notes D6 cites, never of `MODEL_BASES`.
FAMILY_TABLE: Final[tuple[tuple[str, tuple[str, ...], tuple[str, ...]], ...]] = (
    (
        "SYN-001 basis only (R-288, design note §14.4 D3)",
        (
            "syn001.liquid_pump",
            "syn001.conversion_reactor",
            "syn001.component_separator",
            "syn001.heat_exchanger",
            "syn001.kinetic_cstr",
        ),
        ("legacy:syn001",),
    ),
    (
        "C1 basis only (R-288)",
        (
            "c1.feed_source",
            "c1.adiabatic_mixer",
            "c1.tp_heater",
            "c1.tp_flash",
            "c1.stream_splitter",
            "c1.product_sink",
            "c1.reactor",
            "c1.reactor_standin",
            "c1.reactor_surrogate",
        ),
        ("legacy:pr-c1-v1",),
    ),
    (
        "routing on every basis but C1's (S11 §4.4, ADR 0050 D3)",
        ("syn001.feed_source", "syn001.product_sink", "syn001.stream_splitter"),
        ("legacy:syn001", "legacy:iapws95-v1", "legacy:coolprop-heos-v1", "legacy:wilson-ig-v2"),
    ),
    (
        "γ–φ faces (units design §4.5, §4.7)",
        (
            "syn001.tp_heater",
            "syn001.tp_flash",
            "syn001.ph_flash",
            "syn001.valve",
            "syn001.adiabatic_mixer",
        ),
        ("legacy:syn001", "legacy:wilson-ig-v2"),
    ),
    (
        "column (S11 §4.7, §9 I1)",
        ("syn001.column",),
        ("legacy:syn001", "legacy:wilson-ig-v2"),
    ),
    (
        "pure-fluid thermal (units design §4.7 I1b)",
        ("thermal.heater", "thermal.valve", "thermal.mixer", "thermal.flash", "thermal.pump"),
        ("legacy:iapws95-v1", "legacy:coolprop-heos-v1"),
    ),
    (
        "vapour machines (L-GP-2)",
        ("thermal.compressor", "thermal.turbine"),
        ("legacy:iapws95-v1", "legacy:coolprop-heos-v1", "legacy:wilson-ig-v2"),
    ),
    ("not bindable (revision_binding._LIBRARY_ONLY_HINTS)", ("syn001.cascade",), ()),
)
#: D6: the unit with no signature, which `list_models` does not list; it is not bindable.
NOT_BINDABLE: Final = "syn001.cascade"
#: D6 (R-301): the id F0 attributes no file to takes the files of the model it is the surrogate of.
SURROGATE_OF: Final[Mapping[str, str]] = {"c1.reactor_surrogate": "c1.reactor"}
#: D6: the optional dependency whose `pyproject.toml` extra is a method's `pip_extra`.
OPTIONAL_DEPENDENCY: Final[Mapping[str, str]] = {
    "coolprop-heos-v1": "CoolProp",
    "transport.coolprop-v1": "CoolProp",
}
#: D6's factories (`implementation.factory`): the units' builders (ADR 0076 I-19) and the
#: methods' binder.
UNIT_BUILDERS: Final = "openflowsheet.application.model_builders"
BINDER: Final = "openflowsheet.application.revision_binding"
METHOD_FACTORY: Final = {"module": BINDER, "attribute": "basis_provider", "key": None}
#: The `reference_convention` of a provider constructed once per component (D6).
PER_COMPONENT: Final = "per_component"
#: E01's contributors run without any extra; Brightway serves only the offline adapter, which
#: refuses `UNSUPPORTED(LCA_ENGINE_UNAVAILABLE)` by itself (ADR 0060 D2, erratum F-4).
CONTRIBUTOR_EXTRA: Final[Mapping[str, str]] = {}


def _modules() -> None:
    for entry in (str(SOURCE), str(ROOT / "scripts")):
        if entry not in sys.path:
            sys.path.insert(0, entry)


def _import_path(module: str) -> str:
    """The import-root-relative POSIX path of `module`'s file (`openflowsheet/thermo/x.py`)."""
    spec = importlib.util.find_spec(module)
    if spec is None or spec.origin is None:
        raise ValueError(f"{module}: no file")
    return Path(spec.origin).resolve().relative_to(SOURCE).as_posix()


def _descriptor(
    kind: str,
    identifier: str,
    title: str,
    *,
    requires: Sequence[Sequence[str]],
    provides: Sequence[str],
    modules: Iterable[str],
    factory: Mapping[str, Any] | None,
    payload: Mapping[str, Any],
    pip_extra: str | None = None,
    version: str = VERSION,
    status: str = STATUS,
) -> dict[str, Any]:
    return {
        "descriptor_format": "openflowsheet-extension-v1",
        "kind": kind,
        "id": identifier,
        "version": version,
        "title": title,
        "status": status,
        "requires": [list(clause) for clause in requires],
        "provides": list(provides),
        "limitations": [],
        "platforms": ["any"],
        "pip_extra": pip_extra,
        "data_rights": None,
        "implementation": {
            "modules": sorted(modules, key=lambda path: path.encode("utf-8")),
            "factory": None if factory is None else dict(factory),
        },
        "payload": dict(payload),
    }


# -- methods ---------------------------------------------------------------------------------


def _providers() -> dict[str, list[Any]]:
    """Provider id -> its constructed providers: one per selectable basis (CoolProp: one per
    fluid) through the binder's factory, and the two providers no basis selects."""
    from openflowsheet import resources
    from openflowsheet.application.revision_binding import basis_provider
    from openflowsheet.models.revision_flowsheet import selectable_bases
    from openflowsheet.thermo import wilson_ig
    from openflowsheet.thermo.pr_lib import PrLibProvider

    unselectable: dict[str, Callable[[], Any]] = {
        "pr-lib-v1": PrLibProvider,
        "wilson-ig-v1": lambda: wilson_ig.WilsonIdealGasProvider(
            resources.packaged_path(wilson_ig.RECORDS_PATH)
        ),
    }
    found: dict[str, list[Any]] = {}
    for basis in selectable_bases():
        found.setdefault(basis.provider_id, []).append(basis_provider(basis))
    for provider_id, construct in unselectable.items():
        if provider_id in found:
            raise ValueError(f"{provider_id} is selectable now: D6's table needs a re-read")
        found[provider_id] = [construct()]
    return found


def _provider_modules(module: str) -> list[str]:
    """F0's M9 attribution: the files of `module`'s `implementation_sha256` hash set."""
    import corpus_identity

    path = SOURCE / _import_path(module)
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    hashed = corpus_identity._hashed_files(path, tree)
    return sorted(file.resolve().relative_to(SOURCE).as_posix() for file in hashed)


def _pip_extra(provider_id: str) -> str | None:
    dependency = OPTIONAL_DEPENDENCY.get(provider_id)
    if dependency is None:
        return None
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    extras = [
        extra
        for extra, requirements in project.get("optional-dependencies", {}).items()
        if any(
            re.split(r"[\s\[<>=!~;]", requirement, maxsplit=1)[0].lower() == dependency.lower()
            for requirement in requirements
        )
    ]
    if len(extras) != 1:
        raise ValueError(f"{dependency}: expected one extra in pyproject.toml, found {extras}")
    return str(extras[0])


def _described(providers: Sequence[Any]) -> dict[str, Any]:
    """D6's `describe()` members of one provider id: one describe, or one per component."""
    described = [provider.describe() for provider in providers]
    for member in ("phases", "flashes", "state_definition", "provider_id"):
        if len({getattr(d, member) for d in described}) != 1:
            raise ValueError(f"{described[0].provider_id}: {member} varies by component")
    if described[0].state_definition != CONNECTION:
        raise ValueError(f"{described[0].provider_id}: state definition is not {CONNECTION}")
    members: dict[str, Any] = {
        "phases": list(described[0].phases),
        "flashes": list(described[0].flashes),
    }
    if len(described) == 1:
        (only,) = described
        members["properties"] = list(only.properties)
        members["reference_convention"] = only.reference_convention
        members["per_component"] = None
        members["derivative_inputs"] = list(only.derivative_order)
        return members
    per_component: dict[str, Any] = {}
    for d in described:
        (component,) = d.components
        per_component[component] = {
            "reference_convention": d.reference_convention,
            "properties": list(d.properties),
            "derivative_inputs": list(d.derivative_order),
        }
    rows = list(per_component.values())
    members["properties"] = [
        name for name in rows[0]["properties"] if all(name in row["properties"] for row in rows)
    ]
    members["reference_convention"] = PER_COMPONENT
    members["per_component"] = per_component
    members["derivative_inputs"] = [
        name
        for name in rows[0]["derivative_inputs"]
        if all(name in row["derivative_inputs"] for row in rows)
    ]
    return members


def methods() -> list[dict[str, Any]]:
    """D6's 7 legacy property methods."""
    from openflowsheet.models.revision_flowsheet import selectable_bases
    from openflowsheet.registry.tokens import LEGACY_PROVIDERS
    from openflowsheet.verify.certificate import FRESH_PROVIDERS

    providers = _providers()
    if set(providers) != LEGACY_PROVIDERS:
        raise ValueError(f"providers {sorted(providers)} are not D6's seven")
    bases = selectable_bases()
    found = []
    for provider_id in sorted(providers):
        module = type(providers[provider_id][0]).__module__
        declared = importlib.import_module(module).PROVIDER_ID
        if declared != provider_id:
            raise ValueError(f"{module}.PROVIDER_ID is {declared!r}, not {provider_id!r}")
        own = [
            {"record_source": basis.record_source, "components": list(basis.components)}
            for basis in bases
            if basis.provider_id == provider_id
        ]
        payload = {
            "legacy_provider_id": declared,
            **_described(providers[provider_id]),
            "bases": own,
            "selectable": bool(own),
            "verifier_fresh": provider_id in FRESH_PROVIDERS,
        }
        found.append(
            _descriptor(
                "property_method",
                provider_id,
                f"Legacy property method {provider_id}",
                requires=[],
                provides=[f"conn:{CONNECTION}", f"legacy:{provider_id}"],
                modules=_provider_modules(module),
                factory=METHOD_FACTORY,
                payload=payload,
                pip_extra=_pip_extra(provider_id),
            )
        )
    return found


# -- units -----------------------------------------------------------------------------------


def _signatures() -> list[dict[str, Any]]:
    """`list_models`' entries: the operation's own mapping
    (`inspection_service._model_view`) of each `MODEL_SIGNATURES` entry, sorted by model id,
    into its own result type. Not through an application, whose construction builds the process
    registry from the tables written here (W2-7); `tests/test_f1_legacy_builtins.py` holds this
    equal to `list_models()`."""
    from openflowsheet.application import inspection_service
    from openflowsheet.application.inspection_types import ModelRegistryView
    from openflowsheet.application.model_signatures import MODEL_SIGNATURES

    view = ModelRegistryView(
        models=tuple(
            inspection_service._model_view(MODEL_SIGNATURES[model_id])
            for model_id in sorted(MODEL_SIGNATURES)
        )
    )
    models: list[dict[str, Any]] = view.as_document()["models"]
    return models


def _unit_modules() -> dict[str, list[str]]:
    """Model id -> the legacy unit modules F0's M9 scan finds that declare it (`MODEL_ID` or
    `MODEL_IDS`, F0's cross-check rule, R-940)."""
    import corpus_identity

    found: dict[str, list[str]] = {}
    for name in corpus_identity.legacy_unit_modules():
        relative = Path(name).relative_to("src").as_posix()
        module = importlib.import_module(relative.removesuffix(".py").replace("/", "."))
        declared = {getattr(module, "MODEL_ID", None), *getattr(module, "MODEL_IDS", ())}
        for model_id in declared - {None}:
            found.setdefault(str(model_id), []).append(relative)
    return found


def units() -> list[dict[str, Any]]:
    """D6's 31 legacy units: the `list_models` entries and `syn001.cascade`."""
    signatures = {entry["model_id"]: entry for entry in _signatures()}
    if NOT_BINDABLE in signatures:
        raise ValueError(f"{NOT_BINDABLE} has a signature now: D6's table needs a re-read")
    clauses: dict[str, tuple[str, ...]] = {}
    for _, members, clause in FAMILY_TABLE:
        for model_id in members:
            if model_id in clauses:
                raise ValueError(f"{model_id} is in two families")
            clauses[model_id] = clause
    if set(clauses) != {*signatures, NOT_BINDABLE}:
        missing = sorted({*signatures, NOT_BINDABLE} ^ set(clauses))
        raise ValueError(f"the family table and list_models differ on {missing}")
    attributed = _unit_modules()
    found = []
    for model_id in sorted(clauses):
        bindable = model_id != NOT_BINDABLE
        if not bindable:
            modules: list[str] = []
        elif model_id in attributed:
            modules = attributed[model_id]
        elif model_id in SURROGATE_OF:
            modules = attributed[SURROGATE_OF[model_id]]
        else:
            raise ValueError(f"F0 attributes no file to {model_id}")
        requires = [[f"conn:{CONNECTION}"]]
        if clauses[model_id]:
            requires.append(list(clauses[model_id]))
        payload = {
            "family": model_id.split(".", 1)[0],
            "bindable": bindable,
            "signature": signatures.get(model_id),
        }
        factory = (
            {"module": UNIT_BUILDERS, "attribute": "MODEL_BUILDERS", "key": model_id}
            if bindable
            else None
        )
        found.append(
            _descriptor(
                "unit_model",
                model_id,
                f"Legacy unit model {model_id}",
                requires=requires,
                provides=[],
                modules=modules,
                factory=factory,
                payload=payload,
            )
        )
    return found


# -- the table -------------------------------------------------------------------------------


def connection_definition() -> dict[str, Any]:
    """D6's `nTP-v1`."""
    return _descriptor(
        "connection_definition",
        CONNECTION,
        f"Legacy connection definition {CONNECTION}",
        requires=[],
        provides=[f"conn:{CONNECTION}"],
        modules=[],
        factory=None,
        payload={"legacy": True, "state_definition": CONNECTION},
    )


# -- the E01 contributors (core.json) ---------------------------------------------------------


def _registered_factory(module: str, name: str) -> str:
    """The attribute `module` passes to `register_contributor(name, <attribute>)`, by AST."""
    spec = importlib.util.find_spec(module)
    if spec is None or spec.origin is None:
        raise ValueError(f"{module}: no file")
    tree = ast.parse(Path(spec.origin).read_text(encoding="utf-8"))
    found = [
        node.args[1].id
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "register_contributor"
        and len(node.args) == 2
        and isinstance(node.args[0], ast.Constant)
        and node.args[0].value == name
        and isinstance(node.args[1], ast.Name)
    ]
    if len(found) != 1:
        raise ValueError(f"{module}: {len(found)} register_contributor({name!r}, ...) calls")
    return found[0]


def contributors() -> list[dict[str, Any]]:
    """D1's built-in `functional_contributor` descriptors: E01's contributors, in its order."""
    from openflowsheet.assessment.program import CONTRIBUTOR_MODULES, CONTRIBUTOR_ORDER

    found = []
    for name in CONTRIBUTOR_ORDER:
        module = CONTRIBUTOR_MODULES[name]
        attribute = _registered_factory(module, name)
        defining = getattr(importlib.import_module(module), attribute).__module__
        directory = (SOURCE / _import_path(defining)).parent
        modules = [path.relative_to(SOURCE).as_posix() for path in directory.rglob("*.py")]
        found.append(
            _descriptor(
                "functional_contributor",
                name,
                f"Assessment contributor {name}",
                requires=[],
                provides=[],
                modules=modules,
                factory={"module": defining, "attribute": attribute, "key": None},
                payload={},
                pip_extra=CONTRIBUTOR_EXTRA.get(name),
            )
        )
    return found


# -- records (ADR 0061) ----------------------------------------------------------------------

#: F3-WO1: the status of ADR 0061's built-ins; F3's close-out raised it (ADR 0060 D10: status is an
#: evidence field, excluded from the descriptor and registry hashes).
RECORDS_STATUS: Final = "tested"
#: ADR 0061 D1: the schema file of the built-in record types' payloads, in the package.
RECORD_SCHEMA_PATH: Final = "_data/schemas/record-v2.schema.json"
#: ADR 0061 D12 (F3 decision WO3-6, filled at F3-WO5b): each data source's implementation set,
#: its importer module (`records.importers.legacy`; the user-file adapter's
#: `records.importers.user_file`, which `register_record` reaches).
DATA_SOURCE_MODULES: Final[Mapping[str, tuple[str, ...]]] = {
    "legacy-yaml": ("openflowsheet/records/importers/legacy.py",),
    "user-file": ("openflowsheet/records/importers/user_file.py",),
}


def _payload_only(
    kind: str,
    identifier: str,
    title: str,
    payload: Mapping[str, Any],
    version: str = VERSION,
    modules: Iterable[str] = (),
) -> dict[str, Any]:
    return _descriptor(
        kind,
        identifier,
        title,
        requires=[],
        provides=[],
        modules=modules,
        factory=None,
        payload=payload,
        version=version,
        status=RECORDS_STATUS,
    )


def records() -> list[dict[str, Any]]:
    """ADR 0061's built-in record types (D1), correlation forms (D4) and data sources (D12)."""
    from openflowsheet.records.model import CORRELATION_FORMS, DATA_SOURCES, RECORD_TYPES
    from openflowsheet.registry.selfhash import file_sha

    found = []
    for name, record_type in RECORD_TYPES.items():
        schema = (
            None
            if record_type.pointer is None
            else {
                "package": "openflowsheet",
                "path": RECORD_SCHEMA_PATH,
                "pointer": record_type.pointer,
                "sha256": file_sha(SOURCE, f"openflowsheet/{RECORD_SCHEMA_PATH}"),
            }
        )
        found.append(
            _payload_only(
                "record_type",
                name,
                record_type.title,
                {"payload_schema": schema},
                record_type.version,
            )
        )
    for name, form in CORRELATION_FORMS.items():
        found.append(_payload_only("correlation_form", name, form.title, form.payload))
    for name, source in DATA_SOURCES.items():
        payload = {"record_types": source["record_types"], "formats": source["formats"]}
        found.append(
            _payload_only(
                "data_source", name, source["title"], payload, modules=DATA_SOURCE_MODULES[name]
            )
        )
    return found


# -- material (ADR 0062) ---------------------------------------------------------------------

#: F2-WO2: the status of ADR 0062's built-ins until F2's close-out (an evidence field, unhashed).
MATERIAL_STATUS: Final = "implemented"
#: ADR 0062 D3: the schema file of the connection-definition instances, in the package.
DEFINITION_SCHEMA_PATH: Final = "_data/schemas/connection-definition.schema.json"


#: JSON Schema keywords whose members are names, not keywords: a member named `description`
#: there is a schema, which `_without_descriptions` keeps.
_NAMED_MEMBERS: Final = frozenset({"properties", "patternProperties", "$defs", "dependentSchemas"})


#: JSON Schema keywords whose values are instance data, kept as they are.
_VALUE_MEMBERS: Final = frozenset({"const", "enum", "default", "examples"})


def _without_descriptions(node: Any, *, names: bool = False) -> Any:
    """`node` with every `description` keyword removed (annotations, not grammar)."""
    if isinstance(node, dict):
        return {
            key: (
                value
                if key in _VALUE_MEMBERS and not names
                else _without_descriptions(value, names=key in _NAMED_MEMBERS and not names)
            )
            for key, value in node.items()
            if names or key != "description"
        }
    if isinstance(node, list):
        return [_without_descriptions(item) for item in node]
    return node


def _local_refs(node: Any) -> Iterable[str]:
    """The `#/$defs/<name>` names `node` references, in document order."""
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "$ref" and isinstance(value, str) and value.startswith("#/$defs/"):
                yield value.removeprefix("#/$defs/")
            else:
                yield from _local_refs(value)
    elif isinstance(node, list):
        for item in node:
            yield from _local_refs(item)


def instance_schema_sha256(schema: Mapping[str, Any], pointer: str) -> str:
    """ADR 0062 D3, D13 (F2 review S4): the identity of a template's instance grammar,
    `document_sha256` of `{"schema": <the sub-schema at pointer>, "$defs": {<each $defs member
    it reaches by local $ref, transitively, by name>}}`, every `description` keyword removed.
    It moves when that grammar moves, not when a description or another template's grammar
    does. A `$ref` to another file is hashed as its URI (not followed)."""
    from openflowsheet.canonical import document_sha256

    node: Any = schema
    for token in pointer.removeprefix("/").split("/"):
        node = node[token.replace("~1", "/").replace("~0", "~")]
    definitions = schema.get("$defs", {})
    reached: set[str] = set()
    pending = [node]
    while pending:
        for name in _local_refs(pending.pop()):
            if name not in reached:
                reached.add(name)
                pending.append(definitions[name])
    closure = {
        "schema": node,
        "$defs": {name: definitions[name] for name in sorted(reached)},
    }
    return document_sha256(_without_descriptions(closure))


def material() -> list[dict[str, Any]]:
    """ADR 0062's built-in connection-definition templates (D3) and phase families (D6)."""
    from openflowsheet.material.definitions import TEMPLATES
    from openflowsheet.material.phase_id import FAMILIES

    grammar = json.loads(
        (SOURCE / "openflowsheet" / DEFINITION_SCHEMA_PATH).read_text(encoding="utf-8")
    )
    found = []
    for name, template in TEMPLATES.items():
        schema = {
            "package": "openflowsheet",
            "path": DEFINITION_SCHEMA_PATH,
            "pointer": template.pointer,
            "sha256": instance_schema_sha256(grammar, template.pointer),
        }
        found.append(
            _descriptor(
                "connection_definition",
                name,
                template.title,
                requires=[],
                provides=[f"conn:{name}"],
                modules=[],
                factory=None,
                payload={"instance_schema": schema},
                version=template.version,
                status=MATERIAL_STATUS,
            )
        )
    for family in FAMILIES:
        found.append(
            _descriptor(
                "phase_family",
                family,
                f"Phase family {family}",
                requires=[],
                provides=[f"phase:{family}"],
                modules=[],
                factory=None,
                payload={},
                status=MATERIAL_STATUS,
            )
        )
    return found


# -- phase (ADR 0064) ------------------------------------------------------------------------

#: The status of ADR 0064's discrete coordinates (an evidence field, unhashed): `declared` at
#: F5-S2a, `implemented` since F5-S2b built the controller that reads them (`phase/contract.py`).
PHASE_STATUS: Final = "implemented"


def phase() -> list[dict[str, Any]]:
    """ADR 0064's built-in discrete coordinates (D3: `phase_set`) and its trial sets (D2:
    `F5-trials-v1`, F5-W1; Amendment 5's 64-l: the built-in `F5-trials-v2`; payloads and titles
    `phase.trials.TRIAL_SETS`)."""
    from openflowsheet.orchestrator.contract_dispatch import DISCRETE_COORDINATES
    from openflowsheet.phase.trials import TRIAL_SETS

    return [
        *(
            _descriptor(
                "discrete_coordinate",
                identifier,
                title,
                requires=[],
                provides=[],
                modules=[],
                factory=None,
                payload={},
                status=PHASE_STATUS,
            )
            for identifier, title in DISCRETE_COORDINATES.items()
        ),
        *(
            _descriptor(
                "stability_trial_set",
                identifier,
                title,
                requires=[],
                provides=[],
                modules=[],
                factory=None,
                payload=payload,
                status=PHASE_STATUS,
            )
            for identifier, (title, payload) in TRIAL_SETS.items()
        ),
    ]


# -- units (ADR 0065) ------------------------------------------------------------------------

#: F6-WO2: the status of ADR 0065's built-ins until F6's close-out (an evidence field, unhashed).
UNITS_STATUS: Final = "implemented"


def unit_vocabulary() -> list[dict[str, Any]]:
    """ADR 0065 D15's built-in `semantic_role` descriptors: `SEMANTIC_ROLES`, each with its
    `{description}` payload. A role has no modules (the descriptor is its whole content) and
    provides no token (no capability space names roles)."""
    from openflowsheet.units_v2.manifest import SEMANTIC_ROLE_DESCRIPTIONS, SEMANTIC_ROLES

    return [
        _descriptor(
            "semantic_role",
            role,
            f"Semantic role {role}",
            requires=[],
            provides=[],
            modules=[],
            factory=None,
            payload={"description": SEMANTIC_ROLE_DESCRIPTIONS[role]},
            status=UNITS_STATUS,
        )
        for role in SEMANTIC_ROLES
    ]


# -- std.json (ADR 0065 D16, SL-18a) ---------------------------------------------------------

#: The `std.*` units the table registers: (module, the attribute holding its descriptor).
STD_UNITS: Final = (
    ("openflowsheet.std.feed", "DESCRIPTOR"),
    ("openflowsheet.std.sink", "DESCRIPTOR"),
    ("openflowsheet.std.machines", "TURBINE_DESCRIPTOR"),
    ("openflowsheet.std.valve", "DESCRIPTOR"),
    ("openflowsheet.std.splitter", "DESCRIPTOR"),
    ("openflowsheet.std.mixer", "DESCRIPTOR"),
    ("openflowsheet.std.heater", "DESCRIPTOR"),
    ("openflowsheet.std.machines", "PUMP_DESCRIPTOR"),
    ("openflowsheet.std.machines", "COMPRESSOR_DESCRIPTOR"),
    ("openflowsheet.std.flash", "DESCRIPTOR"),
    ("openflowsheet.std.decanter", "DESCRIPTOR"),
    ("openflowsheet.std.conversion_reactor", "DESCRIPTOR"),
    ("openflowsheet.std.cstr", "DESCRIPTOR"),
    ("openflowsheet.std.component_separator", "DESCRIPTOR"),
    ("openflowsheet.std.pid", "DESCRIPTOR"),
    ("openflowsheet.std.pfr", "DESCRIPTOR"),
    ("openflowsheet.std.equilibrium_units", "GIBBS_DESCRIPTOR"),
    ("openflowsheet.std.equilibrium_units", "EQUILIBRIUM_DESCRIPTOR"),
    ("openflowsheet.std.flash_dynamic", "DESCRIPTOR"),
    ("openflowsheet.std.pid_dynamic", "DESCRIPTOR"),
)


def std_units() -> list[dict[str, Any]]:
    """The `std.*` seed's `unit_model` descriptors, each its module's own document (copied)."""
    return [
        json.loads(json.dumps(getattr(importlib.import_module(module), attribute)))
        for module, attribute in STD_UNITS
    ]


# -- methods.json (ADR 0063 D2, F4-WO2) ------------------------------------------------------

#: F4-WO2: the delegating methods' status until F4's close-out.
METHODS_STATUS: Final = "implemented"
#: D2's delegating methods: (legacy provider id, adapter module, family, required fields).
COMPOSED: Final[tuple[tuple[str, str, str, tuple[str, ...]], ...]] = (
    ("coolprop-heos-v1", "coolprop_heos", "helmholtz", ("identity",)),
    ("iapws95-v1", "iapws95", "helmholtz", ("formation", "identity")),
    ("pr-c1-v1", "pr_c1", "cubic", ("identity",)),
    ("wilson-ig-v2", "wilson_ig_v2", "gamma-phi", ("identity",)),
)
#: ADR 0060 D5 ("a method provides `conn:` tokens for every definition it supports"): a composed
#: method is written against `MaterialModel`, ADR 0062's `mat-v1` (D7). Not `nTP-v1`, which would
#: admit the legacy units on it (DECISION F4-WO2-6a, an erratum to F4-WO2-6).
COMPOSED_CONNECTION: Final = "mat-v1"
#: ADR 0065 D5's amendment (card ofs-line07-prc1-liquid-2; DECISION X08-DA-1): the components a
#: delegating method's liquid cannot hold, by legacy provider id, in the provider's order. pr-c1
#: keeps H2, N2, Ar and CH4 out of its liquid (ADR 0026; `limitations.yaml`): `admit()` refuses a
#: unit whose coverage feed is a liquid on it, `liquid_components_excluded`.
LIQUID_EXCLUDES: Final[dict[str, tuple[str, ...]]] = {"pr-c1-v1": ("H2", "N2", "Ar", "CH4")}
#: ADR 0065 Amendment 8 (1) (card ofs-line07-adr0065-am8): ADR 0063 D2's composition rules that
#: admit exactly one record, so a delegating method composed by one declares `max_components: 1`
#: and `admit()` step 0b refuses a unit with `coverage.min_components` >= 2 on it,
#: `too_few_components` (X10G.C10 checks the payload against the rule).
SINGLE_RECORD_RULES: Final = frozenset({"identity", "record"})


def import_closure(module: str) -> list[str]:
    """ADR 0060 D3: the intra-package import closure of `module` by F0's AST import scan, as
    import-root-relative POSIX paths, sorted."""
    _modules()
    import ast

    import corpus_identity

    start = SOURCE / _import_path(module)
    seen: set[Path] = set()
    pending = [start]
    while pending:
        path = pending.pop()
        if path in seen:
            continue
        seen.add(path)
        tree = ast.parse(path.read_text(encoding="utf-8"))
        pending.extend(corpus_identity._imported_modules(path, tree).values())
    return sorted(
        (path.resolve().relative_to(SOURCE).as_posix() for path in seen),
        key=lambda path: path.encode("utf-8"),
    )


def _saturated_beta(delegate: Any) -> bool:
    """F6GAP rulings §2.1, §2.5 (ADR 0064 Amendment 9): a delegating method composed by a
    one-record rule whose delegate answers `Tsat` serves a {β, P} point as the saturated pair
    (`phase.flash.saturated_beta`, the same static predicate), so it provides `flash:PBETA`."""
    return delegate.rule in SINGLE_RECORD_RULES and "Tsat" in delegate.adapter.items


def composed() -> list[dict[str, Any]]:
    """D2's four delegating v2 property methods (module docstring)."""
    _modules()
    from openflowsheet.methods.vocabulary import VERSION as VOCABULARY

    legacy = {row["id"]: row for row in methods()}
    found = []
    for provider_id, adapter, family, fields in COMPOSED:
        module = f"openflowsheet.methods.legacy_adapters.{adapter}"
        delegate = importlib.import_module(module).DELEGATE
        source = legacy[provider_id]
        payload = source["payload"]
        conventions = sorted(
            {payload["reference_convention"]}
            if payload["per_component"] is None
            else {row["reference_convention"] for row in payload["per_component"].values()}
        )
        (native,) = conventions
        modules = {*import_closure(module), *source["implementation"]["modules"]}
        found.append(
            _descriptor(
                "property_method",
                f"composed.{provider_id}",
                f"Delegating property method composed.{provider_id} ({provider_id})",
                requires=[],
                provides=[
                    f"conn:{COMPOSED_CONNECTION}",
                    *(f"vocab:{item}:1" for item in delegate.adapter.items),
                    *(["flash:PBETA"] if _saturated_beta(delegate) else []),
                ],
                modules=modules,
                factory={"module": module, "attribute": "DELEGATE", "key": None},
                payload={
                    "family": family,
                    "required_fields": list(fields),
                    "phase_models": [{"phase": "LIQUID"}, {"phase": "VAPOR"}],
                    "vocabulary": {"version": VOCABULARY, "items": list(delegate.adapter.items)},
                    "derivative_orders": {"P": 1, "T": 1, "n": 1},
                    "attributes_read": [],
                    "convention_capability": {"native": native},
                    "domain_rules": {"domain": "delegate"},
                }
                | (
                    {"liquid_excludes": list(LIQUID_EXCLUDES[provider_id])}
                    if provider_id in LIQUID_EXCLUDES
                    else {}
                )
                | ({"max_components": 1} if delegate.rule in SINGLE_RECORD_RULES else {}),
                pip_extra=source["pip_extra"],
                status=METHODS_STATUS,
            )
        )
    return found


#: ADR 0063 D2's re-implemented method (F4-WO5): (id, module, family, required fields, items,
#: flashes). `flashes` are the `flash:` specifications other than TP the material layer serves on
#: the method's face (ADR 0062 D2; W3 rulings §21.3): `PBETA` on a `NativeProvider` (`single` face;
#: a delegating method provides it by `_saturated_beta`).
NATIVE: Final[
    tuple[tuple[str, str, str, tuple[str, ...], tuple[str, ...], tuple[str, ...]], ...]
] = (
    (
        "cubic.pr-v1",
        "openflowsheet.methods.cubic_pr",
        "cubic",
        ("entries", "identity", "molar_mass"),
        ("h", "s", "v", "lnphi", "h_ig", "s_ig"),
        ("PBETA",),
    ),
)


def native() -> list[dict[str, Any]]:
    """D2's re-implemented v2 property methods (`single`, FLUID; F4-WO5): the factory is the
    module's `METHOD`, the implementation set its import closure (ADR 0060 D3); no native
    convention (DECISION F4-WO5-3), so `convention_capability` names the one it composes on."""
    _modules()
    from openflowsheet.methods.vocabulary import VERSION as VOCABULARY

    found = []
    for identifier, module, family, fields, items, flashes in NATIVE:
        found.append(
            _descriptor(
                "property_method",
                identifier,
                f"Property method {identifier} (re-implemented, single fluid model)",
                requires=[],
                provides=[
                    f"conn:{COMPOSED_CONNECTION}",
                    *(f"vocab:{item}:1" for item in items),
                    *(f"flash:{spec}" for spec in flashes),
                ],
                modules=import_closure(module),
                factory={"module": module, "attribute": "METHOD", "key": None},
                payload={
                    "family": family,
                    "required_fields": list(fields),
                    "phase_models": [{"phase": "FLUID"}],
                    "vocabulary": {"version": VOCABULARY, "items": list(items)},
                    "derivative_orders": {"P": 1, "T": 1, "n": 1},
                    "attributes_read": [],
                    "convention_capability": {"native": None, "shifted": ["ELEMENTAL-ref-v1"]},
                    "domain_rules": {"domain": "records"},
                },
                pip_extra=None,
                status=METHODS_STATUS,
            )
        )
    return found


#: ADR 0063 Amendment X17-A2's `property_source`s (X17 registration §1 decision 1): (id, module,
#: factory attribute).
SOURCES: Final[tuple[tuple[str, str, str], ...]] = (
    ("transport.coolprop-v1", "openflowsheet.methods.transport.coolprop", "CoolPropTransport"),
    ("transport.kinetic-gas-v1", "openflowsheet.methods.transport.kinetic_gas", "KineticGas"),
)


def sources() -> list[dict[str, Any]]:
    """X17-A2's `property_source` descriptors (`{id, version, provides, phases, requires,
    options}`), read from each source module's `SOURCE_ID`, `ITEMS`, `PHASES`, `REQUIRES` and
    (where it has them) `QUANTUM_PARAMETER`, `QUANTUM_FORMULAS`: the factory is the module's
    evaluator class, the implementation set its import closure (ADR 0060 D3); level-0 `vocab`
    tokens (no derivatives, R-1101); `pip_extra` the extra of its `OPTIONAL_DEPENDENCY`."""
    _modules()
    found = []
    for identifier, module, attribute in SOURCES:
        source = importlib.import_module(module)
        assert source.SOURCE_ID == identifier, (source.SOURCE_ID, identifier)
        needs: dict[str, list[str]] = {}
        for item in source.ITEMS:
            for name in source.REQUIRES[item]:
                needs.setdefault(name, []).append(item)
        quantum = ", ".join(sorted(getattr(source, "QUANTUM_FORMULAS", ())))
        quantum_parameter = getattr(source, "QUANTUM_PARAMETER", None)
        found.append(
            _descriptor(
                "property_source",
                identifier,
                f"Property source {identifier} ({', '.join(source.ITEMS)})",
                requires=[],
                provides=[f"vocab:{item}:0" for item in source.ITEMS],
                modules=import_closure(module),
                factory={"module": module, "attribute": attribute, "key": None},
                payload={
                    "phases": list(source.PHASES),
                    "requires": [
                        {
                            "id": name,
                            "items": items,
                            "condition": (
                                f"a component whose formula is {quantum}"
                                if name == quantum_parameter
                                else "every component"
                            ),
                        }
                        for name, items in sorted(needs.items())
                    ],
                    "options": {},
                },
                pip_extra=_pip_extra(identifier),
                status=METHODS_STATUS,
            )
        )
    return found


# -- the tables ------------------------------------------------------------------------------


def _sorted(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(rows, key=lambda row: (row["kind"].encode("utf-8"), row["id"].encode("utf-8")))


def table() -> list[dict[str, Any]]:
    """The legacy table, sorted by (kind, id)."""
    return _sorted([connection_definition(), *methods(), *units()])


def core_table() -> list[dict[str, Any]]:
    """The core table (`core.json`), sorted by (kind, id)."""
    return _sorted(contributors())


def records_table() -> list[dict[str, Any]]:
    """The records table (`records.json`), sorted by (kind, id)."""
    return _sorted(records())


def kinetics() -> list[dict[str, Any]]:
    """The kinetics kind `power_law` (ADR 0062 D5; ADR 0082 D6). Its body is closed by
    `schemas/kinetics-power-law-v1.schema.json`; the kind has no modules."""
    return [
        _descriptor(
            "kinetics_kind",
            "power_law",
            "Kinetics kind power_law (powers of partial pressure, fugacity or concentration)",
            requires=[],
            provides=["kinetics:power_law"],
            modules=[],
            factory=None,
            payload={"writes": "source_terms", "indices": "any_carried"},
            status=MATERIAL_STATUS,
        )
    ]


def material_table() -> list[dict[str, Any]]:
    """The material table (`material.json`), sorted by (kind, id)."""
    return _sorted([*material(), *kinetics()])


def phase_table() -> list[dict[str, Any]]:
    """The phase table (`phase.json`), sorted by (kind, id)."""
    return _sorted(phase())


def methods_table() -> list[dict[str, Any]]:
    """The methods table (`methods.json`), sorted by (kind, id)."""
    return _sorted([*composed(), *native(), *sources()])


def unit_coordinates() -> list[dict[str, Any]]:
    """ADR 0065 D7's built-in discrete coordinate `zero_flow_form` (LINE07 slice D-S4; F6-S1):
    values `absent`, `present` per (instance, form), computed by `units_v2.forms`; and D10's
    `controller_regime` (LINE07 F6-WO7b, Q5.R9): values `tracking`, `saturated_low`,
    `saturated_high` per `std.pid` instance, opening `tracking`, from `units_v2.controller`."""
    from openflowsheet.units_v2 import controller, forms

    titles = (
        (forms.COORDINATE, "zero-flow form per instance and form"),
        (controller.COORDINATE, "controller regime per std.pid instance"),
    )
    return [
        _descriptor(
            "discrete_coordinate",
            coordinate,
            f"Discrete coordinate {coordinate} ({meaning})",
            requires=[],
            provides=[],
            modules=[],
            factory=None,
            payload={},
            status=UNITS_STATUS,
        )
        for coordinate, meaning in titles
    ]


#: ADR 0066 D3's seeds: id -> (title, material, quantity kind, dimension, datum). An `attribute`
#: holdup has the quantity kind and dimension of the attribute it holds, so both are null; angular
#: momentum (kg m2 s-1) has no registered quantity kind (DECISION F7-WO1-3).
HOLDUP_KINDS: Final[Mapping[str, tuple[str, bool, str | None, list[int] | None, str]]] = {
    "amount": ("component amounts", True, "amount", [0, 0, 0, 0, 1, 0, 0], "convention"),
    "attribute": ("an extensive attribute", True, None, None, "convention"),
    "internal_energy": (
        "internal energy of the contents",
        True,
        "energy",
        [2, 1, -2, 0, 0, 0, 0],
        "convention",
    ),
    "wall_energy": ("energy of a wall", False, "energy", [2, 1, -2, 0, 0, 0, 0], "unit_local"),
    "angular_momentum": (
        "angular momentum of a rotor",
        False,
        None,
        [2, 1, -1, 0, 0, 0, 0],
        "convention",
    ),
}


def holdup_kinds() -> list[dict[str, Any]]:
    """ADR 0066 D3's built-in `holdup_kind` descriptors (F7-WO1). A kind has no modules and
    provides no token: the descriptor is its whole content."""
    return [
        _descriptor(
            "holdup_kind",
            identifier,
            f"Holdup kind {identifier} ({meaning})",
            requires=[],
            provides=[],
            modules=[],
            factory=None,
            payload={
                "material": material,
                "quantity_kind": quantity_kind,
                "dimension": dimension,
                "datum": datum,
            },
            status=UNITS_STATUS,
        )
        for identifier, (meaning, material, quantity_kind, dimension, datum) in HOLDUP_KINDS.items()
    ]


def units_table() -> list[dict[str, Any]]:
    """The units table (`units.json`), sorted by (kind, id)."""
    return _sorted([*unit_vocabulary(), *unit_coordinates(), *holdup_kinds()])


#: ADR 0066 D10's run kinds (Amendment 1, A-7): id -> (title, status, payload). A null member is a
#: value the ADR does not state (`docs/F7_DECISIONS.md`, part F7-WO7a).
#: Amendment 5 (E-3): the role whose document has a published schema, by its `$id`.
_DOCUMENT_KINDS: Final = {
    "dynamic_scenario": json.loads(
        (ROOT / "schemas" / "dynamic-scenario.schema.json").read_text(encoding="utf-8")
    )["$id"]
}


def _inputs(*roles: str, optional: tuple[str, ...] = ()) -> list[dict[str, Any]]:
    return [
        {
            "role": role,
            "document_kind": _DOCUMENT_KINDS.get(role),
            "required": role not in optional,
        }
        for role in roles
    ]


def _run_kind(
    problem_form: str,
    inputs: list[dict[str, Any]],
    routes: Sequence[str],
    task: str | None,
    package: str | None,
    *,
    job_operation: str = "run",
    result_schema: str | None = None,
    reproducibility_class: str | None = None,
    checkpoint_schema: str | None = None,
    partial_artifacts: Sequence[str] | None = None,
) -> dict[str, Any]:
    return {
        "problem_form": problem_form,
        "inputs": inputs,
        "solver_routes": list(routes),
        "result_schema": None if result_schema is None else _schema_id(result_schema),
        "reproducibility_class": reproducibility_class,
        "validation_task": task,
        "job_operation": job_operation,
        "partial_artifacts": None if partial_artifacts is None else list(partial_artifacts),
        "checkpoint_schema": None if checkpoint_schema is None else _schema_id(checkpoint_schema),
        "package": package,
    }


def _schema_id(name: str) -> str:
    text = (SOURCE / "openflowsheet" / "_data" / "schemas" / f"{name}.schema.json").read_text(
        encoding="utf-8"
    )
    return str(json.loads(text)["$id"])


def run_kinds() -> list[dict[str, Any]]:
    """ADR 0066 D10's eight `run_kind` descriptors. `optimization` is implemented: the job
    operation `optimize` runs (Amendment 1, A-7). `transient` stays declared until TX."""
    steady = ("steady-eo", "steady-legacy", "steady-coupled", "steady-compiled")
    revision = _inputs("revision")
    kinds: Mapping[str, tuple[str, dict[str, Any]]] = {
        "simulation": (
            "implemented",
            _run_kind(
                "steady",
                revision,
                steady,
                "simulation",
                None,
                job_operation="solve",
                result_schema="run-result",
            ),
        ),
        "optimization": (
            "implemented",
            _run_kind(
                "nlp",
                _inputs("revision"),
                ("nlp-ipopt",),
                "optimization",
                "OPT",
                job_operation="optimize",
                result_schema="optimization-report",
                checkpoint_schema="optimization-checkpoint",
                partial_artifacts=("run_checkpoint",),
            ),
        ),
        "transient": (
            "implemented",
            _run_kind(
                "dynamic",
                _inputs("revision", "dynamic_scenario"),
                ("dae-bdf",),
                "transient",
                "TX",
                result_schema="transient-result",
                checkpoint_schema="transient-checkpoint",
                partial_artifacts=("trajectory_chunk", "trajectory_manifest", "run_checkpoint"),
            ),
        ),
        "synthesis": (
            "declared",
            _run_kind("minlp", _inputs("superstructure"), ("loa",), "synthesis", "X24"),
        ),
        "batch": (
            "declared",
            _run_kind("dynamic", _inputs("revision", "recipe"), ("dae-bdf",), "batch", "X25"),
        ),
        "analysis": (
            "declared",
            _run_kind("post_solve", _inputs("revision", "run"), ("pinch",), "analysis", "X14"),
        ),
        "study": (
            "declared",
            _run_kind("steady", _inputs("study"), ("steady-eo",), "simulation", "unassigned"),
        ),
        "acquisition": (
            "declared",
            _run_kind(
                "acquisition",
                _inputs("acquisition_request"),
                (),
                None,
                "X11 rest",
                reproducibility_class="R3",
            ),
        ),
    }
    return [
        _descriptor(
            "run_kind",
            identifier,
            f"Run kind {identifier}",
            requires=[],
            provides=[],
            modules=[],
            factory=None,
            payload=payload,
            status=status,
        )
        for identifier, (status, payload) in kinds.items()
    ]


#: ADR 0066 D10, A-7: route id -> (status, problem form, certificate class, package).
SOLVER_ROUTES: Final[Mapping[str, tuple[str, str, str | None, str | None]]] = {
    "steady-eo": ("implemented", "steady", "steady", None),
    "steady-legacy": ("implemented", "steady", "steady", None),
    "steady-coupled": ("implemented", "steady", "steady", None),
    "steady-compiled": ("implemented", "steady", "steady", None),
    "nlp-ipopt": ("implemented", "nlp", "optimization", "OPT"),
    "dae-bdf": ("implemented", "dynamic", "trajectory", "TX"),
    "loa": ("declared", "minlp", None, "X24"),
    "pinch": ("declared", "post_solve", None, "X14"),
}


#: The factory of a route that `runs.route` dispatches.
ROUTE_FACTORIES: Final[Mapping[str, dict[str, str]]] = {
    "dae-bdf": {
        "module": "openflowsheet.application.v2_time_route",
        "attribute": "ROUTES",
        "key": "dae-bdf",
    }
}


def solver_routes() -> list[dict[str, Any]]:
    """ADR 0066 D10's `solver_route` descriptors. The routes of the operations `solve` and
    `optimize` are dispatched by the operation and name no factory; `dae-bdf` is `runs.route`'s
    (TX-WO6), and its runs have decision records (ADR 0083 D7)."""
    return [
        _descriptor(
            "solver_route",
            identifier,
            f"Solver route {identifier}",
            requires=[],
            provides=[],
            modules=[],
            factory=ROUTE_FACTORIES.get(identifier),
            payload={
                "problem_form": form,
                "certificate_class": certificate,
                "decision_records": True if identifier == "dae-bdf" else None,
                "package": package,
            },
            status=status,
        )
        for identifier, (status, form, certificate, package) in SOLVER_ROUTES.items()
    ]


def runs_table() -> list[dict[str, Any]]:
    """The runs table (`runs.json`), sorted by (kind, id)."""
    return _sorted([*run_kinds(), *solver_routes()])


def std_table() -> list[dict[str, Any]]:
    """The `std.*` table (`std.json`), sorted by (kind, id)."""
    return _sorted(std_units())


def tables() -> dict[Path, list[dict[str, Any]]]:
    """Each built-in table's file and its regenerated rows."""
    return {
        TABLE: table(),
        CORE_TABLE: core_table(),
        RECORDS_TABLE: records_table(),
        MATERIAL_TABLE: material_table(),
        PHASE_TABLE: phase_table(),
        METHODS_TABLE: methods_table(),
        UNITS_TABLE: units_table(),
        STD_TABLE: std_table(),
        RUNS_TABLE: runs_table(),
    }


def render(rows: Sequence[Mapping[str, Any]]) -> str:
    return json.dumps(list(rows), indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def differences(old: object, new: object, pointer: str = "") -> list[str]:
    """The JSON pointers at which `old` and `new` differ (a whole member when its type differs)."""
    if isinstance(old, dict) and isinstance(new, dict):
        found: list[str] = []
        for key in sorted({*old, *new}):
            where = pointer + "/" + str(key).replace("~", "~0").replace("/", "~1")
            if key not in old or key not in new:
                found.append(where)
            else:
                found.extend(differences(old[key], new[key], where))
        return found
    if isinstance(old, list) and isinstance(new, list):
        found = [
            item
            for index in range(min(len(old), len(new)))
            for item in differences(old[index], new[index], f"{pointer}/{index}")
        ]
        found.extend(
            f"{pointer}/{index}"
            for index in range(min(len(old), len(new)), max(len(old), len(new)))
        )
        return found
    return [] if type(old) is type(new) and old == new else [pointer]


def _shown(path: Path) -> str:
    return path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else str(path)


def _summary(rows: Sequence[Mapping[str, Any]]) -> str:
    kinds: dict[str, int] = {}
    for row in rows:
        kinds[row["kind"]] = kinds.get(row["kind"], 0) + 1
    return ", ".join(f"{count} {kind}" for kind, count in sorted(kinds.items()))


def digest_record(texts: Mapping[str, str]) -> str:
    """`tables.sha256`: one line `<table_sha256>  <name>` per table, by name."""
    from openflowsheet.registry import discovery

    schema = discovery.descriptor_schema_bytes()
    return "".join(
        f"{discovery.table_sha256(name, texts[name].encode('utf-8'), schema)}  {name}\n"
        for name in sorted(texts, key=lambda name: name.encode("utf-8"))
    )


def registry_constant(committed: Mapping[str, Sequence[Mapping[str, Any]]]) -> str:
    """E-F1-5's constant: `registry_sha256` of the built-ins alone, fully validated."""
    from openflowsheet.registry import Registry

    return Registry.build(builtin_tables=committed).registry_sha256


def payload_schema_problems(tables_by_name: Mapping[str, Sequence[Mapping[str, Any]]]) -> list[str]:
    """F1-WO6 F-5: one line per built-in descriptor whose kind is core (ADR 0060 D1) while its
    payload schema is not installed (`PAYLOAD_DEFS`): the registry would serve it as core with a
    payload nothing validates."""
    from openflowsheet.registry.descriptor import CORE_KINDS, PAYLOAD_DEFS

    return [
        f"built-in {name}/{row['kind']}/{row['id']}: kind {row['kind']} is core (ADR 0060 D1) "
        "but its payload schema is not installed"
        for name, rows in tables_by_name.items()
        for row in rows
        if row["kind"] in CORE_KINDS and row["kind"] not in PAYLOAD_DEFS
    ]


def _refused() -> int | None:
    """Exit status 1, after printing the problems, when a regenerated table holds a descriptor of
    a core kind with no payload schema; `None` when there is none."""
    problems = payload_schema_problems({path.stem: rows for path, rows in tables().items()})
    for problem in problems:
        print(problem)
    return 1 if problems else None


def check() -> int:
    committed: dict[str, list[dict[str, Any]]] = {}
    texts: dict[str, str] = {}
    rows: list[dict[str, Any]] = []
    for path, regenerated in tables().items():
        text = render(regenerated)
        if not path.is_file():
            print(f"registry_builtin --check: FAILED, {_shown(path)} is missing")
            return 1
        held = path.read_text(encoding="utf-8")
        if held != text:
            found = differences(json.loads(held), json.loads(text))
            shown = ", ".join(found[:10]) + (
                f" (+{len(found) - 10} more)" if len(found) > 10 else ""
            )
            print(
                f"registry_builtin --check: FAILED, {_shown(path)} differs at "
                f"{len(found)} pointer(s): {shown or 'formatting only'}"
            )
            return 1
        committed[path.stem] = json.loads(held)
        texts[path.stem] = held
        rows.extend(regenerated)
    record = digest_record(texts)
    if not DIGEST_RECORD.is_file() or DIGEST_RECORD.read_text(encoding="utf-8") != record:
        print(f"registry_builtin --check: FAILED, {_shown(DIGEST_RECORD)} is missing or stale")
        return 1
    constant = registry_constant(committed)
    held_constant = CONSTANT.read_text(encoding="utf-8").strip() if CONSTANT.is_file() else None
    if held_constant != constant:
        print(
            f"registry_builtin --check: FAILED, {_shown(CONSTANT)} holds {held_constant}, "
            f"the built-in registry_sha256 is {constant}"
        )
        return 1
    print(
        f"registry_builtin --check: clean, {len(rows)} descriptors in {len(committed)} tables "
        f"({_summary(rows)}); table digests held; registry_sha256 {constant}"
    )
    return 0


def write() -> int:
    written = []
    texts: dict[str, str] = {}
    committed: dict[str, list[dict[str, Any]]] = {}
    for path, rows in tables().items():
        path.parent.mkdir(parents=True, exist_ok=True)
        texts[path.stem] = render(rows)
        committed[path.stem] = json.loads(texts[path.stem])
        path.write_text(texts[path.stem], encoding="utf-8", newline="\n")
        written.append(f"{len(rows)} descriptors ({_summary(rows)}) to {_shown(path)}")
    DIGEST_RECORD.write_text(digest_record(texts), encoding="utf-8", newline="\n")
    constant = registry_constant(committed)
    CONSTANT.parent.mkdir(parents=True, exist_ok=True)
    CONSTANT.write_text(constant + "\n", encoding="utf-8", newline="\n")
    written.append(f"{_shown(DIGEST_RECORD)}; registry_sha256 {constant} to {_shown(CONSTANT)}")
    print("registry_builtin --write: " + "; ".join(written))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n", 1)[0])
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true", help="write the built-in tables")
    mode.add_argument("--check", action="store_true", help="regenerate in memory and compare")
    arguments = parser.parse_args(argv)
    _modules()
    refused = _refused()
    if refused is not None:
        return refused
    return write() if arguments.write else check()


if __name__ == "__main__":
    sys.exit(main())
