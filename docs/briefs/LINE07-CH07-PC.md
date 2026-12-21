# LINE07-CH07-PC: `verify/phase_check.py` (with `verify/phase_check_reads.py`) (opus-engineer)

Standing rules: `docs/LINE07_RULES.md` (read "Code health" and the git rules). Do not spawn sub-agents yourself. Do
not push.

## Task

Carry out work order PC of the CH07 split plan exactly as written: `docs/design/CH07-split-plan.md` on `wp/CH07`,
section 4.3 (the design: the verbatim move of the eight leaf helpers first, then the splits, the spec-row
consolidation only if token-identical, the retarget of `tests/f5/test_phase_check_c1.py`, the falsifier), section 2
(constraints), section 5 (sequence: src commits, static trial, **full gate G2** at the last src commit, retarget
commit, docs commit; trailer `Codehealth-Debt: <before> -> <after>`; PC is **not hashed**: no identity commit), section
6 (gates). Read `docs/CH07_DECISIONS.md` first, from "## CH07-M1" to its end. Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/ch07`, branch `wp/CH07`, **WO base `924de23a`** (M1, M1FIX, M2
in; pin 30270884).

## Facts established

- Module set at base: phase_check.py + phase_check_reads.py debt 230.3 (plan; confirm with `codehealth scan` first and
  report the measured value); phase_check.py NLOC 984. arch 102, 1 cycle, 11 edges; F0 PASS M1..M9; patch_noop 1 flag
  `tests/test_f8_platform_refs.py:245`; base counts `~/.cache/line07/ch07/base-counts`.
- Quiet standing sets: G3a 4628 passed 0 failed; G3b 309 passed 0 failed; full suite 25110 passed, 116 skipped, 18
  xfailed, 0 failed (36 min; BASELINE CH07-WO0-QUIET). Any failing id is new. G3a/G3b/G5 commands in
  `~/.cache/line07/ch07/quiet_chain.sh`. G2 is `codehealth gate --mode refactor --base 924de23a --require-gain --json
  ~/.cache/line07/ch07/PC-full.json` (no map: the tests tier runs the full suite); pass is exit 0.
- G1 reading (CH07-M1-RULE-2): judged on the static checks other than `config`; static config at
  `~/.cache/line07/ch07/static-PC.toml` from base `924de23a`. Any other failing check is a miss.
- G5 (CH07-M1-RULE-3): no `--moved` field (PC is not hashed): counts must PASS unmoved; run it on a clean tree (an
  uncommitted file sets `git_dirty`); `flags` unmasked.
- **Host sharing:** a second engineer (wp/F6WO6) may run suites on this host. Run G2, G3a, G3b and G5 one at a time,
  and before each check that `pgrep -af 'pytest|benchmarks.perf'` shows no other suite; if one runs, wait with a
  Monitor until-loop (no foreground sleep). G2 holds the host about 40 min.
- Layering: `phase_check_reads.py` imports nothing of `openflowsheet.phase`, `material.point_eval`, `material.model`
  (4.3); any new import edge is a G9 miss.
- Anti-gaming (DECISION LINE07-CH-GAMING-1): (a') rises outside the module set <= 0.2 x the module set's fall; (a'')
  report the `shape (touched, python)` line, module-set cognitive total must not rise; `[diff] strict = true`: no allow
  suppressions, no ignore markers, no `.codehealth/*` edits. Do not pack lines with `# fmt: skip` to meet an NLOC
  limit (CH07-M2-NOTE-1).

## Acceptance (judged on these alone; a miss is a miss)

G1, G2, G3a, G3b, G4, G5, G6 (module set <= 60, the ceilings of 4.3, every new helper <= 6, no brain function,
phase_check.py NLOC <= 1000, DIFF PASS), G7 (whole-tree `ruff check .`, `ruff format --check .`, mypy), G8, G9, G10,
G11 (the falsifier fails the test, reverted, quoted in the commit message); (a'), (a''). Bitwise: as in M1/M2, record
the calls of the split functions at base and head (serial) and compare; report calls compared and differing. Thread
pins and `PYTHONPATH=src` on every local run; tools by absolute path from the main checkout as section 6 lists; long
runs via `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh <name> ...` with `run_in_background`.

## STOP (commit what is complete, write the stop in `docs/CH07_DECISIONS.md`, report)

Any count difference in G5; any bitwise difference; a new failing id in G2/G3a/G3b; a needed edit outside
`verify/phase_check.py`, `verify/phase_check_reads.py` and the retarget test (tests that patch or call a moved name
directly may be retargeted by name, each listed in a DECISION); a reading of 4.3 the plan does not settle that would
change numerics or a reported row's order. At about 150k context: commit, write the stop point, end.

## Report (200-300 words)

Commits; module-set debt before -> after and each 4.3 function's debt; `debt flow` and `shape` lines; G1 exit and
checks; G2 exit and counts; G3a/G3b counts; G4, G5, G8, G9, G10, G11 lines; bitwise; any DECISION or STOP; context used.
