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
| `std.gibbs_reactor` | `duty` | `p_spec`, and one specification: the duty or the outlet temperature |
| `std.equilibrium_reactor` | `duty` | the same, and the reactions: one reaction set, named in `references` |
| `std.cstr` | `duty` | `volume`, `p_spec`, and one specification; one reaction set with `kinetics`, named in `references` |
| `std.pfr` | `duty` | `volume`, `p_spec`, `elements`, `thermal`, and one specification; one reaction set with `kinetics`, named in `references` |
| `std.component_separator` | `duty` | `split_top`, `p_top`, `p_bottom`, and its outlet specifications |
| `std.pid` | signals `pv`, `out` | `sp`, `out_min`, `out_max`, `action`, `law`, `gain` |

Two more units hold something in time. A steady solve refuses them; see [Units that run in time](#units-that-run-in-time).

| Unit | Ports besides material | You give |
| --- | --- | --- |
| `std.flash.dynamic` | `duty` | `volume`, `shape`, `inlet_pressure`, `dp_nominal`, and per outlet `vapor_` and `liquid_` a choice `outlet`, a `capacity` and an `opening` |
| `std.pid.dynamic` | signals `pv`, `out` | what `std.pid` takes, and `tau_i`, `pv_span`, `out_bias`; `tau_t` if it is not `tau_i` |

The two equilibrium reactors give an outlet at chemical and phase equilibrium. `std.gibbs_reactor` lets every
component form that the elements of its inlets allow; `std.equilibrium_reactor` lets only the reactions you name run,
so a component outside them passes unchanged. Both need `cubic.pr-v1` and, for each reacting component, a data record
with a standard entropy. No record of an installed package has one: register your own, or the nine of the repository's
`examples/reactor-records.json` with `register_record`, and name the digests that it returns in `component_set`
(`examples/README.md` has the few lines that do it). An equilibrium amount below about 2e-308 mol/s is
reported as zero with the notice `trace_underflow`. The repository's `examples/gibbs-reactor.changeset.json` and
`examples/equilibrium-reactor.changeset.json` are complete documents for the water-gas shift.

`std.cstr` is an ideally mixed tank whose reactions have rates: the `power_law` kinetics of the reaction set, per
volume of the reactor, driven by partial pressures, concentrations or fugacities. A `reversible` rate needs `fugacity`,
so that its rest is the equilibrium of the method. The tank holds one phase; two are refused
(`reaction_phase_ambiguous`). A reactor can have several steady states. Every result says so with the notice
`steady_state_not_unique_checked`; an `initialization_hint` on the outlet selects the start. See
`examples/stirred-tank-reactor.changeset.json`.

`std.pfr` is a plug-flow reactor at constant pressure with the same rate laws. `thermal` is `uniform_flux` (the duty is
spread evenly along the reactor; 0 is adiabatic) or `isothermal` (one temperature, the variable `x[t_reactor]`, and the duty that this needs).
`elements` (1 to 256) is the number of parts the reactor is divided into. It is never changed for you: the verification
repeats the calculation with two and four times as many elements, and the check `discretisation.<unit>` fails when
the outlet is not resolved to 1e-6. Its reason gives a number of elements to try. Where the three calculations agree but
the composition jumps within one element, it gives instead the element of the jump and how far an extent is from a finer
calculation, or it says that the reactor ignites at its outlet: more elements may not help there. For `isothermal`, the
check `isothermal.<unit>` ties `t_reactor` to the outlet's enthalpy. A single element that is too long for the reaction is refused
(`discretisation_unresolved`). See `examples/plug-flow-reactor.changeset.json`.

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
They accept only the component records of that basis. `search_records` with the key `H2O`, for example, finds several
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

## Units that run in time

This version has the first two models of units that hold material or a state in time. Submit them with `submit_run`,
run kind `transient`, with a scenario; see [Runs in time](runs-in-time.md). A steady solve of a flowsheet with such a
unit, and `validate` with the task `simulation`, answer
[`mode_unsupported`](../messages/refusals.md#mode_unsupported) with the unit's name; `validate` with the task
`transient` answers `READY_FOR_TRANSIENT` when the flowsheet can run in time. A request
names a run kind as `{"id": ..., "version": ...}`; the result of its job names it as the pair `[id, version]`. A quantity
outside its range below is refused in a run in time with
[`parameter_quantity_invalid`](../messages/refusals.md#parameter_quantity_invalid): in the revision, in
`variant_parameters`, in each value of an input's trajectory and in each number that an event sets. A value that a
program computes is known only in the run, and is not checked against the range.

**`std.flash.dynamic`** is a vertical drum of one volume. It holds the amounts of the components and the internal energy;
its pressure, temperature and phases follow from them. It is a variant of `std.flash`, with the same ports.

| Parameter | Kind or choice | Meaning |
| --- | --- | --- |
| `volume` | `volume`, above 0 | the volume of the contents |
| `shape` | `vertical` | the level is the liquid's part of the volume, 0 to 1 |
| `inlet_pressure` | `upstream`, `vessel` | `upstream`: the feed has its own pressure and is throttled at the inlet. `vessel`: the inlet stream has the drum's pressure, for a source that leaves the pressure open, as the outlet of another drum |
| `vapor_outlet`, `liquid_outlet` | `valve`, `valve_void`, `pump` | the law of the outlet's flow, below |
| `vapor_capacity`, `liquid_capacity` | `molar_flow`, 0 or more | the flow at opening 1 and the nominal pressure drop |
| `vapor_opening`, `liquid_opening` | `dimensionless`, 0 to 1 | the opening; a signal or an input can move it |
| `dp_nominal` | `pressure`, above 0 | the nominal pressure drop |

The flow of an outlet is opening times capacity times a factor: (P - P_out)/`dp_nominal` for `valve`; that times the
part of the volume that its phase fills for `valve_void`, so that the flow ends with the phase; 1 for `pump`. An outlet
without a phase, or with its valve shut, has a flow of exactly zero. The level is the variable `x[level]` and the
pressure `x[p]`; a signal can probe both.

**`std.pid.dynamic`** is a controller with limits. With the error e = `sp` - `pv` and its integral r in time, the output is
`out_bias` + K (e + r/`tau_i`), where K = `gain` (`out_max` - `out_min`)/`pv_span` for `reverse` and minus that for
`direct`. `law: p` leaves r out. At a limit the integral moves, with the time constant `tau_t`, to the value at which the
output without limits is u = limit + (`tau_t`/`tau_i`) K e. That is the limit itself only at e = 0, so the output does
not stay at the limit after the error has turned. `gain`, `tau_i`, `tau_t` and `pv_span`
are above 0, and `out_min` is below `out_max`.

The repository's `examples/level-loop-revision.json` and `examples/level-loop-scenario.json` are a complete pair of
documents: a steam drum with its level controller, and the scenario of a feed step in it; see
[Runs in time](runs-in-time.md).

## Templates

A committed version 2 revision can serve as a block in another one. An instance with the model id `template`
names that revision by its content hash (`content_sha256` in `list_revisions`) and says which inner ports and
parameters are visible outside. Inside a run, a unit `hx` of the instance `hot` is called `hot/hx`. Replaying
such a run needs the template revision in the project: the bundle names it and does not contain it.

## Recycles

A recycle needs a starting guess: give one connection of the loop an `initialization_hint` with values for its
state. A loop without one is refused. If the run does not converge from the hint, it is started again: first from the
state that the units of the loop give for that connection, then as a plant is started, with the recycle empty. The
empty start finds the answer of a loop whose recycle stops, such as a flash that evaporates all of its feed while its
liquid goes back. It does not use the values of the hint: a flowsheet with more than one steady state can then end at
another one than the hint meant, so check that the result is the state you want. Such a result has the notice
[`empty_start_used`](../messages/notices.md#empty_start_used), except in a flowsheet with a `std.cstr`. Where a flow
that reached zero stopped the first calculation and nothing else succeeded, the run is solved once more from its first
start with such flows kept at zero for a step. The same is done where a flash so close to the start of boiling or
condensing that it leaves out a trace of the second phase stopped it. That result has the notice
[`last_start_used`](../messages/notices.md#last_start_used). `near_threshold` on a point's stability check means that
the number of phases there is decided within the tolerance: the flash alone may find one phase less. A run that converges is checked by its certificate as
every other, from whichever start.

With a `std.cstr` in the loop, give the hint on the recycle, not on the mixed feed of the reactor, with the flows and
the temperature that you expect after the reaction. With the recycle empty the reactor ignites on its own feed and the
recycle fills from it. With the hint on the mixed feed the empty start does not help: it would leave the reactor
without a feed. The run can then converge or fail, and a small change of a value can decide which. A run that fails
says so with the notice [`steady_state_not_found`](../messages/notices.md#steady_state_not_found).

## What is not available

- A distillation column. Use the version 1 unit for it.
- The submission options `warm_start`, `check_tolerances` and `max_property_calls`. They are refused for these flowsheets.
- [Optimisation](optimisation.md) of these flowsheets. The [stream table](stream-table.md) with its energy summary is
  available for their steady runs; for a run in time there is [`get_trajectory`](runs-in-time.md#read-the-values).
- In the flowsheet document: phase assertions on a connection, rate laws written as an expression, kinetics of a kind
  other than `power_law`, and custom sections. Each is refused with
  [`construct_unavailable`](../messages/refusals.md#construct_unavailable). The events of a run in time do take
  expressions, in the scenario: see [Events](events.md).

The registry marks these units and methods `preview`, and each steady run says so with the notice
[`preview_kind`](../messages/notices.md#preview_kind). A `VERIFIED` run is numerical verification of the stated equations, as
everywhere in OpenFlowsheet. It is not validation of the property method.
