# LINE07-X08-R9 (W2): the settle pass at a converged attempt (ruling 11); closes ESCALATION X08-R1-Q1

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
**Hard budget 150k context**: at the cap commit what is complete, write in `docs/F6_DECISIONS.md` `## X08-R9` where you
stopped, end. No push. Report 200 to 300 words. Read narrowly (`grep -n`, `sed -n`); read by function.

Why now (moved ahead of R2..R6, DECISION LINE07-X08-R1-Q1 in `docs/LINE07_DECISIONS.md` on main): X08-R1's outlet
triggers make a cold solve with every inlet dormant take 2 attempts; the label row enters at attempt 1 and one Newton
step leaves ĥ_O 1 ulp from ĥ_I. That is finding F6-W5b1b-F1's start-dependent ulp, on a label row, which ruling 11's
settle pass removes by construction.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (head c707c87b, the X08-R1 result; `git
log -1` and state it). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`.
No other agent runs. Edits: `src/openflowsheet/phase/contract.py` (the call only), the `V2Problem` (`settle`), the
`CompiledProblem` protocol (optional member), tests, digests the change moves (registered). Read only: `verify/`,
`material/`, `methods/`, `models/`, `std/`. Scratch worktrees for a before/after log go under
`~/.cache/line07/x08-r9-scratch/` (not `/tmp`; R1's filled it) and are removed with `git worktree remove` at the end.

## What is binding (read these lines only)

- `docs/derivations/F6-X08-batch-rulings.md` (on main) §11, lines 359-385: the design, acceptance, texts 7-9 and S-3
  (the orchestrator applies the texts).
- The X08-R1 section in `docs/F6_DECISIONS.md` on wp/X08 (`## X08-R1`, the ESCALATION X08-R1-Q1 item and the solve
  log's method).

## Facts established

- At X08-R1's head (c707c87b) the battery (`~/.cache/line07/x08-r1.log`) fails exactly these four, all on the 1-ulp
  label (`h_label` residual 0x3dd0... / 0xbdd0..., not `+0.0`):
  `tests/f6/test_std_heater.py::test_f6s_a4_dormant_inlet_label_is_bitwise_the_inlet`,
  `tests/f6/test_std_mixer.py::test_f6s_a2_all_inlets_dormant_label_is_bitwise_the_first`,
  `tests/f6/test_v2_certificate_forms.py::test_cf2_dormant_sheet_cases_are_verified[mixer-residual.mixer.h_label]` and
  `[heater-residual.heater.h_label]`. Battery otherwise: 4854 passed, 15 xfailed, slice 8/8, F0 PASS, matrix 19/50.
- Findings F6-W5b1b-F1 and F6-W5b2b-F3: a solved copy lands ±1 ulp off its label depending on the start.
- X08-R1's solve log: 221 solves before, 222 after, 206 identical; FB-04, Q1.A9 (a), (c), `test_fb04_verified` bitwise.

## Task (one commit per step, `X08-R9: ...`)

Step A (DECISION LINE07-slice-tmp; mechanical, first, own commit): `scripts/slice_e2e.py` leaks its whole work dir
per run (`work = (arguments.work or Path(tempfile.mkdtemp(prefix="slice-e2e-"))).resolve()` at about line 1376; only
`work / "projects"` is removed at about 1394). About 11k files per run; 47 leaked dirs exhausted /tmp's inodes on
TR09 on 2026-12-07 and every session's shell failed (X08-R1's ENOSPC). Fix: when the script made `work` itself (no
`--work`), remove it with `shutil.rmtree(work, ignore_errors=True)` in a `finally` around the run; with `--work`
given, keep today's behaviour. Check: `ls -d /tmp/slice-e2e-* | wc -l` is the same before and after one
`python scripts/slice_e2e.py` run, and the run's SUMMARY is unchanged. No other edit in this commit.

1. `CompiledProblem.settle` (optional protocol member) and its call in the contract on a CONVERGED attempt's x before
   any closure test reads it; the settled x is what `ContractResult` returns. Not called when not implemented.
2. `V2Problem.settle`: x[target] := x[source] exactly (`+0.0` for a `zero` label) for every present label row and every
   copy row of a `copy_inlet` unit, in plan order; returns `x` itself when nothing changes.
3. Tests: the four failing tests above pass unchanged (no tolerance edited); the §11 acceptance tests; a mutation (settle
   disabled) makes at least one of them fail naming the row.
4. Before/after solve log over `tests/f5 tests/f6` (outcome, attempts, sha256 of x), every move registered with its
   cause (copy or label target, ≤ 1 ulp, listed). Log `## X08-R9` in `docs/F6_DECISIONS.md`.

## Acceptance (judged on these alone)

- C1 the four X08-R1-Q1 tests pass; `test_q1_a9_a_the_root_from_the_probes_cold_start` and
  `test_f6s_a4_c5_dormant_from_a_far_start_is_bitwise` pass; F6S.A3/A5 and Q1.A9 (a) bitwise from every measured start
  (0.0, -1e5, 1e6, 2.9e6, 1.5 ĥ_I).
- C2 F5 solves bitwise and `settle` never called on them (a counter or spy shows 0).
- C3 the solve log: moves only at copy or label targets, each ≤ 1 ulp, listed; E-F6-9 unchanged
  (`zero_flow_coverage --check` PASS, judged 52, failed 0).
- C4 `compiler_sha256`/`registry_sha256` moves registered in the same commits; read-only diff empty; F0 PASS
  (`python scripts/corpus_identity.py --check`); ruff check and format clean.
- C5 the battery once at the end: copy `~/.cache/line07/x08-r1.sh` to `~/.cache/line07/x08-r9.sh` (GATE tag `x08-r9`,
  diff base your start head, read-only list = `verify material methods models std`), run it through
  `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh x08-r9 <cmd>` in the background, wait for its
  notice; report the GATE line, pytest counts, slice SUMMARY (8/8 expected), the matrix count. Start it with at least
  40k context left.

## Report (200 to 300 words)

Commits; C1-C5 with numbers; DECISIONs and findings; tokens used.
