# LINE07-F6-WO8b: the scaling measurement (E-F6-15)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read first:
Pre-1.0 policy, Code health, Before any push, Host runs). Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6wo8`, branch `wp/F6-WO8`, from acb1a0a2 (the branch's head). No push. **Never use `git stash`.**
Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. Log choices as `DECISION F6-WO8b-n` in `docs/F6_DECISIONS.md` (new section at the end). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
OPENBLAS_NUM_THREADS=1`. Temporary files only in `~/.cache/line07/f6wo8b/`. Several agents work at the same time, each in its own
worktree: touch no other worktree.

**Hard budget 110k context.** Read by function or section with `sed -n`/`grep -n`, never a whole large file or log. Commit at
each step. **Wide run:** once, at the final code head, only through `~/.cache/line07/wide.sh <tag> <test dirs and files>`, started
in the background from your worktree: it waits for one of two shared slots, runs two parallel parts plus F0 and prints one line
(details in `~/.cache/line07/<tag>/`). Before it, run only the test files you touch, one process.

**Criterion (ADR 0065, E-F6-15, N9; :564-566):** a `std` flash-stage column template, 10 components, stages {10, 20, 40, 70, 100}, median of 3:
the log-log slope is <= 1.3 for compile time and for time per Newton iteration. The 1e4-variable rate-based probe (50 stages, 10 components,
3 points per stage) records absolute times only (R1). **It is a measured risk: a miss is reported as a miss, never repaired by changing the
stages, the components, the fit or the clock.**

**Facts established:** `units_v2.templates.flatten` and `StoreStack.revisions` read templates from the project store; `tests/f6/template_support.py`
builds them (section F6-WO8 of `docs/F6_DECISIONS.md`). The column must be built from one stage template, repeated, with the registered slot shape
unchanged: that is also the last evidence for freezing slot 7 (L07-SPEC1 FR.3, `/home/eajfpeters/Code/OpenFlowsheet/docs/derivations/L07-SPEC1-rulings.md`
§3.4). `compile_units` at C > 1 needs a registered multicomponent method that `std.flash` admits (coverage matrix).

**Task.** (i) `scripts/f6_scaling.py`: builds the column at N stages, reports per N: variables, nonzeros, flatten time, compile time, time per Newton
iteration (residual, Jacobian, linear solve apart), iterations, outcome; median of 3; writes one JSON with machine class, versions and load average;
prints one summary line with both slopes. Flatten time is reported on its own and also as part of the compile time. (ii) The 1e4-variable probe, if
today's units can build it; if not, say exactly what is missing and give the nearest case (no new unit). (iii) A small regression test (stages 5 and
10: ids, squareness, flat twin equal, no timing). (iv) If a slope is above 1.3: profile the largest case and name the function and its complexity.
Fix it only if it is a plain O(N^2) loop outside `COMPILER_MODULES` that changes no value (bitwise proof); otherwise report it.

**Timing discipline:** one process, BLAS threads 1, through `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh <name> ...` with
`LINE07_CORES=1`; interleave the N values over the 3 repeats; note the load. While developing use N <= 20. A single measurement series should take
minutes, not hours: if N = 100 is too slow for that, report the time and the trend from the smaller N first.

**Acceptance (judged on this alone):**
1. Both slopes with their data table; verdict against 1.3 as it falls.
2. The column solves: outcome and certificate at each N (CONVERGED and VERIFIED, or what it is and why).
3. The probe's absolute times, or what is missing.
4. No change under `src/` unless (iv) applies; then F0, the touched tests, and the bitwise proof. The new tests, `tests/f6/test_templates*.py`,
   `scripts/doc_pages.py --check`, whole-tree `ruff check .` and `ruff format --check .`, mypy on the script. No wide run.
5. `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base acb1a0a2 --head HEAD`: quote the summary line.

**Report (at most 250 words):** head SHA; items 1-5 with numbers; where the time goes at N = 100.
