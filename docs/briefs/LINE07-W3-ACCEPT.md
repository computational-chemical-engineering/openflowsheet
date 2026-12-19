# Work order W3-ACCEPT: write the W3 card's texts as Accepted on wp/W3 (Sonnet, docs only)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Report 200-300 words. Context cap about 150k.

## Task

Card `ofs-line07-w3-accept` was signed **A** by the user (2026-12-19 09:30:32Z, key 50ad2f710ab1ebe8; orchestrator
VERIFIED on its own fetch). Action text: "accept items 1a-1h and 2-9 of docs/derivations/W3-card-batch.md at their
defaults (apply the texts on wp/W3 as Accepted, add phase/contract.py to CH07), then merge wp/W3 into main after CI is
green on all four legs". Your part is only the first half: apply the texts. The orchestrator merges.

Work in `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3` (branch wp/W3, head 4c79b60e, clean; CI is running
on that head, so **do not push** and touch no file outside `docs/`). The batch file is on main:
`/home/eajfpeters/Code/OpenFlowsheet/docs/derivations/W3-card-batch.md` (536 lines, read it by section). Copy it onto
wp/W3 unchanged as `docs/derivations/W3-card-batch.md` (first commit), so the branch carries what was accepted.

For each item, take the `accept:` action text as the instruction and the `> `-quoted text as the words to write; the
quoted source `file:line` refers to wp/W3 at 484c0374 (lines may have shifted a little at 4c79b60e; find the anchor by
its text). Items:

- **1a**: not an ADR text (the batch says so). Write nothing; note it in the log as "work item under the X11 card".
- **1b-1h**: write each text into its target ADR or spec section as **Accepted**, with the date 2026-12-19 and
  "card `ofs-line07-w3-accept` A". Where an amendment's status line reads Proposed, change it to Accepted with that date
  and card. 1h: K03 §5.4 sentence in `docs/derivations/K03-solver-spec.md` (~174-184) and the cycle-start amendment to
  ADR 0065 (text from the rulings / `W3-cycle-start.md` §8 as the batch quotes it).
- **2**: the recorded defaults stand. Mark each Q id (Q-R5-1, Q-R5-2, Q-F1-1..3, Q-S1-1, Q-S1-5, Q-S2-1..3,
  Q-S3-1..3) as closed at its default where the rulings file lists it (one appended line per id, or one closing
  paragraph in the rulings file naming all of them; do not rewrite the questions).
- **3**: the R5 erratum line, in place, as the batch says.
- **4**: ADR 0064 Amendment 6 (`docs/adr/0064-F5-phase-equilibrium.md` ~902-975): status Proposed -> Accepted.
- **5**: K03 §5.3 (e) with the S4-a′ restriction (5a) and register rows R-1123, R-1122 (5b,
  `docs/decision-register.md` ~21315-21328): status to Accepted as the batch's text gives it.
- **6, 7**: facts; no document change beyond what the batch's `accept:` text says (if it says none, log "none").
- **8**: append to `docs/LINE07_DECISIONS.md`? **No**: that is main's file, the orchestrator logs it. On wp/W3 add
  one line to `docs/W3_DECISIONS.md`: "contract.py added to CH07 (sixth module), card ofs-line07-w3-accept A".
- **9**: erratum (a) to ADR 0065 Amendment 9-5 (`docs/adr/0065-F6-unit-model-framework.md` ~887-889): a check (7)
  miss grades FAILED (not UNVERIFIED), as the batch's text gives it. Code unchanged.

If an item's target text is not found, or the batch's instruction is ambiguous about where a text goes, write nothing
for that item and list it in the report as NOT APPLIED with the reason. Do not compose new wording beyond status,
date and card lines.

Log under a new heading `## W3-ACCEPT (sonnet-implementer; brief docs/briefs/LINE07-W3-ACCEPT.md), 2026-12-19` at the
end of `docs/W3_DECISIONS.md`: one row per item: id, file:line written, commit. One or a few commits, named paths only.

## Acceptance (the orchestrator judges on this alone)

1. `git diff 4c79b60e --stat` lists only files under `docs/`.
2. Every item 1b-1h, 2-5, 8, 9 applied or listed NOT APPLIED with a reason; the log table present.
3. Tests that read the touched documents pass: for each touched file, `grep -rln '<basename>' tests/` and run those
   tests with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.` and thread pins
   (`OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1`); quote the summary line. Always include
   `tests/test_m07a_surface_chain.py`.
4. `git status` clean in the worktree at the end; nothing pushed.
