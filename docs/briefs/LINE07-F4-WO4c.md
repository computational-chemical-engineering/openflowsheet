# LINE07-F4-WO4c: two method sets in one v2 run, plumbing and disjoint runs (F4-BND design WO-A)

Build lane, `opus-engineer` (material model, compile path, verifier; the reviewer reads it at F4's end). **Do not
spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read first: Pre-1.0
policy, Code health, Before any push). Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f4wo4b`, branch
`wp/F4-WO4b`, continue from its head e3e550d6 (DECISION LINE07-F6-STACK: F4's WOs stack on one line). No push.
**Never use `git stash`.** Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.5
<noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log choices as
`DECISION F4-WO4c-n` in `docs/F4_DECISIONS.md`. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no xdist above `-n 3`.
Budget about 150k context: at 130k commit what is complete, write in `docs/F4_DECISIONS.md` where you stopped, end.

**The design is settled; do not reopen it.** Read `docs/derivations/F4-BND-design.md` (on this branch) §0, §4.1-§4.4,
§4.7, §4.8, §5 and §6 "WO-A" (lines 331-382) and §7's rows for WO-A, by section (`sed -n`). Skip §4.5, §4.6 and
WO-B: the boundary admission, the `method_boundary` notices, Q1.A6 and Q2.A9 (a) are F4-WO4d. The seam refusal for a
connection between two method sets stays in this WO (boundaries still refused). Where the note is silent, take the
reading that changes no existing byte, log it, carry on; a scientific ambiguity: STOP and report.

**Facts established:** F4-WO4b (this branch, b5a904aa, ad3d9416) stopped on the run-level item: a v2 run with two
method sets; decisions F4-WO4b-1..5 in `docs/F4_DECISIONS.md`. The design admits `overrides` per instance with
`method_set` a registered method id (the `default` form; schema unchanged); `side` and the MethodSet object form stay
refused. One MaterialModel per (substream, method set), keyed `<substream>@<digest>`; a bare key raises when two
compositions share a substream. The verifier reads each judged point's provider (bitwise unchanged on one-method runs).
Identity: `compiler_sha256` and every v2 `model_version` move once here, as a registered move; nothing else for
existing cases. L07-SPEC1 §3.3 row 2 registers the overrides shape `{instance, method_set}` as frozen if F4-WO4d is
judged PASS; keep the admission exactly the note's §4.1.

**Acceptance (judged on this alone):** the note's WO-A items 1 to 9 (lines 361-382), each with its numbers in the
report: (1) admission refusals and `id_duplicate`, exact `Coded`; (2) `IdealGasFace` vs `CubicPR.ideal_gas` within
1e-15, Z == 1.0, ln φ == 0.0, derivatives within 1e-6 of central differences; (3) equal override bitwise no-op; (4)
disjoint run P vs P', both `VERIFIED`, two blocks, bitwise ĥ equality, G's outlet ĥ vs a fresh `t4.ig-v1` point
within 1e-12 and differing from PR by > 1e-6; (5) stale bare key raises `ValueError`; (6) verifier mutation not
`VERIFIED`; (7) F0 PASS with the counts M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42,
`compiler_sha256` re-pinned once, every other moved pin listed with its preimage, the three-revision byte probe vs
ad3d9416; (8) the suites listed, `registry_builtin --check`, `scripts/msg_catalogue.py check`, mypy on touched modules,
whole-tree `ruff check .` and `ruff format --check .`; (9) codehealth
`/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base main --head HEAD`:
`v2_compiled_run.py` and `v2_certificate.py` debt at most base, any rise in `material/model.py` or `units_v2/compile.py`
logged as a DECISION with its CH paydown item.

**Report (200-300 words):** head SHA; items 1-9 with numbers; pins moved (old -> new, cause); test counts; codehealth
line; DECISIONs; what is left for F4-WO4d.
