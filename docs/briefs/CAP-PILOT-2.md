# CAP-PILOT-2: the second capability-contract trial (record and outcome brief), F6WO6 GAP-1 and GAP-2

**Authority.** Card `ofs-line07-cap-pilot-2`, choice A, VERIFIED by the orchestrator 2026-12-20 10:22Z with the exact
text in `docs/briefs/CAP-PILOT-2-card.md`. Rule: `docs/LINE07_RULES.md` ("Second capability-contract trial"). The
trial follows the first trial's procedure (`docs/briefs/CAP-PILOT-F6WO6.md`) plus codex's amendments
(`docs/reviews/CAP-PILOT-RES-1-codex.md`) and the first trial's lessons (`docs/briefs/CAP-PILOT-F6WO6-report.md`).
This file is the record the card requires **before** the start. **Status: amended after codex's review CAP-PILOT-2-R1 (`docs/reviews/CAP-PILOT-2-R1-codex.md`); not started.**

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
into main. Codex checked the merge sequence textually clean (`git merge-tree`, isolated clone). The resulting base
commit is pinned in the record (B9's base). After the final `git merge main` (CH07 landed), every affected row is
re-measured on the actual candidate and any conflict resolution is reviewed as part of the diff.
Done before launch on `wp/F6GAP` (codex item 4): trial 1's record frozen as `benchmarks/f6/equivalence-trial1.json`
(sha256 42180863...; `f6gap_reference.py` reads it, so a trial-2 `--write` of the live `equivalence.json` cannot move
the reference; 3b24444c); work-package id `F6GAP` admitted by ADR 0059 Amendment 9 (D3; F6WO6's missing amendment
recorded; 139e94c1).
**Base pinned (B9), 2026-12-20 19:52Z:** `wp/F6GAP` ba10a9ae = 139e94c1 + `git merge main` (8b186920, F6WO6 merged as
1926d913) + `git merge 77fbdfcf`, both clean. At ba10a9ae: F0 PASS M1-M9; `f6gap_reference.py --check` PASS (38
claims); tests/f6, test_evidence_manifests, test_f1_builtin_identity, tests/f6/test_structure_v2,
test_perf2_reconstruct, tests/f5/test_phase_check_c1: 1601 passed, 28 skipped, 1 xfailed, 0 failed (-n 8, 399 s).

## 4. Acceptance (fixed now, before any run)

Two parts (codex): **build rows** B1-B9, judged once by the orchestrator at the build judgment on a clean measured
commit (the candidate SHA; later commits are recorded as deltas, never folded into the measured one); **post-build
rows** B10-B12, owned by the orchestrator and pending at the build judgment. A miss is a miss: recorded, never
re-pinned to pass. Raw failures stay visible in the record.

| # | Criterion | Evidence | Pass |
| --- | --- | --- | --- |
| B1 | GAP-1 | a table mapping each F6GAP.G1.1-12 to its collected test node ids and the numbers the ruling asks to quote; the tests' run at the candidate SHA; `f6gap_reference.py --check` | every G1 assertion mapped, collected, passed; quoted numbers within the ruling's tolerances |
| B2 | GAP-2 | the same for G2.1-9 | the same. **G2.9 is a hard assertion**: GP-M1's std leg VERIFIED with its S2 C2H5OH amount recorded bitwise +0.0; GP-M2's std leg not refused `flash:PS:zero_amount` |
| B3 | E-F6-5, three verdicts | `f6_equivalence.py --write` then `f6_parity.py --write` and `--check` (ruling 4.4) at the candidate SHA; a summary the build adds (`f6_equivalence.py --summary`) printed from the structured `equivalence.json` at that SHA: SHA, ids per verdict, duplicates, skips, each `document_sha256` against the frozen corpus, denominators | (a) measurement complete: exactly the 9 frozen ids, no duplicate, no skip, hashes equal; (b) gap removed: TH-C1, TH-C2 not refused `state_point_spec:beta/P`, GP-M1, GP-M2 not refused `flash:PS:zero_amount`; (c) equivalence: GP-C1, GP-C2, GP-C3, TH-V1 stay equivalent (a regression is a defect, not advisory). The count against the prediction 7 of 9 is reported, advisory |
| B4 | E-F6-6, three verdicts | the same run, step 2 | (a) the 4 ids (TH-C1, TH-C2, TH-R1, TH-V1), Wilson's 5 refusals counted refused and listed; (b) as B3 for TH-C1, TH-C2; (c) TH-V1 step 2 stays equivalent. Count against 3 of 4, advisory |
| B5 | GAP-3 line | the same run | TH-R1's step-1 and step-2 outcomes on their own line |
| B6 | GAP-4 line | the same run | GP-M2's std and legacy outcomes both reported, `legacy_refused`; parity closes nothing |
| B7a | F0 on the branch | `scripts/corpus_identity.py --check` at the candidate SHA | PASS M1-M9 |
| B8 | Preflight, enumerated | (1) `~/.cache/line07/gensweep.sh` every generator `--check`; (2) each moved pin (`COMPILER_SHA256_PIN` by construction, registry for `flash:PBETA` and for wilson-ig-v2's source hash, the 13-row F0 re-pin of rulings A1 §9.2 with the `repins` entry and the first `state_hash_counts` it records (rulings A3 §11.2 item 1), the two W5c binding pins `S11:C-MW` and `S11:GP-M1` moved by the same source hash (rulings A3 §11.2 item 3), catalogue only per OQ-2; amended 2026-12-21 by the orchestrator, twice) and its consuming tests; (3) whole-tree `ruff check .`, `ruff format --check .`; (4) mypy; (5) `git merge main` and the touched suites at the merge; (6) generated files carry POSIX paths only (grep for backslashes); (7) the manifest validates against the schema | each item clean; a nonzero generator row is "standing" only with the same script's output on main in the same environment quoted. **Re-run in full after every post-review change, the orchestrator's included** |
| B9 | Code health | `codehealth diff --base <pinned base> --head <candidate>` | DIFF PASS, or each rise logged with a reason and read by the orchestrator; `shape` line |
| B10 | Review (post-build) | one `reviewer` over the whole branch | no open must-fix |
| B11 | CI (post-build) | each submission at the branch head | every attempt recorded with its reds by category (attempts apart from the final result); final: four check legs, default-install, identity `success`; **every failing leg read** before any fix |
| B12 | F0 on main (post-build) | `scripts/corpus_identity.py --check` after the merge | PASS M1-M9 |

## 5. The acceptance record (`docs/CAP2_ACCEPTANCE.md` on the branch)

One row per criterion: candidate SHA; the exact command; its output (summary line plus, for B3/B4, the structured
summary); assertion or case ids expected and observed; exclusions with reasons (none expected); counts with
denominators; verdict met / not met / insufficient evidence (B3/B4: one verdict per (a), (b), (c)). The engineer fills
B1-B9; the orchestrator fills B10-B12. Before B3-B6: `f6gap_reference.py --check` passes on the frozen trial-1 record
and, after the trial-2 `--write`, still passes together with the regenerated candidate checks; the 9
`document_sha256` values match the corpus at the candidate SHA (a changed document is a STOP). A row whose evidence
is missing is "insufficient evidence".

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
5. On B1-B9 met: the integrated judgment on the candidate SHA, `reviewer`, a fresh engineer for the fix round, the manifest
   `evidence/F6GAP/<commit>/manifest.json` `status: tested`, B8 again in full, push, CI, merge under the standing merge
   approval after CH07's merge (section 3), F0 on main, push main.
6. Agent limits: at most 2 (this trial and CH07's one).

## 8. Metrics, recorded from the start (codex)

Explicit UTC events in the log (commits corroborate them): first launch, first demonstration (B1-B4 first measured),
ready for CI (B1-B9 met), each push, merge into main. For every agent run (engineer, reviewer, design lane): launch,
end, billed tokens. Blocked intervals with cause; overlapping intervals counted once; waits on CH07 (its merge order,
section 3) reported apart from agent work; design-lane time reported apart. Handovers; orchestrator interventions;
CI attempts and reds by category; reviewer must-fix and should-fix counts; rework commits after the review. The
orchestrator's context peaks are reported on their own and never added to billed tokens (the session does not meter
tokens per task). **Both trials are compared through the same endpoint** (first launch to merge into main) and the
same event definitions, recomputed for trial 1 from its log; the report states observed differences and does not
presuppose a speedup.

## 9. Comparison

Trial 1 (F6-WO6, `docs/briefs/CAP-PILOT-F6WO6-report.md`): about 1.55M agent tokens; launch to first CI about 9 h;
CI runs 3 so far, the third pending (reds: A21 envelope after a post-review change; Windows path separators); and the W3 baseline as recorded
there. Trial 2 differs from both: smaller scope with the design settled first (rulings in 24 min), so it tests the
procedure on a build-only package. The report states that difference.

## 10. Report (`docs/briefs/CAP-PILOT-2-report.md`, to the user via hub)

The rows of section 8 for trial 2, trial 1 and W3 side by side; the acceptance record; whether the speedup held; what
to keep for a default rule. Then the rule lapses until the user evaluates.

## 11. Start checklist (the orchestrator, in order)

1. codex has reviewed this file (CAP-PILOT-2-R1, 2026-12-20 17:52Z); amendments applied and logged (done).
2. F6WO6 merged into main (CI3 green), F0 on main, main pushed.
3. In `.claude/worktrees/f6gap`: `git merge main`, `git merge 77fbdfcf`; F0 and the touched suites at the merge;
   `f6gap_reference.py --check` and the manifest schema test at the merge; pin the base commit in the record.
4. Launch `opus-engineer` on this file. Log `LINE07-CAP-PILOT-2-START` with the time and the base commit.
5. Write `executed` on card `ofs-line07-cap-pilot-2` (fetch, pin `if_version`): `{at, by: "OpenFlowsheet-TR09",
   result: "second trial started on F6WO6 GAP-1/GAP-2, record docs/briefs/CAP-PILOT-2.md at <commit>"}`.
6. Tell codex the start.
