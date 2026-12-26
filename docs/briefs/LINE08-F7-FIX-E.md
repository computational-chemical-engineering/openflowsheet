# LINE08-F7-FIX-E: the index guard in its own scales; the largest flows and the notices in the checkpoint

Build lane, `opus-engineer`. Worktree `.claude/worktrees/f7`, branch `wp/F7` (head 2d8c52468). Do not spawn sub-agents, do not push. **Budget: 120k tokens planned, 200k hard stop** (then commit what is complete, write where you stopped, end). Read by `grep` and ranges. Rules: `docs/LINE08_RULES.md` and, through it, `docs/LINE07_RULES.md`.

**The authority is `docs/design/F7-rulings-R4.md`, read whole.** Build its section 4: two commits, `F7-FIX-E (1)` the guard (tests R4-1 to R4-6) and `F7-FIX-E (2)` the checkpoint (R4-7 to R4-9), then R4-10. Every number and tolerance is there; none is yours to choose. Each test must be seen to fail as its line says, on the unrepaired code or on the named wrong variant; keep that output.

**To watch.**
- R4-10 is the proof that no trajectory moves: hash every record of `tests/f7` at 2d8c52468 and after each commit, as F7-FIX-B and F7-FIX-C did (`docs/F7_DECISIONS.md`; the comparison script's name is there or in `~/.cache/line07`). Notices included. The only runs that may change are those with checkpoints whose outlet closes (2.1): name each.
- `min_weight_full_bipartite_matching` raises where there is no perfect matching: that is "singular, no estimate", and nothing else that it raises may be read so.
- Stored zeros are dropped before the matching; `np.ldexp` gets the sum of the exponents at once (e = 1e-200 in R4-1 depends on it).
- The new bodies must be read by a resumed run: R4-8 is the first time that this is run, since the ruling only read it. Byte equality of E-F7-9 and E-F7-10 stays.
- `ledger.closure` stays optional and unwritten here.

- **The amendment in 1.1 is part of the ruling:** weights -log2, rounded to multiples of 2^-20. With raw weights scipy's matching runs without end on some near-singular blocks, which in production is a run that never ends. My script is `~/.cache/line07/r4chk/e.py` (seeds 18, 177, 240, 348, 396, 437 with `dep=True, grid=False` hang). Add test R4-11: these six blocks return, and are refused; a process with a time limit shows that raw weights do not. If a block still hangs on the grid, stop.

**Stop:** a test of R4 that cannot pass with the ruling's numbers; a moved bit outside 2.1.

**Acceptance, fixed now.** R4-1 to R4-11; `tests/f7` whole, `tests/test_f7_*.py`, the message, schema and checkpoint tests, the surface suites, ruff, mypy, `codehealth diff --base 2d8c52468 --head HEAD` without an unexplained rise, `python scripts/corpus_identity.py --check` PASS. The cost per held solve on the drum, before and after. The evidence manifest of F7 is re-taken last, in its own commit. No wide run and no prepush: the orchestrator does them.

**Speed.** Split the slow test lists into independent parts and run them side by side within the two processes; a script of yours ends in about a minute unless its answer needs more.
**Runs.** `.venv/bin` of the root checkout first on PATH, `PYTHONPATH=src`, OPENBLAS, OMP and MKL threads 1, at most 2 processes, each through `~/.cache/line07/light.sh`. DECISION, FINDING and MEASURED lines in `docs/F7_DECISIONS.md`, part F7-FIX-E. Register, if needed: R-1363, R-1364. The commit hook may fail on the ledger rows that wp/F7 gets with main (known): `--no-verify` for that cause alone, after ruff passes. Named paths, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`, `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. No em dashes.
**Report (at most 200 words):** R4-1 to R4-11, each with its number and that it failed before; runs that moved; the cost; not verified.
