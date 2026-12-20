# LINE07-CH07-M2: `phase/multiphase.py`, set logic and spec flashes (opus-engineer)

Standing rules: `docs/LINE07_RULES.md` (read "Code health" and the git rules). Do not spawn sub-agents yourself. Do
not push.

## Task

Carry out work order M2 of the CH07 split plan exactly as written: `docs/design/CH07-split-plan.md` on `wp/CH07`,
section 4.2 (the design; its line numbers are pre-M1, locate the functions by name), section 2 (constraints: bitwise
behaviour, the gate's static rules, identity mechanics, the seams of 2.4, the numerical hazards of 2.5, the
performance rules of 2.6), section 5 (sequence, commit trailer `Codehealth-Debt: <before> -> <after>`, identity
commit), section 6 (gates). Read `docs/CH07_DECISIONS.md` first, from "## CH07-M1" to its end (M1's moves, the
rulings CH07-M1-RULE-1..3, CH07-M1FIX-1, CH07-M1-MET). Work in the worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/ch07`, branch `wp/CH07`, **WO base `ee3976da`** (the wp/CH07
head; M1 and M1FIX in).

## Facts established

- After M1: module set (multiphase.py, rachford_rice.py, pure_saturation.py) debt 300.2; arch 102, 1 cycle, 11 edges;
  `COMPILER_SHA256_PIN` a96f1e20 (the value M2's identity commit replaces); F0 PASS M1..M9; patch_noop 1 flag
  `tests/test_f8_platform_refs.py:245`; base counts `~/.cache/line07/ch07/base-counts`.
- Quiet standing sets (BASELINE CH07-WO0-QUIET): G3a 4628 passed 0 failed; G3b 309 passed 0 failed. Any failing id is
  new. The G3a/G3b/G5 commands are in `~/.cache/line07/ch07/quiet_chain.sh` (copy them, run in this worktree).
- G1 reading (CH07-M1-RULE-2): judged on the static checks other than `config`, all ok, with `literals` ok except the
  two `COMPILER_MODULES` entries plan 2.3 mandates (name them). Write the static config to
  `~/.cache/line07/ch07/static-M2.toml` with base `ee3976da`.
- G5 (CH07-M1-RULE-3): `counts_equal.py` masks `log`; `structural_sha256` only via `--moved`; `flags` is not masked, so
  a `load` flag is a miss. **Host sharing:** a second engineer (wp/F6WO6, its own worktree) may run test suites on this
  host. Run G3a, G3b and G5 one at a time, and before each check `pgrep -af 'pytest|benchmarks.perf'` shows no other
  suite; if one runs, wait for it with a Monitor until-loop (no foreground sleep). Two concurrent suites made G3 hang
  at 97-98% before. Targeted tests on the files you touch are fine at any time.
- M1's bitwise method: record the calls of the touched functions at base and head (serial run), compare; M1 compared
  97,314 calls with 0 differing. Do the same for the M2 functions.
- Anti-gaming (DECISION LINE07-CH-GAMING-1, `docs/LINE07_DECISIONS.md` on main), in addition to G6: (a') in the `debt
  flow` line of `codehealth diff`, rises in files outside the module set stay at or below 0.2 x the module set's
  fall; (a'') report the `shape (touched, python)` line; the module-set cognitive total must not rise; an unchanged
  cognitive total while debt falls is relocation and the reviewer will weigh it. `[diff] strict = true` is on: no
  allow suppressions, no ignore markers, no `.codehealth/*` edits.
- Layering: M1's violation came from a split module importing a layer above `phase` (CH07-M1-2). A new helper module
  imports nothing that multiphase.py does not already import from the same layer or below; G9 must stay at 102/1/11.

## Acceptance (judged on these alone; a miss is a miss)

G1 (per RULE-2), G3a, G3b, G4, G5, G6 (module set <= 185, the function ceilings of 4.2, every new helper <= 6, no
brain function, multiphase NLOC < 2000, DIFF PASS), G7 (whole-tree `ruff check .`, `ruff format --check .`, mypy),
G8, G9, G10, G12 as section 6 states, with the identity commit of section 5 ((a) to (d), (f); the moved-pins constant
is `CH07_M2_MOVED`); (a') and (a'') above. Thread pins (`OPENBLAS/OMP/MKL_NUM_THREADS=1`) and `PYTHONPATH=src` on
every local run. Tools by absolute path from the main checkout as section 6 lists. Long runs via
`/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh <name> ...` with `run_in_background`.

## STOP (commit what is complete, write the stop in `docs/CH07_DECISIONS.md`, report)

Any differing leaf other than `/model_version` in G12 (b); any count difference in G5 other than a load flag caused by
a concurrent suite (then re-run once on a quiet host); a new failing id in G3a/G3b; a needed edit outside
`phase/multiphase.py` and new modules under `phase/` (other than tests' pins the identity commit names, and tests that
patch a moved seam, by name); a reading of 4.2 that the plan does not settle and that would change numerics; a seam
of 2.4 whose signature or call form would change. At about 150k context: commit, write the stop point, end.

## Report (200-300 words)

Commits; module-set debt before -> after and each 4.2 function's debt; the `debt flow` and `shape` lines; G1 exit and
checks; G3a/G3b counts against the quiet set; G4, G5, G8, G9, G10 lines; bitwise calls compared and differing; G12
(a) line and (b) result; the new `COMPILER_SHA256_PIN` 8 chars; any DECISION or STOP; context used.
