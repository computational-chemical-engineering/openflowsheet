# LINE07-CH07-VC: `verify/v2_certificate.py` (in-module) (opus-engineer)

Standing rules: `docs/LINE07_RULES.md` (read "Code health" and the git rules). Do not spawn sub-agents yourself. Do
not push.

## Task

Carry out work order VC of the CH07 split plan exactly as written: `docs/design/CH07-split-plan.md` on `wp/CH07`,
section 4.4 (the design: the splits of `_Verifier.compiled_checks`, `route`, `point_checks`, `bind`, `audit`,
`form_checks`, `sourced`, `select`; every helper a private method of `_Verifier`; the seams `select`'s signature,
`phase_check` and `stream_point_checks` called from `point_checks`, the PERF `counted` wrappers on `mass_flow`,
`energy_units`, `unit_tolerance` unchanged), section 2 (constraints), section 5 (sequence: src commits, static trial,
**full gate G2** at the last src commit, retarget commit if any, docs commit; trailer `Codehealth-Debt: <before> ->
<after>`; VC is **not hashed**: no identity commit), section 6 (gates). Read `docs/CH07_DECISIONS.md` first, from
"## CH07-M1" to its end (PC's DECISIONs CH07-PC-1..4 show the accepted forms: frames, contexts, closures as methods).
Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/ch07`, branch `wp/CH07`, **WO base `8180f58c`** (the
orchestrator's PC judgment; src identical to a5402a35; M1, M1FIX, M2, PC in).

## Facts established

- Module set at base: v2_certificate.py debt 218.8 (plan; confirm with `codehealth scan` first and report the
  measured value); file 1652 lines. arch 102 violations, 1 cycle, 11 edges; F0 PASS M1..M9; patch_noop 1 flag
  `tests/test_f8_platform_refs.py:245`.
- Quiet standing sets: G3a 4628 passed 0 failed; G3b 309 passed 0 failed; full suite 25110 passed, 116 skipped, 18
  xfailed, 0 failed (BASELINE CH07-WO0-QUIET). G3a/G3b/G5 commands in `~/.cache/line07/ch07/quiet_chain.sh`. G2 is
  `codehealth gate --mode refactor --base <WO base> --require-gain --json ~/.cache/line07/ch07/VC-full.json` (no map:
  the tests tier runs the full suite); pass is exit 0. **Standing in G2** (FINDING LINE07-TESTHEALTH-MPDPS, judged at
  PC): the 5 ids of STOP CH07-PC-G2 in `tests/w3/test_w3_flash_totality.py` (mpmath `mp.dps` leak between xdist
  workers' reference scripts, independent of CH07). If the tests tier fails with exactly a subset of those 5 ids, report
  "G2 met with standing ids". A wall-budget test that fails only inside the full suite follows RULE
  CH07-PC-RULE-1 (its module alone, serial, at base and head, within budget, head not slower by more than 5 %). Any
  other failing id is a STOP. Launch G2 through run.sh with `LINE07_CORES=12` (run.sh refuses without it and puts
  `TMPDIR` on home).
- G1 reading (CH07-M1-RULE-2): judged on the static checks other than `config`; static config at
  `~/.cache/line07/ch07/static-VC.toml` (same as static-PC.toml). Any other failing check is a miss.
- G5 (CH07-M1-RULE-3, CH07-PC-4): VC moves no hash, so compare unmoved (no `--moved`) against `pc-counts` (PC's
  head; src identical to the WO base): must PASS; run on a clean tree (an uncommitted file sets `git_dirty`); `flags`
  unmasked.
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
- Order of state: in `compiled_checks` the assignments to `self.*` (plan 4.4: 606-617, 711, 727 at the plan's
  commit) keep their order relative to the early returns (623-633, 728-733). Re-locate the line numbers at the base.

## Acceptance (judged on these alone; a miss is a miss)

G1, G2 (as above), G3a, G3b, G4, G5, G6 (module set <= 60, the ceilings of 4.4, every new helper <= 6, no brain
function in the module set, DIFF PASS, every pre-existing file outside the module set unchanged), G7 (whole-tree
`ruff check .`, `ruff format --check .`, mypy), G8, G9 (no new import edge), G10, G11 (the plan's falsifier for VC, or,
if 4.4 names none, one mutation of a split helper that a test must catch: it fails the test, reverted, quoted in the
commit message); (a'), (a''). Bitwise: as in PC, record the results (or exception type and text) of the eight split
methods and of `phase_check`/`stream_point_checks` as called from `point_checks`, serial at base and head over tests/f4
f5 f6 w3 x08 x09 prisma and `test_perf3_verifier_bookkeeping.py`; report calls compared and differing (must be 0).
Thread pins and `PYTHONPATH=src` on every local run; tools by absolute path from the main checkout as section 6 lists.

## STOP (commit what is complete, write the stop in `docs/CH07_DECISIONS.md`, report)

Any count difference in G5; any bitwise difference; a failing id in G2 outside the 5 standing ones, or in G3a/G3b; a
needed edit outside `verify/v2_certificate.py` and a retarget test (tests that patch or call a moved name directly may
be retargeted by name, each listed in a DECISION); a reading of 4.4 the plan does not settle that would change
numerics, a certificate row, its order or a digest. At about 150k context: commit, write the stop point, end.

## Report (200-300 words)

Commits; module-set debt before -> after and each 4.4 function's debt; `debt flow` and `shape` lines; G1 exit and
checks; G2 exit and counts; G3a/G3b counts; G4, G5, G8, G9, G10, G11 lines; bitwise; any DECISION or STOP; context used.
