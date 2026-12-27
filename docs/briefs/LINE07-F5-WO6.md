# LINE07-F5-WO6: F5's close-out manifest

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read first; "Evidence manifest and the harvest" is this work
order's procedure). Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f5w3`, branch `wp/F5-W3`, from its head
1e44280c (F5-W5b, judged PASS). No push. **Never use `git stash`.** Commit named paths only, trailers `Co-Authored-By:
Claude Sonnet 5.6 <noreply@anthropic.com>` (your own model's name if it differs) and `Claude-Session:
https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
OPENBLAS_NUM_THREADS=1`. Temporary files only in `~/.cache/line07/f5wo6/`. Budget 80k context; never print a log whole.

**Task.** Write `evidence/F5/<full SHA of 1e44280c>/manifest.json`: F5 as a whole (ADR 0064), not the slice. No code under
`src/` changes. Take the form of the slice manifest `evidence/F5/bc6bbfc55a6b79f98981f82299b646b05533029b/manifest.json`
(which stays as it is) and of `evidence/X08/26932a44*/manifest.json`. `status: tested`; `review` pending (the F5 reviewer
has not run; never `reviewed`). No angle-bracket fields.

**Checks, one per exit.** Take each value from the named source and open the source to confirm it; if a number there
differs from this table, use the source and report it.

| Exit | Result | Source |
| --- | --- | --- |
| E-F5-1, E-F5-6 | pass | slice manifest bc6bbfc5 (cite it; still tested by `tests/f5`) |
| E-F5-2 | **fail** (75 of 82 identical, 7 differ: heater restarts after `phase_disappeared`; strict xfails) | `docs/F5_DECISIONS.md` section F5-W3; `benchmarks/f5/e-f5-2-differing.json`; `tests/f5/test_dispatch.py` |
| E-F5-3 | partial, state what is and is not met | `evidence/X08/26932a44*` X08.E-F5-3; `evidence/W3/20dd603f*` W3.EXIT.E-F5-3; Q5.A10 (a)'s attempt-level record moved to 0.8 |
| E-F5-4, -7, -10 | pass | `evidence/X08/26932a44*` |
| E-F5-5 | **fail** as recorded there | X08.E-F5-5, X08.A14, A15; Q8.A5 and Q8.A7 parts moved to 0.8 (`docs/reviews/X08-review.md` :212, :215) |
| E-F5-8 | pass | `docs/F5_DECISIONS.md` sections F5-W5 and F5-W5b |
| E-F5-9 | pass (O-2 max abs tm* 1.776e-15 over 8 states; O-8 N = 50 median 1.510 s at 800 K, 1.721 s at 450 K, SMM-TR09, one thread) | section F5-W5 |
| E-F5-11, -12, -13 | pass | `evidence/STAB1/633ac45a*`, `evidence/PrISMa/0d7017a8*` |
| F0 | pass | runs below |

A fail or a partial stays one: never reword it as a pass, never drop a row. If a source manifest is not on this branch,
name it by path and commit and say so in the limitation.

**Runs to cite (already made, do not repeat):** the engineer's wide run at 45577e68 (1e44280c changes docs alone after
it): 4732 passed, 37 skipped, 25 xfailed, 0 failed (`docs/F5_DECISIONS.md` F5-W5b "Gates"); the orchestrator's run at
1e44280c, complete `tests/f5 tests/f6 tests/w3 tests/x08`: 136 files, 1902 passed, 1 skipped, 22 xfailed, 0 failed, F0 PASS
(M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42), log `~/.cache/line07/chk-f5w5b.log`.

**Limitations to state:** evidence class (software verification by local runs; no CI yet, not reviewed); E-F5-2's
finding for the reviewer; E-F5-3 and E-F5-5's open parts and where they moved; no registered method declares
`confined_exclusive`, so E-F5-8 rests on fixtures; the open points (a) and (b) of section F5-W5b; what a water-led feed
opens is X21's question; `compiler_sha256` moved 4884c0fb -> c4276c09 on this branch.

**In the same commit:** the harvest rows in `benchmarks/t08/support_envelope.yaml` (sha256 of each item's UTF-8 text),
`HARVEST_SIZE` in `tests/test_m07a_harvest.py` with its comment line, `docs/support-matrix.md` re-emitted. Follow how the
last manifest commit did it: `git log --oneline -3 -- benchmarks/t08/support_envelope.yaml`.

**Acceptance (judged on this alone):**
1. The manifest validates against the evidence schema with every exit E-F5-1 to -13 present, results as above.
2. These pass with the manifest present: `tests/test_t08_w2_*.py`, `tests/test_m07a_harvest.py`,
   `tests/test_m07a_surface_chain.py`, every test that reads evidence manifests (`grep -ln "evidence/" tests/test_*.py`,
   name the ones you ran), `scripts/doc_pages.py --check`, whole-tree `ruff check .` and `ruff format --check .`. At most 3
   processes. Runs over 5 minutes go through `.claude/skills/line07/run.sh` with `LINE07_CORES` set. Name every failing id.
3. `git diff --stat 1e44280c` lists no file under `src/`.

**Report (at most 200 words):** head SHA; items 1-3; HARVEST_SIZE old -> new; any number that differed from its source.
