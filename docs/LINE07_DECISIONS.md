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
