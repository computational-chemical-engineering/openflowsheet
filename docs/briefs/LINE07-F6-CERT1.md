# LINE07-F6-CERT1 (W2): the v2 certificate at zero-flow forms (ruling LINE07-F6-cert, CERT-1)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
**Hard budget 150k context** (the ruling sizes this at ~120k): at the cap commit what is complete, write in
`docs/F6_DECISIONS.md` where you stopped, end. No push. Report 200 to 300 words. Read narrowly (`grep -n`, `sed -n`);
read by function. Do not read whole test files; read the one you copy.

The architect's ruling `docs/derivations/F6-certificate-forms-ruling.md` (on main; adopted by the orchestrator with
defaults O1-O5, `docs/LINE07_DECISIONS.md` 2026-12-06) **is your spec**. Read §2 (invariants), §4 R1, R2, R4-R7, R9
(the forms rules), §5 (interfaces, exact), §6 (CERT-1 row), §7 CF-1 to CF-8, §8 O1-O5. Not yours: R3, R8, R10 and
CR-1..CR-8 (routing, CERT-2, with `std.flash`); the ADR text of §9 (the orchestrator files it). It closes finding
F6-W5b2-F1 (check (8) screened the declared rows at dormancy) and the forms half of F6-W4b2b-F1.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (head: W5b-2b's last commit,
`git log --oneline -3`; record it as `<base>`). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.:scripts`. No other agent runs. Edits as the ruling's §6 CERT-1 row: `verify/v2_certificate.py`,
`application/v2_compiled_run.py` (§5 only), `tests/f6/sheet_method.py`, new `tests/f6/test_v2_certificate_forms.py`,
`tests/f6/test_std_feed.py` (F6-W5b2-F1's strict xfail) and the other strict xfails on F6-W5b2-F1 that now hold.
`units_v2/`, `phase/`, `material/`, `std/`, legacy `models/` read only (CF-8).

## Defaults

The ruling's O1-O5 as written. Any further open choice: the reading that changes no existing byte, logged as DECISION
F6-CERT1-n, one commit.

## Acceptance (judged on these alone)

- CF-1 to CF-7 exactly as the ruling's §7 states them, with the numbers and the failing-id sets printed. CF-6: if
  W5b-2b landed the heater X-form swap, run it; else strict xfail naming W5b-2b, as the ruling says. CF-2's FB-04 case:
  a refusal or non-convergence outside the certificate is a finding, not a miss.
- CF-8: the listed certificates' canonical-JSON SHA-256 unchanged (print before/after); `compiler_sha256` as at
  `<base>` (state it); `git diff <base> -- src/openflowsheet/{units_v2,phase,material,std,models}/` 0 lines; F0 PASS;
  surface suites unchanged; `tests/f5 tests/f6` pass with the xfails you lifted named.
- Battery: `ruff check .`, `ruff format --check .`, `python scripts/coverage_matrix.py --check`, `pytest -q tests/f5
  tests/f6` clean first; then once the battery through `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/
  run.sh x08-cert1 <cmd>` (copy the latest `~/.cache/line07/x08-w5b2*.sh`; read run.sh's usage line): `tests/f4
  tests/f5 tests/f6 tests/test_f1_*.py tests/test_f2_*.py tests/test_f3_*.py tests/test_f8_*.py`, the surface suites
  (`tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`); `python scripts/slice_e2e.py`
  SUMMARY PASS 8/8; `scripts/registry_builtin.py`, `coverage_matrix.py`, `records_legacy_index.py --check`, the message
  catalogue's check, `scripts/doc_pages.py --check` clean; F0 `scripts/corpus_identity.py --check` PASS. Start it in
  the background, **wait for its notice and report the summary line**.

## Report (200 to 300 words)

Commits; CF-1 to CF-8 with the numbers; the GATE line and counts; DECISIONs and findings; tokens used. Next work order
(not yours): F6-W5b3 (`std.pump`, `std.compressor`).
