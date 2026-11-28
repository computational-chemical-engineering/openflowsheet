# LINE06-RC2: the RC job at C' (second cut), the RC records, the lapse report

Build lane, opus-engineer. **Do not spawn sub-agents yourself.** Rules: `docs/LINE06_RULES.md`. This work order is
**`docs/briefs/LINE06-RC.md` with the changes below**; read that brief whole and follow it, reading C, J, K3 there as
C', J', K3' here. No tag, release, publish, push, merge or workflow dispatch. Report at most 20 lines.

## Why a second RC job

The RC job at C c9380cac stopped at step 14 and item E01-G6-nlp (stale m03 inventory; `docs/REL060_DECISIONS.md`,
entry of the RC job at C; the failed attempt's records stay on local branch `wp/REL060-c1`, do not touch it). The new
cut: **K3' = `8583730cc6797db29ff6bea35f682953595da242`** (inventories re-taken), **J' =
`412dd30b41bcacb1b90b7fa7294b32cff0347d2f`**, **C' = `139a20e774ee45c506a7577414f01231e12b5b42`** (journey record),
pushed as branch `rc/139a20e`. At J' the step-14 nlp line exited 0 (215 passed, both inventory checks pass).

## Changes to LINE06-RC.md

- CI at C': push run `46203913060`, `release_rc` dispatch `46203912943` (started 2026-11-29 ~01:25). `--ci-run
  46203912943`.
- `--journey 412dd30b41bcacb1b90b7fa7294b32cff0347d2f`.
- Worktree `rel060`, branch `wp/REL060`, HEAD a157ef5d (C' plus a docs-only log). The orchestrator's local full gate
  runs at C' in the detached worktree `rel060-gate`; do not touch it.
- RC checkout `rc-c-060b` at C'; `--rc <rc-c-060b>/evidence/REL060/139a20e774ee45c506a7577414f01231e12b5b42/artifacts/rc`;
  `--work ~/.cache/line06/rel060-cut2/rc/`. Your predecessor's drivers `~/.cache/line06/rel060-cut/bin/rc_local.sh`
  and `rc_items.sh` and its two logged DECISIONs (step 17 in its own `local --steps 17` after step 1 and `ci`; the
  heavy-start wait "1-min load < 12, at most 60 min") apply unchanged.
- The RC record `docs/REL060-rc-record.md` does not exist on this line (the first attempt's is on `wp/REL060-c1`):
  write it new for C'. Records go under `evidence/REL060/<C'>/`.
- Expected at C': every step and item passes; lapses V14 (b) and V17 carry as at C. Report any difference from the
  first attempt's step and item results (they are in the RC entry of `docs/REL060_DECISIONS.md`).
- Log entry `## 2026-11-29: the RC job at C'`.
