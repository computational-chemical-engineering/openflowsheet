# Reviewer brief: W3 (Seider VCM + row-5 panel), the single review pass

Design lane, `reviewer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Read narrow (`grep -n`, `sed -n`); about 200k context. Report at most 30 lines.

## What is under review

- `wp/W3` at **e17c49e4**, worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3` (read-only for you).
  Base on main: `git merge-base e17c49e4 main` (f7c7dc59). src diff: 63 files, +14 439 / −585 (largest:
  `registry/builtin/std.json`, `phase/multiphase.py`, `application/v2_compiled_run.py`, `material/model.py`,
  `verify/phase_check.py`, `units_v2/reactivation.py`, `phase/contract.py`, `verify/v2_certificate.py`,
  `methods/cubic_pr.py`).
- The parked **wp/W3-D4-1 at 54b6cfce** (worktree `.claude/worktrees/w3-d41`, 4 commits on e17c49e4, 10 files,
  +499 / −92): `Problem.trial_map`, the enthalpy-flow trial path. It merges only if the user's scope card
  `ofs-line07-w3-d4-scope` comes back A or C; review it now so the merge does not wait for a second pass.
- Authority: `docs/derivations/W3-cycle-start.md`, `W3-seider-vcm-registration.md`, `W3-row5-panel.md`,
  `W3-round1-rulings.md` (§8 route rules, §9 WO table, §10 gates, §12 Q-4, §13 round 2, §14 round 3, §15 round 4:
  §15.3-15.4 normative D4-1 design, §15.5 φ 0.001). Build log `docs/W3_DECISIONS.md` (sections from line 5; R1 from
  line 376). The orchestrator's judgements: `docs/LINE07_DECISIONS.md` on main, `grep -n "LINE07-W3"`.

## Measured (orchestrator's numbers)

Merged-head run of 4258f70a: w3 + f5 + x08 507 passed 24 xfailed 0 failed. wp/W3 e4d14463 post-merge: w3 92p 14x,
x08 18p, f5 371p 13x, f6 555p 2s 2x, surface 2546p 28s, F0 9/9, coverage 132/50/82. Every R1 WO judged PASS
(R1-1..R1-8, R1-3b, R1-4 continued, R1-5b, R1-5c, R1-6 revised, D2-1, D3-1b, D4-1). Known and not for you to fix:
31 mypy errors on wp/W3 (fixed after main merges in); 2 f6 skips from `importorskip("coverage_matrix")`
(X08's, order-dependent).

## Rule on each (one ruling per item: sound / must-fix / should-fix, with file:line)

1. **Phase logic.** The vanishing-slot conversion (R1-4 and R1-4 continued: `phase/contract.py` `blocked`,
   `numerics/newton.py` `NewtonResult` field; rulings §8, §14.1), the set-solve start over z's support (D3-1b,
   §14.1 row W3-D3-1b), the enthalpy-flow trial path (D4-1, §15.3-15.4). Do residual and Jacobian describe the same
   function at the same state on every path that changes the set or the trial point?
2. **The certificate.** R1-5b and R1-5c: the stability near flag reaches the certificate; the near limitation names
   the claimed quantity (§14.3). R1-5c keeps `TAU_TM` local (W3_DECISIONS line 885) as a verifier-independence
   guard: is that sound, or a duplicated constant that can drift?
3. Build decisions to rule: **W3-R1-4-4** (W3_DECISIONS line 790); **`amount:` from the blocked hook** (adc14b64,
   line 779-796); **W3-R1-8-1** (line 816); **R1-5b-F1, F2** (line 715; §14.3 D3-3 accepted F2 with words);
   **W3-D3-1b-F1** (line 872; decision R1-4-2 stays); **D4-1 decisions 1-4** (wp/W3-D4-1 `docs/W3_DECISIONS.md`
   last section: `getattr`, no carrier for a shared point h, and the rest).
4. **D2-Q5** (rulings line 505, 572): after the terminal `CHECKPOINT_INCOMPATIBLE` of a partial reopen, does
   anything evaluate or certify through the reopened points? A code-read fact.
5. The verification itself: do the w3 tests verify the registered criteria (gates §10, §13.6, §14.6, §15.8), or
   only reproduce self-generated outputs? Name any strict xfail that hides a pass and any re-pin not traced to a
   ruling.

## Deliverable

`docs/reviews/W3-review.md`: verdict (merge-ready yes / yes after must-fixes / no), must-fix, should-fix, one
ruling per item above, what the review did not establish. Commit it on **main** (docs-only, named path, message
`docs: W3 review`, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`). Do not edit wp/W3 or wp/W3-D4-1. Never
set `reviewed`. Targeted runs only (`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`,
cwd a W3 worktree, read-only); an X08 engineer is running in `.claude/worktrees/x08`: do not touch it.

## Out of scope

WO6 and W3-D4-2 (not built), the user's scope card choice, X08, style, the mypy errors.
