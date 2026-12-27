# LINE07-F6-SAT: a unit inlet on a phase boundary (TH-R1 step 2), and D17's matrix triples

Design lane, `specifier`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md`. You rule and probe; you change
no code under `src/`. Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6sat`, branch `wp/F6-SAT` (base 0d3f1b522 = wp/F6-WO7 with F6-WO9a).

**Why it matters.** E-F6-6 is 3 of 4 and with it line item L07-6 ("`std.*` proved equivalent to the legacy units") is open; 0.7.0 cannot be cut without
it or a card of the user. A flash drum whose liquid feeds a pump is ordinary use, so this is a solver question, not a harness one.

**Facts established** (`docs/F6_DECISIONS.md`, section F6-WO9a, FINDING F6-WO9a-F1 and STOP F6-WO9a-S1; read that section first):
- TH-R1 is the thermal recycle: drum D, pump P on the drum's liquid S6, splitter, recycle S8 torn. S6 is saturated liquid, so the pump's inlet point
  `P#in` flips between LIQUID and VAPOR+LIQUID.
- Start 1 (dormant S8 at the feed's T, P; the legacy route's own rule): step 1 VERIFIED and equivalent (largest ratio 1.05e-5); step 2: native
  VERIFIED, `ELEMENTAL-ref-v1` FAILED, `active_set_cycling(... phase_wall(patience, phase_set:P#in:VAPOR+LIQUID->LIQUID))`.
- Start 2 (S8 from the first causal pass, n 0.273787 mol/s, 393.410 K; diagnostic only): reversed. Native CONVERGED but certificate FAILED, elemental
  VERIFIED. So neither start passes both, and the two conventions differ by round-off only.
- The start was not tuned, and shall not be: a start chosen because it passes is no evidence.
- F6-REVIEW S2 (`docs/reviews/F6-review.md` on wp/F6-REVIEW 8cc0d633) reports a related stall of Newton at a cubic's root boundary. F6-FIX (running, wp/F6-FIX)
  changes `phase/contract.py` for two or more controllers only (`visited` per joint regime). Do not wait for it; say if your ruling touches the same lines.

**Question 1.** What must the phase contract, the point solve or the certificate do when a unit's inlet lies on a phase boundary **by construction** (its
stream is an outlet of a drum, decanter or another saturated state), so that the outcome does not depend on round-off or on the reference
convention? First establish the mechanism with numbers: the beta or stability margin at `P#in` along both attempts, what rejects each set, and
why the native leg of start 2 is CONVERGED but FAILED in the certificate (which row, value, tolerance). Then rule. Candidates to weigh, not a closed
list: (a) both sets are admissible within the tolerance at a boundary point and the contract accepts the one with the zero phase amount
closed; (b) a returned-to signature is accepted when its violation is below the certificate's own tolerance; (c) the inlet point inherits the
upstream outlet's phase set; (d) no change in 0.7: a stated limit with the user's card. Prefer the smallest rule that is right in general. State what
it can wrongly accept, and how the certificate still catches a truly wrong phase set (ADR 0064's D1, D3, D4 and its stability tolerance stand).
Runs that converge today must keep their attempt sequence and x: say why your rule guarantees that, or which registered cases move.

**Question 2.** `scripts/f6_parity.py` stops, since with TH-R1 step-1 equivalent the family `thermal` passes every leg of ADR 0065 D17's parity that the
script reads, and the "matrix-triple leg needs a design-lane reading" (review ruling on DECISION F6WO6-10). Rule (a) which matrix triples D17 means and how the
script reads them, (b) whether `thermal` may close while E-F6-6 is open, and whether closing is wanted in 0.7 at all (closing refuses v2 revisions
that use the legacy family). Default if nothing better: `parity: false` with the blocker named.

**Method.** `scripts/f6_equivalence.py` runs the case; environment `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts OMP_NUM_THREADS=1
MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; one core; probes in `~/.cache/line07/f6sat/`. A prototype of your rule as a monkeypatch there is welcome: run it on
TH-R1 from both starts in both conventions, and on two flash-pump cases you register (one binary, one near-critical or narrow-boiling). Literature
numerics need no full derivation chain: name the source and the check. No wide suite. Budget 200k context.

**Deliverable:** `docs/derivations/F6-SAT-rulings.md`, committed on `wp/F6-SAT` (named path; trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`): mechanism with numbers; ruling 1 with the exact rule, its place in the code (`file:line`),
numbered assertions with states and tolerances, a mutation control, registered moves; ruling 2; ADR text owed; an estimate of the size of the
change; what is not established. If you conclude (d), say what the user would be told.

**Report (at most 250 words):** the mechanism in two sentences; ruling 1; ruling 2; the prototype's results; ADR text owed yes or no.
