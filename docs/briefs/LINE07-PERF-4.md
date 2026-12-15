# LINE07-PERF-4: P1-4, one installation legacy store per process (sonnet-implementer)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 80k context: read by `sed -n` range and `grep -n`; never read a log, a sample file or a bundle whole.
Report 150-250 words.

Authority: card `ofs-line07-perf-gate` VERIFIED A. Design: `docs/derivations/PERF-plan.md` §5 "P1-4" (:321-335), §0
A4 (:24-26) and §2 (invariants I1-I8), with the one location change below (DECISION PERF-4-1).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/perf`, branch `wp/PERF` (check `git log -5`; PERF-2f
may have committed `PERF-2f:` commits on `benchmarks/perf/run.py`, `benchmarks/perf/protocol.json` and its own test;
if it is still running, do not touch those files). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.:scripts:tests OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1`. Commit named paths only,
prefix `PERF-4:`, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. DECISIONs in a new section `## PERF-4` of
`docs/PERF_DECISIONS.md` (append at the end with one `Edit`). Do not push. No timing-mode run. Long runs (more than
10 min) through `.claude/skills/line07/run.sh <name> <cmd>` in the background. K0d/K0e work in `.claude/worktrees/k0`:
do not touch it.

## Facts (at c1fce3d5)

- `src/openflowsheet/records/stack.py:34` `class LegacyStore`: fills an in-memory `RecordStore` from its loader at the
  first `store()` call under a lock; a loader exception leaves `_store` None (the next call retries: I5 holds).
- `src/openflowsheet/application/jobs/runner.py:149-150` imports `available_records`, `LegacyStore`; `:217`
  `LEGACY_STORE: Final = LegacyStore(available_records)`; its only user is `record_stack` at `:225`.
- `src/openflowsheet/run/replay_v2.py:42-43` imports; `:297-300` `installation_stack()` returns
  `StoreStack(RecordStore.in_memory(), LegacyStore(available_records))`: a fresh legacy store per call (759-802 ms
  each, plan §4). Its caller is `src/openflowsheet/application/revision_replay.py`.
- **Location change (why not `records/importers/legacy.py` as §5 says):** that file is the `implementation.modules`
  of the registered `legacy-yaml` data source (`src/openflowsheet/registry/builtin/records.json:128`,
  `scripts/registry_builtin.py:575`), so editing it moves that row's implementation digest and the registry digest.
  `records/stack.py` is hashed by no registry row and is not in `COMPILER_MODULES`
  (`compile/structure_v2.py:84`), and importing `records.importers.legacy` does not import `records.stack` (checked:
  no cycle). Neither `runner.py` nor `replay_v2.py` is in `COMPILER_MODULES`.
- The perf runner's `store` boundary (`benchmarks/perf/run.py:242`) is entered only when `LegacyStore._store is None`,
  so a replay that reuses a filled store shows no `store` boundary.

## Task

1. **Code (one commit).** In `records/stack.py`, after `class LegacyStore`: `INSTALLATION_LEGACY: Final =
   LegacyStore(available_records)` (import `available_records` from `openflowsheet.records.importers.legacy` at the
   top) with a one-line comment (ADR 0061 D8: the installation's records, one per process; PERF P1-4). `runner.py`
   drops its own `LEGACY_STORE` and uses `INSTALLATION_LEGACY` in `record_stack` (no alias, no re-export);
   `installation_stack()` uses `INSTALLATION_LEGACY`. Remove imports that become unused. No other `src/` change.
   Test helpers that build their own `LegacyStore(...)` stay as they are.
2. **Tests (one commit),** `tests/test_perf4_installation_store.py`: (a) `runner.record_stack(None).legacy is
   replay_v2.installation_stack().legacy is stack.INSTALLATION_LEGACY`; (b) two `installation_stack()` calls give
   distinct project stores over the same legacy store; (c) registering a record through the public surface (the
   API's record registration on an in-memory project; find the call used in `tests/test_f3_store.py`) leaves the
   legacy store's record set unchanged (the set of SHAs before equals after) and puts the record in the project
   store only; (d) a loader that raises once then succeeds: `LegacyStore.store()` raises the first time and fills
   the second (I5; use a local `LegacyStore` with a fake loader, not the shared one).
3. **Proof (recorded in the DECISION section).**
   - `scripts/registry_builtin.py --check` clean (no registry digest moves); `compiler_sha256` unchanged by
     construction (state it).
   - A count-mode run of `benchmarks/perf/run.py` on F1 all kinds (cold, then replay in the same process, as the
     protocol orders them) at your head, `--out` a scratch dir outside the evidence tree, judged with
     `run.py --identity` against `evidence/PERF/3e5620f198fc/count-run3/samples.jsonl`: `differing=-` (the line's
     only other tokens must equal count-run3's own baseline line, `run.py --identity` on count-run3 alone:
     `absent_samples=1 ... pins=F5D:cold`, since F5D is not run). Record the F1 replay sample's `store` boundary at
     c1fce3d5 (count-run3's F1 replay row) and at your head (expected: entered at c1fce3d5, absent at the head).
   - `pytest tests/test_k05_replay.py tests/test_f8_replay_v2.py tests/test_f8_v2_route.py tests/test_f3_store.py
     tests/test_f3_legacy.py` plus your test: green, and every test in that set that passed at c1fce3d5 still passes.
   - Surface suites and F0 (`scripts/corpus_identity.py --check`), as PERF-3 ran them (find the command in
     `docs/PERF_DECISIONS.md` "## PERF-3"), through run.sh.
   - ruff check, ruff format --check and mypy clean on the touched `src/` files and your test.

## Rejected (do not reopen)

A cache on the public route beyond the existing shared instance; invalidation or reload logic; a re-export alias of
the old name; moving the instance into `records/importers/legacy.py` (moves the `legacy-yaml` row's digest); changing
test helpers in this WO.

## Acceptance

One shared legacy store for `record_stack` and `installation_stack`; the four tests pass; registry check clean; F1
identity `differing=-` against count-run3 with the replay sample's store boundary gone at the head; the replay and
store tests, surface suites and F0 green; lint clean.

Stops (report, do not choose): any digest moves (x, certificate, checks, structural, registry, `compiler_sha256`);
a test that passed at c1fce3d5 fails; the legacy store's record set changes after a registration; an import cycle.

## Report (150-250 words)

Commits; the location and why; the store boundary before and after; the identity result; registry check; tests,
surface and F0; anything for the reviewer. No manifest in this WO (PERF-6 writes the P1 manifest).
