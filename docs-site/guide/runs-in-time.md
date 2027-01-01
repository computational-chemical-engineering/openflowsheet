# Runs in time

A run in time starts from a flowsheet and a **scenario** and follows the amounts and energies held in its units as time
goes on. The units that hold something are described in [Units that run in time](generic-units.md#units-that-run-in-time).

## Submit a run

`submit_run` (Python, the command line, HTTP and MCP) with the run kind `transient`:

```json
{
  "run_kind": {"id": "transient"},
  "documents": {
    "revision": {"revision_id": "..."},
    "dynamic_scenario": {"document": {"scenario_format": "openflowsheet-dynamic-scenario-v1", "...": "..."}}
  },
  "idempotency_key": "run-1"
}
```

The only policy of the kind is its default, so `policy_id` can be left out. The scenario is given as the document
itself; the job's request then names it `{"artifact_id": ...}`, and you can send that to use it again. A request for
`validate` with the task `transient` checks the revision alone, without a scenario. The revision is a version 2 document:
one of version 1 is refused before there is a job, `unsupported` with
[`mode_unsupported`](../messages/refusals.md#mode_unsupported) in the detail.

The options are those of `transient-options.schema.json`, among them `rtol` (the relative tolerance of the local
error of a step, 1e-6 by default), `atol`, `h_max`, `max_steps` and `checkpoint_every`.

## The scenario

The scenario names its revision by the content hash (`content_sha256` in `list_revisions`). It says:

- `t0` and `t_end`, in seconds, and `record`: `"every_step"`, or `{"interval_s": ...}`;
- `initial_condition`: `steady_at_t0`, or `specified`: the fills of the units that hold something, and in `values` the
  other held variables, such as the integral of a controller (`lic~r[i]`);
- `inputs`: values that change in time, such as a step of a feed;
- `events` and `programs`: what happens when a quantity passes a value, see [Events](events.md);
- for a flowsheet written with steady units: a unit whose model has a dynamic one is replaced by it in the run
  (`std.flash` by `std.flash.dynamic`). `variant_parameters` gives the parameters that only the dynamic model has,
  `variants` names the model if there are several, and a unit in `quasi_steady` stays steady and holds nothing;
- `exchanges`, for a co-simulated unit: the time between two exchanges.

The repository's `examples/level-loop-revision.json` and `examples/level-loop-scenario.json` are a complete pair.

`get_artifact` serves the schemas, with a client that has only the tools too: `schema:dynamic-scenario`,
`schema:functional-program`, `schema:expression`, `schema:transient-options` and `schema:transient-result`. The
example in the first (pointer `/examples/0`, depth 12) has a step of an input and an event. It is of the flowsheet
`level-loop-revision.json`; for your own, put its `content_sha256` in `revision` and your ids in the targets.

A scenario that does not follow its schema, and times that cannot be, are refused at once with the place and the rule;
what needs the flowsheet to judge ends the job as `failed`, with the same detail. So does an option outside its range.

## The result

The job is `completed` when the run has come to its end or has stopped with a reason; that says nothing about whether
the result is right. `result.json` has `t_reached`, `end` (`null` at the horizon, else why the run stopped early),
the events, statistics, a ledger of amounts and energies, the checkpoints, the notices and a certificate. The values
against time are read with `get_trajectory`, in the next section.

A second part of the program, in the same job, reads the stored trajectory and writes the certificate. **With `record` as an interval it cannot
check the balances from step to step, and the run is `UNVERIFIED`** (`not_rechecked`, reason `steps_not_stored`);
record `every_step` when you need `VERIFIED`. `VERIFIED` is a check of the stated equations, not of the property
method, and it does not bound the error in time.

## Read the values

`get_trajectory` gives chosen quantities against time, in SI units. Every number is from a row that the run stored; the
operation makes none. Without variables it lists those there are, with their kind and unit. With `record` as an
interval, the stored rows between two steps are interpolated and a restart can lack its first row. On the command line:

```console
$ openflowsheet trajectory --project plant --job job-000001
$ openflowsheet trajectory --project plant --job job-000001 --variable 'drum~x[level]' --variable 'drum~x[p]'
$ openflowsheet trajectory --project plant --job job-000001 --variable 'drum~x[level]' --every --format csv --output level.csv
```

In Python, on the job of `examples/level-loop-scenario.json`:

```python
from pathlib import Path

from openflowsheet.application.local import LocalApplication

with LocalApplication.open(Path("plant")) as app:
    table = app.get_trajectory("job-000001", variables=["drum~x[level]", "drum~x[p]"])
    level, pressure = table.summary
    print(level["greatest"])  # the highest level and its time, s
    print(level["last"]["value"], pressure["last"]["value"])  # at the end
    for t, order, *values in table.rows:
        print(t, order, *values)
```

- `summary` has the first, last, least and greatest value of each variable with its time, over all stored rows of the
  time asked for, also when fewer rows are shown.
- At most `max_rows` rows are shown (200, or what you ask for up to 2000). The first and the last row, the extremes and
  the restarts are kept; `thinned` counts what had to be left out of these. `every` gives all rows, in pages.
- At a restart (a step of an input, an event with actions) there are two rows at one time: the state before it, and
  the state after it with `order` 0. An event without actions has no row; its time is in `result.json`.
- `t_from` and `t_to` choose the rows between two times. Between two stored rows there is none: a run takes long steps
  where little happens, so an interval can be empty.
- A job that is still running, or was cancelled, gives the rows written until then, with `complete` false.
  A run can stop before `t_end` and be `complete`: see `span[1]`, and `end` in `result.json`.

The values are not a verification; see the certificate. A run in time has no
[stream table](stream-table.md): that is made from the replay bundle of a steady run.

## Stop and go on

`cancel_job` stops a run; the rows written until then are kept. A job writes checkpoints as it goes (the option
`checkpoint_every` counts accepted steps). It writes one more at the step after an input or an event has made the
integrator start again. A run with fewer than `checkpoint_every` steps and no such change leaves no checkpoint. Give a `run_checkpoint` output of a job as `resume_from` of a new request
with the same revision, scenario, options and policy; the run goes on from there under the same program version. Else
the new job is accepted and then ends `failed` with
[`checkpoint_incompatible`](../messages/refusals.md#checkpoint_incompatible): after an update, start the run again.

The same request on the same machine with the same version gives the same result.

## Co-simulated units

A unit whose program keeps its own time steps takes part by exchanging values every step H; see
[A unit that integrates itself](plugins.md). Its result is never `VERIFIED`. An event that a quantity of the run sets off
exactly at an exchange reaches the unit one interval H later; an event that a change of an input sets off there comes
before the exchange. Such a run has checkpoints, at exchanges only, if the unit exports its
state.

## What is not there

- Of the units in the package, only `std.flash.dynamic` and `std.pid.dynamic` hold a state in time. There is no tank
  open to the air and no dynamic valve unit.
- A vessel that drains empty ends the run there
  ([`holdup_dormancy_unsupported`](../messages/refusals.md#holdup_dormancy_unsupported)). It is not refilled.
- A run in time cannot be packed into a replay bundle in this version. Its job keeps the trajectory and the record of
  its decisions; to repeat it, submit it again with a new `idempotency_key` (the same request
  with its key returns the job that ran).
- A gas that enters a full liquid too slowly to form a bubble within a quarter of the time to the next change ends the
  run: move the next change of an input later, or lengthen the run when no input changes before its end, or start with
  the gas in it.
- A run can end `time_step_refused` (`step_too_short`) in two known cases:
  - The state comes to where the property method has no answer, for example steam that is heated in a shut drum to
    22.0 MPa between 647 and 648 K, near its critical point. The results up to there hold; the reason should be `domain`.
  - At `rtol` 1e-8, a breakpoint 0.1 s before a phase disappears: no first step after that event is accepted. Without
    the breakpoint the run goes on, so leave out one that changes nothing, or move it.
