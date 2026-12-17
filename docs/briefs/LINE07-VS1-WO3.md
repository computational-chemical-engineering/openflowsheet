# LINE07-VS1-WO3: stream points from their claim source (WO-VS1-3, opus-engineer, fast lane)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read the "Fast lane" rule: wall-clock time matters).
Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/stab1`, branch `wp/STAB1` (combined STAB1+FL1+VS1),
head aa89eb5b (WO-VS1-2 done and judged). Commit named paths; log DECISIONs in
`docs/VS1_DECISIONS.md` (append-only); do not push. Budget about 150k context: at the cap commit what is complete,
write where you stopped, end. Report 200-300 words including your wall-clock time.
Local runs: `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1`, interpreter
`/home/eajfpeters/Code/OpenFlowsheet/.venv/bin/python`, `PYTHONPATH=src`. Long runs: log to a file, read the summary.
The serial suites took WO-VS1-2 about 1 h 15 min: run the targeted tests first and the wide suites once, at the end.

## The task

ADR 0081 work order **WO-VS1-3** (`docs/adr/0081-VS1-verifier-checks-claims.md` "## Work orders", line 498): D5
(line 136): stream sources, membership from the fresh routing, the parent rule, rows and reasons; `stream_sources`;
the re-flash kept only for source (c) and the audit. Today each outlet is re-flashed from (P, h); after this order a
routed outlet inherits its point's claim (Corollary 4.6) and is not re-flashed. WO-VS1-4 (audit, its CI tests, RC
preflight, manifest) is the next order, not yours.

## Read (by section)

ADR 0081: D5 (136-169), D7 (202) for what default mode establishes, Exit tests E-VS1-1.4, 1.5, 1.6, 1.8 (if it
concerns streams), E-VS1-2.3, 2.4, E-VS1-3, E-VS1-7, E-VS1-12, and the "Fix round" rows that touch them. WO-VS1-2's
code on this branch: `verify/v2_certificate.py` (D1 capture, `claim_override=`), `material/model.py` (`open_claimed`).

## Facts established (WO-VS1-2 on this branch, measured)

- F5 certify median of 3: 11.54 s, of which the points 0.33 s and the streams about 11.2 s; PR evaluate calls under
  certify 5 743, of which 5 569 are the stream re-flash (E-VS1-1.4's bound is 1 500; the ADR's cost model expects
  certify under 1 s). F5 cold N=1 12.70 s. F5 VERIFIED, 42 (id, result) equal to the parent.
- Pins already moved on the branch (do not re-pin; the branch's one re-take does): `compiler_sha256`, descriptor
  count 95, `test_q5_a4_pr_lle_state`, `test_native_method_flashes_bitwise_as_before`, two Q4.A8 in
  `test_fluid_labels.py`, FB-04 `recomposed_floats`, `test_exact_reuse` poison reason. The ADR expects (id, result)
  changes only at E-VS1-7.3, E-VS1-12.7 and E-VS1-9.3's seam; any other is a STOP.

## Acceptance (judged on this alone)

- E-VS1-1.5, 1.6, E-VS1-2.3, 2.4, E-VS1-3, E-VS1-7, E-VS1-12 pass (tests in `tests/f5/test_vs1_streams.py` or the
  files the ADR names); E-VS1-1.4: PR evaluate calls under certify on F5 quoted against 1 500.
- F5 certify median of 3 and F5 cold N=1, quoted with host load.
- `tests/f5`, `tests/x08`, the surface suites (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`,
  `tests/test_m07a_surface_chain.py`) green except moved pins, each listed with cause, not re-pinned.
- F0 `--check` outcome; `vs1_reference.py --check` PASS; ruff, ruff format, mypy clean tree-wide.
