# LINE07-F5-R1 (SL-16): reviewer pass on wp/F5 at the slice (FB-04 registration, F5-S2a, S1, S2b, S3)

Design lane, `reviewer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first). Review
only: write one review file and commit it; no other edit; no push; no LLM session or billed call. **Never use
`git stash`.** Budget about 200k context. Report at most 30 lines.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f5`, branch `wp/F5`, HEAD a8ddfcb2, base 64fa9c19
(`git log --oneline --first-parent 64fa9c19..HEAD`; wp/F4 merged at eaf9030a and 670b2cfd is reviewed separately
in `docs/reviews/F4-slice-review.md`, do not re-review F4). Specification: ADR `docs/adr/0064-F5-phase-equilibrium.md`
(Proposed; D1 to D7, Exit tests, Work orders); the slice note `docs/derivations/LINE07-slice.md` (§2, §3 D-S2, D-S3,
D-S4, D-S6, §4 rows SL-01, SL-04, SL-10, SL-13, SL-14); the FB-04 registration `docs/derivations/FB04-registration.md`
and `benchmarks/f5/fb04/reference.json`. Build log with every number and decision: `docs/F5_DECISIONS.md` (S2a-1..6,
S1-1..6, S2b-1..7, S3-1..4). Orchestrator's judgments: `docs/LINE07_DECISIONS.md` (2026-11-30 SL-01, SL-04, SL-10,
SL-13 entries). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`.
Another agent works in the f6 worktree: do not touch it.

## The question

Does `wp/F5` implement ADR 0064's slice part faithfully and keep every legacy phase decision, certificate and R0
bitwise; is the FB-04 reference independent and right; do the tests test what they claim? Spot-run what you doubt.
Judge in particular: E-F5-1 (61 cases, 0 differ, falsifier 17); the C = 1 flash and IFT derivatives against the
50-digit reference; the attempt loop's reopen and its mutation; the phase check's independence from `phase/`; the
chain links c_14 (R-1077) and c_15 (R-1078) on this branch; FB-04's three-source agreement.

## Rulings required (each: adopt, change the code, or amend the ADR with clause text)

1. S2a-5: the t05b guard exempts `tests/f5/test_dispatch.py` by path (keyword count pinned).
2. S1-6: the Richardson derivative check, absolute 1e-12 for analytic zeros.
3. S2b-3: v3 signatures passed to K03's core through a `cast` (widen `PhaseSignature`?).
4. S2b-6: the mutation removes the whole reopen (adjacency decides only with two points or C > 1).
5. S3-4: the spec-row check in `verify/phase_check.py` (tolerance from the caller, `unsupported` without one; proposal
   tau_E on H-dot, tau_E/T on S-dot) vs leaving the case to D-S6 (2)'s bitwise re-evaluation.

## Deliverable

`docs/reviews/F5-slice-review.md`: findings F-n (must-fix / should-fix / note, `file:line`, the fix); rulings 1 to 5;
closing line "F5's slice part ready for the milestone: yes / yes after must-fixes / no". Commit only that file on
`wp/F5`, message `F5: slice review (reviewer, SL-16)`, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`.
