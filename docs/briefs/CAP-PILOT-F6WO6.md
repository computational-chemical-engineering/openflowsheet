# CAP-PILOT-F6WO6: the one capability-contract trial (record and outcome brief)

**Authority.** Card `ofs-line07-cap-pilot-1`, choice A, signed by the user 2026-12-19 21:14:28Z (key 032ee0a5ae620a90),
VERIFIED by the orchestrator 21:25Z with the exact text in `docs/briefs/CAP-PILOT-card.md`. Rule:
`docs/LINE07_RULES.md`, last bullet ("Capability-contract trial, one time"). Origin: codex-OpenFlowsheet's proposal
(hubmsg 2026-12-19 21:08Z), corrected by the orchestrator (local preflight, the named capability recorded first).
This file is the record the card requires **before** the trial starts. Committing it and launching the first engineer
is the card's execution; then `executed` is written on the card (procedure in section 8).

## 1. The capability

**F6-WO6: `std.*` equivalence, legacy retirement rule, v1 adapter** (ADR 0065 D17, work-order table row 6 at about
line 601; exits E-F6-5, E-F6-6, E-F6-20, E-F6-21 at about lines 528-574). It is a 0.7 line-acceptance item (roadmap
"### 0.7": "`std.*` proved equivalent to the legacy units"; card `ofs-line07-scope` B keeps the full scope).

Why eligible (each condition of the card):
- Already authorized: ADR 0065 is Accepted; the plan's lane column says Opus, design gate "no".
- Would otherwise span several work orders: none of its deliverables exist on main 67767ca3
  (`benchmarks/f6/equivalence-map.yaml`, `scripts/f6_equivalence.py`, `scripts/f6_parity.py`,
  `src/openflowsheet/units_v2/adapter_v1.py`, the `legacy_adaptable.json` generator); four exits over three corpora
  bases (Wilson, IAPWS-95, CoolProp) need more than one ~150k engineer context. Under the standing process it would be
  3 to 5 briefs and judgments.
- Not CH07 and not a release procedure.
- Rejected candidate: X10G's remainder (already merged, 2dc25d27).

## 2. Scope and non-goals

In scope, exactly ADR 0065 D17 and its exits:
1. `benchmarks/f6/equivalence-map.yaml` (model id -> std unit, parameter map, specification map; not a user tool, U4).
2. Equivalence step 1 (E-F6-5): `std.*` on a `T` flowsheet against the legacy units on every corpus case the seed
   covers, on the Wilson, IAPWS-95 and CoolProp bases (CoolProp leg on a machine with the extra); the `syn001` leg
   reports `equivalence_pending(syn001)`; a case with a unit outside the seed is reported, not dropped.
3. Equivalence step 2 (E-F6-6): `std.*` on `T` against `std.*` on `h_mass` with `ELEMENTAL-ref-v1` at every
   non-degenerate corpus state.
4. Retirement rule (E-F6-20): `scripts/f6_parity.py --check` writes `benchmarks/f6/parity.json` (D17 "Retirement"),
   and a v2 revision on a family forced closed is refused `legacy_family_closed`.
5. v1 adapter (E-F6-21): `units_v2/adapter_v1.py`, admitted only for legacy units with no phase-selecting point;
   others refused `legacy_unit_not_adaptable(<model>)` with the ADR's remedy; `legacy_adaptable.json` generated from
   T05b's signature-unit registry, with a `--check`.

Non-goals: no legacy unit retired in the shipped registry; no legacy byte changes (D17 byte freeze, F0 M9); no
SYN-001 delegating composition (`composed.syn001-v1` is a later ADR 0063 amendment); no change to CH07's five modules
(`phase/multiphase.py`, `verify/phase_check.py`, `verify/v2_certificate.py`, `application/v2_compiled_run.py`,
`material/model.py`) or to `phase/contract.py`, `methods/cubic_pr.py`; no new tolerance.

## 3. Acceptance (the one integrated build judgment; criteria fixed now, before any run)

| # | Criterion | Measured by | Pass |
| --- | --- | --- | --- |
| A1 | E-F6-5 | `scripts/f6_equivalence.py` step 1 over the corpus, per basis | every covered case holds D17's relation and Pi (the design note's §2.4 migration proof, as D17 cites it); the `equivalence_pending` list printed and committed; `syn001` prints `equivalence_pending(syn001)`; counts recorded |
| A2 | E-F6-6 | step 2 at every non-degenerate corpus state | as the ADR states; counts recorded |
| A3 | E-F6-20 | `scripts/f6_parity.py --check` writes `benchmarks/f6/parity.json`; a test with a family forced closed | a v2 revision using it is refused `legacy_family_closed`; the same unit in a v1 revision runs unchanged |
| A4 | E-F6-21 | adapter tests as the ADR states them (a `c1` source on `composed.pr-c1-v1`, or the test-only legacy-shaped unit, feeding `std.heater`); a phase-selecting unit refused `legacy_unit_not_adaptable` | adapted rows equal the v1 rows bitwise as E-F6-21 states; `legacy_adaptable.json` generator `--check` clean |
| A5 | F0 | `scripts/corpus_identity.py --check` on the branch and after the merge on main | PASS M1-M9, unchanged counts |
| A6 | Local preflight (card) | every generator `--check` in the repo; the tests consuming any moved pin or digest; `git merge main` into the branch and the touched suites at the merge; whole-tree `ruff check .` and `ruff format --check .`; mypy | all clean before the single CI submission |
| A7 | Code health (LINE07-CH-1, LINE07-CH-GAMING-1) | `codehealth diff --base <branch base> --head HEAD` with the 73465f0 pin | DIFF PASS or each rise logged with a reason; `shape` line reported |
| A8 | Review | one `reviewer` over the whole branch | no open must-fix |
| A9 | CI | one submission at the branch head | four check legs, default-install, identity `success` |

