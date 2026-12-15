# LINE07-RR-fix: the RR reviewer's fix round (opus-engineer)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md`. Worktree
`.claude/worktrees/rr`, branch `wp/RR`, head e53dceab. Read first: `docs/reviews/RR-review.md` there (the findings are
the task), then `docs/RR_DECISIONS.md` (RR1b-1 to RR1b-6 and the proof section) by `grep -n`. Budget **about 120k
context**; read by `sed -n` and `grep -n`. Never run a bare `git stash`. Do not push. Report 200-300 words.

## Ruling for finding 1

Codex RR-REV-1 (filed on main as `docs/derivations/RR-REV-1-codex.md` once answered; the orchestrator names it at
launch). Default, if the launch message says "default": **flat-first for π > S only when the flat step −ρ/d needs no
clipping at the held zeros; otherwise the original direction logic** (the reviewer's minimal correction). Do not
choose another variant yourself; if the ruling's variant fails a test below, stop and report.

## Task

1. Finding 1's edit as ruled, with finding 2 (`_rr_kkt` returns (False, inf) unless r is finite) and finding 8 (the
   docstring) in the **same commit**, and the `compiler_sha256` re-pin in that same commit (finding 7; ADR 0080
   D7.12: one line old -> new in `docs/RR_DECISIONS.md`).
2. Tests (finding 1's end-to-end near-duplicate π > S cases at δ = 1e-3, 1e-7, 1e-13: no refusal, KKT within the
   rule; finding 3: a direction-level fall-through case, a hold case with pre-hold rank < |F| and post-hold rank
   = |on|, one (4,2) operand; finding 4: count refusals in the drum PH test and assert 0). Re-measure the lstsq-call
   bound of `test_capped_operand_reaches_the_vertex` and set it from the measurement with the number logged.
   Use 3(π+S)εr at 40 digits for newly captured operands (finding 9).
3. Finding 5: count `_RRNotConvergedError` over `tests/f5 tests/x08 tests/f6` (expect 0, else list each with its
   test) and show the flash `records` equal before and after on those runs where the suites expose them.
4. Proof again: F5 cold RR calls and capped calls on Python and native (pilot/K1P 8d15e63c, as RR1b did); F5 and F1
   outcome, phase sets, VERIFIED, closure witnesses equal; the state bitwise against 52422b51 on both backends (a
   difference is a STOP: report it, never re-pin a state); suites `tests/f5 tests/x08 tests/f6
   tests/test_t03_phase*`, surface suites, F0, `tests/test_f1_builtin_identity.py`, `scripts/registry_builtin.py
   --check`; ruff and mypy on touched files. No timing sample (the orchestrator times F5 later on a quiet host).

## Acceptance (judged on this alone)

The must-fix closed as ruled with its tests; should-fixes 2 to 5 closed; finding 7's pin in the same commit; the
refusal census numbers; the proof list in task 4 all green, the F5 state bitwise.
