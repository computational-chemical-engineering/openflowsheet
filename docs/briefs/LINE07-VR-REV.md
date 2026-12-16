# LINE07-VR-REV: one independent review of VR-1 to VR-3 before the merge (reviewer)

Design lane, `reviewer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 150k context: read by `sed -n` range, `grep -n` and `git diff` per file, never whole logs. Report
200-300 words.

## Scope

Branch `wp/VR` in the worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/vr`, diff `b0ededd3..962fdfa3`
(VR-1 `fa672935`, `6348203b`; VR-2 `b9ea5815`, `1e8ab620`; VR-3 `2381e450`, `b26a1d83`, `962fdfa3`). Design:
`docs/derivations/VR-verification-repairs.md` §2 (V-2 replay outcome), §3 (V-3 phase-report reconciliation), §4 (V-1
declared specification tolerance), §5 (amendment texts, accepted on card `ofs-line07-vr-amendments` with defaults Q1,
Q2, Q4, Q7; Q5 the note's default), §8 (expected effect). Engineers' decisions: `docs/VR_DECISIONS.md` sections
`## VR-1`, `## VR-2`, `## VR-3`. Do not edit code; do not commit on `wp/VR`.

## Question

Do the three repairs close the three defects of the Codex review 2026-12-12 (V-1, V-2, V-3: each a 0.7 release
blocker, a certificate `VERIFIED` or a replay `MATCH` that should not be), exactly as the note rules, without a
looser check elsewhere? Look in particular at:

1. V-2: can a rerun whose outcome differs still replay `MATCH` on any path (v2, v1, revision replay)? Is every
   manifest member classed by the partition (RP-11)?
2. V-3: entries for refused openings count as active (VR-2 report); the RC-10 helper uses private route functions
   (DECISION VR-2-1); a compiled active point without an entry stays `unsupported`.
3. V-1: the tolerance conversion (linear part, one rounding; SC-1's discriminating cases), the default scale
   `Fraction(t)` (VR-3-1), no rows when the fresh residual is missing (VR-3-2), refusal before dormancy (VR-3-3), the
   derived correction read before any swap (exercised only by hand-assembled cases, M8), SC-9..SC-12 by re-certify
   instead of re-solve (VR-3-6, justified by SC-15?), SC-18's 4.8e-15 K.
4. Identity: R0 moves registered with removal proofs (FB-04: `FB04_R0_F5WO2A` -> `FB04_R0_VR2` -> `FB04_R0_VR`),
   `compiler_sha256` and `model_version` unmoved, F0 unchanged, coverage 50 `VERIFIED` with bytes unchanged.
5. Whether the tests verify what they claim (a mutation each test would catch; a control each compares against).

Measured by the engineers (recheck only what you doubt): VR-3 SC 21/21, `vr_reference --check` PASS, F0 PASS, coverage
50 VERIFIED, surface suites 2544 passed with one known failure outside VR (`test_a21`, fixed on main c422d2c7).

## Output

`docs/reviews/VR-review.md` in the main checkout `/home/eajfpeters/Code/OpenFlowsheet` on `main` (commit that one
file, prefix `VR-REV:`, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`; do not push): numbered findings, each
with severity (blocker / fix before merge / later), `file:line`, the failure scenario, and the fix in one line; then
a verdict line: merge after the fix round / merge as is / not mergeable.

## Report (200-300 words)

The verdict; the findings by severity; anything the note itself got wrong.
