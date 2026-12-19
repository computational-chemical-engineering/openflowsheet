# LINE07-W3-WO3c: the β rows of the certificate (W3 rulings §17.7, finding S1-F1)

Build lane, `opus-engineer` (certificates; `reviewer` with WO3a-R's at W3's review). **Do not spawn sub-agents
yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first). Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, head **62c68f7a** (or later docs-only).
Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. No push. **Never use `git stash`.** Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
OPENBLAS_NUM_THREADS=1`; at most 3 parallel pytest processes. Budget about 150k context: at 130k commit what is
complete, write where you stopped, end. Log choices as `DECISION W3-WO3c-n` in `docs/W3_DECISIONS.md`.

**Authority (binding):** `docs/derivations/W3-round1-rulings.md` §17.7 (files, W3S1.V1 to V4, what may move), with
§17.4 S1-c item 5 and §17.5 S1-F1 for the reason. Read §17 whole first.

**Facts:** W3-WO3a-R PASS (62c68f7a; log `## W3-WO3a-R` in docs/W3_DECISIONS.md): the βP point exists; A11's
interim row reads `unsupported`, reason `phase_check: beta spec not built (W3-WO3c)`; V4 requires that reason gone
from `src/`. The specifier measured the verifier's own search at the references: tm* 0.0 and 6.5e-16, and ±1.55e-8
when T moves 1e-6 K. DECISION W3-WO3a-R-5: `F6_COMPILED_V1` has no `dimensionless` nominal; the two heater quality
tests patch the policy locally. If F6S.A4's certified case needs the route policy, use the same local patch and log
it; do not edit `orchestrator/compiled_policy.py` (a separate ruling, LINE07-W3-R5). `verify/v2_certificate.py` and
`verify/phase_check.py` are CH07 targets: grow them only as needed, log each codehealth rise.

**Acceptance (judged on this alone):** W3S1.V1 to V4 with their numbers quoted in a log section `## W3-WO3c`;
`tests/f5`, `tests/f6`, `tests/w3`, `tests/x09`, `tests/x08` no new failures (baseline at 62c68f7a: f5
689/1s/13x, f6+w3 879/2x, x09+x08 160); surface suites (`tests/test_t07_*.py tests/test_t08_w2_*.py
tests/test_m07a_surface_chain.py`) 2555/28s; F0 (`scripts/corpus_identity.py --check`) PASS; **no pin moves** (no
compiler module); `scripts/registry_builtin.py --check`, `scripts/doc_pages.py --check`; whole-tree `ruff check .`
and `ruff format --check .`; codehealth line (`/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth
diff --base main --head HEAD`). A moved number, digest or outcome of an existing case is a STOP.

**Report (200-300 words):** head SHA; V1-V4 each with its number; test counts; codehealth line; DECISIONs; what is left.
