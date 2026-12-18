# LINE07-PRISMA-WO2: flash with the sorbent at PH (A9-A15, A20), then the R1-0 composition wiring (A22, A23, A27 =)

Build lane, `opus-engineer` (phase logic, residuals, compiler digest). **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first: Pre-1.0 policy, solver speed, Code health,
Before any push, the harvest rule). Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/prisma`, branch
`wp/PRISMA`, head **a705632b**. No push. **Never use `git stash`.** Commit named paths only, trailers `Co-Authored-By:
Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`.
Log each choice as `DECISION PRISMA-WO2-n` in `docs/PRISMA_DECISIONS.md`. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1
MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no `-n` (another engineer runs on wp/X17). Budget about 150k context: at
130k commit what is complete, write where you stopped in `docs/PRISMA_DECISIONS.md`, and end (a fresh agent continues).

**Authority:** `docs/derivations/PrISMa-registration.md` §2 (the phase model), §3.4 (flash cases), §4-§7 (references,
floors, tolerances, assertions A9-A15, A20), §11 (WO2's row), §14 (R1 rulings: §14.1 R1-0, §14.7 assertions added, A22,
A23, A27's equality clause); ADR 0064 PrISMa amendment, ADR 0063 PrISMa amendment, ADR 0062 PRISMA-A2 and ADR 0061
Amendment 2 (all Accepted; the last two gained card `ofs-line07-prisma-r1` A's sentences at a705632b). Prior work:
`docs/PRISMA_DECISIONS.md` (WO1, WO3, WO3b entries). Reference generator
`docs/derivations/scripts/prisma_reference.py --check` (61 claims; it imports no OpenFlowsheet code).

**Facts:** WO1 PASS (b2467c1e, the phase model `langmuir-iast-v1`); WO3b PASS (6332eb02): A16, A17, A19, A24-A26 pass,
A27 without its equality clause; tests/prisma 77; battery 3283 passed; codehealth 167.50 -> 167.50; WO3b moved served
D_18 (c_18 `without_prisma`) and PERF F1/F5D `certificate_sha256` via `model_version` only (`PRISMA_MOVED` in
`tests/test_perf2_reconstruct.py`). The reviewer will look at WO1-F1 (A3 margin); not yours.

**Task.**
1. **Part 1 (§11 WO2 row):** PH flash with the adsorbed slot (`src/openflowsheet/phase/multiphase.py`, lift PH at :957,
   :1424 as the registration names; re-locate if lines moved), `tests/f5/test_adsorbed.py`,
   `tests/prisma/test_prisma_flash.py`, an ideal-gas + isotherm test face; assertions A9-A15 and A20 against
   `benchmarks/prisma/reference.json`. Measure and log the wall time of one PH point with the slot against one TP point
   (no gate). Commit part 1 on its own.
2. **Part 2 (§14.1 R1-0):** the binding of an isotherm set in a substream's lock (sorbent by `isotherm_t_ref`'s index,
   adsorbates by the other entries' second index, `SOLID(model=<set record id>)`, at most one set per substream,
   native methods only), with A22, A23 and A27's equality clause.
3. Where the registration is silent, take the reading that changes no existing byte, log it, carry on. A scientific
   ambiguity or a premise the code contradicts: STOP and report.

**Identity:** a `COMPILER_MODULES` edit moves the compiler digest: prove x, values, checks, reasons and outcomes equal at
a705632b (F5 cold, PERF fresh, as WO3b did) and re-pin once with cause; a numeric field, reason or outcome that differs
is a STOP. A moved served digest is registered in the same commit (the `without_<pkg>` pattern).

**Acceptance (judged on this alone):** A9-A15, A20, A22, A23, A27 (with its equality clause) pass; `tests/prisma`,
`tests/f5`, `tests/f6` 0 failures; the surface suites (`tests/test_t07_*.py tests/test_t08_w2_*.py
tests/test_m07a_surface_chain.py`); `tests/test_doc_pages.py tests/test_m02_schemas.py tests/test_m04_study_job.py
tests/test_perf2_reconstruct.py tests/test_f1_builtin_identity.py` (X11's CI went red on the first three after 2.5 h);
`prisma_reference.py --check`; `python scripts/corpus_identity.py --check` PASS; `scripts/registry_builtin.py --check`
clean; `scripts/doc_pages.py --check`; whole-tree `ruff check .` and `ruff format --check .`; codehealth diff summary
line with every rise logged.

**Report (200-300 words):** head SHA; each assertion's status with its worst error against tolerance; the PH/TP wall
times; digests moved (old -> new, cause); test counts; codehealth line; DECISIONs; what is left (if you stopped at
the cap, where).
