# LINE07-F6GAP-S3: design-lane ruling on CAP-PILOT-2 STOP F6GAP-S3 (specifier)

Standing rules: `docs/LINE07_RULES.md`. Do not spawn sub-agents yourself. Do not push. Write no production code.

## Task

Your Amendment A1 (`docs/derivations/F6GAP-rulings.md` §9, wp/F6GAP 55a9fbf8) ruled S2 as a 13-row F0 identity re-pin
with M3 judged by substitution (`judge_m3`, §9.2 item 3, rule (iii) forbids prefix replacement). Engineer 2 built
`judge_m3` (1b8fecf6, tests T1-T6 + (i) 7 passed) and stopped at §9.2 item 4 (c) with STOP F6GAP-S3
(`docs/F6GAP_DECISIONS.md`, 8aa5e19f; checkpoint `docs/CAP2_CHECKPOINT.md` 9f37a089). Rule S3 in a short appended
section `## 10. Amendment A2 (2026-12-21): STOP S3`, amend §9.2 to match, commit on wp/F6GAP (worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6gap`, head 9f37a089, clean; message `F6GAP: rulings A2 (S3)`).

## Facts (engineer 2, at P = 1b8fecf6)

- (a) identity pin PASS, inner F0 PASS M1-M9. (b) F0 FAIL with exactly A1 fact 1's line; predict PASS M2 5, M3 5, M6 2,
  M9 1. (c) `F0 DIFF STOP: 13 moved`: the 8 M2/M6/M9 rows RE-PIN, the 5 M3 rows STOP (log
  `~/.cache/line07/f6gap-repin.log`: "STOP substituted [4 model_version paths] <head> registered <reg>").
- GP-C1 solved at head and at ba10a9ae, projections diffed: exactly 6 values differ, the 4 `model_version` strings and
  2 `plan_id` values (`/execution_plan/plan_id`, `/execution_plan/steps/0/solve_plan/plan_id`). Each `plan_id` starts
  with the model_version stem. Replacing the stem also at the start of those two values gives the registered hash
  6e6ab158 exactly. Nothing recorded.
- Engineer's proposal: extend (iii) to replace the stem at the start of `plan_id` values only; keep T6; add T7.

## Rule

Whether `plan_id`'s stem is a function of `model_version` by construction (find where `plan_id` is formed; cite
`file:line`), and so whether the narrow extension keeps M3's structural content bit-exact; or another rule. State the
test(s) to add and the exact acceptance line for item 4 (c). The pending Desk card `ofs-line07-f6gap-m3-reading` cites
"M3 judged by substitution per F6GAP rulings A1 section 9.2": say whether A2 changes what that card approves (if so,
write replacement card text to `docs/briefs/F6GAP-S12-card.md` on the branch).

## Report (150-250 words)

The ruling in two lines, the commit SHA, the card question, what the next engineer does first.
