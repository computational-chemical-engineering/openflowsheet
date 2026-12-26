# LINE08-F7-FIX-F: a trace gas that enters a full liquid vessel opens its bubble by chance

Build lane, `opus-engineer`. Worktree `.claude/worktrees/f7`, branch `wp/F7-X13` (head e305dbf3d). Do not spawn sub-agents, do not push. **Budget: 120k tokens planned, 220k hard stop** (then commit what is complete, write where you stopped, end). Read by `grep` and ranges. Rules: `docs/LINE08_RULES.md` and, through it, `docs/LINE07_RULES.md`, newest text in worktree d08f7c. Registers: R-1391, R-1392. This order holds up F7's merge into main.

**The fault, measured.** `tests/f7/test_composed_events.py::test_a_gas_that_enters_a_liquid_opens_a_bubble[1e-07]` failed on CI's Linux x86-64 runner (run 52001246823): the run ends `reinitialisation_failed(EVALUATION_ERROR, time 0)`. It passes on this workstation, but only at that one number. `_entered(feed)`: 1 m3 of liquid NH3 at 300 K and 30 bar, 1 mol/s through it, `feed` mol/s of N2, `bdf.fixed1`, steps of 1 s. With the feed moved by up to 1 % around each value, here:

| Feed, mol/s | Runs | `reinitialisation_failed` |
| --- | --- | --- |
| 1e-7 (1e-9 to 1e-2 relative) | 50 | 11 |
| 1.5e-7; 2e-7; 3e-7; 5e-7 | 21 each | 4; 3; 5; 4 |
| 1e-6 | 21 | 2 |
| below 2.6e-8 | 4 values | `time_step_refused(domain, 0)`, as accepted (Q-AB-4) |

Scripts and output: `~/.cache/line07/f7fixf/`. No run gives a wrong number; the end is typed. But whether a user's run goes on is decided by rounding.

**Authority.** ADR 0066 with Amendments 1 and 2; `docs/derivations/F7-absent.md` (rule 4, Q-AB-4); `docs/F7_DECISIONS.md` (grep `Q-AB-4`, `F7-FIX-C` (3) B5, `entering`). For information: TX has a start step of its own for this under `bdf.variable` (`docs/design/TX-design.md` 2.5, table with N2 into NH3, ruling R5, in worktree tx: read only, a run is reading that tree); R5 calls the row "1e-7; 0 kW" typed and no pass criterion.

**Do:**
1. **The cause.** Which evaluation fails, at which iterate, with which values? What differs between a feed that passes and its neighbour 1e-9 beside it? State the mechanism with numbers before any change. A second hypothesis is tested the same way when the first does not hold.
2. **The repair, if the cause allows one inside the accepted texts:** the opened state is found from a start that is good for a reason and not by luck. Not allowed: a wider tolerance, a number tuned to this case, a retry that hides the cause (a second start is allowed only as a rule that says why it is the better one), a change of what is computed when it does pass.
3. **If it needs a ruling or a new law:** do not build it. Write the smallest case, the mechanism and one proposal, with what it would cost; then make the test honest: at feeds in the band both ends are allowed, the values are asserted where the run goes on, and the limitation is a named finding with the share of refused runs.
4. **The test, in case 2:** the sweep of the table (at least 21 feeds at each value, and 1e-5 and 1e-4 beside them) passes in full, on the default kernel and with `OPENBLAS_CORETYPE` = Nehalem and Sandybridge; a small part of it (under 30 s) becomes the committed test. Without the repair that test must fail.
5. The same sweep under TX's loop, `bdf.variable` at rtol 1e-6, in a scratch copy of `wp/TX` (a36d3565c): the share of refused runs, measured only.

**Acceptance, fixed now:** item 1's mechanism explains both ends of the pair; item 4 or item 3 whole; the feeds that end `time_step_refused(domain, 0)` still do; all other runs of `tests/f7` bit-equal (tools: `~/.cache/line07/txmrg/plug/hashruns.py`, `hash.sh`, `cmp.py`; copy them, write into your own folder), each that moves named with the reason; `tests/f7` passes; ruff, mypy, `generator_checks.py --affected <your start>`, F0.

**Runs.** `.venv/bin` of the root checkout first on PATH, `PYTHONPATH=src:scripts`, OPENBLAS/OMP/MKL threads 1, at most 2 processes, long ones through `~/.cache/line07/light.sh` (its two slots are shared with three other agents). A sweep in three parts takes about a minute. Logs by `grep` and `tail` only.
**Log:** a part F7-FIX-F in `docs/F7_DECISIONS.md`, committed before the last long run. No em dashes.
**Report (at most 200 words):** the mechanism; the repair or the proposal; the sweep before and after per kernel; runs that moved; TX's share; head; not verified.
