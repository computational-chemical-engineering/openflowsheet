# LINE06 state: the 0.6 line (F2, F8, X06, then the 0.6.0 release)

Rewritten in place. History: `docs/LINE06_DECISIONS.md` (append-only, grep it). Rules: `docs/LINE06_RULES.md`.
Procedure: `.claude/skills/line06/SKILL.md`. Host SMM-TR09 (`ref-x86-64`); orchestrator session OpenFlowsheet-TR09.

## Objective

0.6.0 released with F2 (ADR 0062), F8 WO1 to WO3 and WO5 (ADR 0067) and X06 (ADR 0078), per R-1070 and ADR 0057
Amendment 3. Line acceptance: a v2 revision with store-pinned records solves on the legacy route on all three OSes;
the ADR acceptances of card `ofs-line06-adr-clause`; X06's exits.

## Position (2026-11-29, ~11:35)

- **F2**, **X06**, **F8** merged. wp/REL060 merged into main as 46da5cac (card executed); main pushed at 46da5cac.
- First cut: K3 92e1b20b, J 2eef9baf, C c9380cac: gate at C PASS, CI at C green, **RC job STOP** at step 14 / E01-G6-nlp
  (stale m03 inventory). Kept on local branch `wp/REL060-c1` (records under evidence/REL060/c9380cac...).
- **Second cut**: `wp/REL060` (worktree rel060) = f1d3e40f + **K3' 8583730c** (inventories re-taken) + two log commits,
  HEAD e38542ce. Remote wp/REL060 (02239230) is stale; never force-push it (the merge into main goes from local).

## Order and gates (pass criteria fixed before the run; the orchestrator judges each, a miss is recorded as a miss)

| # | Step | Who | Pass criterion |
| --- | --- | --- | --- |
| P1 | F2 premise check: every file, function and interface ADR 0062's work orders name exists as named after S19 (ADR 0076) and F3 | orchestrator | a table in the log with 0 unresolved rows, or a STOP to the design lane |
| F2 | wp/F2, WO1 to WO6, then WO7 close-out | opus-engineer (WO1 to WO6), sonnet-implementer (WO7) | E-F2-1 to E-F2-10 pass; F0 PASS (all nine checks); tests touched pass locally; manifest `tested` |
| F2r | one `reviewer` pass on wp/F2, fix round | reviewer, then engineer | no open must-fix |
| F2m | ADR 0062 Accepted (card), CI green on every leg at the pushed head, merge, F0 on main | the user, orchestrator | card VERIFIED; CI `success` on all four OS legs; F0 PASS on main |
| D1 | X06 architect pass: ADR 0078 Proposed with work orders and exits | architect | ADR committed; ADR 0056 row 8 in full (card A); every deferral argued |
| F8 | wp/F8, WO1 to WO3 (after F2-WO4 and WO6 on wp/F2), WO5 | opus-engineer; sonnet-implementer for WO5 with an Opus review | E-F8-1 to E-F8-6, E-F8-8, E-F8-10 pass; F0 PASS; manifest `tested` |
| F8r, F8m | reviewer pass; ADR 0067 Accepted; CI; merge; F0 | as F2r, F2m | as F2r, F2m |
| X06 | wp/X06 per ADR 0078's work orders, after its acceptance | opus-engineer / sonnet-implementer | ADR 0078's exits pass; F0 PASS; manifest `tested` |
| X06r, X06m | reviewer pass; CI; merge; F0 | as F2r, F2m | as F2r, F2m |
| L3 | the line clause: the registered v2 case lowered and solved on the Linux, Windows and macOS legs | CI | `r0_sha256` and `state_sha256` equal to the v1 run's on every leg (ADR 0062 D8, E-F2-3) |
| R | REL060: LINE06-L1 (specifier), K3, J, C, RC steps 1 to 17, verdict, ledger, H1, step 18, merge, dry run, dispatch | rel050 skill's order | step 18 `v0.6.0 tag may be proposed: YES`; release run `success`; PyPI approved by the user |

