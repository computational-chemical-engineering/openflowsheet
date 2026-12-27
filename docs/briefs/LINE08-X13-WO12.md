# LINE08-X13-WO12: the splitter's part in the third start (W9), and a rehearsal of other platforms

Build lane, `opus-engineer`. Worktree `.claude/worktrees/x13`, branch `wp/X13` (head 7a745f5cb). Other engineers work in other worktrees; touch none. Do not spawn sub-agents, do not push.
**Budget: 110k tokens planned, 180k hard stop** (then commit what is complete, write where you stopped, end). Rules: `docs/LINE08_RULES.md` and, through it, `docs/LINE07_RULES.md`.

**Why.** CI run 51882856708 ended two registered VERIFIED cases in STAGNATION on Windows. The third start gives the recycle the whole outlet of the splitter, and Newton's matrix is then singular. X13's push waits for this order.

**Part 1, W9.** `docs/derivations/X13-rulings.md` section 14, as written, and spec rows X13.A50 and X13.A52. Look first for other units whose start copies one inlet to several outlets; report them, change none.
Acceptance: A52 with its control; A50 (a) to (d), A42 and A51 as the ruling says, those named there bitwise unchanged; every run that converges at the first or second start has the same bytes as at 7a745f5cb (show it on `tests/x13`'s converging runs and by F0); no `model_version` or metadata digest moves. If `compiler_sha256` moves, its pins in one commit with a proof.

**Part 2, the rehearsal.** The specifier reproduced Windows by moving `exp` and `log` of `math` and `numpy` in one result of four by one unit in the last place, fixed by the bits of the result (ruling 14, "Reproduced here").
1. Make it a small tool, `scripts/platform_rehearsal.py`: `--seed n -- <pytest arguments>` runs pytest under that change (a pytest plugin or a wrapper in the test process), prints one summary line with the failed ids. No file under `src/` knows of it. Say which calls it reaches and which not (CasADi's compiled code, OpenBLAS).
2. Run `tests/x13` and `tests/f7` under seeds 1, 2 and 3 on Haswell and once on `OPENBLAS_CORETYPE=Nehalem` with seed 1, files side by side in at most 3 processes, in the background.
3. For each failure: is it an exact pin that is judged on the reference platform only (the suite has its own rule for these: say which), a registered number that rounding decides, or a run that does not converge? Repair the first kind by the suite's rule. **The other two are a stop for that test:** report it with its numbers, do not change the assertion.

**Stops.** A steady result or digest that moves; a case of Part 1 that the ruling does not cover.
**Checks.** `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH`, `PYTHONPATH=src:tests`, OPENBLAS, OMP and MKL threads 1; short runs through `~/.cache/line07/light.sh`; at the end `ruff check .`, `ruff format --check .`, `mypy`, `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base 7a745f5cb --head HEAD`, `python scripts/doc_pages.py --check`, `python scripts/corpus_identity.py --check` (F0), `tests/x13`, `tests/test_perf2_reconstruct.py`, `tests/test_t07_global_state.py` and `tests/f5/test_phase_report.py` on the clean tree. **The orchestrator does the prepush.**
Faults only in scratch copies (own folder by `mktemp -d -p ~/.cache/line07`); no commits while tests run; stop only your own processes, by their own id; no waiting loop in a second shell. DECISION, MEASURED and FINDING lines in `docs/X13_DECISIONS.md`, part X13-WO12. Register number R-1342.
Commits prefixed `X13-WO12`, named paths, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`, `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. No em dashes.
**Report (at most 250 words):** A52 and the variants that fail (of 41, three cases) with W9; what stayed bitwise; the rehearsal's failures by kind; decisions; not verified.
