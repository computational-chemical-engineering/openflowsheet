# LINE07-F4-BND-D: design of a v2 run with two method sets (the method boundary at run level)

Design lane, `architect`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md`.
Work in the worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f4wo4b` (branch `wp/F4-WO4b`, head
ad3d9416). Write one design note `docs/derivations/F4-BND-design.md`, commit it there (named paths, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`), no production code, no push. Budget about 150k context.
Report 200-300 words.

## The question

ADR 0063 D5 (`docs/adr/0063-F4-property-methods.md` lines 116-124) admits a method boundary: two endpoint sides of one
connection with different method sets, under conditions (i)-(iii), with refusals and a boundary report carrying
`T_B(ĥ) − T_A(ĥ)` as a non-R0 float and no boundary energy term. Exits E-F4-4 (Q1.A6) and E-F4-2 (Q2.A9 (a)'s
flowsheet half) need a **VERIFIED v2-compiled run** across such a boundary. Assertions verbatim:
`docs/roadmap/foundation-rulings.md` Q1.A6 (line 182), Q2.A9 (line 400). Design how a v2 run carries more than one
method set, so that a work order (F4-WO4c) can build it with a test that decides pass or fail.

## Facts (measured on wp/F4-WO4b ad3d9416; `docs/F4_DECISIONS.md` F4-WO4b-1..5 and the STOP)

- Built and passing: `src/openflowsheet/material/boundary.py` (D5 (i)-(iii), reusing `material/basis.py:369 boundary()`
  for the integer C and dropped-species reports, and `methods/convention.py` for anchors); one call from
  `application/v2_compiled_run.py` `_topology` to `method_boundaries`, which refuses a connection between two different
  method sets `construct_unavailable(method_boundary:<c>, F4)` (no run today has one). `tests/f4/test_boundary.py`
  8 passed. Q1.A6 at the material level: `composed.pr-c1-v1` producing, `cubic.pr-v1` consuming, `m01`'s five records,
  5 MPa, two units in series: energy residuals 0.0 W, −3.64e-12 W, overall 0.0 W against tau_E 7.53e-5, 7.76e-5,
  1.11e-4 W; T_B − T_A = 2.27e-13 K (the two PR methods agree to rounding, so this pair does not show a real
  boundary). Q2.A9 (a) at the convention level: Δ_{m1,X} = −1.0e5 exactly under {m1}, {m1,m2}, {m2,m1}; stored ĥ
  bitwise when m2 joins; mutation control fails as required.
- What refuses two method sets today: `property_methods.overrides` refused at `revision_v2/validate.py:198`
  (`construct_unavailable(property_methods, F4)`) and `units_v2/binding.py:490` (`_method` returns None); the run builds
  one `_Material` (`application/v2_compiled_run.py:362-381`, one method, one substream); the verifier rebuilds through
  one `fresh_material` (`verify/v2_certificate.py:240`).
- Status in the ADRs: `property_methods: {default, overrides: [{instance, side?, method_set}]}` is `preview`
  (ADR 0062 line 249, D11); ADR 0065 D5 (line 216) "in 0.6 a revision's `property_methods.overrides[].side` stays
  `preview`"; ADR 0065 D19 (about line 493) lists per-side method overrides as preview to the end of 0.6 (R-929). The
  0.7 line item "the preview parts of the v2 schema frozen" is open (ledger L07-SPEC1).
- No registered ideal-gas method composes on records `cubic.pr-v1` also uses: `composed.wilson-ig-v2` refuses
  `records_not_delegable` on `m01` (DECISION F4-WO4b-3). Q1.A6 names "a PR and an ideal-gas method" as an example.
- Rules: F0 (`scripts/corpus_identity.py --check`) must not move; replay identity and the certificate must describe
  the same function at the same state (CLAUDE.md "Scientific conduct"); code-health rule (LINE07_RULES "Code health":
  `v2_compiled_run.py` and `v2_certificate.py` were just paid down by CH07; keep them from regrowing).

## What the note must decide (each with the rejected alternative and why)

1. The smallest admission of `overrides` that serves D5 in 0.7: per instance, per side, or both; what stays preview;
   whether this needs an ADR amendment (ADR 0062 D11, ADR 0065 D5/D19 or ADR 0063 D5) and its exact text. An
   amendment needs the user's acceptance card: say so plainly if it does.
2. The run: per-side `_Material` (or one material per method set) in the problem, the lock and point dispatch; how a
   row of unit U on side S reads its method; how the stream ĥ is the shared currency across the connection.
3. The verifier: per-side recomposition in `v2_certificate.py`, the boundary report's place in run evidence (which
   document, which member, schema change or not, preview or not), and that the certificate checks the same function the
   solver used.
4. Q1.A6's method pair: which registered pair on `ELEMENTAL-ref-v1` shows a non-zero `T_B − T_A` above rounding, or a
   test-only method (as Q2.A9's m1/m2 are), with the reason; and Q2.A9 (a)'s flowsheet half as a run.
5. Identity: which digests move (structure, lock, run evidence, registry), and the proof that no existing case moves.
6. Work orders: one or two WOs of about 150k context each, each with files, a numbered acceptance that decides pass or
   fail (numbers, not prose), and its lane (Opus; Sonnet only for mechanical parts).

## Report

Head SHA; the decision on each of 1-6 in one or two lines; whether an ADR amendment and card are needed (with the
option text); the WO list with sizes. 200-300 words.
