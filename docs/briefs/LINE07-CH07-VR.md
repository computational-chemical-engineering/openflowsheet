# LINE07-CH07-VR: `phase/contract.py` first, then `application/v2_compiled_run.py` (in-module) (opus-engineer)

Standing rules: `docs/LINE07_RULES.md` (read "Code health" and the git rules). Do not spawn sub-agents yourself. Do
not push.

## Task

Carry out work order VR of the CH07 split plan exactly as written: `docs/design/CH07-split-plan.md` on `wp/CH07`,
section 4.6 (contract.py first: `_Run.blocked`, `_Run.screen`, `solve`; then v2_compiled_run.py: `_topology`,
`_start`, `V2Problem.__init__` (`compile_problem` stays called there: PERF seam), `V2Problem._routed`, `_carriers`,
`_unit_code_start`, `_flash_start` (the `_STARTS` dispatch signature stays)), section 2 (constraints, seams 2.4,
hazards 2.5, performance 2.6), section 5 (sequence: contract's src commits first so the rider is paid even at the
cap, then v2_compiled_run's, static trial, **full gate G2** at the last src commit, retarget commit if any, docs
commit; trailer `Codehealth-Debt: <before> -> <after>`; VR is **not hashed**: no identity commit), section 6 (gates).
Read `docs/CH07_DECISIONS.md` first, from "## CH07-M1" to its end (PC's, VC's and MM's DECISIONs show the accepted
helper forms). Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/ch07`, branch `wp/CH07`, **WO base
`77fbdfcf`** (the orchestrator's MM judgment; M1, M1FIX, M2, PC, VC, MM in). Continuation is allowed (plan D3): at
about 150k context commit what is complete, write the stop point, end; a fresh engineer continues.

## Facts established

- Module set at base: contract.py 68.6, v2_compiled_run.py 226.2 (plan; confirm with `codehealth scan` first and
  report the measured values). arch 102 violations, 1 cycle, 11 edges; F0 PASS M1..M9; patch_noop 1 flag
  `tests/test_f8_platform_refs.py:245`. Pins after MM: `COMPILER_SHA256_PIN` 84ede3cd, registry 03aa9f67; VR must move
  neither (if a pin test fails, that is a STOP).
- Quiet standing sets (BASELINE CH07-WO0-QUIET): G3a 4628 passed 0 failed; G3b 309 passed 0 failed; full suite 25110
  passed, 116 skipped, 18 xfailed, 0 failed. G3a/G3b/G5 commands in `~/.cache/line07/ch07/quiet_chain.sh`. G2 is
  `codehealth gate --mode refactor --base <WO base> --require-gain --json ~/.cache/line07/ch07/VR-full.json` (no map:
  the tests tier runs the full suite); pass is exit 0. **Standing in G2** (FINDING LINE07-TESTHEALTH-MPDPS): the 5 ids
  of STOP CH07-PC-G2 in `tests/w3/test_w3_flash_totality.py` (mpmath `mp.dps` leak between xdist workers' reference
  scripts, independent of CH07). If the tests tier fails with exactly a subset of those 5 ids, report "G2 met with
  standing ids". A wall-budget test that fails only inside the full suite follows RULE CH07-PC-RULE-1 (its module
  alone, serial, at base and head, within budget, head not slower by more than 5 %). Any other failing id is a STOP.
  Launch G2 through run.sh with `LINE07_CORES=12`.
- G1 reading (CH07-M1-RULE-2): judged on the static checks other than `config`; static config
  `~/.cache/line07/ch07/static-VR.toml` (copy static-MM.toml, base `77fbdfcf`). Any other failing check is a miss.
- G5: VR moves no hash, so compare unmoved (no `--moved`) against `~/.cache/line07/ch07/mm-counts` (MM's head; src
  identical to the WO base): must PASS; clean tree; `flags` unmasked (a `load` flag from another session's run: re-run
  once on a quiet host).
- Bitwise (as PC, VC, MM): record the results (or exception type and text) of the split functions of 4.6 (both files)
  and of the public `solve`, `compile_problem` as called from `V2Problem.__init__`, serial at base and head over tests/f4
  f5 f6 w3 x08 x09 prisma and `tests/test_perf3_verifier_bookkeeping.py`; report calls compared and differing (must be
  0).
- **Host sharing and waiting:** other suites may run on this host. Run G2, G3a, G3b and G5 one at a time; before each,
  check `pgrep -af 'pytest|benchmarks.perf'`. If one runs, wait for it with a Monitor until-loop on its process id
  (`kill -0 <pid>`), never on `pgrep -f <pattern>` (FINDING LINE07-WAITLOOP: the pattern matches the waiting loop
  itself). Your own long runs: `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh <name> ...` with
  `run_in_background`, and wait for its completion notice. **Set `LINE07_CORES` to the run's worker count** (12 for
  G2 and the full suite, 8 for G3a, 1 for serial runs): jobwatch caps the job's cgroup at `CPUQuota = cores x 100%`,
  default 1 core (FINDING LINE07-JOBWATCH-CORES: two PC G2 runs timed out at 40 % that way). Every pytest run passes
  `--basetemp=/home/eajfpeters/.cache/line07/pt/<run name>` (TR09's `/tmp` is a tmpfs with 1M inodes; a full suite's xdist
  temp dirs filled it at 10:50Z and errored 870 tests: FINDING LINE07-TMP-INODES). For the G2 gate (whose command
  you cannot extend), set `TMPDIR=/home/eajfpeters/.cache/line07/pt/<run name>` in its environment instead. Do not run the bitwise recorders while G2 runs. G2 holds
  the host about 40 min.
- Anti-gaming (DECISION LINE07-CH-GAMING-1): (a') rises outside the module set <= 0.2 x the module set's fall; (a'')
  report the `shape (touched, python)` line, module-set cognitive total must not rise; `[diff] strict = true`: no allow
  suppressions, no ignore markers, no `.codehealth/*` edits. Do not pack lines with `# fmt: skip` to meet an NLOC
  limit (CH07-M2-NOTE-1).
- Downstream: the second capability-contract trial (GAP-1/GAP-2, `docs/derivations/F6GAP-rulings.md`) may run in
  parallel in its own worktree on `material/model.py`, `phase/flash.py`, `verify/phase_check.py`,
  `verify/v2_certificate.py`; VR touches none of these. Keep every seam of 2.4 and every refusal code exactly.

## Acceptance (judged on these alone; a miss is a miss)

G1, G2 (as above), G3a, G3b, G4, G5, G6 (contract <= 32 and v2_compiled_run <= 85, the ceilings of 4.6, every new
helper <= 6, no brain function in the module set, NLOC contract < 1000 and v2_compiled_run < 2000, DIFF PASS, every
pre-existing file outside the module set unchanged), G7 (whole-tree `ruff check .`, `ruff format --check .`, mypy),
G8, G9 (no new import edge), G10 (registry unmoved); (a'), (a''); bitwise 0 differing. Thread pins and
`PYTHONPATH=src` on every local run; tools by absolute path from the main checkout as section 6 lists.

## STOP (commit what is complete, write the stop in `docs/CH07_DECISIONS.md`, report)

Any count difference in G5; any bitwise difference; a moved pin; a failing id in G2 outside the 5 standing ones, or in
G3a/G3b; a needed edit outside `phase/contract.py`, `application/v2_compiled_run.py` and a retarget test (tests that
patch or call a moved name directly may be retargeted by name, each listed in a DECISION); a reading of 4.6 the plan
does not settle that would change numerics, a refusal, an order of terms or a digest. At about 150k context: commit,
write the stop point, end.

## Report (200-300 words)

Commits; module-set debt before -> after per file and each 4.6 function's debt; `debt flow` and `shape` lines; G1
exit and checks; G2 exit and counts; G3a/G3b counts; G4, G5, G8, G9, G10 lines; bitwise; any DECISION or STOP; where
it stopped if it stopped; context used.
