# LINE07-X10G-WO4: X10G close-out (X10G registration §13 row 4)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first, especially "Evidence manifest and the
harvest"). No push. **Never use `git stash`.** Budget about 80k context. Commit named paths only, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 150 to 250 words. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts` and `OMP_NUM_THREADS=1
MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no `-n`.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x10g`, branch `wp/X10G`, at its head (main merged
after X10G-WO3 + WO3r, which are judged PASS: `docs/LINE07_DECISIONS.md`, entry "X10G-WO3 + WO3r judged PASS").

## Task

1. `evidence/X10G/<head commit>/manifest.json`, status `tested` (never `reviewed`), in the form of
   `evidence/E0/*/manifest.json` and `evidence/X08/*/manifest.json`: the package's exit ids (X10G.C1-C15, M1-M6; ADR
   0065 Amendment 8; E-F6-4's closure, R-1098), the commands actually run with their summary lines, the WO list (WO1,
   WO2, WO3 + WO3r) with SHAs from `git log`, the moved pins (from `docs/X10G_DECISIONS.md`, ruling S1-R2), and what
   is not established (no reviewer pass yet; W3's 156-row counts are W3's). No angle-bracket values.
2. In the same commit, the harvest step of LINE07_RULES: rows in `benchmarks/t08/support_envelope.yaml`,
   `HARVEST_SIZE` in `tests/test_m07a_harvest.py` with its comment line, `docs/support-matrix.md` re-emitted.
3. Finding F3 (registration §10, line 273): append one closing line to `docs/F6_DECISIONS.md` closing its "standing
   miss" lines on E-F6-4, citing X10G and R-1098.
4. DECISION X10G-WO4-<n> entries in `docs/X10G_DECISIONS.md`.

## Acceptance (judged on this alone)

`tests/test_t08_w2_support_envelope.py tests/test_m07a_harvest.py tests/test_evidence_manifests.py` pass after the
manifest exists (counts); `python scripts/coverage_matrix.py --check` clean (50/3/13/44/22); `tests/f6` 0 failures;
F0 `python scripts/corpus_identity.py --check` PASS; `scripts/registry_builtin.py --check` and
`tests/test_f1_builtin_identity.py` pass. Report the head SHA and counts.
