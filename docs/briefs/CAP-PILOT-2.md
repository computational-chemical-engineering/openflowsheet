# CAP-PILOT-2: the second capability-contract trial (record and outcome brief), F6WO6 GAP-1 and GAP-2

**Authority.** Card `ofs-line07-cap-pilot-2`, choice A, VERIFIED by the orchestrator 2026-12-20 10:22Z with the exact
text in `docs/briefs/CAP-PILOT-2-card.md`. Rule: `docs/LINE07_RULES.md` ("Second capability-contract trial"). The
trial follows the first trial's procedure (`docs/briefs/CAP-PILOT-F6WO6.md`) plus codex's amendments
(`docs/reviews/CAP-PILOT-RES-1-codex.md`) and the first trial's lessons (`docs/briefs/CAP-PILOT-F6WO6-report.md`).
This file is the record the card requires **before** the start. **Status: DRAFT for codex's review; not started.**

## 1. The capability

Close the two `std.*` gaps the first trial measured, as the design lane ruled them: `docs/derivations/F6GAP-rulings.md`
on `wp/F6GAP` (9c20932d).
- **GAP-1** (section 2): a beta/P state point on a delegating one-component method (`composed.iapws95-v1`,
  `composed.coolprop-heos-v1`) is the saturated pair at T = Tsat(P), edges included; both methods provide
  `flash:PBETA`. ADR 0064 Amendment 9, **Accepted** (card `ofs-line07-f6gap-am` A, R-1126).
- **GAP-2** (section 3): a component at exactly +0.0 takes no part in a delegated PS point (`thermo/wilson_ig_v2.py`,
  `phase/flash.py`; S11.A78 restated). No ADR text; a register entry (finding F2).

Eligible (card A): settled design (accepted ADR amendment and registered rulings), build lane, would otherwise be 2-3
work orders over two modules, not CH07, not a release.

## 2. Scope and non-goals

In scope: the rulings' sections 2.1-2.5 and 3.1-3.3, their assertions F6GAP.G1.1-12 and G2.1-9, the end measurement
of section 4.4, the matrix move and count errata of G1.11 (ADR 0062 D2, ADR 0065 count sentence) in one commit, the
register entry for GAP-2 (F2).

Non-goals: GAP-3 (`initializer:cycle`, TH-R1; needs its own one-line card, finding F1); any change to
`phase/multiphase.py` (rulings 3.2 item 4: a needed change is a STOP), `phase/contract.py` or
`application/v2_compiled_run.py` (CH07-VR runs on them); no new tolerance; no case added, removed or re-registered.

## 3. Branch and base

