# X27-MANIFEST1: the evidence manifest of WO1 and WO2

Agent: `sonnet-implementer`, worktree `.claude/worktrees/x27`, branch `wp/X27`. Do not spawn sub-agents. Context: 120k planned, 200k hard stop.

1. `git merge --no-ff main` (main holds CMP-R12 and the census). Resolve only list conflicts, by keeping both entries; anything else: stop and report.
2. `evidence/X27/<commit>/manifest.json`, `<commit>` the head after step 1, `status: tested`, never `reviewed`. Pattern: `evidence/CMP-R12/bcfa6c84cddf41c77cec66eb8f0ab98405cb6d9a/manifest.json`. The id pattern of the schema already admits `X27`. Scope: WO1, WO2, FIX3 and FIX4 only (the external description, its registration, blocks in the unit's compile; no session, no unit that a user can place: those are WO3 to WO11). Sources: `docs/X27_DECISIONS.md`, `docs/reviews/X27-review1.md`, `docs/design/X27-external-models.md` section 11 for the gates. Every check in the manifest is a command that you ran at that commit, with its count; a number from an older commit is named with that commit or left out.
   Limitations, at least: nothing of this is usable by a user yet; every external unit will carry `row_tolerance_raised` (open for WO5); CI at the head has not run yet; CI run 53214372349 at 7509c749c found one fault on Windows (absolute paths of another system), repaired in c422e3070; no human sign-off.
3. What pins manifests: classify the limitations in `benchmarks/t08/support_envelope.yaml`, `HARVEST_SIZE` in `tests/test_m07a_harvest.py`, and `python scripts/t08_support_matrix.py --emit`.
4. Checks: `tests/x27`, `tests/test_evidence_manifests.py`, `tests/test_m07a_harvest.py`, `tests/test_t08_w2_support_envelope.py`, `tests/test_generator_checks.py`, `tests/test_f1_builtin_identity.py`, F0 (`python scripts/corpus_identity.py --check`), `python scripts/registry_builtin.py --check`, `ruff check .`, `ruff format --check .`, mypy as `scripts/check.sh` runs it.

Root `.venv/bin` first on PATH, `PYTHONPATH=src`; long runs through `~/.cache/line07/light.sh`, at most 2 cores. Paths staged by name, no absolute local path in any committed text. Do not push. Report: at most 150 words.
