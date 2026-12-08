# LINE07-X08-WO2c2 (W2): the Rachford-Rice termination (design round 4)

Build lane, `opus-engineer`; phase logic, so the X08 package `reviewer` pass covers it. **Do not spawn sub-agents
yourself.** Rules: `docs/LINE07_RULES.md` on main (read it first). **Hard budget 150k context**: read by line range. At
the cap commit what is complete, write where you stopped in `docs/F6_DECISIONS.md` `## X08-WO2c2`, end. No push. Report
200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08`, base **8a1da71e** (the head after
X08-R11b; state `git log -1`). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.:scripts`. Scratch `~/.cache/line07/x08-wo2c2-scratch/`. Nobody else works in the tree. Probes that
need an older tree go in your own detached worktree under the scratch directory (remove it at the end).

## Binding (read these lines only)

`/home/eajfpeters/Code/OpenFlowsheet/docs/derivations/F6-X08-round4-rulings.md` (main, 132 lines; read it whole):
§1 rulings, §3 the algorithm (implement exactly this), §4 the gate, §5 the work order (files, commits, acceptance a-d),
§6 falsifiers F1-F4 (literals exact), §7 open questions with defaults. Round 3 item 1 (`F6-X08-round3-rulings.md`
lines 15-75) only for the c1-i and c1-iii tests it names.

## Facts

- The current RR is X08-WO2c's (1b0cfb6f: Jacobi scaling + 4-ulp stop) in `src/openflowsheet/phase/multiphase.py`
  `_rachford_rice` (about 323-383 at 6b3683f9). Round 4 keeps the scaling and replaces the stop and the line search.
- X08-WO2c's log: `docs/F6_DECISIONS.md` `## X08-WO2c` (worktree, from line 2990). Its harness and plugins are in
  `~/.cache/line07/x08-wo2c-scratch/` (`logs.sh`, `shadow.py`, `phasediff.py`, `plugin/`, `align.py`, `certdiff.py`):
  copy them to your scratch, do not edit them in place, do not edit `src/` to capture. Add the 40-digit evaluator (mpmath
  in the main .venv; check with `python -c "import mpmath"`, else use `decimal` at 40 digits).
- `multiphase.py` is in `COMPILER_MODULES`: `compiler_sha256` moves (base f524b8a7 at 6b3683f9; R11b does not move it);
  register it in its own commit with cause.
- **Solve-gate reference (orchestrator amendment to §4's "against f3de015f").** X08-R11b changed the coverage pressures
  after f3de015f, so f3de015f's solve logs differ from the base at points unrelated to the RR. Take the reference logs
  at 8a1da71e with only `src/openflowsheet/phase/multiphase.py` taken from f3de015f (in a detached worktree), and the
  after-logs at your head. §4's RR gate (every call, 40 digits) needs no reference tree. Report the base calls that fail
  the RR gate from the reference run (the (α″) list).
- X08-WO2c's measured base: 62538 RR calls over tests/f5, f6, t03_phase; worst MG-TBETA call 43807 (F2); 52 calls at
  the 500 cap; 220 solves beyond 1e-8 at slots β 1e-12..1e-8; 60 set changes at the decanter's trace-H points.
- Base battery after X08-R11b: `GATE x08-r11b registry=0 records=0 matrix=1 zeroflow=0 ruff=0 format=0
  docpages=0 pytest=0 slice=0 f0=0`; pytest 4960 passed, 28 skipped, 10 xfailed, 0 failed; slice 8/8; matrix 26/55;
  `registry_sha256` 04e2648c; `compiler_sha256` f524b8a7 (`~/.cache/line07/x08-r11b.log`).
- The X08 case and A21's `vapor`-dormant pattern stay strict xfails on `stream_point.H` (X08-WO2-F2) until X08-WO2d (c2).
  Do not convert them.

## Rejected (do not reopen)

The 4-ulp move stop; tuning τ, the factor 3, the (γ) constants or the pass bound; reverting 1b0cfb6f; `within_tau_beta`
(c2, X08-WO2d); any certificate tolerance; the engineer proposal of X08-WO2c (predicted-decrease acceptance).

## Task (commits per §5: algorithm; tests; re-pin; log; messages `X08-WO2c2: ...`)

0. Reference logs (RR calls with operands, solves, certificates) as above.
1. §3 exactly in `_rachford_rice`, its docstring (including §3.6's π > S note) and constants.
2. Tests in `tests/f5/test_rachford_rice.py`: F1-F4 with the stated bounds and lstsq counts (`monkeypatch` counter).
   Show each of F2, F3, F4 failing at 6b3683f9's RR (run it against that file in your detached worktree; record the
   numbers, do not commit a failing test).
3. Shadow run over tests/f5, tests/f6, tests/test_t03_phase* with the RR gate on every call (acceptance c), then the
   solve classification (acceptance d).
4. `compiler_sha256` re-pin commit; log `## X08-WO2c2` with every number of c and d and the open questions' counts.

## Acceptance (judged on these alone; §5 a-d)

a, b, c, d as written in §5, with the numbers quoted. d's battery: copy `~/.cache/line07/x08-wo2c.sh` to
`~/.cache/line07/x08-wo2c2.sh` (GATE tag `x08-wo2c2`, diff base 8a1da71e, exclusion `phase/multiphase.py`), run it through
`/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh x08-wo2c2 <cmd>` in the background, wait for the
notice; report the GATE line, pytest counts (0 failed), slice SUMMARY (8/8), matrix count. Start it with >= 40k context
left. Remove `/tmp/slice-e2e-*` afterwards. A miss in c or d is a STOP to the design lane: commit what is complete,
list the failing calls/solves with operands in the log, report.

## Report (200 to 300 words)

Commits; a-d with numbers (calls, max units, (N)/(Fl)/(C) counts, hold re-solves, base calls failing the gate, max
passes and max(passes - 2Λ), solve classes with counts); F2-F4 numbers at 6b3683f9; DECISIONs; tokens used.
