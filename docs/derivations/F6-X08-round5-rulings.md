# X08 design round 5: ruling (the public route admits record-defined components; HO in the change set)

Design lane (`architect`), 2026-12-08. Brief `docs/briefs/LINE07-X08-design-round5.md`. Read at `wp/X08` 6cf34660:
`application/validation.py` 515-620, `units_v2/binding.py` 118-126, 269-299, `application/v2_compiled_run.py`
213-239, 1385-1400, `records/lock.py` 72-127, `records/stack.py` 66-82, `revision_v2/lower.py` 113-142, 257-270,
`run/replay_v2.py` 114-140, `compile/structure_v2.py` 84-138, the call sites of `validate`, `select_solve_route`,
`v2_admission`; ADR 0062 D12; F2 WO6b-4; R-569; T08 release spec §5.7; registration §2, §4, §6; `## X08-WO3`. No
production code. Work orders: **X08-WO3a** (section 4), then X08-WO3 resumes (section 5).

## 1. Rulings

1. **Admission.** On D-S5's compiled branch only (a v2 revision `lower` refuses), when the caller holds the project's
   record stack, F2's context also knows each component the v1 bases do not, from its record in that stack, with the
   facts the run reads (DECISION S3-6), through one shared function. A record the stack lacks, or one that is not a
   component record, stays `component_unknown`. The lowered branch, the v1 `record_source` route, `component_basis` and
   `selectable_bases` are unchanged. **R-569 is neither narrowed nor reversed**; F2 decision WO6b-4 is narrowed
   (register R-1084, section 6). No frozen interface moves (plan §2.1's `Application.validate(revision_id, task)` keeps
   its signature; internal functions gain an optional keyword `records`), no schema, no served digest. **No ADR** and no
   card text: no ADR sentence is contradicted.
2. **HO.** The change set lists HO in `component_set`, last, in no substream and with no feed. HO is then absent from
   the problem: C = 2, the drum signature and A22's checks are unchanged. Zero-feed HO and a W-H-only set are rejected.
3. **Order.** X08-WO3a (Opus) closes row (a2) with `compiler_sha256` 276e03ae, `registry_sha256` 04e2648c and F0
   unmoved (no module it edits is hashed); X08-WO3 then resumes from its brief with the changes of section 5.

## 2. Argument

- **The fault** is two sources for one fact. The run reads a component's facts from its locked record (S3-6); F2's
  context reads the v1 basis its record's legacy file selects (WO6b-4): no row for the X08 file, none for a
  project-only record. A revision the run solves (step 0 (b): CONVERGED, VERIFIED) is refused before it. The fix makes
  admission read what the run reads, on the route that runs it.
- **Compiled branch only.** A revision that lowers runs on the v1 route, whose facts are `component_basis`'s (SYN-001's
  for a file no basis reads, hence R-569's `components_unsupported`). There `component_unknown` is the truth about the
  route that would run it; widening would trade today's refusal for a later one (bytes move, nothing becomes runnable).
  X08 never lowers: ADR 0062 D12 (a) needs a legacy provider, and its method is `cubic.pr-v1`.
- **Basis first.** A revision admitted today keeps its context object (no store read, no second F2 pass): its errors,
  notices and reports stay bitwise. A record is read only for a component the basis does not know.
- **R-569** governs the v1 `record_source` route and `pr-lib-v1`'s classification (U02: a `record_source` no basis reads
  selects SYN-001, so `components_unsupported`). Neither is touched; the compiled branch has no `record_source` and
  takes its method from the registry. **No ADR:** ADR 0062 D12 asks for a context "from the stores" and lowering that
  "stands without validate"; WO6b-4 left non-legacy records out because only the lowering consumed them then (F4
  unbuilt). That rationale has lapsed; a register entry narrows it.
- **Identity.** `COMPILER_MODULES` lists no `application/*` module and not `units_v2/binding.py`; `registry_sha256`
  hashes descriptors; F0's corpus is admitted today, so basis-first leaves it bitwise.
- **Rejected for Q1.** A basis row for the X08 file (per-case masses in `src`; moves `selectable_bases` and the served
  providers axis, R-288, R-568). Facts in the legacy index (moves `legacy_index.json`; misses project-only records).
  One widened context on both branches (moves lowered-branch refusals). Admitting a SHA without facts (F2's mass, charge
  and basis checks run blind). The lock in validation (`build_lock` adopts: a write inside a read). An ambient store.
