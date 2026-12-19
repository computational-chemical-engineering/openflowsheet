# LINE07-W3-WO3a-R: the βP state point, as ruled (W3 rulings §17.6)

Build lane, `opus-engineer` (phase logic and derivatives; a `reviewer` pass follows at W3's review). **Do not spawn
sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first). Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, head **c8080768**. No push. **Never use
`git stash`.** Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log choices as `DECISION W3-WO3a-R-n` in
`docs/W3_DECISIONS.md`. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`,
`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; at most 3 parallel pytest processes. Budget about 150k
context: at 130k commit what is complete (step 1 alone is a valid stopping point), write where you stopped, end.

**Authority (binding for files, steps, assertions and what may not move):** `docs/derivations/W3-round1-rulings.md`
§17 on wp/W3 (line ~1205): the ruling table, §17.1 Measured (the measurements `pa`..`pf`), §17.2-17.5 (S1-a..S1-d),
**§17.6 Work order W3-WO3a-R** (files, steps (1)-(3), W3S1.A1 to A12, "What may not move"), §17.8, §17.9 defaults
(Q-S1-2: no early stop; Q-S1-3: as §17.9 says; Q-S1-4, Q-S1-5: defaults). Read §17 whole before code. It replaces
ADR 0065 Am. 9 row 3; the ADR texts (§17.5) are not yours to write. W3-WO3c (§17.7) is the next WO, not this one.

**Facts:** W3-WO3a stopped before code (STOP W3-WO3a-S1, `docs/W3_DECISIONS.md` ~1602; probes in
`/home/eajfpeters/Code/OpenFlowsheet/docs/briefs/LINE07-W3-WO3a-S1-probes/`, the specifier's in
`~/.cache/line07/w3s1/`: diagnostics, not evidence). Baseline at 7be63753: x09 118, w3+f6 855/3x, f5 689/1s/13x,
surface 2555/28s, F0 PASS. `material/model.py`, `phase/multiphase.py`, `verify/v2_certificate.py`,
`verify/phase_check.py` are CH07 targets: grow them only as §17.6 needs (split S1-b into a helper as §17.6 says); log
each codehealth rise.

**Acceptance (judged on this alone):** W3S1.A1 to A12 pass with the numbers §17.6 states, each quoted in the log
`## W3-WO3a-R`; `tests/f5`, `tests/f6`, `tests/w3`, `tests/x09`, `tests/x08` no new failures and no changed outcome
except the three pinned tests (A12); MG-PBETA 2.81e-9, MG-TBETA 6.75e-9 and the one-sided β lines of
`tests/f5/test_implicit_rows_w2c2.py -s` bitwise unchanged; F0 (`scripts/corpus_identity.py --check`) PASS; surface
suites (`tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`); `COMPILER_SHA256_PIN` the only
pin that moves, re-pinned once with cause named in the commit; `scripts/registry_builtin.py --check`,
`scripts/doc_pages.py --check`; whole-tree `ruff check .` and `ruff format --check .` (DECISION LINE07-PUSH-LINT-1);
codehealth line `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base main --head HEAD`.
Any other moved number, digest or outcome is a STOP, not a re-pin.

**Report (200-300 words):** head SHA; A1-A12 each with its number (T at stream 12 and stream 7, worst derivative
errors, mutant errors); the re-pin (old -> new); test counts; codehealth line; DECISIONs; what is left.
