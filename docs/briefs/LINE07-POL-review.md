# LINE07-POL-review: the reviewer pass on wp/POL (reviewer)

Design lane, `reviewer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md`. Advice only: write the
review file and commit it on wp/POL; edit no source or test. Never run `git stash`. Budget about 150k context; read by
`git diff`, `sed -n`, `grep -n`. Report 200-300 words.

## What to review

Branch `wp/POL` in `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/pol`, head 5945af0c, from main ad865028:
POL-1 (75b8dff0 `--diff`, `scripts/f0_diff.py`, `scripts/f0_anchors.py`, A0; 527f3d02 Amendment 1's two items alone;
9b2cf8a1) and POL-1b (71ae8ecd D4.4 identity members and M6 substitution, `benchmarks/f0/m6-identity.json`; eb666ef2
column maps; 5945af0c). Review `git diff ad865028..5945af0c -- scripts tests benchmarks/f0/*.schema.json` and the
generators' logic, not the JSON data files' contents.

## Against

ADR 0080 (`docs/adr/0080-pre-1.0-numerics-policy.md`): D2 (lines 77-92), D4 (107-224), D7.10-D7.11, D11's WO-POL-1
and WO-POL-2 rows, OQ-1 and OQ-2, Amendment 1 (474-496; its card is still open, so 527f3d02 and POL-1b-2's reliance on
item 1 must revert cleanly). Briefs `docs/briefs/LINE07-POL-1.md` and `LINE07-POL-1b.md`. Decisions POL-1-1 to POL-1-8,
POL-1b-1 to POL-1b-4 and findings F-1 to F-5 in `docs/POL_DECISIONS.md`.

## Questions

1. Can `--diff` return PASS or RE-PIN when D4 says INVESTIGATE or STOP (a kept-exact measure moved, an unexplained
   move, a discrete difference, a drift or anchor ratio above 1, a non-reproduced value, a sign-only zero)? Look for
   masks, defaults and exceptions that turn a failure into a pass, and for a relative-only comparison deciding RE-PIN.
2. D4.4 (POL-1b-2): is substituting only `implementation_sha256`, and only when M9's scan says an edited file feeds
   it, a correct and complete reading? POL-1-2 counts every file changed since the registry's commit as "edited": can
   that explain a move the commit did not cause?
3. The anchors: are τ_A and the column maps taken from registered, tested sources, not invented (POL-1-5, POL-1b-3)?
   **Ruling needed:** S11.A59 registers a 1e-7 relative tolerance on the TH-C1 efficiency; the test and now the anchor
   apply it to each of three state columns. Is that a valid anchor, or NO ANCHOR for those columns?
4. F-5: a run whose M6 key trail moves while its state does not is a STOP under POL-1-4. Is that right, given that a
   `compiler_sha256` move (D7.12, e.g. wp/RR's) moves structural digests without moving states?
5. Do the tests verify what they claim (each seeded fault runs both runs through the seam; the schema test)?

## Output

`docs/reviews/POL-review.md` on wp/POL: numbered findings, each must-fix, should-fix or note, with `file:line` and a
concrete failure scenario; the ruling on question 3. Commit it (named path, prefix `POL review:`). Report: counts per
class and each must-fix in one line.
