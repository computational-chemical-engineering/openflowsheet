# LINE07-F4-WO4d: method boundaries in a v2 run, Q1.A6 and Q2.A9 (a) run half (F4-BND design WO-B)

Build lane, `opus-engineer` (boundary admission, report, verifier-adjacent; the reviewer reads it at F4's end). **Do not
spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read first: Pre-1.0
policy, Code health, Before any push). Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f4wo4b`, branch
`wp/F4-WO4b`, continue from its head 87865cc1 (F4-WO4c = WO-A, judged PASS). No push. **Never use `git stash`.**
Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log choices as `DECISION F4-WO4d-n` in
`docs/F4_DECISIONS.md`. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`,
`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no xdist above `-n 3`. **Hard budget 150k context**
(WO-A ran to 334k): read by section with `sed -n`, never whole files; run the wide suites once at the end through one
script that writes a log and prints one summary line. At 130k commit what is complete (the note's checkpoint: items 1-5
committed, then 6-8), write in `docs/F4_DECISIONS.md` where you stopped, end.

**The design is settled; do not reopen it.** `docs/derivations/F4-BND-design.md` on this branch: §0, §4.5, §4.6,
§4.8, §6 "WO-B" (lines 383-430) and §7's rows for WO-B. WO-A's decisions F4-WO4c-1..9 are in `docs/F4_DECISIONS.md`
(read that section only). Where the note is silent, take the reading that changes no existing byte, log it, carry on; a
scientific ambiguity: STOP and report.

**Facts established:** WO-A built per-(substream, method set) materials keyed `<substream>@<digest>`, the verifier per
provider, the test face `t4.ig-v1` in `tests/f4/bnd_ext/`; the seam refusal for a connection between two method sets
is still in place (this WO lifts it into `topology.boundaries`). `compiler_sha256` is ca840fff and must not move here
(I-6). **FINDING-8 (WO-A):** F2's `validate` accepts only legacy providers as method ids and so refuses `cubic.pr-v1`
and native/extension methods; the compiled route never calls it. Item 3 goes through `run_v2_compiled_session`: check
first whether that path calls F2's `validate` on overrides; if it does and refuses, log it as a DECISION with the
smallest fix that changes no existing byte, or STOP if the fix would change admitted behaviour. L07-SPEC1 §3.3 row 2
(`docs/derivations/L07-SPEC1-rulings.md` on main) registers the overrides shape `{instance, method_set}` as frozen if
this WO passes: keep the admission as WO-A left it.

**Acceptance (judged on this alone):** the note's WO-B items 1 to 8 (lines 397-430), each with its numbers in the
report: (1) `BoundaryReport.identity` cases, `admit_composed` == `admit`; (2) the Q1.A6 run: `VERIFIED`, energy rows
pass with the same id set as without overrides, one boundary report c2, |T_B − T_A| ≥ 1.0 K (quote it), the first-order
check within 3 % with signs agreeing, the fresh-point checks within 1e-9; (3) the `method_boundary` notice and its
float, `run-evidence.json` validating against the unchanged schema, the zero-flow `method_boundary_unevaluated`
variant; (4) `composed.pr-c1-v1` mechanics with |jump| ≤ 1e-9 K (or its refusal logged and dropped, not a miss); (5)
replay in two fresh processes bytes identical, override moved H2 -> H1 changes `model_version`; (6) Q2.A9 (a) R1/R2
bitwise ĥ, `shifts["X"] == -1.0e5`, R3 refused `anchor_unavailable(t4.ig-v1, X, l)`; (7) the mutation control; (8) F0
PASS (M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42), `compiler_sha256` unchanged, only the catalogue
count and regenerated doc pages move, `scripts/msg_catalogue.py check`, `scripts/doc_pages.py --check`, suites as WO-A
item 8, mypy on touched modules, whole-tree `ruff check .` and `ruff format --check .`, codehealth
`/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base main --head HEAD` as WO-A item 9.

**Report (200-300 words):** head SHA; items 1-8 with numbers; pins moved; test counts; codehealth line; DECISIONs;
FINDING-8's outcome; what is left for F4's close-out (F4-WO6).