A miss is a miss: recorded, never re-pinned to pass.

## 4. Exceptions: the engineer STOPs and writes the checkpoint instead of choosing

Any of these ends the engineer's run with a STOP entry in `docs/F6WO6_CHECKPOINT.md` and goes to the orchestrator:
- an equivalence mismatch outside D17's relation, or a reading of Pi or the relation that the ADR does not settle
  (design lane: `specifier`), never a widened tolerance or a dropped case;
- any change of numerics on an existing path, any F0 move, any moved identity pin or digest (`COMPILER_SHA256_PIN`,
  `registry_sha256`, certificate digests, catalogue sha256);
- a frozen interface or schema change, or a reason code not named in ADR 0065 D17;
- a needed edit to a CH07 module or `phase/contract.py` / `methods/cubic_pr.py` (coordination with CH07);
- a test that fails on main already (standing failure): recorded, not fixed inside the trial.

## 5. How the trial runs (replaces per-WO briefs and judgments for this capability only)

1. Branch `wp/F6WO6` from main, worktree `.claude/worktrees/f6wo6`. One `opus-engineer` at a time, launched with this
   file as its only brief, plus `docs/LINE07_RULES.md`. "Do not spawn sub-agents yourself." It commits named paths in
   small commits `F6WO6: <what>`, logs DECISIONs in `docs/F6WO6_DECISIONS.md`, never pushes.
2. Checkpoint, not judgment: the engineer keeps `docs/F6WO6_CHECKPOINT.md` (on the branch, rewritten in place, one
   screen: done, next step, numbers so far, open STOPs) and commits it **before** about 130k context, then ends with a
   200-word report. The orchestrator does not judge an intermediate run. It checks `git status` and ListAgents, and
   launches a fresh engineer with the same file plus "continue from the checkpoint". It never resumes an old agent.
3. A STOP goes to the orchestrator, who routes it (design lane or CH07 coordination) and records the ruling in the
   checkpoint before the next engineer starts.
4. When the engineer reports A1-A7 met: the orchestrator's single integrated judgment on section 3 (spot-check one
   number per exit), then `reviewer` (A8), a fresh engineer for the fix round if needed, the manifest
   `evidence/F6WO6/<commit>/manifest.json` with `status: tested`, push the branch (A9), merge into main under the
   standing merge approval, F0 on main, push main.
5. Agent limits hold: at most 2 agents, critical-path only (F6-WO6 is line acceptance, so critical). The pilot takes
   one slot beside CH07's one; CH07's "M1 beside PC" pairing waits while the pilot runs.

## 6. Comparison baseline (serial process, measured from the log before the start)

W3 (Seider VCM, the last multi-WO capability on the serial process), counted from `docs/LINE07_DECISIONS.md`
(grep counts, approximate): 79 brief files `docs/briefs/LINE07-W3*`; about 53 judged entries; at least 28 agent runs
with logged token counts, together about 4.74M tokens (engineers ran 150k to 268k against 100k to 120k caps);
elapsed 8 days, registration 330e1248 12-11 to main 2ce21054 12-19; branch CI runs 2 (first red in 5 categories:
record-count pins, route digests, start digests, a 1.84e-15 vs 1e-15 bound, a macOS row). Line-wide: about 17 of 36
LINE07 CI runs red. W3 includes a registration and design rounds the pilot does not need; the report states that
difference rather than hiding it.

## 7. Report after the trial (`docs/briefs/CAP-PILOT-F6WO6-report.md`, to the user via hub)

Elapsed wall clock (first launch to main), active engineer time, orchestrator interventions, engineer runs and their
tokens, STOPs and their routing time, CI submissions and reds, reviewer must-fix and should-fix counts, rework commits
after the review, defects found after the merge (to 0.7.0), and the same rows for the baseline. Then the rule lapses
(LINE07_RULES) and the standing process returns until the user evaluates.

## 8. Start checklist (the orchestrator, in order; nothing here waits for the user)

1. CH07-WO0 judged; context reset done; CH07-M1 launched (slot 1).
2. `git worktree add -b wp/F6WO6 .claude/worktrees/f6wo6 main`; check ADR 0065's SHA and D17's text against this file.
3. Launch `opus-engineer` (slot 2) on this file. Log `LINE07-CAP-PILOT-START` with the time and the main commit.
4. Write `executed` on card `ofs-line07-cap-pilot-1` (fetch, pin `if_version`):
   `{at, by: "OpenFlowsheet-TR09", result: "trial started on F6-WO6, record docs/briefs/CAP-PILOT-F6WO6.md at <commit>"}`.
5. Tell codex-OpenFlowsheet (hubmsg) the start and the record's path.
