# Triage of the Codex review of 2026-12-12

Review: `docs/reviews/EXT-codex-2026-12-12.md` (from branch `review/codex-2026-12`, da05f72a; snapshots main 35f743e9,
X08 7f85dae9, W3 c07d54be). Triage by the LINE07 orchestrator, 2026-12-13. The user's instruction: confirmed
false-verification issues are 0.7 release blockers; decisions on scientific semantics, scope or significant extra
effort go to the user through the Decision Desk; avoid extra bureaucracy, tests and CI runs.

## 1. The three verification and replay findings: reproduced

The appendix probe was run unchanged in a detached worktree at X08 7f85dae9 (`~/.cache/line07/cdx/repro.py`, log
`~/.cache/line07/cdx-repro-x08.log`; Linux x86-64, one thread). Output, verbatim:

```
spec 1e-09 VERIFIED [('residual.n_feed#spec', 1.000017846308765e-10, 1e-09, 'pass')]
spec 1e-12 VERIFIED [('residual.n_feed#spec', 1.000017846308765e-10, 1e-09, 'pass')]
extra VERIFIED True
control CONVERGED CONVERGED True True exact_replay MATCH () True
mutant CONVERGED EVALUATION_ERROR True False exact_replay MATCH () True
```

Each line matches the review's tables. The causes were checked by reading the code, not taken from the review:

| # | Finding | Confirmed cause | Severity | Released? |
| --- | --- | --- | --- | --- |
| V-1 | A fixed specification's declared tolerance never reaches the verifier: 1e-12 declared, 1e-10 error, `VERIFIED` | `units_v2/binding.py` `_specification` builds `SpecificationRow` without the tolerance; `v2_compiled_run.py:498` takes row tolerances by kind from the policy. ADR 0065 D3 and F6-S1 R1 say the tolerance "is read only by the verifier": the code does not implement that sentence | **False verification against the user's declared criterion.** Reached only when the declared tolerance is tighter than the policy's by-kind tolerance; a looser one is judged by the stricter policy value (conservative) | No: `units_v2/binding.py` and `verify/v2_certificate.py` are not in v0.6.0 (v2 route merged at SM, 2026-12-04) |
| V-2 | Replay says `exact_replay MATCH` when the rerun ends `EVALUATION_ERROR` and the archive `CONVERGED` | The manifest's outcome is written but not compared; integrity of each bundle cannot show agreement between them | **False replay agreement.** Shown by patching the outcome only; a real run with a changed outcome and identical artifacts is unlikely but not excluded, and the replay contract (ADR 0067 D5 step 7) claims agreement of the run, not of its files | No for this path: v0.6.0 refuses to re-run a v2 bundle (`construct_unavailable`, F8-WO6). The v1 compare path is to be audited in the repair |
| V-3 | An extra report entry with an instability witness (tm = -1) is copied into a `VERIFIED` certificate | `v2_certificate.py` looks up each expected point and never accounts for surplus or dormant entries | **A contradictory certificate** (it carries a witness that refutes stability and still says `VERIFIED`). No producer emits such an entry today; this is defence in depth that ADR 0064 D7 requires | No (v2 only) |

**Correction (2026-12-13, VR-0 audit, `docs/derivations/VR-verification-repairs.md` §2.3 and §9 Q7):** the v1 route,
which ships in v0.6.0, has V-2's gap too (a manifest-only outcome change still gives MATCH; probe
`~/.cache/line07/vr0/probes/v1_outcome.py`, rerun by the orchestrator), with narrower exposure because a real change
of outcome also changes the compared solve events. The v1 route also reads no declared tolerance (V-1's class).
0.6.0's support matrix claims only "residuals at registered tolerances" (L05), so no published claim is false, but
the gap is real. VR-1 fixes v1's replay; v1's declared tolerance goes on the VR card (Q7).

All three are accepted as **0.7 release blockers**. None changes a published 0.6 result. After the repairs, F0 and
the coverage matrix run through the corrected verifier; any VERIFIED row that changes is reported and judged, never
re-pinned.

**Plan.** One design-lane pass for all three (brief `docs/briefs/LINE07-VR-0.md`, `specifier`): V-1's semantics
(absolute through ADR 0016 D1's difference conversion including offset units; relative with and without `scale`;
derived targets; dormant specifications; refusal of an unsupported reading), V-2's comparison rule (outcome and the
registered near-threshold and environment allowances), V-3's reconciliation (unknown, dormant, missing). It writes
the ADR 0065/0067/0064 amendment text and numbered tests. Then three work orders on a new branch `wp/VR` from `main`
after X08 merges (X08 rewrites `v2_certificate.py`, so starting earlier would conflict): VR-1 (V-2, small), VR-2 (V-3,
small), VR-3 (V-1, medium, moves certificate rows: registered under the identity procedure). One reviewer pass, one CI
run at the merge. Estimate: 0.8 to 1.0M tokens, one 2.5 h CI run. V-1's semantics go to the user as one ADR card
after the ruling (scientific semantics); the blocker status itself is the user's instruction and needs no card.

