# LINE07-SL-18-R: design ruling on SL-18b's three stops (public v2 route, Q9.A4/A7 on a real run, S-4 usage)

Design lane, `architect`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first). Writes
no production code. Output: one committed design note `docs/design/LINE07-SL18-route-ruling.md` on `wp/F8`
(worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f8`, HEAD 90bb176b, clean), plus the work order(s)
that finish SL-18 (named files, exact behaviour, acceptance check), and a 200 to 300 word report. Do not push. Never
use `git stash`. Commit named paths, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`.

## Facts established (SL-18b, opus-engineer, `docs/F8_DECISIONS.md` :776-806 "SL-18b stop")

- Done on wp/F8 (20234efa, 93d49578, 90bb176b): D-S5 dispatch in `application/validation.py` `v2_admission`
  (`lowered | compiled | refused`; FB-04 `compiled`, validate `READY_FOR_SIMULATION`); `revision_run.run_v2_compiled_session`
  writes bundle v2 (manifest valid, lock and snapshot hashes equal, tamper fails: E-F8-2); `revision_replay._reproduce_v2`
  reruns through `served_stack`, `exact_replay`/`MATCH` on FB-04, also from a store with no record (E-F8-4 embedded);
  E-F8-6 usage non-empty and within `extensions_used`; FB-04 `changeset.json` hash equal. `tests/test_f8_v2_route.py`
  9 passed; battery 3916 passed; F0 9/9; no served digest moved.
- **Stop 1, public route.** `select_route` (`application/revision_run.py:209`) has no route for a `compiled`
  revision, so public `solve`/`submit_job` refuse FB-04 `revision_unsupported` after READY. A run record needs a
  route value: `schemas/run-result.schema.json` `solve_path` (:16, :67) and `job_records.SolvePath`
  (`application/job_records.py:41`, `Literal["revision_eo", "legacy_eo", "revision_coupled"]`) are a frozen enum;
  `orchestrator.policies` registers no default policy for a v2 route (the registered v2 policy is `F6-compiled-v1`,
  R-1080). Engineer's proposal: `solve_path` `v2_compiled`, default policy `F6-compiled-v1`, the enum addition
  registered as the next free surface link (served digests move; the `without_<pkg>` pattern in
  `tests/test_t08_w2_surface_digest.py`); the runner calls `run_v2_compiled_session` with `ServiceCore.records`.
  Slice Q8 (`docs/derivations/LINE07-slice.md:335`): the policy's public id follows the existing registered-policy
  pattern, logged as DECISION, listed on the merge card. The user (memory, 2026-11): outward interfaces may be
  redesigned now, via ADR, no shims.
- **Stop 2, Q9.A4/A7 on a real run** (`docs/roadmap/foundation-rulings.md:1252-1258`; ADR 0067 E-F8-7 :281). FB-04's
  `composed.iapws95-v1` is the `identity` delegate: `entries_read` is `()`, the s05 water record has no `entries`, so
  the real run's validation class is empty and an origin flip cannot change it. The `file`/`record` delegates
  (`composed.pr-c1-v1`, `wilson-ig-v2`, `coolprop-heos-v1`) refuse an edited record (`records_not_delegable`, ADR
  0063 D2). Current evidence: the test-only SHA-substituting double, DECISION F8-WO4-5 (`docs/F8_DECISIONS.md:699`).
  Options named: an entries-reading delegate that admits a non-committed record (X17 sources), or a ruling that the
  identity delegate's reads count, or that WO4-5's double is the registered evidence for the slice and the real-run
  form moves to a later package.
- **Stop 3, S-4's usage clause** (slice :219): the rerun's usage set must contain `composed.iapws95-v1`, `std.feed`,
  `std.turbine`, `std.sink`, `phase_set`, `zero_flow_form`. The route does not resolve `std.*`, `phase_set` or
  `zero_flow_form` through the registry, so they never appear in usage; SL-19's harness will fail S-4.

## Questions (answer each with a ruling, the rejected alternative and the reason)

1. The route value and policy default for a compiled run: the enum addition, its surface-link registration, ADR
   needed or not (and which ADR it amends), what moves (served digests, schema fixtures), and how admission step 3 and
   the runner reach `run_v2_compiled_session`.
2. What evidence satisfies Q9.A4 and Q9.A7 at the slice exit, and where the real-run form goes if not here.
3. S-4: should the compiled route resolve `std.*` units, `phase_set` and `zero_flow_form` through the registry so
   that they are recorded as used (what code, which identity moves), or is S-4's list wrong for the slice (an erratum
   to the slice doc, with reason)? Usage must stay a true record of resolution, never a declared list.

## Rejected already

Opening the route without a run-record route value (a placeholder `solve_path` would be a false record). Loosening
E-F8-6 or S-4 to pass. Building a `MaterialModel` on an edited committed record (ADR 0063 D2).

## Acceptance (judged on this)

The note answers 1-3 with rulings; each ruling names the files and the test that would catch its failure; the
follow-up work order(s) are complete enough for `opus-engineer` with no open choice except those listed as
DECISION-with-default; anything that needs the user (a public name, an ADR acceptance) is listed for the merge card.
