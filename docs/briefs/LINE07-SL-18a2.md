# LINE07-SL-18a2: composed methods provide `conn:mat-v1` (wp/F4), wp/F6 merges wp/F4, the held `std.json` lands

Build lane, `opus-engineer` (registry identity). **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md`
(read it first; it binds you). No push, no LLM session or billed call. **Never use `git stash`.** Budget about 150k
context; at the cap commit what is complete, write where you stopped in the package's decisions file, and end.
Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`.

## Facts established

SL-18a (`docs/F6_DECISIONS.md` section "F6-SL18a" on wp/F6, S18a-1..7 and STOP S18a-Q1) left wp/F6 at df6be293 and
held the `std.json` table on local branch `wp/F6-sl18a-std` (10155a56, parent acf63f3b). With it, ADR 0060 D5 step 1
refuses FB-04 `capability_missing(std.{feed,sink,turbine}, composed.iapws95-v1, conn:mat-v1)`; coverage matrix 33
triples, 0 admitted. Cause: F4-WO2-6 (`docs/F4_DECISIONS.md:53-59`) gave the four composed methods (`composed.iapws95-v1`,
`composed.coolprop-heos-v1`, `composed.pr-c1-v1`, `composed.wilson-ig-v2`) `vocab:` tokens only.

**Ruling S18a-Q1 (orchestrator, by the ADR text):** ADR 0060 D5 (`docs/adr/0060-*.md:197-200`): "a method provides
`conn:` tokens for every definition it supports". A composed method is written against `MaterialModel`, i.e. the
`mat-v1` definition (ADR 0062 D7), and E-F6-16 requires std.turbine with composed.iapws95-v1 on `mat-v1` to admit.
So each of the four composed methods provides `conn:mat-v1`, and nothing else new: **not** `conn:nTP-v1` (that would
admit legacy units on composed methods and change existing verdicts). Erratum to F4-WO2-6.

## Part 1 (worktree `.claude/worktrees/f4`, branch `wp/F4`, HEAD c4b42cb6)

Add `conn:mat-v1` to the four composed methods' `provides` at their source (generator `scripts/registry_builtin.py`
:222 reads it; find where the provides list is built), regenerate `methods.json`, `tables.sha256`, the registry
fixture and every pin with the committed generators (never by hand), log `DECISION F4-WO2-6a` (the erratum, with
this ruling's reason) and the old/new `registry_sha256` and descriptor hashes in `docs/F4_DECISIONS.md`. No legacy
byte moves; no numerics move. Tests: `tests/f4`, F1 registry tests, surface suites, F0.

## Part 2 (worktree `.claude/worktrees/f6`, branch `wp/F6`, HEAD df6be293)

`git merge --no-ff wp/F4` (D-S7 allows it). Expect conflicts only in the registry-table files; resolve as the union and
regenerate (`registry_builtin.py --write`, `--check`), as LINE07_DECISIONS "wp/F5 merges wp/F4; link c_15" did.
Message `F6: merge wp/F4 (F4-WO2-6a, conn:mat-v1) for SL-18a`.

## Part 3 (wp/F6)

`git cherry-pick 10155a56` (the `std.json` table; conflicts only in regenerated files: regenerate). Then: FB-04
admitted by `units_v2.binding.admit` with the std descriptors registered; coverage matrix regenerated, the admitted
count of the 33 std triples logged with the reason for every refusal left (each must follow from the declarations);
F1 table-set and descriptor-count pins, `test_admission_sides` and the other failing tests S18a's log names updated to
the new registry, each by reading, never by loosening an assertion. **R-1080**: `## R-1080` in
`docs/decision-register.md` for the new §6.6 root `F6-compiled-v1` (T05b spec §6.6, R-560's rule "a new root takes a
row in both" plus the register entry). D1's sentence in `docs/derivations/T05b-limitations-spec.md` naming
`T05b-phase-contract-v2` for every root: erratum in the same commit, "with the phase contract its row names"
(`T05b-v2`, `s01-default-v1`: v2; `F6-compiled-v1`: `F5-phase-contract-v3`); DECISION S18a-8, to the SL-20 review.
Delete the local branch `wp/F6-sl18a-std` once its commit is on wp/F6.

## Acceptance (judged on this alone)

1. wp/F4: four composed methods provide `conn:mat-v1`; `registry_builtin --check` clean; `tests/f4` + F1 registry
   tests + surface suites 0 failed; F0 PASS (nine checks).
2. wp/F6: merge and cherry-pick committed; `registry_builtin --check` and `coverage_matrix --check` clean; registry
   and coverage hashes logged; FB-04 `VERIFIED` through `application/v2_compiled_run.py` under `F6-compiled-v1`
   with the std descriptors registered (SL-18a's numbers within rounding: worst |r|/tol 1.819e-3, energy -1.455e-11 W
   vs tau_E 1.813491e-2 W); E-F6-3 still bitwise (A10's 1705/1705).
3. wp/F6: surface suites, `tests/test_x06_mcp_http.py`, `tests/test_t05b_literal.py`, `tests/f4 tests/f5 tests/f6`,
   F1 tests: 0 failed; served digest D_16 unchanged (if it moves, STOP); F0 PASS; ruff clean; both trees clean.

## Stops

As the rules; plus: a legacy descriptor's bytes or any existing legacy admission verdict moving; a std triple refused
for a reason the declarations do not give; F0 moving; the served digest moving.
