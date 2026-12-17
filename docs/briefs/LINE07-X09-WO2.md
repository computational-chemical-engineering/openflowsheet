# LINE07-X09-WO2: the saturation route at C_active = 1 and `saturation_absent`

Build lane, `opus-engineer` (phase logic: a `reviewer` pass follows at the package end). **Do not spawn sub-agents
yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first). No push. **Never use
`git stash`.** Budget about 150k context; at the cap commit what is complete, write where you stopped in
`docs/X09_DECISIONS.md`, and end. Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.5
<noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to
300 words. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts` and
`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no `-n`. Long runs: log to a file, read the summary; run
each long suite in the foreground of one command with a timeout.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x09`, branch `wp/X09`, head **00ee594c**
(registration, X09-WO1 PASS: `tests/x09` 5 passed; X09-WO4 design note, which you do not touch). main is not merged in
yet: wp/E0 (4 src files under `records/`, `run/compare.py`, `studies/surrogate/conformal.py`, none of yours) lands later
and is merged into wp/X09 then. Do not merge main yourself.

## Task: registration `docs/derivations/X09-registration.md` §15 row 2

Read §0-§5, §7, §8 (A1-A11, A17), §9, §10, §12 (F5, F6), §13 (Q3), and §1's decision 4 (PBETA at C_active = 1 is
implemented once, shared with W3: W3 finding F5, VCM.A6; do not build a second route).

Implement §4 in `src/openflowsheet/phase/multiphase.py` (PH/PS/PBETA/TBETA dispatch at C_active = 1 to the
saturation route; record route `pure_saturation` and its iteration count; no "set change at" bisection), the new
refusal `saturation_absent(<component>, P|T)` in `src/openflowsheet/messages/catalogue/refusals.yaml` (and wherever the
catalogue's own tests require a new code to be registered), and `tests/x09/test_x09_pure.py` asserting A1-A11 and A17
against `benchmarks/x09/reference.json` through the conftest WO1 wrote. Tolerances, states and expected values are the
registration's; do not change them. A10's budget is 20 face evaluations per state from a cold start: if a measured
count exceeds 20, **STOP** (rule 6, §4 last paragraph: the document is amended by the design lane, not the test).
Any other scientific ambiguity (a state the route mis-classifies, the five-component face disagreeing with the
one-component face beyond A11's 1e-12): **STOP** with the facts; do not choose.

Identity: C_active >= 2 must be untouched. Run F0 (`python scripts/corpus_identity.py --check`); any moved working pin
or F0 item is handled per A16 and the pre-1.0 policy in the rules file (registered re-pin with every discrete result
equal, listed in `docs/X09_DECISIONS.md`), or a STOP if a released number moves.

## Acceptance (judged on this alone)

`tests/x09` all pass (A1-A11, A17 present by name, A10's measured counts reported per state, each <= 20); A17's
negative control is graded failure; F0 `--check` PASS; `tests/f5` and `tests/f6` no new failures against 00ee594c
(run both at the base first if needed, counts in the report); the LINE07 surface suites (rules file, "Every work
order's acceptance includes the surface suites"); the catalogue tests; ruff and mypy on touched files clean. DECISION
X09-WO2-<n> entries in `docs/X09_DECISIONS.md`. Report the head SHA, the counts and the A10 table.
