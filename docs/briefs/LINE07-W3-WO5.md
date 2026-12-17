# LINE07-W3-WO5: the W3 records on the public route and PR's liquid checks at the case's states (Opus)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 150k context; at the cap commit what is complete, write where you stopped in `docs/W3_DECISIONS.md`,
end. Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3` (base: the head after W3-WO4 is
judged). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`. Do not push. Long
runs through `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh`, logs under `~/.cache/line07/`.

## Task

W3.1a §14 row 5 (`docs/derivations/W3-seider-vcm-registration.md`): `cubic.pr-v1` on the five W3 records selectable
from a v2 revision through the public route (X01 selectability), and its PR-liquid behaviour checked at the case's
states (X09): VCM.A9, A10, A11 (§7 lines 226-228; reference values in `benchmarks/w3/reference.json`).

1. **Profile.** Register the W3 records as the legacy importer's profile `w3`, the way X08 is
   (`src/openflowsheet/records/legacy_profiles.yaml:142-144`, `rights-register.json`, then
   `python scripts/records_legacy_index.py --write`; `--check` clean). No `pr_kij` set (k_ij = 0 for every pair; the
   test-only workaround of DECISION W3-WO1-3 in `tests/w3/test_w3_records.py` is replaced by the real profile). This
   closes the open failure `tests/test_f3_legacy.py::test_e_f3_6_the_check_is_clean_on_the_checkout`
   (`benchmarks/w3/components.yaml ... has no profile`; DECISION LINE07-W3-WO10-judged). Any served-digest move is
   registered in the same commit by the `without_<pkg>` pattern of `tests/test_t08_w2_surface_digest.py`.
2. **Selectable.** A v2 revision on the five records with `cubic.pr-v1` composes and runs on the public route, as
   `benchmarks/x08/revision.json` does for X08 (record hashes, parameter sets, material definition). If anything on
   the selectability path refuses (X01), report the exact refusal and fix it only if the fix is in the records or
   profile layer; a refusal in the method or admission layer is a stop (report it).
3. **The checks** in `tests/w3/test_w3_pr_states.py`, each on small public-route revisions built from W3.1a §2's
   specifications (no recycle, no reactor, no separator: those are WO2-WO4):
   - VCM.A9: the mixer of stream 3 and stream 16 at the registered states gives T4 (1e-8 rel.); the valve 9 -> 10
     gives T10 (1e-8 rel.).
   - VCM.A10: `std.pump` (isentropic, η = 1) from stream 4 to 26 atm gives T5 and the work (1e-8 rel.).
   - VCM.A11: β exact (0 or 1) with a single-phase label at the single-phase streams you can build here (at least
     3, 4, 5, 9, 10, 16; list the rest as "with WO6"), streams 8 and 10 single-phase.
   Feed specs at the registered (T, P, n) from `reference.json` `streams`; tolerances exactly W3.1a §6's.

## Acceptance (the orchestrator judges on these alone)

- C1 `pytest -q tests/w3`: 0 failed; A9, A10, A11 each named in a passing test with its measured difference.
- C2 `pytest -q tests/test_f3_legacy.py tests/f4/test_x08_lock.py tests/f6/test_record_admission.py
  tests/test_t08_w2_inventory.py`: 0 failed (E-F3-6 passes).
- C3 Surface suites `tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`, `tests/f6`,
  `tests/x08`: 0 failed. `scripts/coverage_matrix.py --check` PASS. `scripts/corpus_identity.py --check` PASS.
- C4 `records_legacy_index.py --check`, `w3_vcm_reference.py --check`, `w3_records_vetting.py --check` PASS.
- C5 `ruff check`/`ruff format --check` clean on touched Python. Commits prefix `W3-WO5:`, named paths, trailers
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
  `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Decisions as `W3-WO5-<n>` in
  `docs/W3_DECISIONS.md`.

Stops: a refusal in the method or admission layer; a test that passes only with a looser tolerance; any F0 move.

## Report (200-300 words)

C1-C5 with counts and A9-A11's measured differences; commit shas; decisions; stops.
