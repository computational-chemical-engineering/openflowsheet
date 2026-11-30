# LINE07-SL-20 (R-F6F8): reviewer pass on wp/F6 and wp/F8 at the slice exit

Design lane, `reviewer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first). Review
only: write one review file and commit it; no other edit; no push; no LLM session or billed call. **Never use
`git stash`.** Budget about 200k context; read diffs and the decision logs by `grep`/`sed -n` ranges, not whole.
Report at most 30 lines.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f8`, branch `wp/F8`, HEAD 1e34b7b1 (tree clean;
contains wp/F6 ab11af66). Two ranges:
- **F6:** `git log --first-parent 64fa9c19..wp/F6` (47 commits; the wp/F5 and wp/F4 merges in it are reviewed in
  `docs/reviews/F5-slice-review.md` and `F4-slice-review.md`, do not re-review them).
- **F8 (0.7):** `git log --first-parent wp/F6..wp/F8` (40 commits; the merges of wp/F6 17e314ae and of main 6a0c587b
  are not F8's work).
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`.

Specification: ADR 0065 (`docs/adr/0065-*.md`, Proposed; Decisions, Exit tests, Work orders by `grep -n '^#'`), ADR
0067 WO4/WO6 and Amendment F8-1, the slice note `docs/derivations/LINE07-slice.md` (§3, §4 rows SL-11, SL-12, SL-15,
SL-17, SL-18, SL-19; §5 S-1 to S-8 with errata), the route ruling `docs/design/LINE07-SL18-route-ruling.md` (§0, §8,
§9, §12). Build logs: `docs/F6_DECISIONS.md` (on wp/F6), `docs/F8_DECISIONS.md` (sections from "F8-SL18" on).
Orchestrator's judgments: `docs/LINE07_DECISIONS.md`.

## Facts established

- Slice exit harness: `scripts/slice_e2e.py` at 1e34b7b1 gives `SUMMARY slice_e2e PASS 8/8` (orchestrator rerun; log
  `~/.cache/line07/spot19b-e2e.log`). S-2 against the 50-digit reference: beta 4.1e-16, h 2.2e-10 J/kg, T 1.1e-13 K,
  W rel 7.1e-16. F0 9/9; no served digest moved since c_17.
- FB-04 identity moved once, by SL-19b's F-1 (packaging the water record moves `resources.py`'s bytes, hashed by the
  compiler set): `model_version` ...@ff4fc85e -> ...@1704b7a8, `structural_sha256` 00eafb49 -> 17496c93,
  `data_lock_sha256` 93d71487 -> aececa47, built-in `registry_sha256` 7a091ad3 -> 644cebd9; no float, R0 or state hash.
- **A known failure:** `tests/test_v03_semantic_roles.py::test_a31_a_no_source_file_names_the_role` passes on main
  and fails on wp/F6 and wp/F8: A31 (a) (ADR 0062 D12 (c), ruling F2-R1) allows only `revision_v2/lower.py` to name
  `semantic_role`; F6 adds `units_v2/{manifest,admission,binding}.py`, `std/{feed,sink,machines}.py` and
  `registry/descriptor.py` (ADR 0065 D5, D15: the per-side semantic-role check). CI would fail on it.

## Rulings required (each: adopt, change the code, or amend the ADR or the registered assertion with clause text)

1. **A31 (a) against ADR 0065 D15.** Which is right, and the exact restated assertion or code change.
2. **SL19-5:** a project-registered record does not validate on the public route (`validation.revision_context`
   knows legacy records only; build decision F2 WO6b-4, `docs/F2_DECISIONS.md:589-594`, deferred the store-based form
   to F4). Is that acceptable for 0.7's slice exit (S-6 is driven internally), and who owns the fix?
3. **SL19b-3 and SL19b-4:** the water record classed as attributed data; the registered S05.A26 (a) assertion
   restated by the engineer to the exact s05 entry set. A build-lane edit of a registered assertion: confirm or
   correct it.
4. **SL19b-2** (envelope L40 names the shipped record) and **F-3** (`inspect` fixed instead of refused).
5. **F8-SL18e-4 to -7** (engineer decisions; -7 refuses C > 1 in `_topology` rather than in `std/machines.py`).
6. **Every item batched "to the F6 review (SL-20)" or "to the SL-20 review"** in `docs/LINE07_DECISIONS.md`
   (`grep -n "SL-20" docs/LINE07_DECISIONS.md`: lines about 342, 347, 479, 527, 580, 600, 649, 664, 686, 729, 745,
   761, 842, 880). Rule each in one line.

## The question

Do wp/F6 and wp/F8 implement ADR 0065's slice part and the route ruling faithfully, keep every legacy route, policy,
certificate, R0 and bundle bitwise, and do the tests and the slice harness test what they claim? Judge in particular:
the public `v2_compiled` dispatch and its typed ends (no `internal_error` on any public operation of a v2-compiled
job); `_dormant_refusal`'s placement against ADR 0065 D6; the energy check and certificate on the v2 route; the
harness's wheel step (D-S8) and its S-4, S-6 readings (SL19-3 to -9); every served-digest or pin registration.
Spot-run what you doubt.

## Deliverable

`docs/reviews/F6F8-slice-review.md`: findings F-n (must-fix / should-fix / note, `file:line`, the fix); rulings 1 to
6; closing line "F6 and F8 slice parts ready for the milestone: yes / yes after must-fixes / no". Commit only that
file on `wp/F8`, message `F6/F8: slice review (reviewer, SL-20)`, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`.
