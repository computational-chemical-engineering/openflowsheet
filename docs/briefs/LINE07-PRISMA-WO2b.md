# LINE07-PRISMA-WO2b: part 2 of PRISMA-WO2, the R1-0 composition wiring (A22, A23, A27 =) and FINDING WO2-F1

Build lane, `opus-engineer`, fresh agent (phase logic, compiler digest). **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first: Pre-1.0 policy, solver speed, Code health,
Before any push, the harvest rule). Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/prisma`, branch
`wp/PRISMA`, head **9430faae**. No push. **Never use `git stash`.** Commit named paths only, trailers `Co-Authored-By:
Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`.
Log each choice as `DECISION PRISMA-WO2-n` (continue the numbering after WO2-5) in `docs/PRISMA_DECISIONS.md`. Run
with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1
MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; `-n` up to 8 is allowed (no other engineer runs). Budget about 150k
context: at 130k commit what is complete, write where you stopped in `docs/PRISMA_DECISIONS.md`, and end.

**Authority:** `docs/derivations/PrISMa-registration.md` §14 (R1 rulings: §14.1 R1-0, §14.7 assertions added, A22,
A23, A27's equality clause, §14.9 the `isotherm:<kind>` foundation), plus §2, §6, §7 as referenced there; ADR 0064 and
ADR 0063 PrISMa amendments, ADR 0062 PRISMA-A2 and ADR 0061 Amendment 2 (all Accepted). Read by section
(`grep -n '^#'`). Prior work: `docs/PRISMA_DECISIONS.md` from "PRISMA-WO2" on (lines about 170-237: DECISIONs WO2-1
to WO2-5, FINDING WO2-F1, part 1 measured, identity, where it stopped). The original brief
`docs/briefs/LINE07-PRISMA-WO2.md` (Task 2, Identity, Acceptance) stays binding; this brief narrows it to part 2.

**Facts:** part 1 PASS at 017ee94a/9430faae (A9-A15, A20; worst 2.52e-08 on A14 against 1e-6). `compiler_sha256` is
**5c333187** after part 1 (`tests/f6/test_structure_v2.py`); F1 `certificate_sha256` a6608b8d, F5D 9b971b01
(`PRISMA_MOVED` in `tests/test_perf2_reconstruct.py`). Part 1 proof method (reuse it): PERF count pilot
`benchmarks.perf.run --mode count --pilot` (thread pins 1) at the old head in a detached worktree and at the new tree,
compare every field except wall times, `structural_sha256` and the digests that carry `model_version`.
FINDING WO2-F1: `IsothermParameters.sorbent_cp` documented per formula unit (`isotherm.py:116`) but `_fields` multiplies
by M_s (`isotherm.py:295`); the reading that moves no reference value: per formula unit, `cp_s = sorbent_cp`, tests pass
M_s * cp_mass (exact for 0.125 * 900 and 1.25 * 900).

**Task.**
1. §14.1 R1-0: bind an isotherm set in a substream's lock (`native.compose_native`): sorbent by `isotherm_t_ref`'s
   index, adsorbates by the other entries' second index, `SOLID(model=<set record id>)`, at most one set per substream,
   native methods only. A22, A23, A27's equality clause as tests in `tests/prisma/`.
2. FINDING WO2-F1 fixed as above; the removal of `sorbent_h_ref`/`sorbent_s_ref` and the `isotherm:<kind>` foundation
   `design-lane` per §14.9, if the registration orders them (cite the line).
3. Optional, if part 2 makes it possible: A13 through `std.heater` (DECISION WO2-4's reversal); else leave WO2-4.
4. Where the registration is silent, take the reading that changes no existing byte, log it, carry on. A scientific
   ambiguity or a premise the code contradicts: STOP and report. **Not yours:** DECISION WO2-3's question
   (adsorbed-only state; refusal stays), WO1-F1's A3 margin, WO4 (Zenodo), WO5 docs.

**Identity:** a second `compiler_sha256` re-pin with its own PERF proof at 9430faae (DECISION WO2-5); a numeric field,
reason or outcome that differs is a STOP. A moved served digest is registered in the same commit.

**Acceptance (judged on this alone):** A9-A15, A20, A22, A23, A27 (with its equality clause) pass; `tests/prisma`,
`tests/f5`, `tests/f6` 0 failures; the surface suites (`tests/test_t07_*.py tests/test_t08_w2_*.py
tests/test_m07a_surface_chain.py`); `tests/test_doc_pages.py tests/test_m02_schemas.py tests/test_m04_study_job.py
tests/test_perf2_reconstruct.py tests/test_f1_builtin_identity.py`; `prisma_reference.py --check`;
`python scripts/corpus_identity.py --check` PASS; `scripts/registry_builtin.py --check` clean;
`scripts/doc_pages.py --check`; whole-tree `ruff check .` and `ruff format --check .`; codehealth
`/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base main --head HEAD` summary line with
every rise logged.

**Report (200-300 words):** head SHA; A22, A23, A27 status with worst error against tolerance (and A9-A15, A20 still
pass); digests moved (old -> new, cause); WO2-F1 resolution; test counts; codehealth line; DECISIONs; what is left.