Parallelism: at most two agents. F2 first; D1 runs beside F2 once the X06 scope card is answered; F8-WO1 can start
once F2-WO4 is on wp/F2 (F8 branches from wp/F2's head, merges after F2).

## Next action (2026-11-29 ~11:35): CI at the merge commit running

H job done: step 18 at H2 (775bca32) YES, re-run by the orchestrator. wp/REL060 (ae05b512) merged into LOCAL main as
**03e338ea** (F0 PASS, step 18 YES at 03e338ea); main local HEAD = 03e338ea + docs logs; origin/main still 46da5cac.
03e338ea pushed as branch `rel/v0.6.0-merge`: **ci 46254413208, Site 46254413170** (~2.5 h); a background loop in this
session polls every 300 s. If this session reset: `gh run view 46254413208 --json status,conclusion`.
On green on every leg: push main (origin/main 46da5cac -> local main), wait for main's push run green (memory: release
waits for main CI), then `gh workflow run release.yml --ref main -f version=0.6.0 -f
rc=139a20e774ee45c506a7577414f01231e12b5b42 -f dry_run=true`; on success the same with `dry_run=false`; PyPI waits for
the user in the GitHub `pypi` environment; then main's working form 0.7.0.dev0 (RP 7.4), delete `rel/v0.6.0-merge`.
Any red leg: stop and leave it for the user (01:40 conditions). Backlog for 0.6.1: README F-5, F-6, F-7.
0.7: v17-c3 FIRST (the user, 2026-11-29).

Then verdict, step 18, message 1 (no claim-set change;
predicted lapses V17 carry, V14 (b): note §9), dry run, dispatch, PyPI (each the user's card).
3. OpenFlowsheet code-health backlog (session code_health declined them as not tool defects): F8 debt (platform_refs
   23, bundle_v2 9); F2 `application/validation.py` large_file (nloc 1003); S2 `reproduce` AttributeError on a named
   bundle; `render_error` without code prefix; REL060 review notes N-2..N-5 (`docs/reviews/REL060-machinery.md`).

**Rules learnt** (LINE06_DECISIONS 2026-11-27): the full local gate (`scripts/gate.sh`, ~1.5 h, detached worktree)
passes before any package push; the codehealth diff is informational. Branch pushes for CI are the orchestrator's.

## Decisions settled (Decision Desk, 2026-11-26, each choice A, VERIFIED, `executed` written)

- `ofs-line06-rest`: new 0.7 "multiphase core and generic units"; dynamics 0.8, design toolkit 0.9,
  batch/relief/synthesis/electrolytes 0.10; 1.0 unchanged. Applied in `roadmap.md`, ADR 0057 Amendment 3, R-1070.
- `ofs-line06-adr-clause`: the 0.6 line acceptance requires ADR 0062, 0067 and 0078 Accepted; 0063 to 0065 to 0.7,
  0066 to 0.8. Applied likewise.
- `ofs-line06-x06-scope`: X06's architect pass designs ADR 0056 row 8 in full, in its order. In the D1 brief.

- `ofs-x06-accept-adr0078` (A, VERIFIED, executed): ADR 0078 accepted as written at dcbab9b7 with Q1-Q3, Q5, Q6 defaults.
- `ofs-x06-mcp-clients` (A, VERIFIED, executed): static bearer only in 0.6; OAuth later.
- `ofs-x06-descriptions-human` (A, VERIFIED, executed 2026-11-27): the 11 texts human-reviewed (wp/X06 1b9561a3).

## Open decisions (later, not yet requested)

ADR 0062 acceptance (before F2m), ADR 0067 (before F8m); each merge; the release cards.

## Estimate (extrapolated, not measured)

About 16 work orders plus 1 architect, 3 reviewer, 1 specifier and 1 verdict pass: 1.5 to 2.5 weeks of wall clock,
about 8 to 12M tokens. Baseline: F1 (7 WOs, 14 h) and F3 (6 WOs, 2.5 days) from ADR to merge.

## Anchors

ADR 0062 work orders `docs/adr/0062-F2-material-model.md` (section "Work orders"), exits ("Exit tests"); ADR 0067
the same sections; ADR 0056 row 8 (X06's scope); `release/lines/0.6.json`; `docs/briefs/LINE06-line-0.6.md`;
`scripts/release_gate.py` `load_line`, `line_problems`, `line_release`.
