# LINE07-F6GAP-S: design rulings for F6WO6 GAP-1 and GAP-2, and the second trial's frozen record (specifier)

Standing rules: `docs/LINE07_RULES.md` (read "Second capability-contract trial" and "Host runs"). Do not spawn
sub-agents yourself. Do not push. Writes no production code.

## Task

Write `docs/derivations/F6GAP-rulings.md`: the design-lane rulings that close two `std.*` capability gaps found by the
F6-WO6 trial, plus the frozen record the second capability-contract trial (card `ofs-line07-cap-pilot-2` A) starts
from. Work in a new worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6gap` on a new branch
`wp/F6GAP` from `9d606055` (wp/F6WO6's head, under CI; do not commit to wp/F6WO6). Commit the rulings and any
machine-readable values there.

1. **GAP-1** (`state_point_spec:beta/P` refused on a delegating pure-fluid method; `material/model.py`, the method
   behind `std.*` on `h_mass`). The reviewer's direction (`docs/reviews/F6WO6-review.md` on wp/F6WO6, "Rulings on the
   five batched questions" item 1): amend W3 rulings §17.4 item 2 so that, for a delegating pure-fluid face at fixed P,
   β fixes T = Tsat(P) (the Gibbs-degenerate case); a β-specified saturated point is the canonical Rankine spec and
   `thermal.heater` has it. Rule the semantics, the residual or closure equations, refusal codes and their edges (β
   outside [0, 1], P at or above Pc, a mixture face), and numbered falsifiable assertions with registered states and
   tolerances.
2. **GAP-2** (`flash:PS:zero_amount`, `phase/flash.py`). The reviewer's direction: a component at exactly `+0.0`
   takes no part in the PS point (its ds/dn column is structurally absent rather than NaN). Rule the structural-zero
   treatment, its exactness (bitwise `+0.0` only, never a threshold), what the certificate reports, and assertions.
3. **The trial record**: the frozen corpus case ids the second trial measures (from
   `docs/derivations/scripts/f6wo6_corpus.json` and `benchmarks/f6/equivalence.json` on wp/F6WO6), which cases each
   gap is expected to move, GAP-3 and GAP-4 reported apart (GAP-3: the harness tear line of the review's item 1; GAP-4:
   `legacy_refused`, ADR 0065 Amendment 10 (7)); the end measurement E-F6-5 and E-F6-6 re-run with denominators
   unchanged.
4. Say for each ruling whether it amends an ADR or a registered ruling that needs the user's acceptance card; if so,
   give the exact card option texts (A recommended, B, C) in a section at the end. Do not file cards.

## Facts established

- Trial 1 result (manifest `evidence/F6WO6/bc83ec7a.../manifest.json` on wp/F6WO6): E-F6-5 4 of 9 compared cases
  equivalent; E-F6-6 1 of 4. Refusals of the std leg: TH-C1, TH-C2 `state_point_spec:beta/P` (GAP-1); GP-M1, GP-M2
  `flash:PS:zero_amount` (GAP-2); TH-R1 `initializer:cycle` (GAP-3). GP-M2's legacy leg refuses
  (`isentropic_state_two_phase`, S11.A81): `legacy_refused` since Amendment 10 (7) (R-1125).
- ADR 0065 Amendment 10 Accepted 2026-12-20 (D17 on `h_mass`; text in the ADR on wp/F6WO6 and
  `docs/derivations/F6WO6-S1-ruling.md` §6). Register R-1124, R-1125.
- **Dependencies (flag in the rulings, do not resolve by choosing):** GAP-1's build lands in `material/model.py`, a
  CH07 module restructured by CH07's MM work order (running order VC, MM, VR on `wp/CH07`, not on main). Write GAP-1
  against behaviour, functions and equations, never line numbers. GAP-2's build is in `phase/flash.py` (not a CH07
  module); if the ruling needs the present-set logic of `phase/multiphase.py`, say so explicitly: that file is
  restructured on `wp/CH07` (M1, M2 done there) and the build must then wait for CH07's merge.
- Another engineer (CH07-VC) runs full suites on this host. Probes: serial, small, through
  `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh` with `LINE07_CORES=1` and `run_in_background`;
  no full suites.

## Acceptance

One committed `docs/derivations/F6GAP-rulings.md` on wp/F6GAP with: both rulings with numbered assertions (registered
states, tolerances, exact refusal codes), each with its falsifier named; the frozen case-id list and the expected
movement per gap; the dependency statements; the card section if any. Any probe numbers quoted from a real run with its
command.

## Report (200-300 words)

Commit; the two rulings in one line each; assertion counts; frozen case ids; dependencies; whether a card is needed and
its id proposal; context used.
