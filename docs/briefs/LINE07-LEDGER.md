# LINE07-LEDGER: one checked ledger of every 0.7 work order, exit and line item

Role: `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md`. Budget about 150k context;
if you reach it, commit what is complete and write where you stopped at the end of the ledger file. Work on `main` in
`/home/eajfpeters/Code/OpenFlowsheet` (no worktree: docs plus one new script and its test; nothing else changes).
Commit named paths only; do not push. Read narrowly (`grep -n`, `sed -n`); never read `docs/LINE07_DECISIONS.md`
(5 600 lines) whole.

## Why (the user, 2026-12-22: "Something is not going fully right with the bookkeeping of workorders")

On 2026-12-21 the line looked one package from REL070; the exit harvest (`docs/LINE07_EXIT_HARVEST.md`, 3dcfcb43)
then found nine ADR work orders never built. Causes: no single list of the line's WOs (they live in four ADR
"## Work orders" tables, their line notes, `docs/derivations/LINE07-slice.md` §4 and §7, and each X registration);
the state file shows only the next action; WO ids are spelt several ways (F5-W3 vs F5-WO3, F4-WO4 vs WO4a/WO4b,
"Close-out" rows with no id); slice-time manifests were never re-taken; nothing checks that every exit has an owner.

## Task

1. **`docs/LINE07_WORKORDERS.yaml`** (format `wo-ledger-v1`, line "0.7"), three lists:
   - `workorders`: every WO of the 0.7 line, one row each: `id` (canonical; give unnamed close-outs ids F4-WO6,
     F5-WO6, F6-WO9 as the ADR tables number them), `aliases` (every other spelling found in the repo), `package`,
     `source` (`file:line` where it is defined), `closes` (exit ids, or parts like `E-F4-2 (Q2.A5)`), `lane`
     (Opus/Sonnet/specifier/reviewer/orchestrator), `status` (one of `open`, `briefed`, `running`, `judged-pass`,
     `judged-miss`, `merged`, `moved`, `dropped`), `order` (integer, the planned sequence for open ones; null when
     done), `branch`, `brief`, `judgment` (`docs/LINE07_DECISIONS.md:<line>` or a package decisions file anchor),
     `merge` (merge commit on main), `note` (one line). Scope: ADR 0063, 0064, 0065, 0067 (WO4, WO6) tables and line
     notes; the slice SL-01..SL-21; F5-S*/F5-W*/F6-W* names from the slice note; the X items' registrations (X08,
     X09, X10G, X11, X17, PrISMa, W3) and their WO sections; VR, PERF, RR, POL, E0, STAB1/FL1/VS1, CH07, F6WO6,
     F6GAP; fix WOs that got their own brief (`docs/briefs/LINE07-*.md`) may be grouped under their parent as one row
     with aliases. Status from merges on main (`git log --merges --oneline main`), judgments in the decisions logs,
     and the harvest file.
   - `exits`: every exit id in the "## Exit tests" sections of ADR 0063, 0064 (including amendment exits E-F5-11..13),
     0065, and 0067's WO4/WO6 ids, one row each: `id`, `status` (`met`, `partly`, `open`, `moved`), `evidence`
     (manifest path + check id or judgment anchor; take it from the harvest file, do not re-judge), `by` (the ledger
     WO ids that close what is missing; empty only when met or moved), `moved_by` (anchor, when moved).
   - `line_items`: the roadmap's "### 0.7" line acceptance items (`docs/roadmap/roadmap.md`) plus G17, with `status`,
     `evidence`, `by`.
   Scope B is in force (card `ofs-line07-scope-2`, VERIFIED 2026-12-22): nothing is `moved` unless a recorded decision
   moved it (e.g. X08 review ruling 6 for parts of E-F5-3/-5, X11's "To 0.8").
   Order for the open WOs per DECISION LINE07-B-ORDER (state file, "Next action" item 2).

2. **`scripts/wo_ledger.py`** (stdlib + PyYAML; no openflowsheet import), modes:
   - `--check`: exit 0 and print exactly one line
     `WO-LEDGER 0.7: wo <n> (merged a, judged-pass b, running c, briefed d, open e, moved f, dropped g, judged-miss h);
     exits <n> (met a, partly b, open c, moved d); line items <n> (met a, open b); problems 0`, or exit 1 with that line
     (problems > 0) followed by one line per problem. Problems: unknown status word; duplicate id or alias; a bold WO id
     (`**F4-WO1**`-style) in the four ADR "## Work orders" sections that is neither an id nor an alias; an exit id in
     the ADR "## Exit tests" sections missing from `exits` or listed twice; an exit or line item not `met`/`moved`
     whose `by` is empty or names an id not in `workorders` or names only `merged`/`moved`/`dropped` WOs (an open exit
     needs a live owner); a `merged` WO whose `merge` is not an ancestor of `main` (`git merge-base --is-ancestor`);
     `briefed`/`running` without an existing `brief` file; a `judgment` anchor whose file does not exist or whose line
     does not mention the WO id or an alias; `order` duplicated among open WOs.
   - `--next`: the open and running WOs sorted by `order`, one line each (`order id lane status closes`).
   Whole-tree `ruff check .` and `ruff format --check .` clean.

3. **`tests/test_wo_ledger.py`**: the checker against small fixture ledgers in `tmp_path` (one clean, one per problem
   class above, each asserting the problem line), plus one test that the live ledger passes `--check`
   (`pytest.mark.skipif` when `docs/LINE07_WORKORDERS.yaml` is absent). Run with `OPENBLAS_NUM_THREADS=1
   OMP_NUM_THREADS=1 MKL_NUM_THREADS=1`.

## Acceptance (the orchestrator judges on these alone)

`python3 scripts/wo_ledger.py --check` exits 0 with problems 0; the nine never-built WOs of the harvest (F4-WO4b,
F5-W3, F5-W5, F6-WO3, F6-WO7, F6-WO8, F4/F5/F6 close-outs) appear `open` with an `order`; the exit counts equal the
harvest's (F4 5/3/0, F5 8/3/2 incl. amendments, F6 12/4/6, F8 4 met); `tests/test_wo_ledger.py` passes; lint clean.
Commit the four files (ledger, script, test, this brief's report appended nowhere else). Report 200 to 300 words: the
summary line, counts, the WOs whose status you could not establish (status `open` with a note saying so), and every
spelling clash you resolved.
