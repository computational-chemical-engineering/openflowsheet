# LINE07-F6GAP-S5: design-lane ruling on CAP-PILOT-2 STOP F6GAP-S5 and the held GAP-1 flags (specifier)

Standing rules: `docs/LINE07_RULES.md`. Do not spawn sub-agents yourself. Do not push. Write no production code.

## Task

GAP-1 (rulings `docs/derivations/F6GAP-rulings.md` §2) is mostly built on wp/F6GAP (worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6gap`, head 652fdbfc, clean). Engineer 7 stopped with STOP
F6GAP-S5. Rule it, and in the same pass rule the three design-lane flags held for this point (batched per the agent
budget), in one appended section `## 12. Amendment A4 (2026-12-21): STOP S5 and the GAP-1 flags`, amending earlier
sections in place where needed. Commit on wp/F6GAP with message `F6GAP: rulings A4 (S5, F6GAP-6, -7, E7-1)`.

Read in `docs/F6GAP_DECISIONS.md` (headings by `grep -n '^## '`), whole for each:
- **STOP F6GAP-S5** (line ~215): G1.5 requires h_L's intensive n and beta columns bitwise +0.0; measured (9.09e-13,
  -1.21e-12) at W-101325, beta 0.25, n 1, and up to 1.82e-12 at four n 2.5 edges. Engineer's default: set those columns
  to +0.0 on the saturated-beta route.
- **DECISION F6GAP-6** (line ~149, flagged): E2 applied at the material layer only; `units_v2` `amount_weighted` stays a
  plain product, so an empty slot with a negative per-phase value gives -0.0 (iapws95, ELEMENTAL convention, beta 1,
  LIQUID). F6GAP-6 recorded n 1 as exact, which S5 contradicts.
- **DECISION F6GAP-7** (line ~162, flagged): a beta/P edge claim holds only the bulk slot; the verifier re-creates the
  empty slot at the saturated pair (`capture`, `open_claimed`, `_off_claim`, stream-source read; `phase_check` signature
  and two-sided saturation row |tm*| <= 1e-8; equilibrium stays ONE_PHASE at an edge).
- **FINDING F6GAP-E7-1** (line ~204): TH-C1 step 1 fails on `S5.beta 1.055e-17 vs 0.0` and R1 `near S5.VAPOR`; the
  harness's PH sibling (F6WO6-4) re-flashes h one ulp above h_L; the run's own beta/P point is exact.

Also accepted by the orchestrator without a ruling (for context): F6GAP-5 (flash-layer beta refusal), F6GAP-8 (TH-C2
harness fix: S5's own-point check skips an isentropic reference; std vs legacy agree within D2.1 at every connection).

## Rule

(1) S5: is G1.5's bitwise +0.0 the right requirement (derivative columns of an intensive h_L on the saturated route are
exactly zero by construction?), and if so where it is enforced (the engineer's default, or derived exactly); give the
acceptance line. (2) F6GAP-6: must E2 also hold in `amount_weighted` (sign of zero on an empty slot), or is the material
layer the right place; state whether any F0/identity row moves either way. (3) F6GAP-7: accept, amend, or reject the
verifier's re-creation of the empty slot. (4) E7-1: how TH-C1 step 1 is judged (fix in the harness's PH sibling, a
named tolerance on beta at an edge, or unchanged as a known gap), without relaxing any equivalence check silently.
For each: what the next engineer does, in order, with acceptance lines. Say whether Desk card
`ofs-line07-f6gap-m3-reading` (version 2; text `docs/briefs/F6GAP-S12-card.md`) or B8 (2) of
`/home/eajfpeters/Code/OpenFlowsheet/docs/briefs/CAP-PILOT-2.md` must change (give replacement wording if so).

## Report (150-250 words)

Each ruling in a line or two, the commit SHA, the card/B8 question, what the next engineer does first.