- **Q2.** Method rows are per substream (`_material`: one `method_entry` per substream, `DataLock.resolved(...,
  members)`): with substreams (W, H), the PR model, its one k_ij pair (W–H 0.5, the patched route's), the stability
  layer and the RR see two components, and no port, point or row carries HO. So C = 2, the signature {FLUID, FLUID.2,
  FLUID.3} and A22's checks are unchanged; HO adds bytes of the new case only (revision id, `configuration_sha256`, the
  lock). WO3a (e) falsifies this (S = 2 on every call). Rejected: zero-feed HO (C = 3 everywhere, an absent RR slot:
  not §4's problem); a W-H-only set (moves `components.yaml` and the legacy index; W–H 0.5 in two records); relaxing
  D10's match (weakens an accepted check). HO last keeps W, H at positions 0, 1 wherever the order is read.

## 3. The design (X08-WO3a implements exactly this)

1. `units_v2/binding.py`. `record_component_facts(component_id, record) -> ComponentFacts`: today's `_facts` loop body
   moved verbatim (`record["amount_basis"]`; `molar_mass` through `convert_input_value(component_id, value, unit,
   "molar_mass", "molar_mass", "", None, {})` as `_si` does; `int(record.get("charge", 0))`).
   `with_record_components(context, revision, records) -> ValidationContext`: for each `component_set.components`
   entry, in revision order, whose `id` is not in `context.components`: `records.record(entry["record"])`; a
   `RecordStoreError` coded `data_unavailable` skips it (other errors propagate, as in `records/lock.py` `_resolved`);
   `record["record_type"] != "component"` skips it; else add `record_component_facts(id, record)`. Nothing added: return
   `context` itself; else `replace(context, components={**context.components, **added})`. Reads only (no `adopt`).
2. `application/v2_compiled_run.py` `_facts` calls `record_component_facts` (a no-op; the run's bytes are unchanged).
3. `application/validation.py`. `v2_admission(revision, records: StoreStack | None = None)`: bind `context =
   validation_context(revision)`; `errors, notices = v2_validate(revision, context)` and the `lower` attempt verbatim;
   at the top of `except LoweringError`: if `records` is not None, `widened = with_record_components(context, revision,
   records)`, and if `widened is not context`, `errors, notices = v2_validate(revision, widened)`; then today's code.
   `validate(..., records=None)`, keyword-only, passed to `_v2_stage` and through `_validate_optimization` to its inner
   `validate`. Docstrings state the rule and cite R-1084.
4. `application/revision_run.py`: `select_solve_route(document, *, surrogates=None, records=None)`;
   `_compiled(document, records=None)` calls `v2_admission(parsed, records)`. `application/admission.py`: the solve
   admission (the function holding :178 and :187) takes `records: StoreStack | None = None` for both calls.
5. **Callers** (every project-scoped admission of a stored revision passes that project's stack, beside `surrogates`):
   `revision_service.py:428` (commit), `validation_service.py:99, :102`, `job_service.py:468` and its solve-admission
   call, with `self._core.records`; `jobs/runner.py:738` with `self.context.record_stack()`;
   `structure_inspection.py:57` from its caller. Unchanged: `capabilities.py:417` (OQ-R5-3); `runner.py:1208`
   (optimize); the replay rerun (it does not admit; it reads `served_stack`).

## 4. Work order X08-WO3a (Opus; reviewer: the X08 package pass)

Base `wp/X08` 6cf34660. Commits: section 3.1-3.4; callers (3.5); tests; log (`docs/F6_DECISIONS.md` `## X08-WO3a`,
with section 5's §4 sentence in the registration). Tests in `tests/f6/test_record_admission.py`, on a project built as
step 0's probe built it (`api register_record` of the four identity projections of `benchmarks/x08/components.yaml`),
revision `decanter_revision()` with `cubic.pr-v1`, HO last and the `pr_kij` set.
- **T1** With the stack: `validate` READY_FOR_SIMULATION (SCHEMA-01 `V2_COMPILED_MESSAGE`), `select_solve_route`
  `v2_compiled`. Without: INVALID, message `component_unknown(H); component_unknown(HO); component_unknown(W)`
  exactly, no route. **T2** W's SHA one the stack lacks: `component_unknown(W)`. **T3** W's SHA the set's: the same.
- **T4** A v2 revision `lower` accepts with records H2O, N2 of `benchmarks/l01/components.yaml` (provider and convention
  by ADR 0050 D1): `v2_admission` with the stack equals it without, field by field. If none lowers, log `X08-WO3a-n`
  with `lower`'s refusal and drop T4 (b stays).
- **T5** Through the application service (commit, the validate operation, the solve admission to its route; no solve):
  READY, admitted, route `v2_compiled`.

Acceptance, judged on these alone:
- **a.** T1 to T5 pass; T1's message bitwise.
- **b.** Sweep: every JSON file under `benchmarks/` and `tests/` that `revision_v2.parse` accepts: `v2_admission` with
  `record_stack(None)` equals it without. Report N and each difference; one is admissible only for a compiled-branch
  document with a component the basis lacks and the stack holds (expected 0); any other is a STOP.
- **c.** Battery: `~/.cache/line07/x08-wo2d.sh` copied as `x08-wo3a.sh` (tag `x08-wo3a`, base 6cf34660), through
  `.claude/skills/line07/run.sh`: GATE `matrix=1` (standing), all else 0; pytest 0 failed (4986 passed plus the new
  tests); slice 8/8; matrix 26/55. An existing test that changes is admissible only in b's class, listed by node id.
- **d.** `compiler_sha256` 276e03ae and `registry_sha256` 04e2648c unmoved; F0 PASS bitwise; the surface suites pass
  and no served digest moves; `git diff --stat 6cf34660 -- src` names only section 3's files.
- **e.** Step 0's `premise.py` (HO last) on the checkout and the wheel: commit READY, solve CONVERGED and VERIFIED (only
  `phase_admissibility.feed#feed.spec` `not_applicable`). `probe_route.py` with the project's stack, wrapped:
  `ln_phi.shape[1]` on every `_rachford_rice` call and the composition length on every call of the stability layer's
  entry are all 2 (counts reported; a 3 is a STOP to the design lane). Log wall and CPU per solve, cProfile's top 10
  cumulative (checkout), and the largest relative outlet-amount difference from §4's table (measured; A22 gates it).
- A miss is a STOP to the design lane. Nothing above is tuned.

## 5. X08-WO3 resumes (its brief stays, with these changes)

- Base: X08-WO3a's head; C4's diff base becomes that head (still no `src` edit in X08-WO3).
- Step 0 again (at most 10k): (a2) must read yes; new row (d): each of the four X08 records is embedded in the case's
  v2 bundle (every source `permitted`, ADR 0061 D11), since the wheel's replay reads them from it (`served_stack`).
- Part A.1: `component_set` = W, H, HO in that order with their full SHAs (765dbd4e..., 6c56a69a..., d904f165...),
  `parameter_sets` = the `pr_kij` set (4b1ea5b2...); substreams and the feed name W and H only. A22's test also asserts
  HO is in no substream and has no feed entry, and every composition in the solution state names exactly W, H.
- C1 also reports the solve's wall time.
- Registration §4, after "with the W–H k_ij parameter set;" (applied verbatim by X08-WO3a): "The change set lists HO
  last in `component_set`, in no substream and with no feed, because the registered `pr_kij` set names it (ADR 0061
  D10); HO is absent from every port, point and row, so C = 2 (design round 5, ruling 2)."

## 6. Register entry (the orchestrator appends it on main when X08-WO3a is judged)

> **R-1084: on D-S5's compiled branch, F2's context knows a component by its record in the project's stack**
> (2026-12-08; design lane `architect`, X08 round 5 ruling 1; text: this file §1-§3; evidence: X08-WO3 step 0 at
> 6cf34660, INVALID `component_unknown(H); component_unknown(HO); component_unknown(W)` on wheel and checkout while
> `run_v2_compiled`, unpatched, is CONVERGED and VERIFIED; affected X08, F6 D-S5, F2 WO6b-4 (narrowed)). **Decision.**
> For a v2 revision `lower` refuses, a caller holding the project's record stack widens F2's context by each component
> the v1 bases lack, from its component record there, with the run's facts (S3-6, one function); absent or non-component
> records stay `component_unknown`; lowered branch, v1 `record_source` route, `component_basis`, `selectable_bases`
> unchanged; R-569 stands. **Rejected:** a basis row; facts in the legacy index; widening both branches; admitting
> without facts; the lock in validation; an ambient store.

## 7. Open questions (each with a default)

- **OQ-R5-1 (fact).** Why the public-route solve takes minutes (patched: seconds); WO3a (e) measures it, S = 2 rules
  out HO. Default: proceed, no bound; if the slice case exceeds a CI leg's budget, a performance item outside X08.
- **OQ-R5-2 (fact).** Where a basis knows a component, admission keeps its mass while the run reads the record's
  (pre-existing; equal for water, S3-6). Default: basis first; records alone after a sweep shows bitwise equality.
- **OQ-R5-3 (preference).** A draft's unit check (`capabilities.py:417`) gets no stack, so a record-defined draft still
  lists `component_unknown` in its hint; both outcomes refuse `revision_unsupported`. Default: unchanged in X08.
- **OQ-R5-4 (fact).** Validation builds no lock, so a change set without HO commits READY and fails at solve with the
  typed `parameter_set_component_missing`. Default: leave it; the lock's refusal is precise.
