# LINE07-X09-review: reviewer pass on wp/X09 (PR liquid regime, pure-NH3 saturation route, wider reactor box)

Lane: design (`reviewer`), once for the package. Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md`.
**Do not spawn sub-agents yourself.** Do not edit source. Write `docs/reviews/X09-review.md` in the worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x09` and commit that path only (trailers `Co-Authored-By:
Claude Opus 5.5 <noreply@anthropic.com>`, `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`).
No push. Never use `git stash`. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.:scripts` and `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; serial (`-n` not used).
Do not rerun the reactor box (2230 s, 12 workers); judge it from its record.

**What to review:** `git diff df7879d6..b2c1e8b1` on wp/X09 (df7879d6 = the merge base with main; main E0 merged in
at f95b3039). Code: `src/openflowsheet/phase/multiphase.py` (saturation route `pure_saturation`,
`_PURE_SATURATION`, `saturation_absent`), `application/v2_compiled_run.py` (A13 derived-target fix, X09-WO3b),
`adapters/pymrm/child_cont.py` (hot-side start, trigger `round2_after_C`, profile M01-S123C-v2),
`adapters/experiments/backends.py`, `adapters/variants/registry.json` + `variants/pymrm-6089593-g2-nz800-s123-v4.json`,
the catalogue entries (`messages/catalogue/{notices,refusals}.yaml`), `benchmarks/x09/` (reference.json, reactor_box.py,
the box records), `tests/x09/`, the re-pinned tests in `tests/f5`, `tests/f6`. Authority:
`docs/derivations/X09-registration.md` (§1 decisions, §4 saturation route, §5 references, §6 box, §7 tolerances, §8
assertions, §9 outcomes, §12 findings), `docs/design/X09-reactor-start.md` (§4, §5, §8 Amendment R1), ADR 0064
Amendment 7 (Proposed, 64-o to 64-q; FL1 §8 amended FL1.A9, A10, A13). Decisions: `docs/X09_DECISIONS.md`. Evidence:
`evidence/X09/e6778f689f142a854dfb229dad9eb3f0eacb661f/manifest.json`.

**Facts (engineers; orchestrator spot-checked):** saturation route A10 counts 13-17 per state (budget 20; old path
60-1632); re-pins X09-WO2-6 (compiler digest b85bace6 -> 93fb7943, PERF certificates model_version only, Q4.A8
HALF_MASSES ulps, catalogue digest), discrete results equal. A13 T-spec CONVERGED VERIFIED, 11 cells worst 1.1e-16
(X09-WO3b; main has the latent KeyError on a `{derived}` target, fixed here). Box: WO5 selected `none` (W1 19/21);
WO7 with the round-2 trigger selected W1 (W1 21/21, W2 21/21 both runs; R2 defect <= 2.11e-8; R3, DG0 21/21; R4
61/61; DG1 1.21e-7; DG3 fired only at i10, i20, i35, the other 209 entries bitwise WO5's; DG4 cert2 2.23e-8, 7.93e-8,
5.06e-8); v4 registered (document 075ff608...6ad9). tests/x09 95 passed; f6 588 + 1 xfail; f5 667; surface 2545; F0
PASS, nothing moved by WO7. Codehealth: child_cont.py 4.0 -> 1.0 after WO7's paydown; v2_compiled_run +0.1
(X09-WO3b-4).

**Questions, in this order:**
1. The saturation route: does `multiphase.py` implement §4 and Amendment 7 exactly (when it fires, C_active = 1 PH/PS
   on a single face, the two-phase β, the `saturation_absent` refusal)? Residual and Jacobian the same function at the
   same state? Any state where it and the old early-union route give a different discrete result that §8 did not
   register?
2. **X09-WO2-1:** PBETA and TBETA on a `single` face name β's phase by character (`vapour_like`/`liquid_like`). Is
   that the right public naming against the existing phase-label conventions, or a must-fix? State the exact change.
3. The A13 fix in `v2_compiled_run.py` (topology kind, XP point spec, start seed X09-WO3b-2): correct, and does it
   change any other route's behaviour on main?
4. The reactor start and box: does `child_cont.py` follow the design note §5 and R1; is the round-2 trigger (§8.3,
   X09-WO7-2) applied only where registered (DG3 says 3 of 212 entries)? Is selecting W1 per §6/§9's rule as fixed
   before the run? **X09-WO7-6:** v4's `timeout_s` 7560 from §5.3's formula (max s/pseudo-step 0.819 from a one-step
   round-2 stage including setup) against the expected 2000-3000 s: keep, or a must-fix with the exact value and rule?
5. Catalogue and docs: X09 added catalogue codes. Run `python scripts/doc_pages.py --check` and
   `pytest tests/test_doc_pages.py tests/test_m02_schemas.py tests/test_m04_study_job.py` (X11's CI went red on all
   legs on exactly these after 2.5 h); report any red as a must-fix. Note the `tests/x09/conftest.py` import clash when
   collected together with root `tests/*.py`: does it affect CI's collection (`scripts/check.sh`)?
6. Code health: rises in the diff (`codehealth diff --base main`, binary
   `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth`) without a logged reason are should-fix.
7. The manifest: does it claim more than the evidence (8 limitations, 18 checks)?

**Output:** must-fix / should-fix / note, each with `file:line` and a failing scenario; the rulings of 2 and 4 with
exact changes for a fix round; a verdict line "X09 review: N must-fix". 200-300 words in your reply; detail in the file.
