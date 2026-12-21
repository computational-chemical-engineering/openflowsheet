# Reviewer brief: W3-RV3's certificate guard (narrow)

Design lane, `reviewer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md`. Report at most 15 lines.
Context cap about 60k: this is one small diff.

## Under review

`git -C /home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3 diff a6155610 4c79b60e -- src` (wp/W3, pushed; CI
running; read-only for you): `application/v2_compiled_run.py` (`_own_start` turns a `DomainError` out of any `_STARTS`
entry into a typed EVALUATION_ERROR run, x = the start's state so far, 0.0 where it did not reach, then certified) and
`verify/v2_certificate.py` (`_Verifier.solver_values`: a dormant point the solver model cannot evaluate, never opened,
is recorded as a failed `residual` row `claim_absent(<refusal>)` instead of raising). Log: `docs/W3_DECISIONS.md` there,
`## W3-RV3` (DECISIONs W3-RV3-1, -2). Context: FINDING W3-RV2-F1 and DECISION LINE07-W3-RV3 in main's
`docs/LINE07_DECISIONS.md`; the first W3 review's M1 (`docs/reviews/W3-review.md`) for the earlier escape at
`v2_certificate.py` ~321.

## Rule on (sound / must-fix / should-fix, file:line)

1. Fail-closed: can the guard ever let a run grade better than it would have if the point had been evaluable (in
   particular VERIFIED, or UNVERIFIED where FAILED is due)? Does it catch anything beyond "never opened" (a real
   refusal at an opened point that should still surface)?
2. The 0.0 fill of x where the start did not reach: can it reach a certified number, a replay digest, or the solution
   state as if computed?
3. Does any path that succeeds today change (the engineer measured F0, w3+f6 972p, surface 2565p unchanged)?

## Deliverable

Append a section `## W3-RV3 addendum` to `docs/reviews/W3-review-2.md` on **main** (`/home/eajfpeters/Code/OpenFlowsheet`),
commit that one path, message `docs: W3 review 2, RV3 addendum`, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Never set `reviewed`. No test runs needed;
targeted ones allowed (thread pins, `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`).
