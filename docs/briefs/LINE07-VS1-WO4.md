# LINE07-VS1-WO4: the audit mode (WO-VS1-4 without the manifest, opus-engineer, fast lane)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read the "Fast lane" rule: wall-clock time matters).
Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/stab1`, branch `wp/STAB1` (combined STAB1+FL1+VS1),
head 2e7fc8a8 (WO-VS1-1..3 done and judged). Commit named paths; log DECISIONs in `docs/VS1_DECISIONS.md`
(append-only); do not push. Budget about 150k context: at the cap commit what is complete, write where you stopped,
end. Report 200-300 words including your wall-clock time.
Local runs: `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1`, interpreter
`/home/eajfpeters/Code/OpenFlowsheet/.venv/bin/python`, `PYTHONPATH=src`. Long runs: log to a file, read the summary.
Run the targeted tests first and the wide suites once, at the end.

## The task

ADR 0081 work order **WO-VS1-4** (`docs/adr/0081-VS1-verifier-checks-claims.md` "## Work orders", line 498), except
its manifest and harvest rows (the combined branch writes one manifest at its close-out): D6 audit (slot matching,
`audit.stability`, `audit.scan`, the saturation class), its two CI tests, the RC preflight entry in
`docs/derivations/release-procedure.md`, the count harness and timing report. The audit is opt-in; default mode must
not change (F5 certify 0.334 s median, 174 PR evaluate calls; keep both).

## Read (by section)

ADR 0081: D6 (170-201), D7 (202), Exit tests E-VS1-10 (all), E-VS1-1.2 (streams), 1.3, 1.4, 1.8; "Fix round" rows that
touch them. On this branch: `verify/tpd_search.py` (WO-VS1-1, holds D6's 961-point binary scan), `verify/stream_point.py`
and `verify/v2_certificate.py` (WO-VS1-2, -3).

## Facts established (measured on this branch)

- Default mode on F5: VERIFIED, 42 (id, result) equal to the parent; certify median 0.334 s; PR evaluate under certify
  174; stream re-flash points opened under certify 0 (E-VS1-1.2 streams to be counted on the wrapped functions here).
  Whole-process F5 cold (PERF runner) 3.58 s: solve 0.196, certify 0.34, import 0.84, start 1.03, store 0.81.
- E-VS1-10.8 (WO-VS1-1): −0.0654827947 at u 1.8, 47 witnesses. The scan costs 961 evaluations per binary point
  (about 2 s), which is why it is audit-only (Q11 default).
- Registered expected-move classes: E-VS1-7.3, E-VS1-12.7, E-VS1-9.3's seam, and (orchestrator, VS1-WO3-Q2) the six
  `test_v2_certificate_routing` CR-3/CR-4 N9/CR-5 id-sets gaining `stream_point.V`/`.L`. Pins already moved on the
  branch are re-taken at the close-out, not by you.

## Acceptance (judged on this alone)

- E-VS1-10 (all), E-VS1-1.2 (streams), 1.3, 1.4, 1.8 pass; the two audit CI tests exist and pass; the RC preflight
  entry written.
- Default mode unchanged: F5 certify median of 3 and PR evaluate count quoted (no regression beyond noise).
- `tests/f5`, `tests/f6`, `tests/x08`, the surface suites green except the already-moved pins and registered classes
  (any new move listed with cause, not re-pinned); F0 `--check`; `vs1_reference.py --check` PASS; ruff, format, mypy
  clean tree-wide.
