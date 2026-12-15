# LINE07-PERF-2d: the reconstruction judge's bundle-set defect, the pack's durability, the next-protocol digest, then the manifest (opus-engineer)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 150k context (PERF-2b used 297k: read by `sed -n` range and `grep -n`; never read a bundle, a preimage, a
log or `support_envelope.yaml` whole; parse with short scripts that print counts). Report 200-300 words.

Authority: card `ofs-line07-perf-gate` VERIFIED A. Ruling: codex PERF-2b-RES, verbatim in
`docs/derivations/PERF-2b-RES-codex.md` (on main), binding.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/perf`, branch `wp/PERF` (head 6c093f2b). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.:scripts:tests OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1`. Commit named paths only,
prefix `PERF-2d:`, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. DECISIONs in a new section `### PERF-2d` under `## PERF-2b`
of `docs/PERF_DECISIONS.md`. Do not push. **No `src/` change.** No solve regeneration (codex: none needed). Long runs
through `.claude/skills/line07/run.sh <name> <cmd>` in the background. Another engineer (K0d) works in
`.claude/worktrees/k0`: do not touch it.

## Facts (measured; `docs/PERF_DECISIONS.md` "## PERF-2b", "PERF-2b resume results")

- Pack `evidence/PERF/3e5620f198fc/reconstruct/artifacts/pack` (ignored, about 12 MB): `keys=22
  listing_sha256=ad2d52d8bf66ccb35535844e0a1066cd7916600dab2092605c21c8e43266c316`. Rows: F1 x7 (cold, warm, c1,
  c2, replay, warm-discard, warm-sep), F5 x6, F5D x1 (no bundle), S1 x5, X2 x3. So 22 certificates, 21 bundles.
- `--check --causality --controls`: `PASS reconstruction affected=22 ... reversed_leaves=362 failures=0`; controls
  5/5. Tests: `tests/test_perf2_reconstruct.py` 12 passed (about 10 min with the pack).
- PERF-2c (lint only): ruff, format and mypy clean on `reconstruct.py`, `regenerate.py`, `run.py`,
  `tests/test_perf2_reconstruct.py` at 6c093f2b, no commit. Its discarded manifest draft found: keys must match the
  PERF-2 manifest; no `->` in text (angle bracket rule: write "to"); `--emit` adds a PERF row to
  `docs/support-matrix.md`; three P limitations moved `HARVEST_SIZE` (123, 1315, 189) to (124, 1318, 189).
- **The defect (codex, reproduced by the orchestrator):** `benchmarks/perf/reconstruct.py:603`
  `if (pack / "head" / key / "bundle").is_dir(): line += prove_structural(...)`. Renaming
  `head/F1-cold-1/bundle` on a temp copy leaves the preimage and gives `PASS 22, 352 leaves, failures=0`: a
  missing bundle is skipped, not failed. The test counts 21 bundles, but the CLI can falsely pass.

## Task (each a commit; Task 1 before the manifest)

1. **Required bundle sets.** Derive the expected certificate set (22) and bundle set (21) from `protocol.json` and
   each sample's role (F5D excluded by its route; F1 replay included even though its sample has no structural
   field), on both sides (p0 and head). `prove()` fails with a clear line on any missing or extra bundle or
   preimage, on either side. New negative control `missing_bundle` (the rename above, on a copy) must fail; controls
   become 6/6. A test for it.
2. **The listing verified independently.** Commit a per-file listing (path, size, sha256) of the pack under
   `evidence/PERF/<sha12 of this commit>/reconstruct/pack-listing.json` (small, committed), whose own digest equals
   the `listing_sha256` the check prints; `--check` recomputes the pack's listing and fails unless it equals the
   committed one. A test that a changed byte in the pack fails the check.
3. **The ignored pack never counts as reviewed when missing.** DECISION, default: the pack stays an ignored artifact
   referenced by hash (repo rule: no large binaries in git), plus one compressed archive of it outside the repo at
   `~/.cache/line07/evidence/PERF-2b-pack-<listing sha12>.tar.xz` with its sha256 recorded in the DECISION and the
   manifest; `reconstruct.py --check` without the pack exits non-zero with `MISSING pack` (never a pass); the pack
   tests skip only with the reason `pack absent: proof not reproduced here`, and the manifest's check entry says the
   proof needs the pack. Alternative: commit the archive if it is under 2 MB (state its size). Reversible by: one
   commit.
4. **Codex (a), for the next protocol only.** In `benchmarks/perf/run.py` add a benchmark-side field
   `certificate_canonical_sha256` = SHA-256 over `canonical_json(certificate.as_document())` (the bundle's bytes),
   checked against the bundle's certificate file where a bundle exists; versioned (`hash_scheme` with the old and
   new name) and dual-written beside the existing sample digest, which is unchanged, so P0 and the F5D pins stay
   comparable. A protocol amendment entry as PERF-1-4 and PERF-2-1 did (reason; old and new protocol digests).
   P0's digests and the PERF-2b proof are immutable: no rewrite of any existing sample, bundle or pin. Keep the
   typed/raw numeric checks separate where float/int type distinctions matter. A test on one cheap fixture (F1 or
   X2) that the field equals the bundle's bytes and that the old digest is unchanged.
5. **Rerun and record.** `reconstruct.py --check --causality --controls` (expect `PASS reconstruction affected=22`,
   the same 362 leaves, controls 6/6), `pytest tests/test_perf2_reconstruct.py tests/test_perf2_ab.py
   tests/test_f1_builtin_identity.py`, `scripts/registry_builtin.py --check`; ruff, format and mypy on every touched
   file. Numbers into the DECISION section.
6. **The manifest** `evidence/PERF/<sha12 of your proof head>/manifest.json`, status `implemented`, modelled on
   `evidence/PERF/3e5620f198fc/manifest.json`, with the harvest step of `docs/LINE07_RULES.md` in the same commit
   (precedent 65d52f34: rows in `benchmarks/t08/support_envelope.yaml`, `HARVEST_SIZE` with its comment line, `python
   scripts/t08_support_matrix.py --emit`, `pytest tests/test_t08_w2_support_envelope.py tests/test_m07a_harvest.py`).
   Checks: strict judge (raw FAIL kept, the 17 pairs), integrity 348, reconstruction 22/21/362, controls 6/6,
   without_PERF2 1b705c14, listing, tests. Limitations: the raw drift (visible by design); identity accepted on this
   pack only (codex); the pack's location and archive hash; `method_set_sha256` accepted as derived only with the
   proved old/new `implementation_sha256` of `cubic.pr-v1`.

## Rejected (do not reopen)

A mask; any `src/` change; regenerating preimages; changing P0's digests, bundles, pins or the existing sample
digest; relaxing the strict judge; skipping a missing bundle.

## Acceptance

The `missing_bundle` control fails the proof and a missing or extra bundle or preimage on either side is a FAIL;
controls 6/6; `--check` refuses a pack whose listing differs from the committed one and exits non-zero without the
pack; the full proof reruns with `PASS reconstruction affected=22` and 362 leaves; the new field equals the bundle
bytes on the test fixture with the old digest unchanged; the tests above pass; lint clean on touched files; manifest
`implemented` with the harvest tests passing.

Stops (report, do not choose): the rerun differs from 362 leaves or fails a row; the expected bundle set derived from
the protocol is not 21; the new field disagrees with the bundle bytes; any change to an existing digest.

## Report (200-300 words)

Commits; the required-set rule and its counts; the controls; the listing file and its digest; the pack archive (path,
size, sha256); the new field and the protocol digests; the rerun numbers; the manifest path and `HARVEST_SIZE`;
anything for codex.
