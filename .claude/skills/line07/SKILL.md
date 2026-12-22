---
name: line07
description: Resume or run OpenFlowsheet's 0.7 line campaign (LINE07) - v17-c3 first, then F4, F5, F6, F8 WO4/WO6, the X items, then the 0.7.0 release. Read order, routing by role, how a work order is written and judged, merge and release order, what waits for the user. Use after a context reset or when asked to continue 0.7, v17-c3, F4, F5 or F6.
---

# LINE07: the 0.7 line, orchestrator procedure

Position, numbers and rules live in files on `main` (`/home/eajfpeters/Code/OpenFlowsheet`). Read, in order:

1. `docs/LINE07_STATE.md`: position, gate table, next action, open cards, running jobs.
1a. The work-order ledger: run `python3 scripts/wo_ledger.py --check` (one line) and `--next` (the open WOs in
   order). `docs/LINE07_WORKORDERS.yaml` is the only list of the line's WOs, exits and line items; the state file
   points into it and never replaces it. A problem count above 0 is fixed before any new brief.
2. `docs/LINE07_RULES.md`: the user's words, stops, lanes, agents, git, runs. Every brief names it.
3. `docs/LINE07_DECISIONS.md` and the package files `docs/{F4,F5,F6,V17C3}_DECISIONS.md`: append-only; `grep` them.
4. The package's ADR by section only (`grep -n '^#'`): 0063 (F4), 0064 (F5), 0065 (F6), 0067 (F8 WO4, WO6):
   Decisions, Exit tests, Work orders, Risks. For V17: `docs/derivations/V17-c3-registration.md` once it exists, and
   the T07 spec by section.
5. For the release (only when `python3 scripts/wo_ledger.py --ready` prints YES): the `rel050` skill's order (read REL050/REL051 for "wp/REL050"), RP by section, LINE06's release
   entries in `docs/LINE06_DECISIONS.md` as the latest precedent. The release merge commit goes straight to `main`.

## Roles

- `opus-engineer`: work orders marked Opus (numerics-adjacent, identity, schemas, replay, phase logic).
- `sonnet-implementer`: work orders marked Sonnet (close-out, manifests, fixtures, mechanical), with a complete spec.
- `specifier`: v17-c3's registration; X09, X08, X17, X11 rest, PrISMa; the 0.7 line file. `reviewer`: once per
  package before its merge. `verdict`: G17 on v17-c3; once at the release. `recon`: location work for a brief and the
  premise checks' location tables.
- The orchestrator (this session): writes each brief as a file `docs/briefs/LINE07-<WO>.md`, judges premise checks,
  reads one result per wake, spot-checks the one number that matters, merges, logs, keeps the state file. At most 2
  agents; never resume a large-context agent.

## A work order

Brief file: the task in one paragraph; the ADR sections and `file:line` anchors; the facts established (numbers);
what was tried and rejected; the acceptance check (exit ids, the test command, F0, the surface suites); "Do not spawn
sub-agents yourself"; `docs/LINE07_RULES.md`; a 200-300 word report. The engineer works in the package worktree,
commits named paths, logs DECISIONs in the package file, does not push. Judge it on the acceptance check alone; a miss
is a miss.

**Ledger discipline (the user 2026-12-22: the bookkeeping of work orders went wrong).** A WO exists only as a ledger
row with its canonical id (no new spellings; an alias goes in `aliases`). Every state change is written to its row in
the same commit as the event: brief written (`briefed`, `brief`), launched (`running`, `branch`), judged
(`judged-pass`/`judged-miss`, `judgment` anchor), merged (`merged`, `merge`), moved by a card (`moved`). A fix WO or a
split gets its row before its brief. When an exit's evidence changes, its `exits` row changes in the same commit.
A package's close-out re-takes its manifest, so no manifest stays at slice time. After it reports: `git status` in the worktree and ListAgents before the next agent on the same tree.

## The one capability-contract trial (card `ofs-line07-cap-pilot-1` A, VERIFIED 2026-12-19)

F6-WO6 runs under `docs/briefs/CAP-PILOT-F6WO6.md` instead of per-WO briefs and judgments: one outcome brief (that
file), fresh engineers continuing from `docs/F6WO6_CHECKPOINT.md`, no intermediate judgment, STOPs routed as its
section 4 says, one integrated judgment, reviewer, local preflight, one CI submission, merge. Start it by its section 8
checklist as soon as CH07-M1 holds slot 1; write `executed` on the card at the start; the report (its section 7) goes
to the user via hub at the end. Everything else in this skill applies unchanged.

## Merge order per package

All WOs pass -> manifest `tested` -> reviewer pass and fix round -> ADR acceptance card (DECISION-REQUEST to hub) ->
push the branch (CI must judge it) -> CI green on all legs -> merge into main (merge commit; no merge card: the
standing merge approval in `docs/LINE07_RULES.md`) -> F0 on main -> push main -> delete the worktree.

## Waits for the user (Decision Desk via hub; "the user", action text per option)

ADR acceptances, every merge into main, every billed V17 session set, the release's messages, tag, dispatch, PyPI.
Act only on VERIFIED (`python3 ~/.claude/tools/decision_desk_verify.py D <id> --action "<exact action>"`), then write
`executed`.

## Milestones and self-reset

At a milestone (a WO judged, a package merged) or above ~150k context, with no agent of this session running:
run `scripts/wo_ledger.py --check` (problems 0) and quote its summary line in the state file's Position; rewrite
`docs/LINE07_STATE.md` (and every running job's PID, log, what to do when it ends), commit on main (local),
then run `python3 ~/.claude/tools/self_reset.py "Resume LINE07: invoke the line07 skill."` and end the turn. While
0.6.0's release is open, resume with the line06 skill first.