## 2. The other recommendations

| # | Rec. | Assessment | Disposition | Cost, timing |
| --- | --- | --- | --- | --- |
| 1.4 | Verifier energy bookkeeping grows quadratically (call counts 200 to 20,000 for 10 to 100 units) | Sound: it measures call counts, not time, and says so. Relevant to a usable 1.0 (columns, plants). ADR 0065 E-F6-15 times compile and Newton only | **Accept, in F6-WO8**: time verification separately on E-F6-15's fixtures; build the verifier's energy records once per state with summation order kept, only if WO8's numbers show the cost matters | none now; inside WO8 |
| 2.1a | Keep the four W3 outcomes (refused, solver failure, book mismatch, verified) distinct in the release report | Correct and cheap | **Accept**: REL070 line file and W3 ledger | none now |
| 2.1b | Show the `local` stability qualifier next to the grade | Correct: a small balance error is not a global phase minimum. Science honesty, user-facing | **Accept**: X01's specifier pass and the Seider ledger | inside X01 |
| 2.1c | Slice §7 puts X01, X11 rest, X09, X10 gaps inside step 3; the gate table puts them after W3 | Real inconsistency. W3 has proceeded without them (C10 VERIFIED), so the gate table is the practice | **Accept**: record per item the smallest prerequisite for the public Seider run, at W3's close-out; a real order change goes to the user | small, W3 close-out |
| 2.1d | One row per numbered exit (8 + 10 + 22) with work order, test, tested commit, limitation | Useful: the release verdict needs exactly this, and package labels hide what remains | **Accept, in the 0.7 line file** that the specifier writes for REL070; no new document now | inside REL070 |
| 2.1e | Keep pr-c1's moved refusals visible beside 50/50; treat `coverage.feed` edits as public admission changes | Correct | **Accept**: release notes; one line in `docs/LINE07_RULES.md` for engineers and the reviewer | trivial |
| 2.2 | Map 1.0 obligations R01-R03 to owners; a census of distinct case families | Correct and the most useful item for 1.0. The R10 contract draft (Q1-Q8) still waits for the user | **Defer** to the start of 0.8 planning, as the first specifier item. DECISION below | none in 0.7 |
| 3.1 | Cold start: `docs/progress.md` still points at the 0.2 queue; the state file has two "Next action" blocks and a stale warning | Correct; a fresh worker could follow a superseded instruction | **Accept**: progress.md gets a short current pointer; the state file keeps one next-action block, history stays in the log. **Reject** the heading-check script (more tooling than the fault needs) | done with this triage |
| 3.2a | Run `tests/test_f1_builtin_identity.py` and `registry_builtin.py --check` before a push | Correct: CI 48998122709 went red on all legs for a stale pin, a minute's local check | **Accept**: one line in the rules | trivial |
| 3.2b | Merge-tree of X08 and W3: two textual conflicts, registry digest to regenerate; a joint control for bound landing (D5) and the trial map (D4-1) | Correct; the joint control is the right test now that D5 (d) and W3-D5-1 both land | **Accept**: in the work order that merges `main` into wp/W3 after X08 (with the 31 mypy errors); one test, both signs, cyclic and acyclic | inside that WO |
| 3.2c | Evidence delta from the tested SHA to the merge candidate | Correct: X08's `tested` manifest names 95dcdb7d; 16 source files changed since | **Accept**: each merge card names the manifest at the candidate head and the delta (changed checks, limitations, pin, CI run) | inside X08's close-out |
| 3.2d | Run the 39 non-CoolProp admitted cases on the other CI legs | Useful cross-platform evidence, but CI minutes on every push | **Defer** to 0.8 (CI cost); the X08 merge card states where the full table ran | none now |
| 3.3 | The manifest guard accepts a status-only promotion to `reviewed` | Correct (no promotion has happened). A name-shaped string cannot prove a human signed | **Accept, test-only**: `reviewed` requires each review field to cite a Decision Desk card id whose card verifies; agent prose and `pending: ...` rejected. No schema change (the schema is frozen), archived manifests unchanged | Sonnet, in the REL070 preflight |

## 3. Decisions taken by the orchestrator (reversible)

- DECISION: V-1 to V-3 repaired on `wp/VR` after X08's merge, not on wp/X08. Alternative: fold them into X08
  (rejected: X08 is at its last CI run; adding three work orders delays it and its merge card). Reversible by
  rebasing the WOs onto wp/X08.
- DECISION: 2.2 (1.0 census) at the start of 0.8 planning. Alternative: a specifier pass now, beside 0.7
  (rejected: two agent slots are on the critical path; the census does not change 0.7). Reversible by the user
  asking for it now.
- DECISION: 3.3 as a test rule, not a schema change. Alternative: a schema field for the approval reference (needs
  an ADR on a frozen schema). Reversible by an ADR at 0.8.

## 4. What waits for the user

- After the VR-0 ruling: one ADR card for V-1's tolerance semantics (and V-2, V-3's amendment text on the same card).
- Nothing else now. The R10 1.0 contract draft (Q1-Q8) remains open from November.
