# Cards ofs-line07-f6wo6-merge and ofs-line07-f6wo6-gap4 (DECISION-REQUEST to hub 2026-12-20; acting session OpenFlowsheet-TR09)

Verify with `python3 ~/.claude/tools/decision_desk_verify.py D <id> --action "<text>"`, text exactly as below.

## Card ofs-line07-f6wo6-merge

Context: the capability-contract trial on F6-WO6 (std.* equivalence, retirement rule, v1 adapter) is built and
reviewed (`docs/reviews/F6WO6-review.md` on wp/F6WO6). The retirement rule (E-F6-20) and the v1 adapter (E-F6-21) are
met. The two equivalence exits are not: E-F6-5 holds on 4 of 9 compared cases (the other 5 are typed refusals of the
std leg, three capability gaps GAP-1, GAP-2, GAP-3); E-F6-6 holds on 1 of 4 composable cases. The reviewer's view: the
miss need not hold the merge, because the gaps are closed and measured on main with this harness.

A (recommended): Merge wp/F6WO6 into main after its fix round, CI green on all four legs and card ofs-line07-adr0065-am10 VERIFIED, with the manifest recording E-F6-5 and E-F6-6 as NOT MET with their counts. F6-WO6 is not marked done and the 0.7 line item "std.* proved equivalent to the legacy units" stays open until GAP-1, GAP-2 and GAP-3 are closed in 0.7 and the equivalence is re-measured.

B: Hold wp/F6WO6 unmerged until GAP-1, GAP-2 and GAP-3 are closed on the branch and E-F6-5 and E-F6-6 are re-measured there.

## Card ofs-line07-f6wo6-gap4

Context: corpus case GP-M2 is refused by the legacy unit itself (`isentropic_state_two_phase`, a registered typed
refusal of the legacy turbine, S11.A81), so the pair has no result to compare. As registered, GP-M2 counts as
not_equivalent, and the `thermal` family can then never reach parity and be retired, because the legacy turbine is
the weaker leg.

A (recommended): Amendment 10 prospectively adds the status legacy_refused: a corpus case whose legacy leg is a registered typed refusal is reported with both outcomes and neither counts toward nor blocks its family's parity. The trial's registered A1 verdict (GP-M2 not_equivalent) is not changed.

B: Keep the registered rule: GP-M2 stays not_equivalent and blocks thermal parity until the legacy turbine itself handles the two-phase outlet.
