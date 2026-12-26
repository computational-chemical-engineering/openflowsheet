# LINE08-X07B-1: the direct cyipopt adapter in place of PyNumero

Build lane, `opus-engineer`. Worktree `.claude/worktrees/x07b`, branch `wp/X07b` (head 71d242a8b, from `main`). Other engineers work in other worktrees; touch none. Do not spawn sub-agents, do not push.
**Budget: 150k tokens planned, 250k hard stop** (then commit what is complete, write where you stopped, end). Rules: `docs/LINE08_RULES.md` and, through it, `docs/LINE07_RULES.md`.

**Task.** Row X07B-1 of `docs/design/X07b-environments.md` section 8: section 4.4 "The direct adapter", without the environment record and without the changes under "Availability" and "Schema" that need it (those are X07B-3). In this order: `NLP_LIBRARIES`, the absent-library text, the PyNumero hash and the null members of the report's `pynumero_asl` belong here, as they follow from the removal.
**Read:** the note's sections 2, 3.2, 4.4, 5, 6 (G1, G2) and 10; `src/openflowsheet/studies/nlp/{greybox,closure}.py`; ADR 0032 D1, D3, D5; `docs/m03-ipopt-audit.md` by `grep`; `scripts/m03_nlp_check.sh`, `scripts/m03_fixture_compare.py`.

**Commits.**
1. The new class beside the PyNumero route, with the comparison G1 as a script or test that runs both in one environment.
2. PyNumero, `libpynumero_ASL` and its hash removed. The trust-region study must run without that library (the note read this, nobody ran it): **if it does not, stop and report.**
3. The optimisation fixtures re-taken where they moved, with the reason and the old and new number of each moved field that is not a count.
4. `docs/adr/0032-*.md` Amendment 2, status **Proposed**, short: the note's (a) direct adapter in place of PyNumero, a departure from blueprint A06, with its reason and G1's numbers; (b) locks per platform, the admission rule, MKL excluded; (c) section 5's claims. State only what the note or your runs show.

**Known facts.** The design's probe (about 60 lines): on NLP-1 equal status and iterations (21, 16, 17), decisions within 2.2e-16, scaled primal within 9.5e-15; on NLP-INF status 2 from all starts with other iteration counts (132, 326, 106 against 167, 317, 113). The probe had no assessment outputs, so the y variables, their rows and the admissibility rows are untried: G1 must have cases with them. The release candidate of 0.7.1 had 215 passed in `m03_nlp_check.sh`, 189 s. The environment is `/home/eajfpeters/Code/OpenFlowsheet/.venv-nlp`: read and run it, install nothing into it.

**Acceptance: G1 and G2 of the note's section 6, as written.** A changed status, classification or active set is a stop, not a band. No band is widened. No steady `model_version`, digest or F0 row moves.

**Checks.** `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH`, `PYTHONPATH=src:tests`, OPENBLAS, OMP and MKL threads 1; runs through `~/.cache/line07/light.sh`, longer ones as the rules say; at the end `ruff check .`, `ruff format --check .`, `mypy`, `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base 71d242a8b --head HEAD`, `python scripts/doc_pages.py --check`, `m03_nlp_check.sh`, the default-environment tests that name `nlp`, `optimiz` or `pynumero`, and the surface suites (`tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`) on the clean tree. **The orchestrator does the wide run, F0 and the prepush.** Known red on `main`: `t07_reference`.
Faults only in scratch copies (own folder by `mktemp -d -p ~/.cache/line07`); no commits while tests run; stop only your own processes, by id; no waiting loop in a second shell. DECISION, MEASURED and FINDING lines in a new `docs/X07b_DECISIONS.md` as X07B-1-n. No register entries (say if one is needed).
Commits prefixed `X07B-1`, named paths, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`, `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. No em dashes.
**Report (200 to 300 words):** G1's table (worst differences, any status or iteration change); G2's counts; whether the trust-region study runs without the library; which documents moved; decisions; not verified.
