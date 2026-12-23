# LINE07-F6-INTEG3: one re-pin and the gate of the merged F6 head

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read first: Pre-1.0
policy, Code health, Before any push, Cores, Host runs). Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6int`, branch `wp/F6-INT`,
from 4a97dff1e. No push. **Never use `git stash`.** Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. Log in `docs/F6_DECISIONS.md` (new section "F6-INTEG3" at the end; read the section
"F6-INTEG" first). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
OPENBLAS_NUM_THREADS=1`. Temporary files only in `~/.cache/line07/f6integ3/` (no file there named like a package). Touch no other worktree.

**Hard budget 110k context** (the two engineers before you used 270k and 211k: read by function with `sed -n`/`grep -n`, never a whole large file or log). Commit per
part. At the budget: commit, write where you stopped, report, end. No job of yours may still run when you report.

Facts: the seven package heads are merged at 1ead665f, judged PASS; F6-INTEG2 (undeclared parameters, small items) PASS at 4a97dff1e. 56 of 56 `VERIFIED`, E-F6-5 8 + 1 of 9, E-F6-6 4 of 4, no table moved. Red on purpose
until F6-INTEG3: `COMPILER_SHA256_PIN` (`tests/f6/test_structure_v2.py`) and the certificate digests of `tests/test_perf2_reconstruct.py`. The orchestrator
runs the test files in the worktree f6run at 4a97dff1e while you work.

## Task

**D. One re-pin at the end**, with every cause named and the proof as in the log's section F6-SATB-PIN (old digest forced gives the old pins; x, checks and counts
equal). A number that moves for a reason you cannot name is a STOP.

**E. Failures of the orchestrator's run** (127 of 806 files done at 1ead665f, the largest first; the other 679 run now, and I send you further failures by message). Fix each at its
cause; no assertion is weakened. One cause so far, the unregistered move of the served surface: `tests/test_m07a_surface_chain.py` 34 failed, `tests/test_t07_v17_c3_harness.py` 42 errors,
`tests/test_t08_w2_surface_digest.py` 10, `tests/test_t07_w5e_application_results.py` 7, `tests/test_x06_mcp_http.py` 1. 35 tools as before; tool list digest de241b22 -> 0c596680, 724a4809 -> 01991c15.
Also `test_template_run.py::test_a_revision_without_a_template_keeps_its_identity`: a stale model-version pin, cause not examined (F6-INTEG2-F2): establish the cause before you re-pin.
v17-c3 is a closed, billed campaign: its harness must keep reading the surface it was run on; never edit its records.
The served surface moved with F6 (at least `solve-policy`'s second `cycle_rule` value, response `get_solve_policy`; look for the stream table
too), and the move is not registered: the tests of `tests/test_t08_w2_surface_digest.py` (the chain `test_<pkg>s_surface_move_decomposes_onto_...`, and
`test_a26_the_model_facing_size_of_the_tool_list`) and those of `tests/test_t07_w5e_application_results.py`. Register it as one link with the `without_<pkg>` pattern
(precedent: X17's and F5's links in both files), with a test that the link removed gives the old digest; a served change you cannot attribute to a named F6 commit is a STOP.

## Acceptance (judged on this alone)

1. Every pin moved, old -> new, cause, proof.
2. F0 PASS (`scripts/corpus_identity.py --check`).
3. `scripts/f6_scaling.py` once at the final head, alone on its core through `jobrun`: both slopes against 1.3; a miss is reported as a miss.
4. `scripts/f6_equivalence.py`, `f6_parity.py`, `f6_heat_capacity.py`, `coverage_matrix.py` with `--check`: as in the facts.
5. The failing files of E and every file you touch pass. The orchestrator runs the whole suite on your head.
6. Whole-tree ruff (check and format), mypy; `codehealth diff` against c31ebd9f and 221dc180b, both quoted.

**Report (at most 250 words):** head SHA; pins; slopes; failing ids; DECISIONs.
