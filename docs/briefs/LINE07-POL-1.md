# LINE07 work order POL-1: the combined lean WO-POL-1 (F0 `--diff`, ADR 0080 D4 with WO-POL-2's anchors)

Lane: build, **opus-engineer**. Branch `wp/POL` from `main` in `.claude/worktrees/pol` (create it:
`git worktree add .claude/worktrees/pol -b wp/POL main`). Decisions file `docs/POL_DECISIONS.md` (create it). Rules:
`docs/LINE07_RULES.md` (read it first; it binds every point below). Do not spawn sub-agents yourself. Do not push.

## Task

Give `scripts/corpus_identity.py` a third mode, `--diff [--reason TEXT]`, that implements ADR 0080 D4.1 to D4.5 and
writes `f0-diff.json` with one summary line and the verdict PASS, RE-PIN, INVESTIGATE or STOP; make `--record` re-pin
only after a RE-PIN report and append the `{parent, reason, report_sha256}` entry to the registry's `repins` list.
Fold in WO-POL-2 (ADR 0080 D11 row 2): `scripts/f0_anchors.py --emit/--check` writing `benchmarks/f0/anchors.json`
(per run its independent anchor with τ_A and citation, or NO ANCHOR; and A0's raw values at a recorded `main` commit).
This is the "lean" form signed on card `ofs-line07-adr0080` A: only this work order now; WO-POL-3 to 6 are later.

## Authority, by section (read these, not the whole ADR)

`docs/adr/0080-pre-1.0-numerics-policy.md`: D2 (lines 77-92, what stays exact), D4 (107-224, the rule you implement),
D7.2, D7.10, D7.11 (280-296), D11 rows WO-POL-1 and WO-POL-2 (364-372), OQ-1 and OQ-2 (458-473), Amendment 1
(474-496). The card text: `docs/briefs/LINE07-ADR0080-card.md`. Codex's review: `docs/derivations/ADR0080-REV-codex.md`.

## Facts established

- `scripts/corpus_identity.py` (971 lines): `run_measures` :294 (M2-M6 per run; M4 stores only
  `target_state_sha256`, `n_state_hashes`, `state_trail_sha256`, no raw floats), `measure_all` :802, `compare` :829,
  `summary` :900, `record` :913 (reference platform only), `check` :939, `main` :952 (thread pins set before numpy).
  Registry `benchmarks/f0/corpus.json` (103 kB, recorded 2026-11-21); M6 sample `benchmarks/f0/m6-requests.json`.
  Test module `tests/test_f0_corpus_identity.py`, support `tests/f0_support.py`.
- Because the registry holds hashes only, A0 (raw binary64 of every M4-covered float, D4.2(b)) does not exist yet;
  `f0_anchors.py --emit` creates it and must assert that each A0 state's recomputed `state_sha256` equals the
  registered M4 hash (D4.2(f)). Store raw values exactly (hex float or repr; D7.10).
- Last F0 on `main`: PASS at 43ef5773 (M1 50/50 ... M9 42/42), and after the VR merge 9df14399. Record A0 at your
  branch base after running `--check` there and seeing PASS; name that commit in `anchors.json`.
- Anchor files exist: `benchmarks/syn001/reference_values.yaml`, `benchmarks/t05/reference_values.yaml`,
  `benchmarks/t06/reference_values.yaml`, `benchmarks/s11/thermal_reference.yaml` (D4.2(c) table). `s11-gp` and
  `m02` C1 are NO ANCHOR by default (OQ-2): scan the M02 and S11 specs for a registered independent reference, and log
  what you find; do not invent one.
- Signed zero: `canonical.py:100` maps -0.0 and +0.0 to the same digest, so equal hashes do not prove an equal sign
  of zero (Amendment 1 item 1). D4.2(e) as signed already lists "the exact-zero pattern with the sign of zero" as a
  discrete result of M4.
- Scales (D4.2(d), ADR 0025 D5): 31 mol/s molar flow, 1000 K, 1e7 Pa, 1.01e6 W; τ = 1e-9, s_f = τ_kind/1e-9.

## Amendment 1 (card `ofs-line07-adr0080-am1`, open)

Build the signed text first. Then put Amendment 1's two WO-POL-1 items in **one separate commit**, so it reverts
alone if the user declines the card: (i) `--diff` compares the raw zero and sign masks of every covered final state
also when the hashes agree, and a sign-only change is a STOP; (ii) the `molar_flow_squared` floor 9.3e-8 (s_f = 93)
in the scale table. Item 4's "scaled drift and independent anchor limits; a relative difference alone never decides
RE-PIN" is D4.2(d) as signed: build it in any case. Log the separate commit as a DECISION in `docs/POL_DECISIONS.md`.

## Rejected or out of scope

- No tolerance on a hash, ever (D1, D4.1). No change to `--check`'s behaviour or output (it stays the bitwise gate).
- No re-pin of `corpus.json` in this work order: `--record` after RE-PIN is tested on a copy.
- WO-POL-3 (pin inventory), 4, 5, 6 and the replay fingerprint (Amendment 1 item 2) are not this work order.
- Do not edit ADR 0080 or any other ADR. A scientific ambiguity (for example a field whose kind is not in the scale
  table, or an anchor whose τ_A is not registered) is logged as a finding and treated by the ADR's default; if there
  is none, stop and report it.

## Acceptance check (judged on this alone; a miss is a miss)

1. (a) Unmodified tree: `--diff` gives PASS, 0 moved, and `--check` counts equal to the last PASS on `main`.
2. (b) Seeded faults on copies, through a test seam that is active in both runs: a SYN-001 flow perturbed so its
   larger ratio is 0.01 gives RE-PIN; perturbed to a ratio of 100 gives INVESTIGATE with that ratio reported; one
   check result flipped gives STOP; one hash moved with no file edited gives STOP; a value that differs between the
   two runs gives STOP. With the Amendment 1 commit: a sign-only change (+0.0 to -0.0) gives STOP.
3. (c) `f0-diff.json` validates against its schema (commit the schema).
4. `f0_anchors.py --check` reproduces `anchors.json` byte for byte; `--emit` refuses on each of D11 row 2's four
   conditions (one test each); it prints the NO ANCHOR list.
5. `--record` after a RE-PIN on a copy appends exactly one `repins` entry and refuses without a RE-PIN report.
6. `python scripts/corpus_identity.py --check` PASS on the branch head (F0), `tests/test_f0_corpus_identity.py` and
   the new tests pass, the surface suites (rules "Every work order's acceptance includes the surface suites") pass,
   ruff and mypy clean on touched files. Record the wall time of `--check` and of `--diff`.

## Report (200-300 words)

Commits (hashes), each acceptance item with its number, the NO ANCHOR list, both wall times, every DECISION and
finding (with `docs/POL_DECISIONS.md` line), what is left. At about 150k context: commit what is complete, write where
you stopped in `docs/POL_DECISIONS.md`, and end.
