# LINE07-PRISMA-review: reviewer pass on wp/PRISMA (adsorption isotherms as an equilibrium phase)

Lane: design (`reviewer`), once for the package (registration §11: "one `reviewer` pass after WO2, before the merge").
Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md`. **Do not spawn sub-agents yourself.** Do not edit
source. Write `docs/reviews/PRISMA-review.md` in the worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/prisma`
and commit that one path (trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`, `Claude-Session:
https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`). No push. Never use `git stash`. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts` and `OMP_NUM_THREADS=1
MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; serial (no xdist; another engineer runs on wp/X09).

**What to review:** `git diff 1698d8b9..4cf4deb7` on wp/PRISMA (1698d8b9 = main's last merge base; 54 files, src 17
files: `methods/isotherm.py` (new, langmuir-iast-v1), `methods/native.py` (R1-0 binding), `phase/multiphase.py` (PH with
the adsorbed slot), `methods/cubic_pr.py`, `records/isotherm_rules.py`, `records/{lock,model,validate}.py`,
`application/confinement.py`, `revision_v2/{confined,validate}.py`, `units/__init__.py`, `compile/structure_v2.py`, the
registry tables, `messages/catalogue/records.yaml`), `tests/prisma/`, `tests/f5/test_adsorbed.py`,
`benchmarks/prisma/reference.json`, `benchmarks/perf/reconstruct.py`, the re-pinned tests. Authority:
`docs/derivations/PrISMa-registration.md` (read by section, `grep -n '^#'`: §1-§2 semantics and the phase model, §4-§7
references, floors, tolerances, assertions, §14 rulings R1 incl. §14.1 R1-0 and §14.7 added assertions); the PrISMa
amendments of ADR 0064, 0063, ADR 0062 PRISMA-A2, ADR 0061 Am. 2 (Accepted). Decisions: `docs/PRISMA_DECISIONS.md`
(WO1-*, WO3-*, WO3b-*, WO2-1..11, FINDINGs WO1-F1, WO2-F1). Reference generator
`docs/derivations/scripts/prisma_reference.py --check` (61 claims, imports no OpenFlowsheet code).

**Facts (engineers; orchestrator spot-checked):** A1-A27 pass at 4cf4deb7 (worst: A3 5.0e-11 vs 1e-10, A14 2.52e-08 vs
1e-6 against Richardson differences, A22 1.16e-16 vs 1e-12, the rest at 1e-14 or below); tests/prisma 100 passed
(orchestrator rerun); `compiler_sha256()` = pin 530eb2dd (orchestrator); every compiler re-pin preceded by a PERF count
proof (part 2: 1928 equal fields vs 9430faae; only `structural_sha256` and certificate digests via `model_version`);
F0 PASS; PH F4 32.3 ms vs TP 10.3 ms (bracket evaluates TP at the box ends). The PERF-2 pack-gated proofs skip on this
host (pack absent), so DECISION WO2-11's `reconstruct.py` edit is exercised only by the history test.

**Questions, in this order:**
1. Numerics: do `isotherm.py`'s IAST inversion, analytic derivatives and partial molar H, S, V implement §2.1-§2.4
   exactly? Is the PH lift in `multiphase.py` correct with the slot active (bracket, fixed-set solve, A14's rows)?
2. FINDING WO1-F1 (A3 margin 2 at M2, column S): rule the floor (the engineer's suggested reading: judge against
   max(largest term, 1), or state the M2 floor). Give the exact registration text.
3. DECISION WO2-3: is an adsorbed-only state (gas absent) a TP outcome and should PH's bracket accept it? Default kept:
   the typed refusal `construct_unavailable(flash_face:adsorbed_alone, design-lane)`, tests on a 200-1500 K box
   because at the default (150, 1500) K F4 is refused. Rule: keep the refusal for 0.7 or order the change.
4. FINDING WO2-F1's fix (`sorbent_cp` per formula unit, tests pass M_s · cp_mass) and the removal of `sorbent_h_ref`,
   `sorbent_s_ref`: consistent with §1.3 and §14.1?
5. R1-0 binding (WO2-6: an isotherm set or adsorbate the substream does not hold is passed over, not refused; WO2-8:
   A27's equality on WO3's X08 case with S1 added): what §14.1 means, or a must-fix?
6. Identity: can any existing flowsheet's residual, certificate or stored state change? WO2-11's `reconstruct.py`
   change: does it weaken the PERF-2 proof?

**Output:** must-fix / should-fix / note, each with `file:line` and a failing scenario; rulings for 2, 3, 5 with exact
text; a verdict line "PRISMA review: N must-fix". 200-300 words in your reply; detail in the file.
