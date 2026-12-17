# LINE07-X08-R11b (W2): coverage pressures as feed ratios; the pre-check; the pr-c1 finding name (round 3 ruling 3; card prc1-liquid)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` on main (read it
first). Hard budget 120k context; read by line range. At the cap commit what is complete, write where you stopped in
`docs/F6_DECISIONS.md` `## X08-R11b`, end. No push. Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08`, base **6b3683f9** (state
`git log -1`). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. A design
agent may read the tree; nobody else writes it. Do not touch `src/openflowsheet/phase/`.

## Binding

`/home/eajfpeters/Code/OpenFlowsheet/docs/derivations/F6-X08-round3-rulings.md` §3, lines 159-205: the ruling, the
values (turbine r 0.5, compressor 1.5, pump 1.5), the work order "X08-R11b" with its files and acceptance. The WIP
pre-check patch `~/.cache/line07/x08-r11-scratch/precheck-wip.patch` (adds `domain_problems`, extracts `_material_of`;
inclusive bounds): apply it, then change its selection to ratio-form parameters only.

Plus one item from the signed card `ofs-line07-prc1-liquid` (choice A, VERIFIED 2026-12-08): in
`tests/f6/test_coverage_ci.py` (`FINDINGS` and its comment, lines 46-49) the composed.pr-c1-v1 `liquid` triples
(std.pump, std.flash, std.decanter) are named under **F5-WO2**, not F6-W5b6a-F2. Keep `liquid` omitted for pr-c1 in
the bases. If F6-W5b6a-F2 then names nothing, drop it from `FINDINGS`; say which.

## Facts

- Base battery (X08-WO2c, 6b3683f9): GATE all 0 except `matrix=1` (standing E-F6-4 miss), pytest 4956 passed,
  10 xfailed, 0 failed, matrix 26/55, slice 8/8, F0 PASS; `registry_sha256` 3f45f2db; `compiler_sha256` f524b8a7.
- The turbine instantiates 0.5 x 100000.0 = 50000.0 exactly, so turbine rows must be bitwise.

## Acceptance (judged on these alone)

- C1 the ruling's acceptance (lines 190-195): pre-check over every admitted triple with a bases entry,
  `construct_unavailable` included, 0 problems, one log line per ratio parameter; turbine rows bitwise; pump and
  compressor rows that were VERIFIED stay VERIFIED, each with old and new work; matrix count does not drop (>= 26/55).
- C2 tests: a synthetic block with r x P_feed outside a method's domain gives
  `coverage_parameter_out_of_domain(...)`; a Pa-valued `pressure_drop` is not checked.
- C3 the pr-c1 finding renamed as above.
- C4 `registry_sha256` move registered with cause; `compiler_sha256` unchanged; no served digest moves; F0 PASS; ruff
  clean; the battery once at the end: copy `~/.cache/line07/x08-wo2c.sh` to `~/.cache/line07/x08-r11b.sh` (GATE tag
  `x08-r11b`, diff base 6b3683f9, exclusions `std/machines.py`, `registry/builtin`), run it through
  `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh x08-r11b <cmd>` in the background, wait for the
  notice; report GATE line, pytest counts (0 failed), slice SUMMARY (8/8), matrix count. Remove `/tmp/slice-e2e-*`
  afterwards.

## Report (200 to 300 words)

Commits; C1-C4 with numbers; DECISIONs; tokens used.