Branch `wp/F6GAP` (worktree `.claude/worktrees/f6gap`; holds the rulings and Am9). Before the first engineer:
`git merge main` after F6WO6 has merged (the trial measures on F6WO6's harness), then `git merge 77fbdfcf`
(wp/CH07 at MM: GAP-1 builds on CH07's restructured `material/model.py`, `verify/phase_check.py`,
`verify/v2_certificate.py`). **Merge order into main: CH07 first** (its reviewer pass and CI), then `git merge main`
into `wp/F6GAP`, the touched suites again, then the trial's CI and merge. The trial never carries unreviewed CH07 work
into main.

## 4. Acceptance (one integrated judgment; fixed now, before any run)

Each criterion is one row of the acceptance record (section 5). A miss is a miss: recorded, never re-pinned to pass.

| # | Criterion | Measured by | Pass |
| --- | --- | --- | --- |
| B1 | GAP-1 | tests implementing F6GAP.G1.1-12 (rulings 2.7), `f6gap_reference.py --check` | every G1 assertion as written, numbers quoted where the ruling asks |
| B2 | GAP-2 | tests implementing F6GAP.G2.1-9 (rulings 3.4) | every G2 assertion as written |
| B3 | E-F6-5 re-measured | `scripts/f6_equivalence.py --write` at the candidate SHA on the 9 frozen ids (rulings 4.1) | record complete; counts over 9; predicted 7 of 9 (4.2). Met = measured and recorded honestly; the count is reported against the prediction |
| B4 | E-F6-6 re-measured | the same run, step 2, over 4 | as B3; predicted 3 of 4 |
| B5 | GAP-3 line | the same run | TH-R1's outcome on its own line |
| B6 | GAP-4 line | the same run, `f6_parity.py --check` | GP-M2 `legacy_refused` with both outcomes; parity closes nothing |
| B7 | F0 | `scripts/corpus_identity.py --check` on the branch, and on main after the merge | PASS M1-M9 |
| B8 | Preflight | (a) `~/.cache/line07/gensweep.sh` (every generator `--check`); each nonzero row classified against main; (b) the pins that move (`COMPILER_SHA256_PIN` by construction, registry for `flash:PBETA`, catalogue only per OQ-2) and their consuming tests; (c) whole-tree `ruff check .`, `ruff format --check .`, mypy; (d) `git merge main` and the touched suites at the merge; (e) generated files carry POSIX paths only | all clean, or standing on main, **re-run in full after every post-review change, the orchestrator's included** |
| B9 | Code health | `codehealth diff --base <branch base> --head HEAD` | DIFF PASS or each rise logged with a reason; `shape` line |
| B10 | Review | one `reviewer` over the whole branch | no open must-fix |
| B11 | CI | one submission at the head | four check legs, default-install, identity `success`; **every failing leg read** before any fix |

## 5. The acceptance record (codex's amendment; `docs/CAP2_ACCEPTANCE.md` on the branch)

One row per criterion B1-B11, written by the engineer, judged by the orchestrator against section 4 alone:
candidate SHA; the exact command; its summary line as printed; case or assertion ids expected and observed;
exclusions with reasons (none expected); counts with their denominators; verdict met / not met / insufficient
evidence. Before B3-B6: `f6gap_reference.py --check` passes and the 9 `document_sha256` values match the corpus at the
candidate SHA (a changed document is a STOP). A row without a printed summary line is "insufficient evidence".

## 6. Exceptions: the engineer STOPs and writes the checkpoint instead of choosing

- an assertion that fails against the ruling, or a reading the ruling does not settle (design lane), never a widened
  tolerance or a dropped case;
- a needed edit to `phase/multiphase.py`, `phase/contract.py` or `application/v2_compiled_run.py`;
- a moved pin or digest other than those named in B8 (b); any F0 move; a changed digit on an existing path
  (G1.12, G2.7);
- OQ-1's default fails (a separator case does not VERIFY on a newly admitted method); OQ-4's default fails (a
  structural +0.0 drifts in GP-M1's run);
- a test that fails on main already: recorded as standing, not fixed here.
A failed prediction in B3/B4 is **not** a STOP: it is reported with the case's failures.

## 7. How the trial runs

1. One `opus-engineer` at a time with this file and `docs/LINE07_RULES.md` as its brief. "Do not spawn sub-agents
   yourself." Small commits `F6GAP: <what>`, DECISIONs in `docs/F6GAP_DECISIONS.md`, never pushes.
2. **Checkpoint by 120k context** (codex): `docs/CAP2_CHECKPOINT.md` (done, next step, numbers, open STOPs), committed,
   then a 200-word report. No intermediate judgment; a fresh engineer continues from the checkpoint.
3. **Waits by job id only** (codex; FINDING LINE07-WAITLOOP): long runs via
   `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh` with `LINE07_CORES` equal to the worker count
   and `run_in_background`; the completion notice is the wait. Never `pgrep -f` a pattern. pytest with
   `--basetemp=/home/eajfpeters/.cache/line07/pt/<run>`. Never edit a script a job is running.
4. STOPs go to the orchestrator, who routes them and records the ruling in the checkpoint before the next engineer.
5. On B1-B9 met: the integrated judgment, `reviewer`, a fresh engineer for the fix round, the manifest
   `evidence/F6GAP/<commit>/manifest.json` `status: tested`, B8 again in full, push, CI, merge under the standing merge
   approval after CH07's merge (section 3), F0 on main, push main.
6. Agent limits: at most 2 (this trial and CH07's one).

## 8. Metrics, recorded from the start (codex)

In `docs/CAP2_CHECKPOINT.md` and the log, from the first launch: launch and end time of every agent run (engineer,
reviewer, design lane), its tokens; critical path (UTC from commit times); unique blocked minutes (waiting on the
host, a card, a STOP ruling, CI) with the cause; handovers (engineer to engineer, to design lane, to orchestrator);
orchestrator interventions; CI submissions and reds by category; reviewer must-fix and should-fix counts; rework
commits after the review. The orchestrator's own token use is reported as its context peaks per segment (the session
does not meter tokens per task); the report says so.

## 9. Comparison

Trial 1 (F6-WO6, `docs/briefs/CAP-PILOT-F6WO6-report.md`): about 1.55M agent tokens; launch to first CI about 9 h;
CI runs 3 so far, the third pending (reds: A21 envelope after a post-review change; Windows path separators); and the W3 baseline as recorded
there. Trial 2 differs from both: smaller scope with the design settled first (rulings in 24 min), so it tests the
procedure on a build-only package. The report states that difference.

## 10. Report (`docs/briefs/CAP-PILOT-2-report.md`, to the user via hub)

The rows of section 8 for trial 2, trial 1 and W3 side by side; the acceptance record; whether the speedup held; what
to keep for a default rule. Then the rule lapses until the user evaluates.

## 11. Start checklist (the orchestrator, in order)

1. codex has reviewed this file (via hub, `shared/procedures/codex-contact.md`); amendments applied and logged.
2. F6WO6 merged into main (CI3 green), F0 on main, main pushed.
3. In `.claude/worktrees/f6gap`: `git merge main`, `git merge 77fbdfcf`; F0 and the touched suites at the merge.
4. Launch `opus-engineer` on this file. Log `LINE07-CAP-PILOT-2-START` with the time and the base commit.
5. Write `executed` on card `ofs-line07-cap-pilot-2` (fetch, pin `if_version`): `{at, by: "OpenFlowsheet-TR09",
   result: "second trial started on F6WO6 GAP-1/GAP-2, record docs/briefs/CAP-PILOT-2.md at <commit>"}`.
6. Tell codex the start.
