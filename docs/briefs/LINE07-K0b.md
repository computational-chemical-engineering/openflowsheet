# LINE07-K0b: codex's pre-CI fixes to K0 (opus-engineer)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first,
including "Evidence manifest and the harvest"). Budget about 100k context: `sed -n` ranges and `grep -n` only. Report
150-250 words.

Authority: card `ofs-line07-adr0079-step0` VERIFIED A (Step 0 only). Review: `docs/derivations/K0-RES-codex.md`
(read it whole; short). K0's decisions: `docs/K0_DECISIONS.md` on wp/K0.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/k0`, branch `wp/K0` (head: the orchestrator's
harvest commit on top of 9bb4038b). Main `.venv` for OFS, `~/.cache/line07/k0-venv` for build tools. Commit named
paths only, prefix `K0b:`, the usual trailers (`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`,
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`). DECISIONs appended to
`docs/K0_DECISIONS.md` under `## K0b`. Do not push. Builds at `-j4` at most.

## Task (all before the four-leg CI run)

1. **CI classification (`ci.yml:1314`):** never downgrade a known reference fingerprint on a strict failure.
   Preclassify each leg by its environment before the differential runs; a strict failure on a reference
   fingerprint stays a failure; an unknown environment stays unqualified pending review; exploratory diagnostics may
   still be gathered and uploaded.
2. **Q1, `_dot` NaN:** the exception is narrow and documented: matched NaN positions only; raw bits for every other
   value (signed zeros, infinities); `cubic_roots` strict; masks, decisions and digests unchanged. The differential
   reports raw and allowed difference counts separately. `test_oracle_nan_payload_is_not_defined` must not require
   differing signs on every platform: it records the observation, and the comparator is tested with constructed NaNs
   and with a mismatch that must be rejected.
3. **Q2, install:** keep K0-7's exact-version `[native]` extra and the compiler-free base. Add tests: the native wheel
   missing (or yanked) and a version mismatch: `auto` falls back to the reference path; forced `native` fails with a
   clear error; no runtime download. Benchmark rows show the actual backend. Install instructions in `native/`
   README: `openflowsheet[native]` for performance, binary-only (`--only-binary openflowsheet-native`).
4. **Q3:** record in `docs/K0_DECISIONS.md` that the provenance deferral holds only while no native solve exists,
   with codex's list of what K1 must register first (versioned numerical-policy addendum, old policy bytes and hash
   kept, per-kernel backend map, build fingerprint, the tests he names). No code for Q3 now.
5. **Harvest filter:** replace the regex at `tests/test_t08_w2_support_envelope.py:~215` with an explicit frozen set
   of the v0.1 ids present in `evidence/` (P00-P03, K01-K06, T01-T07, T05b), keeping the quoted (18, 232).
6. If any manifest text changes, update its harvest rows, `HARVEST_SIZE` and the support matrix in the same commit.

## Acceptance

The new tests pass and the mismatch test fails when the comparator is loosened (show it once); the CI YAML change is
shown on a dry classification of the four legs' known environments; `tests/test_t08_w2_support_envelope.py`,
`tests/test_m07a_harvest.py`, `tests/test_evidence_manifests.py`, `tests/test_f1_builtin_identity.py`, the K0 tests,
`scripts/registry_builtin.py --check`, `scripts/t08_support_matrix.py --check` pass; ruff, format, mypy clean.

Stops: any OFS digest or F0 move; a needed change to `t08_dist.py` or the wheel reuse.

## Report (150-250 words)

Commits; the classification table per leg; the tests added and the mutant run; what CI must show.
