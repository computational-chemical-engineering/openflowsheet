# LINE06-J2: the re-takes at K3' (J') and the journey at J' (the proposed C'), after the stop at C

Do not spawn sub-agents yourself. Rules: `docs/LINE06_RULES.md`. This work order is **`docs/briefs/LINE06-J.md`
with the changes below**; read that brief whole and follow it, reading every K3, J, C there as K3', J', C' here.
No tag, release, publish, push or merge. Return about 30 lines.

## Why a new cut

The RC job at C c9380cac stopped (RP §12) at step 14 and item E01-G6-nlp: the committed m03 inventory predated
X06-WO1's `bindings.mcp_http`. RP §5.1 admits no other D2.4 change between K3 and C, so the orchestrator made
**K3' = `8583730cc6797db29ff6bea35f682953595da242`** = K3 92e1b20b + its docs log f1d3e40f + the re-taken m03 and trsp
inventories and a host-independent HM-22 test (commit message has the details). F0 PASS at K3'. The failed attempt's
records stay on local branch `wp/REL060-c1` (do not touch it).

## Changes to LINE06-J.md

- Branch `wp/REL060` (new line from f1d3e40f), HEAD **e38542ce** (K3' plus two docs-only log commits cherry-picked
  from the failed line). Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/rel060`.
- Run trees `rc-k3-060b` at K3', `rc-j-060b` at J', `rc-c-060b` at C' (new, clean, `--detach`). Outputs under
  `~/.cache/line06/rel060-cut2/`. Your predecessor's driver scripts are in `~/.cache/line06/rel060-cut/bin/`; reuse
  them with the new commits and paths.
- The committed G10, REAL and IDAES records at K3' are J's (2eef9baf, version `0.6.0`, host SMM-TR09, platform
  `Linux-6.12.86+deb13-amd64-x86_64-with-glibc2.41`): read them from the files, do not assume. Expect `version=0` now.
  J's proof counts are in `docs/REL060_DECISIONS.md` (J entry); report yours beside them.
- Journey: compare with J's record (`benchmarks/m07/journey/2eef9baf*/` at c9380cac, i.e. `git show
  c9380cac:<path>`) and with 0.5.1's; every number bitwise is the expectation. Nothing in K3' touches a journey input
  (`v0_2_gate.journey_carry` paths): if `journey_carry(J, c9380cac)`-style reasoning says the journey would carry,
  still run it (RP §5.1: C' is J' plus the journey record at J').
- Also at K3', measure and report (change nothing): P1 (28 packages), P3 (36 ADRs), P4 (`RP.L01-L11: PASS` with
  `<K3>` = K3'), P6, as LINE06-K3.md's section "Preconditions" words them; and `bash scripts/m03_nlp_check.sh
  <nlp prefix> <nlp cache> -- <the args step 14 uses>` at K3' in the clean run tree must exit 0 (the stop's cure).
- Log in `docs/REL060_DECISIONS.md` (one dated entry `## 2026-11-29: J' and C'`).
