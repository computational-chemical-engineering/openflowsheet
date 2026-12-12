# LINE07-X08-CID-2: exact-target landing in K03's Newton (R2) (Opus)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 150k context: read narrow (`grep -n`, `sed -n`). At the cap commit what is complete, write where you
stopped in `docs/F6_DECISIONS.md`, end. Report 200-300 words.

## Authority

Card `ofs-line07-x08-cid-landing` signed **A** by the user (2026-12-12T09:45Z, verified by the orchestrator): "Amend
K03 §5.3 with exact-target landing (X08-CID R2) and implement it on wp/X08 as X08-CID-2; register it as a new R entry
beside R-064." This is a change to `main`'s `numerics/newton.py`, authorised by that card only, and only as R2 states.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08`, head bff154c6. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`. Do not push. Long runs through
`/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh`, logs under `~/.cache/line07/`. W3 agents work in
`.claude/worktrees/w3*`: do not touch them.

## Task

The ruling is `docs/F6_DECISIONS.md` `## X08-CID` (line 3733): **Ruling 2** (lines 3795-3848, rule R2 and the
prototype) and the "Work orders" row **X08-CID-2** (line 3850 on). That row's scope, files and acceptance items (1)
to (6) are binding; read them, do not re-derive them. Three additions from the card:

1. **K03 amendment.** `docs/derivations/K03-solver-spec.md` §5.3 (line 156, "Bound-aware step and exact landing"):
   add a paragraph "(c) Exact-target landing (X08-CID R2, R-1085)" stating R2 as Ruling 2 words it (conditions,
   bitwise criterion, overshoot and exact steps untouched), with one sentence naming the card. No other K03 change.
2. **Register entry.** `docs/decision-register.md` on wp/X08: new `## R-1085` after R-1084, in the R-782 entry's form
   (line 15386: Decision, Rationale/evidence, Rejected alternatives (i)-(iv) of Ruling 2, what would reopen it, the
   measured landing counts from your item (6)). Title: "K03's Newton lands an exact Newton target of `+0.0` that the
   factorization undershoots (amends R-064's lineage, R-782)". R-1085 is the next free number on every branch (main
   R-1083, wp/X08 R-1084, wp/W3 R-1083).
3. If a committed generator covers the register or K03 text, run its `--check`.

## Facts established

- Prototype `~/.cache/line07/x08cid/plug/land_newton.py` (R2 as a pytest plugin) and `site/sitecustomize.py` (R2 in
  every process). Falsifier `plug/perturb_step.py` (every Newton step times 1 + kε), `plug/hide_coolprop.py`. Core
  loop `~/.cache/line07/x08cid/run_cores.sh <tag> <pytest args>` (one line per core type). Use them; port, do not
  copy blindly: the row's CSC/CSR design and "no tolerance anywhere" bind.
- Prototype numbers: F2 passes under Prescott (1 landing), −4ε (2), Haswell (0); heater + certificate files 31/31
  under −4ε (18 landings) and on Haswell (2); F0 PASS with R2 everywhere; `coverage_matrix --check` 50 VERIFIED, 82
  refused, 0 landings.
- Orchestrator reproduction: `tests/f5/test_boundary_diagnostics.py -k "LB and zero_flow"` 1 failed 9 passed under
  `OPENBLAS_CORETYPE=Prescott`, 10 passed under Haswell. SkylakeX dies here (illegal instruction): not a core type.
- Gates at bff154c6 (X08-CI2): mypy clean (506 files); f5+x08 391 passed 13 xfailed; f6 531 passed 2 skipped
  1 xfailed; surface 2545 passed 28 skipped; F0 PASS; matrix 132/50/82. mypy must stay clean (CI runs it before
  pytest in `scripts/check.sh`).
- `compiler_sha256` may move (precedent X08-WO6-3, X08-CID-1-a): prove it as there and log it.

## Rejected (do not revisit)

Ruling 2's (i) dormancy tolerance at closure, (ii) landing in X08's `settle`, (iii) row-read dormancy (ADR 0065 D7
amendment), (iv) a tolerance on the landing test.

## Acceptance (the orchestrator judges on these alone)

The row's items (1) to (6), each with its number; plus (7) mypy `Success` on the tree; (8) ruff check and format
clean on touched files; (9) the K03 paragraph and R-1085 present. Commits prefix `X08-CID-2:`, named paths, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log `## X08-CID-2` at the end of
`docs/F6_DECISIONS.md` (decisions as X08-CID-2-a, ..., findings as X08-CID-2-F1, ...).

**Stops (write the stop in the log, commit, end):** F0 moves; a VERIFIED row moves a byte; any landing in
`coverage_matrix --check`; a test passes under one core type and not another after R2; R2 needs a tolerance or a
condition the ruling does not state.

## Report (200-300 words)

Items (1) to (9) PASS/MISS with numbers, landing counts, commits, decisions, findings.
