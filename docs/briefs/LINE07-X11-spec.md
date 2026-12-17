# LINE07-X11-spec: X11 rest (data fetchers, regression, estimation flagged as estimated), specifier pass

Design lane, `specifier`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first; note the
"Fast lane for literature numerics" rule and the user's wall-clock concern). Write the registration, any ADR amendment
text (Status: Proposed), the reference values and the work-order table only; no production code, no push, no billed
call, no network fetch from the repository's code paths (you may cite public documentation). Budget about 150k
context; at the cap commit what is complete, write where you stopped, end. Report at most 30 lines.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x11`, branch `wp/X11` (base: main d9afa91f). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. Commit named paths only, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`.

## Why

Card `ofs-line07-scope` B (the user, 2026-12-17) keeps "X11 rest: data fetchers, regression, estimation flagged as
estimated · F3, F4 · specifier" (`docs/roadmap/roadmap.md:96`) in 0.7.0. X11's full scope is ADR 0056 Amendment 1
(`docs/adr/0056-capability-extension-plan.md:76-93`, row :84; FB-07 `docs/USER_FEEDBACK.md:28`; R-926
`docs/decision-register.md:18305`, R-706 :13699). F3 (ADR 0061) built the core and names what it unblocks for X11 rest
(`docs/adr/0061-F3-component-data.md:616-619`). You decide X11 rest's 0.7 scope, semantics and tests.

## Facts (recon `docs/briefs/LINE07-X11-recon.md`, spot-checked by the orchestrator)

- F3 surface on main: provenance per entry ADR 0061 D4 :128-143 (`origin ⊆ {measured, computed, estimated,
  synthetic}`, `derivation: direct | fitted | generated`, `inputs` hashed, finding `fit_inputs_unhashed`); retrieval
  provenance :77; store D8 :233 (`src/openflowsheet/records/store.py:179` `RecordStore`); rights D11 :322
  (`records/rights.py:152,166`, `records/rights-register.json`); importers D12 :357 (`records/importers/legacy.py:174`
  `import_file(profile, data, *, registry)`, `records/importers/user_file.py`; registered sources legacy-yaml,
  user-file, ADR 0060:64); operations D13 :467-491: `search_records`, `get_record`, `register_record`,
  `validate_record`, `assess_rights` only (no `fetch`, no `fit`); service `application/records_service.py:162`.
- No HTTP client for data sources in `src/`; no NIST/PubChem/ThermoML/DIPPR/Joback/group-contribution code; no record
  with `origin: estimated` or `derivation: fitted` anywhere in `benchmarks/`, `data/` or fixtures. Fitting code exists
  only as the parameter-estimation study (`studies/estimation.py:39,440`, scipy `least_squares`).
- No CI network policy written anywhere; no recorded-response fixtures for external sources. Venv: CoolProp 8.0.0,
  scipy 1.15.3; `thermo`, `chemicals`, `pubchempy`, `rdkit` absent.
- Consumers in 0.7:
  - Seider VCM (wp/W3, `git show wp/W3:docs/derivations/W3-seider-vcm-registration.md`, around :118-133): its
    records' T_c, P_c, ω, c_p^0 coefficients are **derived** from CoolProp 8.0.0 reference EOSs (ω by its definition,
    c_p^0 by linear least squares of the EOS ideal-gas part at 240-800 K), "record flag `derived`, provenance naming
    the formula, none estimated", and it assigns "the records" to X11 rest ("the data path, flagged `derived`").
    Note: ADR 0061 D4 has no origin `derived`; the nearest is origin {computed} with derivation fitted/generated and
    hashed inputs. Reconcile this.
  - X17 (wp/X17, `docs/derivations/X17-registration.md` :44-52, :66-72; card `ofs-line07-x17-adr` open): needs V_c,
    dipole moments, a Lucas Q parameter as parameter-set entries; it defers "core record ids on component records and
    fetchers" to X11 **in 0.8**.
  - X09 (wp/X09): needs no X11 data (k_ij only as the PR pair `pr_kij`).
  - PrISMa (`docs/briefs/PrISMa-scoping.md:75-84`): no fitted isotherm model; a Langmuir fit only for uncertainty.
- The user (2026-12-16/17): development feels slow; weigh calendar time; literature numerics without a full
  derivation chain (fast lane); solver and property evaluation must not be wasteful.

## Deliverable

`docs/derivations/X11-registration.md` plus, if numbers are registered, `benchmarks/x11/reference.json` and its
generator with `--check`, in the style of X17's registration (`git show wp/X17:docs/derivations/X17-registration.md`).
Decide and register, each with its argument:

1. **Scope for 0.7.0**, the smallest coherent set a 0.7 user can use, judged against what Seider, X17, X09 and PrISMa
   actually need (above). Candidates: (a) a `fit` path that writes `derivation: fitted` entries with hashed inputs
   from a data table or another record (Seider's c_p^0 fit is the live case); (b) estimation by one named
   group-contribution method (e.g. Joback, cited to page), written with origin {estimated}, and refused outside its
   validity; (c) one web fetcher (NIST WebBook, PubChem or ThermoML) behind the importer interface with retrieval
   provenance and a rights row; (d) core record ids. State which go to 0.7, which to 0.8, with the reason; it is
   acceptable to register that fetchers wait for 0.8 if no 0.7 consumer needs them, but argue it.
2. **Semantics**: how `derived` (Seider) maps onto D4's origin/derivation vocabulary (no new origin value without an
   ADR 0061 amendment); how an estimated value is flagged at every surface where a user sees it (record view, stream
   table or solve report, MCP) and whether a solve that consumes an estimated value carries a finding; what `fit`
   records as identity (inputs, method, objective, residual statistics, validity range) so that two fits of the same
   data give one SHA.
3. **Operations**: any new D13 operation (`fit_record`, `estimate_record`, `fetch_record`) with right, HTTP route,
   request and response, all four transports (rule C1), audit rows; or none, with the reason.
4. **Offline and replay**: a fetcher (if in scope) must not run in CI against the network; how tests use recorded
   responses; how replay resolves a fetched record (by SHA from the store, never by re-fetching).
5. **References and tolerances**: per registered case, an independent reference (an analytic fit on synthetic data
   with a known answer; a cited literature worked example for the estimation method, page and example number; for
   Seider's c_p^0, the fit reproduced from the CoolProp ideal-gas part) and a tolerance argued from the source.
6. Any ADR amendment text (0061 most likely; 0019 if operations are added), Status: Proposed, for one card.

Work-order table: files, assertions, acceptance numbers, lane (Sonnet where mechanical). Register entries from
**R-1105** (wp/X09 proposed R-1092..R-1095, wp/X10G R-1096..R-1099, wp/X17 R-1100..R-1104). Log choices as
DECISION X11-S-<n> in a new `docs/X11_DECISIONS.md`.

## Acceptance (the orchestrator judges on these)

The registration committed on wp/X11 with numbered assertions; every assertion with an independent reference and a
tolerance argued from the source; the generator's `--check` passes (if numbers are registered); items 1-6 decided with
arguments; the `derived` reconciliation stated; a work-order table with acceptance numbers; register entries.

## Report (at most 30 lines)

Head SHA, files, the 0.7 scope in three lines, what goes to 0.8, assertions count, references cited, ADR amendments
proposed, work orders, open questions with defaults.
