# LINE07 design ruling: native opened points as a function of (signature, inputs) (F5-W2a-5, F5-W2a2 open)

Lane: design (`architect`). Standing rules: `docs/LINE07_RULES.md`. Tree: `.claude/worktrees/x08` (wp/X08, head
06ba07ce), read-only for you except the one note below. Do not spawn sub-agents yourself. Write no production code.

## Question (one paragraph)

At C > 1 a native method's flash (`phase/multiphase.py` `flash_face`, line 724) ends in a fixed-set Newton solve
(`solve_set`, line 234; `_newton`, line 323) whose last bit depends on the path that reached it. Two consequences are
open. (1) X08.A6 / Q4.A1 (trial order must not change the answer, bitwise) misses by 2 ulp at MG-VLLE's PH point.
(2) On a native run the certificate is FAILED: `MaterialModel.evaluate` (`material/model.py` about 630-645)
re-solves an opened point with `solve_set` seeded from the opening's slots, while the verifier opens afresh at x*
and takes `flash_face`'s answer; `state_point.turbine#in` (1 output) and `turbine#isen` (2 outputs) differ in the last
bit. So a native opened point is a function of (opening, inputs), not of (signature, inputs). Rule how the build lane
makes the two agree, without relaxing any check. Candidates (rank them, or name a better one):
- (a) **canonical restart**: every final value (flash_face's answer and every `evaluate`) comes from one solve whose
  seed is a deterministic function of (signature, inputs) only. Say what that seed is (it must not be the converged
  answer of a path-dependent solve, or the dependence returns), and what the extra cost is.
- (b) **replay the opening**: the certificate records the solver's opening (point id, inputs bits), and the verifier
  evaluates the same chain (open at the recorded inputs, then `evaluate` at x*). Say whether this weakens what the
  certificate establishes (ADR 0013 D1, `verify/projection.py` header) and whether X08.A6 then still needs (a).
- (c) a tolerance in the comparison: only if (a) and (b) both fail, and then as an explicit certificate-policy change
  with its bound; state why it is not a relaxed check.

## Facts (measured, F5_DECISIONS.md lines 445-449 and 515-534)

- MG-LL, PR-LL, PR-VLLE: forward and reversed trials bitwise equal. MG-VLLE PH point 1/3: x_A 0.14835589556232934
  vs ...942 (5.4e-16 rel); reversed trials reach `_bracketed`'s union (line 763) through other TP closures.
  `tests/f5/test_flash_cgt1.py:166-175` holds it as `xfail(strict=True)`.
- C = 1 bytes must stay unchanged (F0 corpus, every legacy fixture). C = 1 TP on one FLUID slot gives n =
  100.00000000000004 for z = 100 (ln n round trip in `_newton`'s `feasible`, line 341); balances pass at 3.1e-8.
- PR-VLLE drum through MaterialModel: T 335.1677757530086 K bitwise equal to flash_face (evaluate at the opening's
  own inputs returns the opening, `_bits(inputs) == opened`). Derivative rows match central differences.
- Q9 turbine (PR water PS 75 kPa): two FLUID slots, T 366.4587281305628 K, 4.3 s per flash.
- Rejected so far: nothing built. The orchestrator's earlier default was (a) as one isolated DECISION commit judged
  by the reviewer later; the engineer twice asked for a ruling first, and (2) puts certificate policy in play, which
  is design-lane (CLAUDE.md "The two lanes").

## Output

Append a section `## F5-W2a3 ruling (restart)` to `docs/F5_DECISIONS.md` in the worktree and commit only that path
(`F5: ruling on native opened-point determinism (F5-W2a-5)`). At most 500 words: the choice and why; the seed or
replay definition precise enough for an Opus engineer; whether C = 1 is touched; the numbered acceptance assertions
for F5-W2a3 (X08.A6 un-xfailed, the native certificate verdict, C = 1 bitwise, F0) with their exact pass conditions;
what the ruling does not establish. Report to the orchestrator in 200 to 300 words.
