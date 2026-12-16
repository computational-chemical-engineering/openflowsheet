# LINE07-PERF-2e: codex PERF-2d-RES follow-ups (archive in git, canonical digest on every route, presence rules) (opus-engineer)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 120k context: read by `sed -n` range and `grep -n`; never read a bundle, a sample file or a log whole.
Report 200-300 words.

Authority: card `ofs-line07-perf-gate` VERIFIED A. Ruling: codex PERF-2d-RES, verbatim in
`docs/derivations/PERF-2d-K0-CI2-codex.md` (on main; the PERF part only), binding.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/perf`, branch `wp/PERF` (head 509a85bb, local). Run
with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts:tests OPENBLAS_NUM_THREADS=1
MKL_NUM_THREADS=1 OMP_NUM_THREADS=1`. Commit named paths only, prefix `PERF-2e:`, trailers `Co-Authored-By: Claude
Opus 5.5 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`.
DECISIONs in a new section `### PERF-2e` under `## PERF-2b` of `docs/PERF_DECISIONS.md`. Do not push. **No `src/`
change.** No timing-mode run; no solve regeneration. Long runs through `.claude/skills/line07/run.sh <name> <cmd>` in
the background. Another engineer (K0d) works in `.claude/worktrees/k0`: do not touch it.

## Facts (measured; `docs/PERF_DECISIONS.md` "### PERF-2d" and the surface-run note)

- Accepted by codex: the reconstruction (PASS 22/21, 362 leaves; removing F1-cold-1 fails exactly once). The raw
  strict FAIL stays.
- Archive `~/.cache/line07/evidence/PERF-2b-pack-ad2d52d8bf66.tar.xz`, 80 436 B, sha256
  `e564b4be190c12064132d2d53db459e802d1df7f0d1e57eb1bd44016398b4248`; listing
  `evidence/PERF/7dc6a820992a/reconstruct/pack-listing.json` (542 files, `ad2d52d8`).
- `certificate_canonical_sha256` (`HASH_SCHEME`, `benchmarks/perf/run.py:62-66`, `:125`, `:615`, `:1109-1111`) is
  written on the v2 route only. Protocol 566a99e0de0a (PERF-2d-3).
- **Defect (codex):** `run.py:1655 bundle_mismatch` returns False when either side is missing, so a sample with the
  field but no bundle digest (or the reverse) passes silently.
- Manifest `evidence/PERF/938e29e0b9d8/manifest.json` `implemented`, HARVEST_SIZE (124, 1319, 190).

## Task (each a commit)

1. **The archive in git.** Commit the archive at `evidence/PERF/7dc6a820992a/reconstruct/pack.tar.xz` (pinned sha256
   above, checked by `--check`/a test). A short `README.md` beside it: safe extraction (into a fresh empty directory,
   refusing absolute paths, `..` and links; a `reconstruct.py --extract <dir>` doing that is preferred over a bare
   `tar`), the checkout instructions including the git history the proof needs (the pinned SHAs 8e405f27 and
   3e5620f1 must be reachable, `COMPILER_MODULES` sources read at them), then the `--check` command. A test that
   extraction into a temp directory reproduces the committed listing and refuses a member with `..`. Add the path to
   `.gitignore` exceptions if the `artifacts` rule would hide it (it is not under `artifacts/`).
2. **The canonical digest on every deterministic route.** Write `certificate_canonical_sha256` on the legacy and
   `revision_eo` routes too, wherever they produce a deterministic certificate, computed outside the measured window
   (as on v2); historical hashes and P0 samples unchanged. A protocol amendment entry (reason, old and new digests).
3. **Presence rules.** For new samples (the protocol at or after this amendment), `expected_pairs`/the strict judge
   require the field by protocol and route: present wherever a certificate exists; `bundle_certificate_sha256`
   present exactly where the route writes a bundle, and **absent on F5D** (a present one fails). `bundle_mismatch`
   fails on a missing side where the route requires both (rename it or return a reason; no silent pass). Historical
   P0 samples (protocol before the amendment) are exempt by protocol digest, not by a flag on the sample.
4. **Deletion controls.** Negative controls on a temp copy of a new count-mode sample set: field deleted, bundle
   digest deleted, a bundle digest added on F5D, the field altered; each must fail the strict judge. A test per control.
5. **Rerun and record.** One count-mode smoke outside the evidence tree on cheap rows (F1, X2, F5D, one legacy row,
   one revision_eo row), judged with the new rules; `reconstruct.py --check --causality --controls` (expect the same
   PASS 22/21, 362, 6/6); `pytest tests/test_perf2_reconstruct.py tests/test_perf2_ab.py
   tests/test_f1_builtin_identity.py` plus your new tests; `scripts/registry_builtin.py --check`; ruff, format, mypy
   on touched files. Refresh the manifest (new directory at your head, `implemented`, with the surface and F0 result
   of 509a85bb folded in as a check if the code under it is unchanged, else rerun the surface suites and F0) and the
   harvest step of `docs/LINE07_RULES.md` in the same commit.

## Rejected (do not reopen)

Rewriting any historical sample, bundle, pin or digest; a flag on old samples to exempt them; relaxing the strict
judge; any `src/` change; regenerating preimages.

## Acceptance

The archive is in git with its pinned sha256 and safe extraction tested; the field is written on legacy and
revision_eo samples outside timing with P0 unchanged; a missing side in the bundle check fails; F5D with a bundle
digest fails; the four deletion controls fail; the proof reruns unchanged; tests and lint pass; manifest and harvest
updated.

Stops (report, do not choose): a route whose certificate is not deterministic across two count runs; any change to
an existing digest or pin; the proof's counts change.

## Report (200-300 words)

Commits; the archive path and README; the routes now writing the field and the protocol digests; the presence rule and
its controls; the smoke and proof numbers; the manifest path and HARVEST_SIZE; anything for codex.
