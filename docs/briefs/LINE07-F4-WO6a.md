# LINE07-F4-WO6a: the untyped `ValueError` of `composed.pr-c1-v1`, and `boundary.py`'s paydown (before F4's close-out)

Build lane, `opus-engineer` (a certificate field and phase logic; the F4 reviewer reads it). **Do not spawn sub-agents
yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read first: Pre-1.0 policy, Code health,
Before any push, Host runs). Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f4wo4b`, branch
`wp/F4-WO4b`, continue from its head 5a3f07aa. No push. **Never use `git stash`.** Commit named paths only, trailers
`Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. Log choices as `DECISION F4-WO6a-n` in `docs/F4_DECISIONS.md`.
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1
MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`. **Temporary files go in your own directory `~/.cache/line07/f4wo6a/`**, never
directly in the session scratchpad: another agent shares it, and today one agent committed another's text from there.

**Hard budget 100k context.** Read by function with `sed -n`/`grep -n`, never whole files, never a log whole. Commit at each
item. Run the wide suites once at the end, as 3 processes over disjoint test files at the same time
(`~/.cache/line07/chk_shard.sh <tag> 3 <dirs>` does this and adds F0; it reads the current directory), through
`.claude/skills/line07/run.sh` with `LINE07_CORES=4`.

**Task.**
1. **FINDING F4-WO4d-F1** (`docs/F4_DECISIONS.md`, grep it). A heater flowsheet (revision Q of `tests/f4/test_bnd_boundary.py`)
   on `composed.pr-c1-v1`, alone or in a boundary pair, raises `ValueError: phase_report: tm_min is not finite (nan)`
   (`src/openflowsheet/verify/phase_report.py:116`, `PhaseStabilityEntry`). Find the cause first: which trial or closed form
   gives the NaN, and whether "no trial answered" (Q5.R5: an absent root is unanswered, no witness) was folded into
   `tm_min` as NaN. Then fix it where the NaN arises. If all trials are unanswered the entry says so in the form the code
   already has for it (`tm_min` null with its reason); if the method cannot serve the state, a typed refusal. Do not
   relax the finiteness check, and do not turn a NaN into a pass: a point with an unanswered trial claims no more than
   the answered ones support. If the right claim is a scientific choice the ADRs do not settle, STOP on this item.
2. **Paydown** (DECISION F4-WO4d-5): `src/openflowsheet/material/boundary.py` debt 4.0 -> at most 1.0 by one value
   object `BoundaryAt(connection, definition, substream)` for `admit` and `admit_composed`; behaviour bit-identical, no
   suppression.

**Acceptance (judged on this alone):**
1. The cause in two or three sentences with the numbers (state, trial, value). `test_wo_b_4_registered_pair` (strict xfail
   today) and `..._fails_alone` become ordinary tests of the right outcome: `VERIFIED`, or the exact typed refusal.
   A test of the point itself, and a mutation control: the fix removed brings the failure back.
2. `boundary.py` debt (quote before and after); `tests/f4` boundary numbers unchanged bitwise.
3. No existing case moves: F0 (`python scripts/corpus_identity.py --check`) PASS; complete `tests/f4`, `tests/f5`,
   `tests/f6`, `tests/w3`, `tests/x08`, the surface suites (`tests/test_t07_*.py tests/test_t08_w2_*.py
   tests/test_m07a_surface_chain.py`), `tests/test_msg_*.py`, `tests/test_package_imports.py`,
   `tests/test_f1_builtin_identity.py`, `tests/test_perf2_reconstruct.py`; `scripts/msg_catalogue.py check`,
   `scripts/registry_builtin.py --check`, `scripts/doc_pages.py --check`, `scripts/coverage_matrix.py --check`; mypy on
   touched modules; whole-tree `ruff check .` and `ruff format --check .`. **Name every failing test id**, also one you
   believe is inherited, and show that it fails at 5a3f07aa. Pins re-pinned once with their cause.
4. Codehealth `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base 5a3f07aa --head HEAD`: no
   file rises. Quote the summary line.

**Report (at most 250 words):** head SHA; items 1-4 with numbers; pins; test counts and failing ids; DECISIONs; what is
left for F4-WO6 (manifest, harvest rows, doc anchors: Sonnet).
