# Generic units (`std.*`)

The [unit catalogue](units.md) lists units that are each tied to one property basis. The generic units,
`std.*`, are not: one `std.turbine` works on water, on an ideal or a cubic mixture, and the solver finds
which phases are present. They are used in a **version 2** flowsheet document. This page says how such a
document differs, what the units are, and what is not available.

## What is different in a version 2 document

| Topic | Version 1 (`syn001.*`, `c1.*`, `thermal.*`) | Version 2 (`std.*`) |
| --- | --- | --- |
| Property method | follows from `component_set.record_source` | named in `property_methods.default` |
| Components | names the basis knows | each names its data record by content hash (`search_records` finds it) |
| Stream state | mostly temperature and pressure | molar flows, specific enthalpy and pressure; `materials.definitions` describes the stream type |
| Phases | declared per stream | never declared; each run finds them and the verifier tests them again |
| Solve policy | `T06-revision-v2` under `default` | `F6-compiled-v1` under `default`; a version 1 policy is refused |
| Replay bundle | v1 | v2, with the data lock and the records your rights allow |

`commit_change`, `validate`, `solve`, `submit_job` and `reproduce` take both. `validate` checks a version 2
document at the compiler's admission: it reports one check, `SCHEMA-01`, and no count of degrees of freedom.

## The units

| Unit | Ports besides material | You give |
| --- | --- | --- |
| `std.feed` | | `t_spec`, `p_spec`; the flows are specifications on its stream |
| `std.sink` | | nothing |
| `std.mixer` | | nothing |
| `std.splitter` | | `split_fraction` |
| `std.valve` | | `p_spec` |
| `std.heater` | `duty` | `pressure_drop`, and one specification: the duty, the outlet temperature or its vapour fraction |
| `std.pump` | `work` | `p_spec`, `eta`, `work_model` |
| `std.compressor`, `std.turbine` | `work` | `p_spec`, `eta` |
| `std.flash` | `duty` | `pressure_drop`, and one specification |
| `std.decanter` | `duty` | `pressure_drop`, and one specification; outlets `vapor`, `light`, `heavy` |
| `std.conversion_reactor` | `duty` | `key`, `conversion`, `p_spec`, and one specification |
| `std.component_separator` | `duty` | `split_top`, `p_top`, `p_bottom`, and its outlet specifications |
| `std.pid` | signals `pv`, `out` | `sp`, `out_min`, `out_max`, `action`, `law`, `gain` |

`list_models` does not list these units. The registry does, and it also says whether a unit goes with a method:

```bash
openflowsheet capabilities --kind unit_model --prefix std.
openflowsheet admission --unit std.pump --method composed.pr-c1-v1
```

The second command answers `"admitted":false` with the reason `liquid_components_excluded`: that method cannot
form the liquid a pump needs.

## Property methods

| Method | For |
| --- | --- |
| `cubic.pr-v1` | mixtures with Peng–Robinson in vapour and liquid; component data from records |
| `composed.wilson-ig-v2` | methanol, ethanol, water: the Wilson liquid with an ideal-gas vapour |
| `composed.iapws95-v1` | pure water |
| `composed.coolprop-heos-v1` | one pure fluid; needs the `coolprop` extra |
| `composed.pr-c1-v1` | the ammonia-loop gases; no unit that needs a liquid feed |

The four `composed.*` methods compute what the [property basis](property-bases.md) of the same name computes, and the
limits given there hold here too.
They accept only the component records of that basis. `search_records` with the key `H2O`, for example, finds four
records of water; `composed.iapws95-v1` takes the one whose source is `legacy.s05`. Another one ends in the refusal
[`records_not_delegable`](../messages/refusals.md#records_not_delegable).

## Connections that carry no material

- An **energy connection** (`kind: energy`, definition `heat-v1` or `work-v1`) joins two duty ports or two
  work ports. Its value `<id>~Q` or `<id>~W` is positive from the `from` unit to the `to` unit. A specification
  can fix it with the target `{"energy": "<id>"}`. The certificate's row `heat_direction` fails when the whole
  giving side is colder than the whole receiving side. It does **not** see a temperature cross inside an
  exchanger: a run whose cold outlet is warmer than the hot inlet can be `VERIFIED`. Compare the end temperatures yourself.
- A **signal** (`kind: signal`) carries a value from a probe, for example a stream's temperature, to a
  specification or to a unit's parameter.

**Controllers.** `std.pid` measures a value through a signal at `pv` and moves a specification or a parameter through a
signal from `out`, until `pv` is at `sp` or `out` is at a limit. `sp` has the quantity kind of `pv`; `out_min` and `out_max`
have that of `out` ([`parameter_quantity_invalid`](../messages/refusals.md#parameter_quantity_invalid) otherwise). At steady
state only the law `pi` is available. When you only need a target value, specify it directly, for example an outlet temperature.

## Templates

A committed version 2 revision can serve as a block in another one. An instance with the model id `template`
names that revision by its content hash (`content_sha256` in `list_revisions`) and says which inner ports and
parameters are visible outside. Inside a run, a unit `hx` of the instance `hot` is called `hot/hx`. Replaying
such a run needs the template revision in the project: the bundle names it and does not contain it.

## Recycles

A recycle needs a starting guess: give one connection of the loop an `initialization_hint` with values for its
state. A loop without one is refused.

## What is not available

- Dynamics: every `std.*` unit runs in steady mode only.
- A distillation column or a kinetic reactor. Use the version 1 units for those.
- The energy summary and [optimisation](optimisation.md) for these runs. The [stream table](stream-table.md) gives the
  temperatures and phases; the bundle's `solution-state.json` holds enthalpies.
- Phase assertions on a connection, expressions, kinetics in reaction sets, and custom sections. Each is refused
  with [`construct_unavailable`](../messages/refusals.md#construct_unavailable).

The registry marks these units and methods `preview`, and each run says so with the notice
[`preview_kind`](../messages/notices.md#preview_kind). A `VERIFIED` run is numerical verification of the stated equations, as
everywhere in OpenFlowsheet. It is not validation of the property method.
