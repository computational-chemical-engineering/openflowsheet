# LINE07-X08-R: reviewer pass on wp/X08 (the VLLE decanter, W2, F5-WO2) with the X08 ruling round

Design lane, `reviewer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first). Review
and rule only: write one review file and commit it; no other edit; no push; no LLM session or billed call. **Never use
`git stash`.** Budget about 250k context: the range is large (186 files, +43k lines), so read diffs and logs by
`grep -n` and `sed -n` ranges, never whole, and sample where the logs point. Report at most 30 lines.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08`, HEAD 359cccf6 (tree clean),
range `git log --first-parent f7c7dc59..359cccf6` (342 commits; f7c7dc59 is the merge base with `main`; the two
`Merge wp/X08-F4C` and `Merge wp/X08-F5W1` commits are X08 work). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, cwd the worktree. No other
agent works on this tree.

Specification (read by section, `grep -n '^#'`):
- the registration `docs/derivations/X08-decanter-registration.md` (on wp/X08): §4 decanter, §5 tolerances, §6
  assertions X08.A1-A21, §12 work-order table;
- ADR 0064 (F5) and ADR 0065 (F6), sections Decisions and Exit tests; the W2 gate is E-F5-3, -4, -5, -10 and
  E-F6-4, -7, -9, -10, -13;
- the design rulings (on main, `/home/eajfpeters/Code/OpenFlowsheet/docs/derivations/`): `F6-X08-batch-rulings.md`
  (rulings 1-12), `F6-X08-ruling1-check.md`, `F6-X08-round2-rulings.md` .. `F6-X08-round5-rulings.md`,
  `F5-WO2b-design.md`; diagnosis `docs/design/X08-WO2-F2-diagnosis.md`.

Build logs (on wp/X08): `docs/X08_DECISIONS.md` (95 lines: the index, start here), `docs/F6_DECISIONS.md` sections
from line 2320 (X08-R3 .. X08-WO4), `docs/F5_DECISIONS.md` lines 1268-1843 (F5-WO2a .. F5-WO2b-5). Orchestrator
judgments: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_DECISIONS.md` lines 2200-2268 (`grep -n` by id).

## Facts established (orchestrator battery `x08-close` at 829d1741; log `~/.cache/line07/x08-close.log`)

- pytest 5765 passed, 47 skipped, 1 deselected, 7 xfailed (all strict), 0 failed; slice_e2e 8/8; F0 9/9;
  `compiler_sha256` cfbfa5a5, `registry_sha256` 26ea37e9. The battery took 6419 s; do not rerun it, spot-run tests.
- Coverage matrix 50 of 53 admitted cases VERIFIED (132 triples, 79 refused). The three misses (std.pump,
  std.flash, std.decanter on `composed.pr-c1-v1`, no liquid root) wait for the user's card `ofs-line07-prc1-liquid-2`;
  not yours to rule.
- Manifest `evidence/X08/829d1741.../manifest.json`, status `tested`, 16 limitations. X08.A: 24 met, 2 not met (A14
  kinetic heater, finding F5-W2d2-F2; A15 salt disappearance, F5-W2d-F1). E-F5-5 and E-F6-4's case half not met.
- Performance finding LINE07-X08-WO3a-F1: one public-route solve of the decanter case takes about 6.5 min.

## The question

Does wp/X08 implement the registration and the rulings faithfully, keep every legacy and released number, hash,
certificate, R0 and replay bitwise (F0, the surface suites), and do the tests test what they claim? Judge in
particular: `std.decanter` and the decanter case on the public route against X08.A20, A21 and the registered states;
the Rachford-Rice repair and termination (round 3 §1, round 4) and `within_tau_beta` (round 3 §2) against ADR 0064
D1; the delegated face of F5-WO2b (design note §2-§6) and its derivative checks; the coverage basis moves; each strict
xfail and not-met row (is it honest, and is the reason the real one); whether any check was relaxed, any case removed
or any denominator narrowed to pass. Spot-run what you doubt.

## Rulings required (each: adopt, change the code (name the work order), or amend the ADR or registration with clause text)

1. **X08-WO4 Q0-Q3** (`docs/F6_DECISIONS.md` on wp/X08 lines 3416-3476; brief `docs/briefs/LINE07-X08-WO4.md`):
   the public carrier of a native F5 failure, `AttemptRecord.observations`, the nearest valid result, the ambiguous
   class's code. Write the answers so that `docs/briefs/LINE07-X08-WO4.md` can be amended into X08-WO4-B (Parts A, B,
   C1-C5) from them alone.
2. **X08-R11-Q1 (a), (b)** (L2218, L2225; round 3 §3; X08-R11b at `docs/F6_DECISIONS.md` line 3044): closed by
   round 3 §3 and X08-R11b, or what is still open; whether card text 7-11 may now go on the ADR card, and its text.
3. **Finding LINE07-F5-WO2b3b-F1** (the coverage domain pre-check covers feed states only, not unit outlet states)
   and the two basis moves `wilson-ig-v2` vapour 390 -> 370 -> 360 K (LINE07-F5-WO2b3b-basis, -WO2b4-F1): a case
   moved inside the method's declared domain, or a relaxation? Is an outlet-state pre-check required before 0.7.0?
4. **The F5-WO2b items**, one line each: F5-WO2b-1-1..4, F5-WO2b-2-1..6, F5-WO2b-3a-0..4, DECISION F5-WO2b4-1, -2;
   the orchestrator's LINE07-F5-WO2b1-G2, -WO2b1-R4, -WO2b2-tm, -WO2b4-F2.
5. **The manifest's limitations[14]**, one line each: X08-WO3-1 (replay class "identical" read as S-5's criterion),
   X08-WO3-2..5, X08-WO2-1..3, F5-W4b-2, F5-W2d2-3, F6-W5b6b-3.
6. **The seven strict xfails and the not-met rows** (limitations[3], [6]-[12]): for each, merge with it named as a
   0.7 limitation, or a work order before the X08 merge.
7. **The older parked list.** For each: closed (cite the ruling or commit) or rule in one line. F6-W4b2-2, -4, -5;
   F6-W4b1-3, -5, -F2; registration findings F1-F10 (F3, F7 on the ADR card); F4-WO5-5; Q-F5-W1-1, F5-W1-7;
   F5-W2a-2, -3; F5-W2a2-6; F5-W2a4-1; F5-W2a5-5; the F5-W2a3 settle-DomainError choice; F5-W2b-F1, -F2; F5-W2c2-2,
   -F1..F3; F5-W2d-F1; F5-W2d2-F1..F3; F5-W4a-3, -F1, -F2; F5-W4b-2, -3, -5, -6, -F1; F4-WO5c-3; F6-W5b1b-F1;
   F6-W5b2b-F3; F6-CERT1-F2; F6-W5b3-5; LINE07-CERT1-CF3 (CF-3 amended); X08-R8-1, -2; X08-R10's FB-04 PR-water
   correction (LINE07-X08-R10-FB04).
8. **LINE07-X08-WO3a-F1** (6.5 min per decanter solve): acceptable for the merge, or a work order?

## Deliverable

`docs/reviews/X08-review.md` on wp/X08: findings F-n (must-fix / should-fix / note, `file:line`, the fix); rulings 1
to 8; a section **"ADR card texts"** listing every ADR 0064 / 0065 amendment or erratum the round notes and your
rulings put on the acceptance card (id, ADR section, clause text or the file and lines holding it); closing line
"X08 ready for the merge: yes / yes after must-fixes / no". Commit only that file on wp/X08, message
`X08: review and ruling round (reviewer, X08-R)`, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`.
