# Plugins (extensions)

A **plugin** is a separately installed Python distribution that adds entries to OpenFlowsheet's
**extension registry**: message codes, and declarations of unit models, property methods, record
types and the other kinds the registry knows. The registry lists everything it holds, built-in
or installed, through the `list_capabilities` operation, and checks unit and method pairs through
`check_admission`. The rules are those of
[ADR 0060](https://github.com/computational-chemical-engineering/openflowsheet/blob/main/docs/adr/0060-F1-extension-registry.md)
(D2 the descriptor, D7 discovery and trust, D9 the evidence flags); this page states them for a
plugin author.

**What a plugin can do in this release.** An installed plugin is discovered, validated and
listed. Its message entries become part of the message catalogue: `explain` resolves them and a
descriptor's `limitations` may name them. A version 2 revision on the thermal coordinate `h_mass`
can **select its unit models and its property methods**: they are validated, solved, verified and
replayed like the built-in ones (see [Selectability](#selectability) below for the conditions).
Its other descriptors are listed, with the stability `core` for the kinds that have a payload
schema and `preview` for the rest (see [Kinds](#kinds-in-this-release)). A plugin's
`functional_contributor` is listed but never passed to the cost and LCA assessment.

## The example plugins

The repository ships two plugins. The one with a unit model and a property method is described
under [Selectability](#selectability). The minimal one is in
[`examples/plugins/demo/`](https://github.com/computational-chemical-engineering/openflowsheet/tree/main/examples/plugins/demo).
It registers one descriptor, a message catalogue with one code, `demo.feed_too_wet`, and
`tests/test_x01_example_plugin.py` discovers it through the same entry-point discovery an
installed plugin goes through. Its layout (illustrative):

<!-- snippet: illustrative -->
```text
examples/plugins/demo/
├── pyproject.toml
└── src/openflowsheet_demo_plugin/
    ├── __init__.py        # package(): the extension package document
    └── messages.yaml      # the message catalogue
```

Install it next to OpenFlowsheet (illustrative; any installer that reads `pyproject.toml` works):

<!-- snippet: illustrative -->
```console
$ pip install ./examples/plugins/demo
```

## The entry point

A plugin declares one entry point in the group **`openflowsheet.extensions`**. The entry point's
name is the plugin's **namespace**, `^[a-z][a-z0-9_]*$`; its value names a zero-argument callable.
From the example's `pyproject.toml`:

<!-- snippet: file examples/plugins/demo/pyproject.toml -->
```toml
[project.entry-points."openflowsheet.extensions"]
demo = "openflowsheet_demo_plugin:package"

[tool.setuptools.package-data]
openflowsheet_demo_plugin = ["messages.yaml"]
```

The package data line ships `messages.yaml` in the wheel; without it the catalogue is missing
after installation and the package is quarantined.

The callable returns the **extension package document**
`{package_format: "openflowsheet-extension-package-v1", namespace, descriptors: [...]}`. It must
import only the standard library and `openflowsheet.registry`: the registry calls it while it is
being built, and implementations are imported only when a factory is resolved. The example's:

<!-- snippet: file examples/plugins/demo/src/openflowsheet_demo_plugin/__init__.py -->
```python
def package() -> dict[str, Any]:
    """The extension package document: one `message_entries` descriptor naming the catalogue
    `messages.yaml` in this package, read through `importlib.resources`."""
    return {
        "package_format": "openflowsheet-extension-package-v1",
        "namespace": NAMESPACE,
        "descriptors": [
            {
                "descriptor_format": "openflowsheet-extension-v1",
                "kind": "message_entries",
                "id": "demo.messages",
                "version": "0.1.0",
                "title": "Demo plugin messages",
                "status": "tested",
                "requires": [],
                "provides": [],
                "limitations": [],
                "platforms": ["any"],
                "pip_extra": None,
                "data_rights": None,
                "implementation": {
                    "modules": ["openflowsheet_demo_plugin/messages.yaml"],
                    "factory": None,
                },
                "payload": {
                    "catalogue": {"package": "openflowsheet_demo_plugin", "path": "messages.yaml"}
                },
            }
        ],
    }
```

## The descriptor

Every descriptor is a closed object (schema `schemas/extension-descriptor.schema.json`); an
unknown member, a missing one or a wrong type quarantines the package.

| Field | What you declare |
| --- | --- |
| `descriptor_format` | `openflowsheet-extension-v1` |
| `kind` | one of the registry's kinds (see [Kinds](#kinds-in-this-release)) |
| `id` | `<namespace>.<name>`, letters, digits, `_`, `-` and `.` separators, at most 128 characters |
| `version` | `MAJOR.MINOR.PATCH`, compared numerically; (kind, id, version) is unique, several versions of one id may coexist |
| `title` | a plain noun phrase, 1 to 80 characters |
| `status` | `declared`, `implemented`, `tested`, `reviewed` or `released`: your evidence claim (see [Trust](#trust-and-the-evidence-flags)) |
| `requires`, `provides` | capability tokens (`<space>:<name>[:<level>]`); `requires` is a list of clauses, each a list of alternative tokens, and every clause must hold |
| `limitations` | `{code, params}` pairs; `code` is a core message code or one of your own catalogue's |
| `platforms` | `["any"]` or a subset of `linux-x86_64`, `linux-aarch64`, `windows-x86_64`, `macos-x86_64`, `macos-arm64` |
| `pip_extra` | the extra of your distribution whose requirements the implementation needs, or `null` |
| `data_rights` | `null`, or your statement on data the plugin ships: `{source, licence_stated}` |
| `implementation` | `{modules, factory}`: the files that make up the extension, relative to the import root, and the callable that constructs it: `{module, attribute, key}`, or `null` when nothing is constructed |
| `payload` | the kind's content, validated by the kind's payload schema where one exists |

**`data_rights` is your statement, not the project's assessment.** It records where the data came
from and the licence its source states, for example (illustrative):

<!-- snippet: illustrative -->
```json
{"source": "Smith and Jones (2019), Table 3", "licence_stated": "CC-BY-4.0"}
```

The project's own judgement of data rights lives in its rights register, not in your descriptor.

**`modules` is hashed.** The registry hashes every file named in `modules` (line endings
normalised) into the descriptor's `self_sha256`, so a change to the code or data of a plugin
changes its identity. List every code and data file the extension consists of, including data
read through `importlib.resources`; the example lists `messages.yaml`. A path that does not
resolve to a regular file quarantines the package (`self_hash_unavailable`). With `modules: []`
nothing is hashed, so zip imports and namespace packages work, but then no file of the extension
enters its identity. The entry-point module need not be listed: the descriptor hash covers what
`package()` returns, and the example lists only the data file. (A `record_type` payload schema
file is read from the import root too, so it needs a regular file on disk.)

The registry adds computed fields to each registered descriptor: `self_sha256`,
`descriptor_sha256`, `origin`, `distribution`, `distribution_version`, `entry_point`,
`effective_status`, `evidence_class` and `stability`. You never declare them.

## Message entries

A `message_entries` descriptor's payload names a YAML document in the message catalogue's format,
read through `importlib.resources`: `{"catalogue": {"package": <your package>, "path": <file>}}`.
Its `namespace` is your namespace and every code starts with `<namespace>.`; a code can never
replace a core code. The example's catalogue:

<!-- snippet: file examples/plugins/demo/src/openflowsheet_demo_plugin/messages.yaml -->
```yaml
catalogue: openflowsheet-messages-v1
namespace: demo
entries:
  - code: demo.feed_too_wet
    family: refusal
    kind: input
    complete: false
    title: Feed too wet for the demo dryer
    summary: The demo dryer refuses a feed whose water fraction is above its limit.
```

The catalogue is validated before anything is registered: a document that fails the catalogue's
schema, names another namespace or a code outside it, or cannot be read, quarantines the package
with [`extension_invalid`](../messages/refusals.md#extension_invalid). Once registered, its codes
resolve like core ones:

<!-- snippet: cli -->
```console
$ openflowsheet explain demo.feed_too_wet
```

## Kinds in this release

A plugin cannot declare a `holdup_kind`: the holdup kinds are built in, and a package with one is refused with
[this error](../messages/refusals.md#holdup_kind_builtin_only) (ADR 0066 D3).

Thirteen kinds have a payload schema for plugins in this release: `message_entries`, `record_type`,
`correlation_form`, `data_source`, `attribute_kind`, `derived_quantity`, `kinetics_kind`,
`phase_family`, `revision_section`, `semantic_role`, `equipment_class`, `run_kind` and
`solver_route` (ADR 0061 installs
`record_type`, `correlation_form` and `data_source`; ADR 0062 the next five; ADR
0065 the next two; ADR 0066 the last two). A plugin descriptor of one of the first
four is registered as `core`, with one exception: a `record_type` whose payload has
`payload_schema: null` is `preview`; a `record_type` naming a `payload_schema` (`{package, path,
sha256}`) is `core`, and a `sha256` that is wrong, or names a file that cannot be read, quarantines
the package with [`extension_invalid`](../messages/refusals.md#extension_invalid) at
`/payload/payload_schema/sha256`. Registered `record_type` and `correlation_form` descriptors are
read by record validation. A plugin descriptor of one of the last nine must satisfy its payload
schema (a payload it refuses quarantines the package with
[`extension_invalid`](../messages/refusals.md#extension_invalid)) and is registered `preview` in
this release. One exception: a `derived_quantity` whose auxiliary point lists its phase
candidates, instead of `"method"`, is refused and quarantines the package with
[`construct_unavailable`](../messages/refusals.md#construct_unavailable). Every other kind has no
payload schema: its payload need only be an object, except that a `unit_model` payload must be a
valid version 2 unit manifest and a `property_method` payload's `max_components`, if given, must be
an integer of at least 1; otherwise the package is quarantined. These kinds are registered with the stability `preview`, and flagged
[`preview_kind`](../messages/notices.md#preview_kind) wherever it is used. That includes
`unit_model`, `property_method`, `connection_definition` (the plugin form of these three is the v2
form) and `functional_contributor` (listed, never passed to the assessment).

## Discovery, namespaces and quarantine

The registry is built once per process, at the start of a `LocalApplication` or at the first
message lookup, from the built-in tables and then from every distribution on the path that
declares an `openflowsheet.extensions` entry point, in the order of (distribution name, entry
point name). Installation order never matters.

**Namespaces.** Your namespace is your entry point's name and the first segment of every id and
code you register. Reserved: `openflowsheet`, `core`, `std`, `legacy`, `x`, `user`, and the first
segment of every built-in id (`syn001`, `c1`, `thermal`, `cost`, `lca`, `derived`, `pr-lib-v1`,
`component`, `assay`, `parameter_set`, ...).

**Quarantine.** A package is registered whole or not at all. A package with a problem is
quarantined with one typed reason, and the build continues: one plugin never stops the program
or another plugin.

| Problem | Code |
| --- | --- |
| two distributions declare the same namespace (both are quarantined; the same distribution name and version seen twice is not a conflict, two versions of one distribution quarantine both) | [`namespace_conflict`](../messages/refusals.md#namespace_conflict) |
| the namespace is reserved | [`reserved_namespace`](../messages/refusals.md#reserved_namespace) |
| the entry point does not import, or its callable raises | [`extension_load_failed`](../messages/refusals.md#extension_load_failed) |
| the document fails the schema, its `namespace` differs from the entry point's name, an id lacks the namespace prefix, one (kind, id, version) appears twice, a catalogue fails, a `record_type`'s `payload_schema.sha256` does not match its file, or a limitation code is unknown | [`extension_invalid`](../messages/refusals.md#extension_invalid) |
| a token names an unknown space, an unknown capability in a fixed space, or a malformed name | [`capability_unknown`](../messages/refusals.md#capability_unknown) |
| a token is reserved: any `legacy:` token, or an `x:` token provided outside your namespace | [`reserved_capability`](../messages/refusals.md#reserved_capability) |
| a file in `modules` cannot be read | [`self_hash_unavailable`](../messages/refusals.md#self_hash_unavailable) |

The reason of a quarantine is recorded in the registry's snapshot; no operation returns it in this
release. From Python:

<!-- snippet: python -->
```python
from openflowsheet.registry import default_registry

print(default_registry().snapshot()["quarantined"])
```

## Trust and the evidence flags

**Installing a distribution is the trust boundary.** Whoever can install a package into the
Python environment can already run code there, so every installed entry point is loaded. Trust in
the *results* is a matter of evidence, and it is flagged rather than enforced:

- A plugin's `status` counts up to `tested`. A declared `reviewed` or `released` counts only with a
  project attestation for exactly that id, version and pair of hashes; attestations cannot be
  recorded in this release, so every plugin descriptor has `effective_status` at most `tested`
  and `evidence_class` `unreviewed`.
- Every `unreviewed` descriptor that a result uses carries the notice
  [`extension_unreviewed`](../messages/notices.md#extension_unreviewed), and every `preview` one
  [`preview_kind`](../messages/notices.md#preview_kind). `check_admission` reports carry these
  notices, and so does the run evidence report (`artifacts/run-evidence.json`) of a version 2
  replay bundle; `list_capabilities` items carry the same facts as the fields `evidence_class` and
  `stability`.
- Evidence never moves an identity: `status` and the flags enter no hash.

## Listing installed plugins

`list_capabilities` pages the registry, built-in and installed alike, sorted by kind, id and
version, filtered by kind and id prefix. It is one operation on every transport: Python
(`LocalApplication.list_capabilities`), the CLI, HTTP (`GET /v1/capabilities`) and the MCP tool
`list_capabilities`. From the command line, without a project:

<!-- snippet: cli -->
```console
$ openflowsheet capabilities --prefix demo.
```

For the example this prints one item, `demo.messages`, with `entry_point` `demo`, `distribution`
`openflowsheet-demo-plugin`, `origin` `installed`, `effective_status` `tested`, `evidence_class`
`unreviewed` and `stability` `core`. `openflowsheet admission --unit U --method M` checks a pair
the same way (`check_admission`).

`openflowsheet explain` prints a `Docs:` link into the core site's message pages; for a plugin
code that link does not resolve (tracked under MSG).

## Selectability

A version 2 revision whose `materials.thermal_coordinate` is `h_mass` selects a plugin's unit
model by an instance's `model`, `{"id": "demo_units.pressure_drop", "version": "0.1.0"}`, and its
property method by `property_methods.default`. Version 1 revisions, and version 2 revisions on
the coordinate `T`, take built-in units and methods only.

The repository's second example,
[`examples/plugins/units/`](https://github.com/computational-chemical-engineering/openflowsheet/tree/main/examples/plugins/units),
registers one of each, and `tests/test_x01_plugin_selection.py` solves a flowsheet with them
between the standard (`std.*`) units:

- **`demo_units.pressure_drop`**, a unit model with an inlet, an outlet and a parameter `dp`. Its
  descriptor's payload is the unit manifest (ports, parameters, rows, reactivation rules), and its
  factory takes the instance's parameters in SI units and returns the unit: an object with
  `declare` and `contribute`, the two methods the compiler calls.
- **`demo_units.water`**, a property method. Its factory is a `Delegate`: the component record it
  admits, the function that builds the property provider, and the ideal-gas anchor.

From its unit:

<!-- snippet: file examples/plugins/units/src/openflowsheet_demo_units/pressure_drop.py -->
```python
def build(parameters: Mapping[str, float]) -> PressureDrop:
    """The descriptor's factory: the unit from the instance's parameters in SI."""
    return PressureDrop(parameters["dp"])
```

**Identity and replay.** A run records each selected extension with its version, `descriptor_sha256`
and `self_sha256`. A replay without the plugin is refused with
[`extension_unavailable`](../messages/refusals.md#extension_unavailable), and with other code or
another descriptor with [`extension_changed`](../messages/refusals.md#extension_changed). Two
conditions protect this record, and an extension that breaks one is refused with
[`factory_unavailable`](../messages/refusals.md#factory_unavailable): the factory's module is
listed in `modules`, and the digests a unit declares are those of its registered descriptor. **List
every other file the implementation imports from your package yourself**: only the factory's module
is checked, and a change to an unlisted helper leaves the identity unchanged.

**What is not covered.** The interfaces a unit or method is written against
(`openflowsheet.std`, `openflowsheet.units_v2`, `openflowsheet.methods`) are not frozen before
1.0; test a plugin against each release. The verifier recomputes the rows a unit declares and
the balances around it, not whether the rows are the right physics. The example runs one component
with no phase routing, reactions or energy ports; other features of the unit manifest are tested
with the built-in units only.

**A unit that integrates itself (co-simulation).** A unit for a
[run in time](runs-in-time.md) gives its states to the flowsheet's solver, which integrates them
together with all others and controls the error (model exchange). **Use this form if you can.** A unit whose program
must keep its own time steps declares `execution.class: cosimulation`, `stateful: true`, `modes: [dynamic]` and, in
`exchange`, the ports by which it receives values (`receives`, signal inlets) and gives flows (`gives`, energy ports).
Its class has a method `child()` that returns the program as a Python object with `start`, `advance`, `export_state`,
`restore` and `close`. What to know before you choose it:

- This version connects a child that is **written in Python**. It connects no FMU and no other program.
- A unit that integrates itself can give energy only, a heat duty or a power, and no material stream. A unit that must
  give material hands its states to the flowsheet's solver instead.
- A run has at most one such unit. The scenario gives its exchange step H in `exchanges`, and the run is a whole number
  of steps long.
- Between two exchanges each side holds the other's last values. The error is about proportional to H and **nothing
  controls it**: run again with H/2 to see its size.
- The flowsheet receives the **mean** flow over the step. Return what the child gave up during the step, divided by the
  step, and not the flow at the start of it: the program cannot see that difference, and energy is then lost.
- An event of the state that falls on an exchange, such as a level that reaches its limit just then, fires after it.
  The child sees the values from after that event one H later. A step in an input at that time comes before the exchange.
- The result is never `VERIFIED`: the program sees what is exchanged, not whether the child's own equations hold.
- **Checkpoints need the child's state.** `export_state()` returns, as bytes, everything the child needs to go on *bit
  for bit*: each number that a later `advance` reads and is not given, unrounded. `restore(bytes)` takes the place of
  `start` in a new object. The program stores the bytes and compares their hash; it cannot see that something is
  missing, and the resumed run would then differ from an uninterrupted one. Checkpoints are taken at exchanges only.
  To go on, the run reads the job's `exchange-record.json`, `exchange-records/part-*.json` and `exchange-records/state-*.bin`: all of
  them are needed.
- `export_state()` may return `None`. The run then has no checkpoints, says so
  (`cosimulation_state_not_exported`) and cannot be resumed. The same holds if it raises an error, whose words are then
  in the notice.
- The format of the bytes is yours. Use JSON or plain doubles and never `pickle`: a `restore` that can run code runs
  what is in the file. **Resume only from checkpoints and job files whose source you trust.**

**A revision never loads code.** It names ids in the registry, and the registry holds only what
installed distributions declare through the entry point. There is no separate switch: installing
a distribution that declares the entry point enables it, uninstalling it disables it. A package
that is importable but declares no entry point, or that is quarantined, is not in the registry, and
a revision that names a unit of it is refused with
[`model_unsupported`](../messages/refusals.md#model_unsupported).

Two built-in descriptors are listed and cannot be selected: the property method `pr-lib-v1`
([`factory_unavailable`](../messages/refusals.md#factory_unavailable)) and the unit model
`syn001.cascade` ([`model_unsupported`](../messages/refusals.md#model_unsupported)).
