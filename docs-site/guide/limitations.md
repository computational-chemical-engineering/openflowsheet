# Limitations and support

**Unlisted is unsupported.** The authoritative envelope is the repository's
[support matrix](https://github.com/computational-chemical-engineering/openflowsheet/blob/main/docs/support-matrix.md), generated from the registered envelope with the
evidence for every row (a test, a manifest check or a document). This page states its substance in
plain words.

Each code below links to its explanation in [Messages](../messages/index.md), and each limitation
row of the support matrix has its own section in [Limitations](../messages/limitations.md).

## Supported

- **Property bases:** the five of [Property bases](property-bases.md), each within its domain; in a version 2
  document, the property methods of [Generic units](generic-units.md#property-methods).
- **Units:** the models of the [unit catalogue](units.md), each on the bases listed there, and the `std.*` units,
  each on the methods it is admitted with, the four [reactors](generic-units.md#the-units) among them.
- **Runs in time:** the run kind `transient` of `submit_run` ([Runs in time](runs-in-time.md)), for flowsheets with
  `std.flash.dynamic` or `std.pid.dynamic`, and with at most one [co-simulated unit](plugins.md) of a plugin.
- **Topologies:** acyclic flowsheets; recycles (single, nested, high-gain) by tearing with
  Newton on the tear variables, or merged into one equation-oriented region (the Anderson recycle
  and its restart are library-only: no policy the application offers requests them);
  cross-unit specifications; exact zero flows. More than one loop or region per plan is not
  exercised by a registered case.
- **Solve policies:** `T06-revision-v2` (the default for revision solves), `F6-compiled-v1` (the default for
  flowsheets of generic units), `T04-W12`, and by
  explicit id `T08-warm-v1`, `RRC-revision-v1` ([Revision continuation](revision-continuation.md)) and
  the experimental `T08-ptc-v1`. A run in time has one policy, its `default`.
- **Interfaces:** Python, CLI, HTTP and MCP, as in [Interfaces](interfaces.md).
- **Platforms:** Linux x86-64 and aarch64, Python 3.13, with the pinned dependency set. Windows
  x86-64 and macOS arm64 run the same CI checks, with the limits under
  [Windows](../getting-started/install.md#windows) and [macOS](../getting-started/install.md#macos).

## Not supported, and how each is refused

| Request | What happens |
| --- | --- |
| A property method other than the selectable bases | a version 1 document has no property-method member; a version 2 document names one, and a method the registry does not hold is refused; another provider's components are [`components_unsupported`](../messages/refusals.md#components_unsupported) |
| A `std.*` unit with a method it is not admitted with | refused before the solve, with the reason, for example [`liquid_components_excluded`](../messages/refusals.md#liquid_components_excluded) |
| A model not in the registry, or on a basis it does not bind on | [`model_unsupported(<id>)`](../messages/refusals.md#model_unsupported) at binding, with the bases it does support |
| A state outside a basis's domain | [`INITIALIZATION_FAILED`](../messages/outcomes.md#INITIALIZATION_FAILED), or `invalid_trial_state` inside a solve; never extrapolated |
| Optimisation (`validate` with `task: optimization`, the `optimize` job) without the audited `nlp` environment (built for Linux x86-64, Linux aarch64, macOS arm64 and Windows x86-64) | [`unsupported`](../messages/api-errors.md#unsupported) ([`nlp_solver_unavailable`](../messages/refusals.md#nlp_solver_unavailable)); the library returns an `UNSUPPORTED` report |
| Optimisation of a coupled (torn) flowsheet, of `std.*` units or of a `legacy_eo` document | `UNSUPPORTED` ([`OPTIMIZATION_ROUTE_UNAVAILABLE`](../messages/refusals.md#OPTIMIZATION_ROUTE_UNAVAILABLE)) |
| A change with `task: optimization` (`commit_change`, `preview_change`) | [`task_unsupported(optimization)`](../messages/refusals.md#task_unsupported) |
| Time-varying specifications in a revision or a steady solve | a time member or a profile value in a revision is a schema refusal ([`SCHEMA-01`](../messages/checks.md#SCHEMA-01) INVALID); what changes in time goes in the `dynamic_scenario` of a [run in time](runs-in-time.md) |
| Gauge pressure, unregistered unit spellings | refused at validation |
| Second derivatives through the property callback | reported absent; never zeros |
| A specification pairing other than one freed column per promoted target | [`UNSUPPORTED_RANK_STRUCTURE`](../messages/outcomes.md#UNSUPPORTED_RANK_STRUCTURE) at plan construction |
| Container or installer artifacts, container replay | not provided |

## Known limitations worth knowing first

- A version 2 flowsheet computes one `mixed` substream per stream, with the same id everywhere, no attributes, no group
  basis, no adsorbed phase and amounts in mol. Any other is refused
  [`construct_unavailable`](../messages/refusals.md#construct_unavailable). **Version 0.8.0 did not refuse all of
  these:** a substream of kind `solid` was computed as a fluid and could end [`VERIFIED`](../messages/statuses.md#VERIFIED), and a group basis without fast
  reactions, whose groups are not the components, could give wrong numbers, with a certificate that ends [`FAILED`](../messages/statuses.md#FAILED). Check a document run with 0.8.0:
  in the material definitions that its streams name, look for a substream `kind` other than `mixed` and for `groups` in
  `conserved_basis` (changelog).
- A [`VERIFIED`](../messages/statuses.md#VERIFIED) certificate certifies residuals at registered tolerances; the solution-error bound
  is recorded, not promised. Energy checks share the property provider with the solver.
- Trace flows in a recycle with very little purge, in 0.8.0 and in this version: where a recycle returns all but a
  thousandth or less of its flow, the flow of a component that is present only as a trace, and that reacts, can be
  wrong although the result is [`VERIFIED`](../messages/statuses.md#VERIFIED). Each equation is solved to its
  tolerance, and such a loop multiplies what is left of it. In the cases measured, a `std.cstr` with its outlet
  returned, the error was at most 1.7e-7 mol/s with a purge of 1/1000 and 2.6e-6 mol/s with a purge of 1/10 000; an
  estimate of its limit is 1e-9 mol/s divided by the purge. Where less than about 1e-9 mol/s of the component is fed,
  the result can be many times the true flow (29 times in one case). Nothing in the result
  or its certificate shows it, and the component's balance over the plant closes. If such a trace matters, solve again
  with the flows of the result as the `initialization_hint` of the recycle and compare the trace; if it changed, use
  the second result. In the 57 wrong cases where this was tried, the second result was right.
- Bitwise reproduction is reported, never promised across platforms.
- Pseudo-transient continuation (`T08-ptc-v1`) is experimental.
- The `thermal.*` units take declared stream regimes; they do not discover them (the `std.*` units do), and a closure in another
  regime is refused [`phase_regime_mismatch`](../messages/refusals.md#phase_regime_mismatch). A dormant single-phase thermal outlet certifies
  [`UNVERIFIED`](../messages/statuses.md#UNVERIFIED) (rank-deficient).
- Runs in time: the certificate does not bound the error in time, a run cannot be packed into a replay bundle, and a
  vessel that drains empty ends the run ([`L-TX-1`](../messages/limitations.md#L-TX-1) to
  [`L-TX-8`](../messages/limitations.md#L-TX-8)).
- The `std.*` reactors: the two equilibrium reactors and `reversible` rates need component records with a standard
  entropy, and the package has none; no solid phase; other steady states are not searched for; a cooled `std.pfr` close
  to the point where cooling just takes away the heat of reaction can be reported with that steady profile although the
  real one ignites or goes out ([`L-X13-1`](../messages/limitations.md#L-X13-1) to [`L-X13-4`](../messages/limitations.md#L-X13-4)).
- A `simulation` job cannot be resumed ([`L-F7-2`](../messages/limitations.md#L-F7-2)).
- The column: see [Distillation column](column.md#what-the-column-does-not-do).
- Cancellation is not cooperative inside the verifier.
- Optimisation holds phase and assessment regimes per start and verifies local stationarity only;
  its boundary, zero-flow and robustness limits are in
  [Optimising a revision](optimisation.md#declared-limitations).
- Transport properties (`mu`, `lambda`, gas `D_ms` in the stream table, off by default): pure fluids from CoolProp's
  reference correlations and dilute-gas kinetic theory; no dense-gas or liquid mixture, no liquid diffusivity, no
  validation against experiment (changelog, X17).
- Agent evidence: one pinned model and configuration, over MCP only, not out of sample, and none for the operations
  that 0.7 and 0.8 added.

## Verification, validation, optimality

| | Status |
| --- | --- |
| Numerical verification | established against independent references (for example the SYN-001 oracle against 20-digit reference values) and by blind comparison on four shared distillation cases, to about one part in a million: BioSTEAM agrees on all four, IDAES on three and DWSIM on two (the other runs gave no result that could be compared) — these programs share the equations, so this is verification |
| Empirical validation | the Wilson basis against measured vapour–liquid equilibrium (within its bands; methanol's liquid enthalpy and heat capacity not within band); IAPWS-95 and CoolProp carry their own published validation; the ammonia loop, its reactor, the `std.*` reactors, the units that run in time and every SYN-001 result are **not** empirically validated |
| Optimality | **not** established |

The checks are automated, and AI agents wrote most of the code and the checks.

What each work package has and has not shown is recorded in its evidence manifest
([`evidence/`](https://github.com/computational-chemical-engineering/openflowsheet/tree/main/evidence)).
