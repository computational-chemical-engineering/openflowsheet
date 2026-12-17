# LINE07-X08-CID-1: the coordinate pass gets a deterministic test (Opus)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 150k context: read narrow (`grep -n`, `sed -n`). At the cap commit what is complete, write where you
stopped in `docs/F6_DECISIONS.md`, end. Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08`, head 0c2c6b9b. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`. Do not push. Long runs through
`/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh`, logs under `~/.cache/line07/`. W3 agents work in
`.claude/worktrees/w3`: do not touch it. Do not touch `numerics/newton.py` (X08-CID-2's, waiting for a card).

## Task

The ruling is `docs/F6_DECISIONS.md` `## X08-CID` (line 3733), Ruling 1 (F1, its constructed pass state and control
at about lines 3756-3795). Your work order is that section's row **X08-CID-1** in "Work orders": scope, files and the
seven acceptance items are there and are binding. In short: move the (N)/(Fl)/(C) block of
`phase/multiphase.py` `_rachford_rice` (lines 410-439) into `_rr_direction` with the same operations in the same
order; replace `test_f5_coordinate_pass` with the deterministic test on the constructed state (expected step and
control); keep the old input as `test_f5_one_ulp_pair_certificate` without the path assertions.

## Facts established

- `OPENBLAS_CORETYPE` reaches Prescott, Nehalem, Sandybridge, Haswell here; SkylakeX dies (illegal instruction).
  The old test fails under three of the four. The orchestrator reproduced the architect's F2 split (Prescott fails,
  Haswell passes) on `test_boundary_diagnostics -k "LB and zero_flow"`: that is X08-CID-2's, not yours.
- X08-WO6's scratch (grid-1 generator, hits) is `~/.cache/line07/x08-wo6-scratch/`; the architect's probes are in
  `~/.cache/line07/x08cid/`.
- X08-CI1's gates at f96ba631: C2 3557 passed, 28 skipped, 14 xfailed, 0 failed; F0 PASS; coverage 132 triples, 50
  VERIFIED, 82 refused.
- `compiler_sha256` moves with this refactor (precedent X08-WO6-3; not a registered value): prove the move as there.

## Acceptance (the orchestrator judges on these alone)

The row's items (1) to (7), each with its number: bit-identity 0 differences over the six hits, the committed input
and >= 20 000 fixed-seed draws; `tests/f5/test_rachford_rice.py` passing under each of the four core types; the
mutation result; `tests/f5 tests/x08` and the surface suites 0 failed with counts; coverage 50 VERIFIED, 82 refused,
VERIFIED rows byte-identical; F0 PASS; ruff clean. Commits prefix `X08-CID-1:`, named paths, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log `## X08-CID-1` at the end of
`docs/F6_DECISIONS.md` with DECISION X08-CID-1-a.

**Stops:** any bit difference in the identity probe; a VERIFIED byte moves; a loosened assertion beyond what the
ruling names; a constructed state that passes under some core type and not another.

## Report (200-300 words)

Items (1) to (7) PASS/MISS with numbers, commits, decisions, findings.
