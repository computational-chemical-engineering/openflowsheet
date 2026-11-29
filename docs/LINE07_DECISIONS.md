# LINE07 decisions (append-only; grep, do not read whole)

## 2026-11-29: campaign prepared

The user, in chat: "Prepare for the development needed for 0.7". Scope as recorded in the roadmap "### 0.7" (card
`ofs-line06-rest`, choice A). Created `docs/LINE07_STATE.md`, `docs/LINE07_RULES.md`, this log,
`.claude/skills/line07/{SKILL.md,run.sh}`, brief `docs/briefs/LINE07-V0.md` (v17-c3 registration, specifier) and
worktree `.claude/worktrees/v17c3` on `wp/V17C3` from main 11da877b. P4/P5 premise check of ADR 0063/0064 started
(recon, read-only).
- DECISION: v17-c3's registration starts before 0.6.0's tag -> yes; main 11da877b carries the 0.6.0 surface (the
  merge 03e338ea plus docs). Alternative: wait for the tag. Reversible by: re-pinning the registration's commit to
  v0.6.0 (no surface change expected; the billed runs happen at the tag in any case).
- V0 started: specifier on brief LINE07-V0 (worktree v17c3).

## 2026-11-29: P4 (ADR 0063, F4) and P5 (ADR 0064, F5) premise checks, at main 11da877b (recon, read-only)

Judged by the orchestrator. Rows (item grain): F4 24 = resolved 13, moved 3, changed 2, missing-to-add 3, new 3, clash
0; F5 15 = resolved 2, moved 1, changed 2, missing-to-add 3, new 5, dependencies not started 2 (F4-WO4, as expected).
Predecessors done: F2-WO3 (`docs/F2_DECISIONS.md:191`), F3-WO3/WO4 (`docs/F3_DECISIONS.md:204`, `:253`).
- Re-anchored for the briefs (location drift, not a contradiction): CoolProp anchor: `_guard`
  `src/openflowsheet/.../coolprop_heos.py:457`, call in `_run_guard` :492, `_jet` def :523 (ADR says :475, :509-545);
  IAPWS-95 `phi_jet` def :431 (ADR says 424-428, now inside `_nonanalytic_series` :405); `SolutionCertificate` is in
  `verify/verdict.py:290` (fields :293-312, `as_document` :318), not `verify/certificate.py`.
- Ahead of the docs: `ELEMENTAL-ref-v1` is already live in F2 code (`revision_v2/validate.py:65`,
  `schemas/process-revision-v2.schema.json:31`) but not yet in ADR 0001 D5, `interfaces-frozen.md` §3 or the
  `registry/tokens.py:48-58` CONVENTIONS table. F4-WO3 registers it (ADR 0063 D4); no byte of F2 moves.
- `registry/tokens.py:60-61` `VOCABULARY = frozenset()`, "until ADR-F4": F4-WO1 fills it.
- `material/` has basis, definitions, layout, phase_id, state, vid: no clash with F4's `model.py`, `scales.py`,
  `boundary.py`. `methods/` and `phase/` absent. Name overlaps without path clash: `thermo/stability.py:27`
  `StabilityReport`, `orchestrator/phase_contract.py` (T05b controller); F5's briefs name them.
- **Open for F5-WO4 (not F4):** ADR 0064 D7 assumes an `r0_projection` on `SolutionCertificate`; on main it is the
  module-level `run/identity.py:65` (and `graph/report.py:190`). Default for the brief: call the module function, add
  no certificate method (changes no byte); confirm in F5's reviewer pass.
- **P4 PASS** (0 unresolved after re-anchoring). **P5 PASS** with the one open row above, carried to F5-WO4's brief.
