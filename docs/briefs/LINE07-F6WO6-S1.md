# LINE07-F6WO6-S1: ruling on D17 step 1 and E-F6-21 when no `std.*` path runs on a `T` flowsheet (specifier)

Standing rules: `docs/LINE07_RULES.md`. Do not spawn sub-agents yourself. Do not push. Context: the capability-contract
trial on F6-WO6 (`docs/briefs/CAP-PILOT-F6WO6.md`, sections 2 to 4). Its engineer stopped under section 4 before
writing code; checkpoint `docs/F6WO6_CHECKPOINT.md` on branch `wp/F6WO6` (commit 4016b720, worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6wo6`). Read the checkpoint first; it is one screen.

## Question

ADR 0065 D17 (line 450 on; exits E-F6-5, E-F6-6, E-F6-21 at lines 528-577) prescribes equivalence step 1 as
"`std.*` on a `T` flowsheet (`nTP-v1`, native convention, the legacy provider through its delegating composed method)
against the legacy units", step 2 as that run against `std.*` on `h_mass` with `ELEMENTAL-ref-v1`, and E-F6-21 as a
legacy (`nTP-v1`, `T`) source feeding `std.heater` through the v1 adapter. The engineer found that no `std.*` unit
runs on a `T` flowsheet. Decide which reading the trial builds, so that E-F6-5, E-F6-6 and E-F6-21 test what D17
means, without a widened tolerance or a dropped case.

## Facts established (engineer's probe, run 1; verify the one that your ruling rests on)

- `std.heater` on `composed.iapws95-v1` via `scripts/coverage_matrix.case_revision` and `run_v2_compiled`:
  `h_mass`/`mat-v1`/ELEMENTAL VERIFIED; `thermal_coordinate: T` on `mat-v1` raises `KeyError 'h'`; `T` with `nTP-v1`
  connections refused `capability_missing(std.feed, composed.iapws95-v1, conn:nTP-v1)`; any non-ELEMENTAL convention
  on `h_mass` refused `convention_mismatch`.
- ADR 0062 D11 in `src/openflowsheet/revision_v2/validate.py:446-461`: `nTP-v1` refused in an `h_mass` revision
  (`thermal_coordinate_mismatch`).
- ADR 0065 Amendment 8 (line 817 on), its point (4) near line 833: legacy methods stay refused `conn:mat-v1` on
  `std.*`; "D17's adapter is not their path".
- `docs/F6_DECISIONS.md:2292` DECISION F6-W5b6c-6: no T-form `std.*` variant planned; building one "needs a design
  ruling: a second registered manifest or a variant per definition".
- The relation and Π: `docs/design/` target-architecture §2.4 (migration proof, lines 632-647 per the checkpoint).

## Readings the engineer listed (the engineer prefers b)

(a) build `nTP-v1` T-form variants of the seed (new manifests; registry and coverage-matrix digests move);
(b) step 1 = `std.*` on `h_mass`/`mat-v1`/ELEMENTAL against legacy on `T`, Π compared after removing the convention
shift (steps 1 and 2 merge; step 2 becomes vacuous); (c) amend D17. Plus, separately, E-F6-21: how an adapted
`nTP-v1` port meets a `mat-v1` std port (a T -> h conversion at the connection would be new architecture).

## Also rule

1. Corpus (engineer's default, confirm or correct): step 1 over S11 thermal (`TH-C1`, `TH-R1`, `TH-V1` IAPWS-95;
   `TH-C2` CoolProp) and S11 GP (`GP-C1..C3`, `GP-M1`, `GP-M2`, Wilson); the 50 T07 revisions (all `syn001.*`) report
   `equivalence_pending(syn001)`; the 16 S11 flowsheets with columns report `equivalence_pending(<family>)`.
2. Whether the ruling stays inside D17 as written (an interpretation recorded in `docs/F6_DECISIONS.md`) or needs an
   ADR 0065 amendment (then draft it as a Proposed amendment section; acceptance goes to the user by card).

Already ruled by the orchestrator (not yours): S2. The three codes are listed in ADR 0065 line 584-586; adding them to
`messages/catalogue/refusals.yaml` is mandated, done in one isolated identity commit with the sha256 before and after
logged; F0 must stay PASS.

## Deliverable

A committed ruling on `wp/F6WO6` (worktree above), `docs/derivations/F6WO6-S1-ruling.md`, at most two pages: the
chosen reading for step 1, step 2 and E-F6-21, each with the numbered assertions the engineer's tests must show
(what is compared, at which states, the relation and Π as D17 cites them, the counts expected); the corpus list;
inside D17 or amendment. If an amendment: the Proposed text in the same file. Commit named paths, message
`F6WO6: S1 ruling`. Report in 200-300 words: the reading, why the others are rejected, the assertions' count, whether
a card is needed, and context used.
