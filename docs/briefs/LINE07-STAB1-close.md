# LINE07-STAB1-close: merge wp/RR, one re-take, the end-to-end exits, manifest (opus-engineer, fast lane)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read "Fast lane", "Evidence manifest and the harvest",
"Before any push", "Identity"). Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/stab1`, branch
`wp/STAB1` (STAB1 + FL1 + VS1 combined, card `ofs-line07-fastlane` A), head 30947e11 (all build orders done and
judged). Commit named paths; log DECISIONs in `docs/STAB1_DECISIONS.md`; do not push. **Never use `git stash`.**
Budget about 150k context: at the cap commit what is complete, write where you stopped, end. Report 200-300 words
with wall-clock time. Local runs: `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1`, interpreter
`/home/eajfpeters/Code/OpenFlowsheet/.venv/bin/python`, `PYTHONPATH=src:.:scripts` where scripts are imported. Long
runs: log to a file, read the summary. Targeted tests first; the wide suites once, at the end.

## Task, in order

1. **Merge `wp/RR`** (head f713c95d: RR's stop rule, its close-out, main through a420b5e4 with wp/PERF) into wp/STAB1.
   Expected conflicts: `docs/VS1_DECISIONS.md` (add/add: keep main's design-lane entries first, then the branch's
   build entries) and `src/openflowsheet/verify/v2_certificate.py` (VS1's claim capture and D5 versus PERF's/VR's
   changes from main: keep both behaviours; the result must give F5 VERIFIED with 42 (id, result) equal to
   WO-VS1-4's and certify about 0.34 s). Any other `src/` conflict: resolve only if both sides' intent is clear,
   else STOP. After the merge: `tests/f5/test_vs1_*.py`, `tests/f5/test_fl1_early_union.py -k "a13 or a16"`,
   `tests/f5/test_stab1_coverage.py`, `tests/f5/test_rr_stop.py`, `tests/test_perf2_*.py` (PERF's exact pins: their
   values may move with STAB1/FL1/VS1; list them).
2. **The one re-take** (ADR 0080 D4, a registered move; cause per pin). Every pin listed as moved in
   `docs/STAB1_DECISIONS.md`, `docs/FL1_DECISIONS.md`, `docs/VS1_DECISIONS.md` (grep "moved", "re-take", "pins"),
   plus the registered classes (E-VS1-7.3, E-VS1-12.7, E-VS1-9.3's seam, the six `test_v2_certificate_routing`
   CR-3/CR-4 N9/CR-5 id sets, orchestrator ruling VS1-WO3-Q2) and PERF's exact pins after the merge. Re-pin each with a
   one-line cause comment. **Any exact float/count/digest pin on a BLAS-dependent path gets the `PINNED_ON =
   "x86_64/Haswell"` guard** (pattern: `tests/test_perf2_ab.py:49-54,228-233`, `tests/f5/test_rr_stop.py`
   RR-pins-1); CI runners differ in OpenBLAS kernel (SkylakeX, aarch64, macOS) and wp/RR's CI went red on exactly
   this. A pin that moves for no listed cause is a STOP.
3. **End-to-end exits** (folded in from STAB1-WO2 and FL1-WO2): STAB1.A11 (F5 cold, c1, c2 CONVERGED VERIFIED), A12
   (cost band: v2 − v1 ≤ 15 % of v1 on F5; measured +11.6 % on the panel), A14 (census: `scripts/stab1_census.py`
   per STAB1 §9; a decisive miss is a STOP), A13 (d); FL1.A14 (ADR 0080 D5 S5/S6 report). F0 `--check` (all WOs
   measured PASS with M1-M9 full: a move now is a STOP).
4. **Small items:** the certificate schema's description text listing four reasons -> six (text only); register F5
   and FB-04 as RC preflight cases in `scripts/vs1_audit_preflight.py` / release-procedure §6.11 (VS1-WO4-Q2 ruling).
5. **Manifest:** work-package id `STAB1` admitted as RR did (schema pattern, its test lists, ADR 0059 amendment, the
   RR-close precedent ccea87c8); `evidence/STAB1/<FULLSHA>/manifest.json` `tested` covering STAB1, FL1, VS1 (checks
   per exit id with pass/blocked/miss: E-VS1-10.7's ambiguous case is a recorded miss, xfail strict); harvest rows,
   `HARVEST_SIZE`, `docs/support-matrix.md` in the same commit.
6. **Final run:** `tests/f5`, `tests/f6`, `tests/x08`, `tests/test_t03_phase*`, the surface suites
   (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`), `tests/test_perf*.py`,
   `tests/test_evidence_manifests.py`, `tests/test_m07a_harvest.py`, `tests/test_t08_w2_support_envelope.py`,
   `tests/test_f1_builtin_identity.py`; `registry_builtin.py --check`; F0; `doc_pages.py --check`; ruff, ruff format,
   mypy (project mode, no path) clean.

## Acceptance (judged on this alone)

Item 6 all green (counts quoted); every re-pin has a cause; every new exact BLAS-path pin guarded; F0 PASS; STAB1.A11,
A12, A14, A13 (d), FL1.A14 met or a STOP; manifest `tested` with the harvest; F5 certify median and one F5 cold total
quoted after the merge.
