# LINE07-X08-WO3a (W2): F2's context knows a record-defined component on the compiled route (design round 5)

Build lane, `opus-engineer`; application layer, reviewed in the X08 package `reviewer` pass. **Do not spawn
sub-agents yourself.** Rules: `docs/LINE07_RULES.md` on main (read it first). **Hard budget 150k context**: read by line
range. Commit point after the tests (T1-T5 green): if you reach about 110k there, commit, write where you stopped in
`docs/F6_DECISIONS.md` `## X08-WO3a`, and end; the rest runs from this brief as X08-WO3a-B. No push. Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08`, base **6cf34660** (clean).
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. Scratch
`~/.cache/line07/x08-wo3a-scratch/`. X08-WO3's step 0 probes (`premise.py`, `probe_route.py`, the built wheel) are in
`~/.cache/line07/x08-wo3-scratch/`: copy them, do not edit in place. Nobody else works in the tree.

## Binding

`/home/eajfpeters/Code/OpenFlowsheet/docs/derivations/F6-X08-round5-rulings.md` (main, 4a05b511): §1 rulings, §3 the
design (implement exactly this: 3.1-3.5, the files and callers it names), §4 the work order and acceptance a-e, §5 last
bullet (the registration §4 sentence you apply verbatim). §2 only if a §3 line is unclear. §6 is the orchestrator's,
§7's defaults stand. The engineer's step 0 table: `docs/F6_DECISIONS.md` (worktree) `## X08-WO3` (lines 3188-3218).

## Facts

- At a952bdb5 (src identical at 6cf34660): battery `GATE x08-wo2d registry=0 records=0 matrix=1 ...` all else 0;
  pytest 4986 passed, 28 skipped, 7 xfailed, 0 failed; slice 8/8; matrix 26/55; `compiler_sha256` 276e03ae;
  `registry_sha256` 04e2648c.
- Step 0: CLI commit INVALID `component_unknown(H); component_unknown(HO); component_unknown(W)` on wheel and checkout;
  `run_v2_compiled` unpatched CONVERGED and VERIFIED; the unpatched solve was still running after 6 min 13 s CPU.

## Rejected (do not reopen; ruling §6 "Rejected")

A basis row; facts in the legacy index; widening the lowered branch too; admitting without facts; building the lock in
validation; an ambient store; a W-H-only parameter set; a zero-feed HO. No edit to any file `compiler_sha256` hashes.

## Acceptance

§4 a-e exactly as written, numbers quoted: T1's message bitwise; b's N and differences (expected 0); c's battery
(copy `~/.cache/line07/x08-wo2d.sh` to `~/.cache/line07/x08-wo3a.sh`, GATE tag `x08-wo3a`, diff base 6cf34660, src
exclusions = §3's files; run through `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh x08-wo3a <cmd>`
in the background, wait for the notice, start it with >= 40k context left; remove `/tmp/slice-e2e-*` afterwards);
d's identity; e's counts (every RR and stability call at 2 components), wall and CPU per solve, cProfile top 10,
largest relative outlet-amount difference from §4's table. A miss or a 3-component call is a STOP: commit what is
complete, log it, report.

## Report (200 to 300 words)

Commits; a-e with numbers; DECISIONs (X08-WO3a-n in `docs/F6_DECISIONS.md`); STOPs; OQ-R5-1's timing and profile in
one line; tokens used.
