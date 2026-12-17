# LINE07-X09-R1: one hot-side start fix for X09's reactor box (card ofs-line07-x09-n7, A)

Lane: design (`architect`), one pass. Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md`. **Do not
spawn sub-agents yourself.** Write no production code. Output: an amendment section appended to
`docs/design/X09-reactor-start.md` ("§8 Amendment R1: hot-side fallback") in the worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x09` (branch `wp/X09`, head **c30df860**), committed alone
(trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`, `Claude-Session:
https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`). No push. Never use `git stash`. Probes allowed (reactor
environment as in the design note; serial, at most a few minutes of CPU each; another engineer runs on the machine).

## The user's decision (card `ofs-line07-x09-n7`, signed A, VERIFIED)

"X09 gets one more hot-side start round: the design lane picks one fix (fall back to the v3-direct start S1 where the
continuation start fails its certificate, or a round-2 trigger after the continuation start), one work order
implements it, and the reactor box job runs again (two full runs); W1 or W2 is selected by the unchanged section 6
rule, else X09 closes as in B." The selection rule and the certificate threshold do not change (no relaxed check).

## Measured facts (X09-WO5, `docs/X09_DECISIONS.md` X09-WO5-1..9, record `benchmarks/x09/reactor-box.json`)

- W1 19/21, W2 20/21 `ok` in both runs. Refused at stage `certificate`, both runs: W1-10 (773.15 K, 9 MPa, H2/N2 3.5,
  y_inert 0.035), W1-20 (773.15 K T face), W2-14 (733.15 K, 11 MPa, 3.5, 0.035).
- At those three: every continuation step accepted, S3 converged in 9 steps, S3 defect 9.3e-8..9.6e-8 (just under
  round 2's 1e-7 trigger, so round 2 did not run), KPI drift 1.08e-3..1.13e-3 against a threshold ~1e-3; passing
  points reach 9.93e-4 (incl. V5 corners under v3). The WO4 probe at an inlet 2^-40 from W2-14 passed at drift
  2.78e-5. num_timesteps 100 of C is not the cause (identical with and without).
- v3-direct (S1) and the cold march both pass at all three inlets. The cold face (the design's target) passes at all 9
  W1 points via C + M.
- Design §4 rejected S1 on the hot side "for simplicity". Constraints of §2 stand (pure function of request and
  variant, every limit a count, profile id in identity).

## Question

Pick one fix and specify it for a work order: (a) S1 fallback after a certificate refusal of C + S3, or (b) a round-2
trigger after the continuation start (what trigger, and does round 2 address KPI drift at all: show it by a probe at
one of the three inlets), or a better single change within the card's words. State: the new profile id, what changes
in `child_cont.py` and v4's document, which existing records stay bitwise (R3/DG0/R4 as before), the expected result at
the three points from your probes (numbers), the risk that a fallback hides a wrong answer (DG1 must still hold between
routes), and the work order (files, acceptance numbers, the box job as in §6). 400-800 words in the amendment; reply in
200-300 words with the choice, the probe numbers and the work order summary.
