# LINE07-W3-RV-1: a refused reopen leaves the frozen openings in the model (reviewer M1) (Opus)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 120k context: read narrow (`grep -n`, `sed -n`). At the cap commit what is complete, write where you
stopped in `docs/W3_DECISIONS.md`, end. Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, head e17c49e4. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`. Do not push. Long runs through
`/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh`, logs under `~/.cache/line07/`. Do not touch
`.claude/worktrees/x08` (an engineer runs there) or `.claude/worktrees/w3-d41` (parked).

## Task

The W3 review (`docs/reviews/W3-review.md` on main, must-fix **M1**) answered D2-Q5 (rulings
`docs/derivations/W3-round1-rulings.md` lines 500-507 and 572) **yes**: when `_reopen` (`phase/contract.py:917-951`)
raises part way, `_restart_opening` (:954-975) returns terminal `CHECKPOINT_INCOMPATIBLE`, but the points already
reopened keep their new sets in `run.model` (`material/model.py:539-569`). Afterwards `certify` evaluates through
them (`verify/v2_certificate.py:321`, `self.e.solver_model.evaluate`, outside the `try` at :311-319, so a refusal
escapes untyped), `state_points` writes their sets beside an `x` of the frozen set (`application/v2_compiled_run.py:1638`),
and the `amount:` observation loop can read through the reopened routing. D2-Q5's registered default is the fix:
**restore the frozen openings before returning** the terminal decision (snapshot what `_reopen` changes: point sets,
dormant openings, routings, forms; restore on `DomainError`). One commit for the fix, one for the test.

Step 1 (fact, report it): does HR φ 0.01 on wp/W3 (without D4-1) reach this path and leave a point reopened? Use the
HR test in `tests/w3/test_row5_hr.py` with a temporary probe; remove it after.

## Acceptance (the orchestrator judges on these alone)

(1) A new test: a constructed or registered case where `_reopen` refuses after at least one point reopened; after the
run, every point's opening equals the frozen signature's, `certify` completes without an exception, and
`state_points`' sets match the frozen signature. Mutation: the restore removed, the test fails; recorded.
(2) `tests/w3 tests/f5 tests/f6 tests/x08` 0 failed with counts (base: w3 92p 14x, f5 371p 13x, f6 555p 2s 2x,
x08 18p); surface suites (`tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`) 0 failed
(base 2546p 28s). (3) F0 PASS (`scripts/corpus_identity.py --check`). (4) `coverage_matrix --check` 132/50/82, VERIFIED
rows byte-identical. (5) ruff check and format clean on touched files. No VERIFIED byte moves; no re-pin (a moved
value is a STOP, reported with the run and the value). Commits prefix `W3-RV-1:`, named paths, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log `## W3-RV-1` at the end of
`docs/W3_DECISIONS.md`.

## Out of scope

Reviewer S1 (restart point on the trial map: design lane), S2 and S3 (wp/W3-D4-1 and card B), the mypy errors.

## Report (200-300 words)

Step 1's fact; items (1) to (5) PASS/MISS with numbers; commits; decisions; findings.
