# LINE07-W3-WO3a: the βP state point (ADR 0065 Am. 9, row 3)

Build lane, `opus-engineer` (phase logic and derivatives; a `reviewer` pass on them follows at W3's review). **Do not
spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first).
Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, head **7be63753**. No push.
**Never use `git stash`.** Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`
and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log choices as `DECISION W3-WO3a-n` in
`docs/W3_DECISIONS.md`. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`,
`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; at most 3 parallel pytest processes. Budget about 150k
context: at 130k commit what is complete, write where you stopped, end.

**Authority:** ADR 0065 Amendment 9 on wp/W3, read by section: the "Work orders" table row 3
(`grep -n 'W3-WO3a' docs/adr/0065-F6-unit-model-framework.md`, line ~1014; binding for files and acceptance), the
paragraph at line ~908 (`{derived: vapor_fraction}` compiles through a βP point), and "Risks" line ~1037.
`docs/derivations/W3-seider-vcm-registration.md` VCM.A7 and `saturation_K`; `docs/W3_DECISIONS.md` (grep W3-S1, W3-HR1).

**Facts (established):**
- X09's code is in wp/W3 (X09 is on main 19626c66 and merged here). The flash layer already has PBETA, TBETA
  (`phase/multiphase.py`, module doc lines 2, 86-112; F5-W2b) and PBETA at C_active = 1 through the saturation route
  (`_pure`, X09 registration decision 4: implemented once; do not re-implement it).
- Missing, and this WO's work: `material/model.py:154` `SPECS` has no {beta, P} entry (form lookup at :441);
  `units_v2/compile.py:487-488` `_XP_SPECS = {"T": ...}` only, refusal at :571
  (`construct_unavailable(state_point_spec:vapor_fraction/P, F5-WO1)`, finding F6-W5b2b-F1, doc :42-43);
  `units_v2/binding.py:323-333` reads `_XP_SPECS`; `DERIVED` at :97 already lists `vapor_fraction` (dimensionless).
- `tests/f6/test_std_heater_modes.py:237` `test_f6s_a4_quality_b25` is a strict xfail on F6-W5b2b-F1.
- Pattern for the derivative check: `tests/f5/test_implicit_rows_w2c2.py` (`_Dropped` at :167, central differences at
  :122, :201). F5-W2c2's measured PBETA floor is 2.81e-9. `implicit_rows` is at `phase/multiphase.py:977`.
- `material/model.py` and `phase/multiphase.py` are CH07 targets (card ofs-line07-codehealth A): do not grow them
  without need; log any codehealth rise.

**Task (row 3):** `SPECS` gains {beta, P} -> PBETA with its derivative rows through `implicit_rows` as PH and PS;
`_XP_SPECS["vapor_fraction"]` in compile/binding with the F5-WO1 refusal removed; `tests/f6/test_std_heater_modes.py`;
new `tests/w3/test_w3s1_beta_point.py`. Where Am. 9 is silent, take the reading that changes no existing byte, log it,
carry on. A scientific ambiguity (which phase β names, the β = 0/1 edge, the free variable): STOP and report.

**Acceptance (row 3, judged on this alone):** (1) `test_f6s_a4_quality_b25` passes with its strict xfail removed, the
refusal test replaced by it; (2) on `cubic.pr-v1` with the W3 records: β = 0 at stream 12's amounts and 1215900 Pa
gives T within 1e-8 relative of 366.72242697504479 K (VCM.A7); β = 1 at stream 7's amounts and 2634450 Pa gives T
within 1e-8 relative of 428.83926215174357 K (`saturation_K.Tdew_z7_26atm`); (3) both points' derivative rows against
Richardson central differences (relative step 1e-6, steps h and 2h): worst relative error <= 1e-6, quoted; a worst
above 1e-7 is reported as such; (4) the `_Dropped` free-variable coupling mutation gives worst error > 1e-3; (5) F0
(`scripts/corpus_identity.py --check`) PASS; surface suites (`tests/test_t07_*.py tests/test_t08_w2_*.py
tests/test_m07a_surface_chain.py`), `tests/f5`, `tests/f6`, `tests/w3`, `tests/x09`, `tests/test_f1_builtin_identity.py`,
`tests/test_perf2_reconstruct.py`: no new failures (baseline at 7be63753: x09 118, w3+f6 855/3x, f5 689/1s/13x, surface
2555/28s); `scripts/registry_builtin.py --check`, `scripts/doc_pages.py --check`, whole-tree `ruff check .` and
`ruff format --check .` (DECISION LINE07-PUSH-LINT-1). A `COMPILER_MODULES` edit: PERF count proof vs 7be63753 and
one re-pin with cause. A differing x, value, check, reason or outcome of any existing case is a STOP. Codehealth line:
`/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base main --head HEAD`, rises logged.

**Report (200-300 words):** head SHA; each acceptance item with its number (T at both points, worst errors, mutant
error); digests moved (old -> new, cause); test counts; codehealth line; DECISIONs; what is left.
