# LINE07-PERF-2f: the strict judge compares the bound canonical digest across runs (codex PERF-2e-RES) (sonnet-implementer)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 80k context: read by `sed -n` range and `grep -n`; never read a sample file, a bundle or a log whole.
Report 150-250 words.

Authority: card `ofs-line07-perf-gate` VERIFIED A. Ruling: codex PERF-2e-RES, verbatim in
`docs/derivations/PERF-2e-RES-codex.md` (on main), binding.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/perf`, branch `wp/PERF` (check `git log -5`: 0bf21129
plus any `PERF-3:` commits; PERF-3 may still be running in this worktree on `src/openflowsheet/verify/` and its own
test: do not touch those files, and stage only your named paths). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts:tests OPENBLAS_NUM_THREADS=1
MKL_NUM_THREADS=1 OMP_NUM_THREADS=1`. Commit named paths only, prefix `PERF-2f:`, trailers `Co-Authored-By: Claude
Opus 5.5 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`.
DECISIONs in a new section `### PERF-2f` under `## PERF-2b` of `docs/PERF_DECISIONS.md` (append at the end of that
section with one `Edit`, never rewrite the file). Do not push. **No `src/` change.** No timing-mode run. Long runs
through `.claude/skills/line07/run.sh <name> <cmd>` in the background.

## Facts

- `benchmarks/perf/run.py`: `BOUND = ("certificate_canonical_sha256", "bundle_certificate_sha256")` :1669;
  `bundle_unbound` (around :1698) checks the two **within** one sample; `expected_bound` (around :1733);
  `identity_across` :1746 builds `seen[key]` from `(*DIGESTS, *VERDICT_FIELDS)` (:1778), so `BOUND` is **not**
  compared across samples.
- **The defect (codex, reproduced by codex at 0bf21129):** two synthetic `F4:cold` copies added to `P0_SETS` with the
  current `protocol_sha256`, unchanged P0 fields, and canonical = bundle = `'a'*64` on one and `'b'*64` on the other:
  `identity_across` returns `PASS rows=31 differing=- bundle=-`. A change of the final document across runs escapes.
- `benchmarks/perf/protocol.json` :881-889: PERF-2e-2's amendment, `exempt_protocol_sha256` lists five digests, the
  last `abc5526b1f2d...` (the intermediate PERF-2e-1 protocol; no evidence sample uses it; only a manifest description
  mentions it).
- Codex (1): PERF-2e-1 stands (the canonical digest binds `solve_route`'s final document; `_run_identity` adds
  `policy_id` and `plan_id`; the P0 verifier digest and checks are preserved). Document both input documents beside the
  encodings.

## Task (one commit for 1-3, one for 4)

1. **Cross-run comparison of the bound digest.** In `identity_across`, separately from the P0 tuples: per normalized
   `<row>:<kind>` pair, collect the distinct `certificate_canonical_sha256` values over the samples whose
   `expected_bound` requires it (comparable, binding-required samples; F5D included: its canonical digest is required,
   its bundle digest absent); more than one distinct value is a FAIL naming the pair and the values (a new token, for
   example `canonical=`). Exempt (historical) samples carry none and are not compared.
2. **The paired-change control.** A test reproducing codex's synthetic case (two `F4:cold` copies, current protocol,
   unchanged P0 fields, canonical = bundle = `'a'*64` and `'b'*64`) that now FAILS with the new token; plus the same
   on `F5D:cold` (canonical only); plus a positive case (equal canonical values on two copies) that passes.
3. **Drop abc5526b prospectively.** A new amendment entry in `protocol.json` (reason: codex PERF-2e-RES (2); history
   kept): the exempt list from now on omits `abc5526b...`; PERF-2e-2's entry stays as written (history). Record the
   old and new protocol digests in the DECISION. Existing artifacts unchanged.
4. **Documentation.** In the `### PERF-2f` DECISION section and in the `protocol.json` field description of
   `certificate_canonical_sha256`: the two input documents (the verifier's result -> `certificate_sha256` and
   `checks_sha256`, P0's encoding `json.dumps(as_document(), sort_keys=True, default=str)`; `solve_route`'s final
   document with `policy_id` and `plan_id` -> `certificate_canonical_sha256`, encoding `canonical_json`, equal to the
   bundle file) and which route writes which.
5. **Rerun.** `run.py --identity` over the P0 sets (expect `PASS rows=31`) and over P0 plus count-run3 (expect the same
   17 differing pairs, no `canonical=` failure: count-run3 is exempt); over PERF-2e's two smokes if they are kept
   (find them in "### PERF-2e"; expect no `canonical=` failure); `pytest tests/test_perf2_reconstruct.py
   tests/test_perf2_ab.py` plus your tests; ruff, format, mypy on `benchmarks/perf/run.py` and your test file.

## Rejected (do not reopen)

Rewriting any sample, bundle, pin or digest; removing history from `protocol.json`; relaxing any existing check.

## Acceptance

Codex's synthetic case fails with the new token on F4 and F5D, the equal case passes; P0 sets `PASS rows=31`; P0 plus
count-run3 gives exactly the 17 pairs; the new amendment and both protocol digests recorded; the two documents
documented; tests and lint pass.

Stops (report, do not choose): any real sample set (not synthetic) now fails with the new token; the P0 sets no longer
pass.

## Report (150-250 words)

Commits; the rule and its token; the control results; the protocol digests; the rerun results; tests.
No manifest in this WO.
