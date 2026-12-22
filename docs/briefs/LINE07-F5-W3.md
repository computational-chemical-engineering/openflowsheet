# LINE07-F5-W3: the generalised controller forced on the corpus (ADR 0064 E-F5-2)

Build lane, `opus-engineer` (phase logic and decision equivalence; the reviewer reads it at F5's end). **Do not spawn
sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read first: Pre-1.0 policy,
Code health, Before any push). Create worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f5w3` on a new
branch `wp/F5-W3` from `main` (`git worktree add -b wp/F5-W3 .claude/worktrees/f5w3 main`); F5's later WOs (F5-W5,
F5-WO6) stack on it. No push. **Never use `git stash`.** Commit named paths only, trailers `Co-Authored-By: Claude Opus
5.5 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log choices
as `DECISION F5-W3-n` in `docs/F5_DECISIONS.md`. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no xdist above `-n 3`.
**Hard budget 150k context** (the last two engineers ran to 300k+): read narrowly (`grep -n '^def '` for a file's map,
`sed -n` for one function; never a whole test file or ADR). At 130k commit what is complete, write in
`docs/F5_DECISIONS.md` where you stopped, end.

**Task.** ADR 0064 (`docs/adr/0064-F5-phase-equilibrium.md`) dispatches v1-path runs to the T05b contract (D3) and
runs the generalised attempt controller only on v2-compiled runs (F5-S2b). E-F5-2 (line 119-121): "The same [decision
equivalence over the corpus] with the generalised controller forced (test seam) on every two-candidate point:
identical R0 sequences and bitwise floats, with openings at two-candidate points taken from the provider's TP flash,
as D3's dispatch rule requires." Build that test seam (a test-only way to force the generalised controller on a
v1-path run; no production behaviour change, no new public option) and the E-F5-2 test over the corpus, next to
E-F5-1's. Read also "Alternatives rejected" (:107-108) and Risks item 1 (:160-161).

**Facts (premise check LINE07-PC-B2, judged `docs/LINE07_DECISIONS.md:5655-5666`; 0 unresolved rows):** dispatch and
the attempt loop exist (`contract_dispatch.py:50, :55`; `orchestrator/attempts.py:223`, the v2 loop of F5-S2b); no seam
forces the generalised controller on v1-path runs and no E-F5-2 test exists: the seam is this WO. E-F5-1's test:
`tests/f5/test_dispatch.py:164` (copy how it walks the corpus and compares R0 sequences and floats). Seam patterns to
follow: `tests/f5/test_dispatch.py:96`, `tests/f5/test_settle.py:102`. Paths are relative to `src/openflowsheet/` where
not under `tests/`.

**If E-F5-2 fails** on some points (ADR Risk 1: where T05b's choices are not the count lattice): this is not a STOP and
not a reason to change the controller or relax the comparison. Record every differing point (case, point, first
differing attempt/event, both values) in `docs/F5_DECISIONS.md` and in a committed JSON under `benchmarks/f5/`, mark
the test `xfail(strict=True)` on exactly those points with the reason, and report it as a finding for the reviewer
(Risk 1's default: dispatch keeps E-F5-1). Changing production phase logic in this WO is a STOP.

**Acceptance (judged on this alone):** (1) the seam: test-only, `git diff main -- src/` limited to a hook with no
behaviour change when unused (state why, file:line), or empty; (2) the E-F5-2 test runs every two-candidate point of
the corpus with the generalised controller forced; report the counts (cases, two-candidate points, identical, differing)
and that "identical" means equal R0 attempt/event sequences, equal signatures and bitwise floats, openings taken from
the provider's TP flash; (3) a mutation proves the test bites (perturb one opening or one decision in the forced path:
the test fails), quoted; (4) F0 (`python scripts/corpus_identity.py --check`) PASS with its counts, no pin moves (a
moved pin is a STOP unless the hook is in `COMPILER_MODULES`: then one re-pin with cause); (5) `tests/f5`,
`tests/test_package_imports.py`, the surface suites (`tests/test_t07_*.py tests/test_t08_w2_*.py
tests/test_m07a_surface_chain.py`) pass; mypy on touched modules; whole-tree `ruff check .` and `ruff format --check .`;
(6) codehealth `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base main --head HEAD` line,
any rise logged with its reason; runtime of the new test (mark it `slow` if over 60 s, as E-F5-1 is marked).

**Report (200-300 words):** head SHA; items 1-6 with numbers; differing points if any; DECISIONs; codehealth line.
