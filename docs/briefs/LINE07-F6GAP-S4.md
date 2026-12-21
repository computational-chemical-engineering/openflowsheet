# LINE07-F6GAP-S4: design-lane ruling on CAP-PILOT-2 STOP F6GAP-S4 (specifier)

Standing rules: `docs/LINE07_RULES.md`. Do not spawn sub-agents yourself. Do not push. Write no production code.

## Task

Your rulings A1 (`docs/derivations/F6GAP-rulings.md` §9) and A2 (§10) set the 13-row F0 re-pin of the wilson-ig-v2
edit. Engineer 3 built A2's tool case (a6578740, F6GAP.A2.C met), ran the re-pin (ca3a6da2: (a)-(f) PASS, `F0 DIFF
RE-PIN: 13 moved`, every M3 row hashes back with 0 pointer-check failures, F0 PASS M1-M9, DECISION F6GAP-REPIN-1) and
stopped at (g), the consumers, with STOP F6GAP-S4. Read the STOP record whole: `docs/F6GAP_DECISIONS.md` from the
heading `## STOP F6GAP-S4` (wp/F6GAP 3f5282bc; checkpoint `docs/CAP2_CHECKPOINT.md`). Rule S4 in a short appended
section `## 11. Amendment A3 (2026-12-21): STOP S4`, amend §9.2 item 5 / §10.4 to match, commit on wp/F6GAP (worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6gap`, head 3f5282bc, clean; message `F6GAP: rulings A3 (S4)`).

## Facts (engineer 3, at ca3a6da2)

- f0 consumers 3 failed, 84 passed: (a) `test_record_appends_one_repin_entry_only_after_a_re_pin[RE-PIN]` (one of the
  18; the registry now holds this re-pin's own `repins` entry, the copy holds two); (b)
  `test_a_phase_branch_leaf_that_appears_is_a_discrete_change`, (c) `test_the_state_hashes_are_counted_per_artifact`
  (passed before; `--record` wrote `state_hash_counts` (61 runs) into `corpus.json` for the first time, D4.2(e), a key
  §9.2 item 5 does not name; both tests' first leg models a registry without counts).
- Surface 2 failed, 2462 passed: `test_t07_w5c_signatures.py::test_binding_outcome_is_unchanged[S11:C-MW]` and
  `[S11:GP-M1]`; both pass at ba10a9ae; the probe shows exactly one differing value each, the `label` term
  `wilson-ig-v2-fff6d9ebaea2` -> `-5d3b7b9d70d8` (the term M2 judged). §9.2 item 5 allows a served-surface digest to
  move only through `registry_sha256`.
- `registry_builtin --check` clean; noncanonical suite 95 passed.
- Engineer's proposals: tests only for (a)-(c) (assertions keep their intent; (b), (c) keep an uncounted leg on a
  registry copy without `state_hash_counts` and add a counted leg); register the two binding pins as moved by the same
  edit, comment citing F6GAP-REPIN-1.

## Rule

(1) Whether `state_hash_counts` entering the registry is part of the re-pin as D4.2(e) intends (and so §9.2 item 5
names it), or must not be written now. (2) Whether the three test edits keep each test's power to catch its fault (say
what each must still fail on). (3) Whether the two binding pins are a consequence of the same identity move (cite where
`label` is formed, `file:line`) and may be re-pinned, and whether B8 (2) of `docs/briefs/CAP-PILOT-2.md` or the Desk
card `ofs-line07-f6gap-m3-reading` (version 2, action cites A1 §9.2 as amended by A2 §10; the card's text is in
`docs/briefs/F6GAP-S12-card.md` on the branch) must change. If the card's approval no longer covers the merge, write
replacement text to that file. State the exact acceptance lines for the rerun of (g).

## Report (150-250 words)

The ruling in a few lines, the commit SHA, the card question, what the next engineer does first.
