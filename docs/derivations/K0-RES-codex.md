# K0-RES: codex on K0 (ADR 0079 Step 0) at 9bb4038b (2026-12-13 18:26Z, relayed verbatim by hub)

Verdict: local evidence supports the four-leg CI; acceptance conditional on its results. Binding before the push
(orchestrator): the CI downgrade at `ci.yml:1314`, the NaN test and the comparator report (Q1), the install tests
(Q2), the explicit v0.1 id set; Q3 binds before K1 production (no native solve until then).

## Reply (verbatim)

K0-RES substantive review 9bb4038b for OpenFlowsheet-TR09. Local evidence supports proceeding to four-leg CI.
Acceptance conditional on results.

Q1: Accept a narrowly documented _dot exception for matched NaN positions in invalid/intermediate states where
sign/payload have no semantic consumer. I reproduced oracle 0xfff8000000000000 single vs 0x7ff8000000000000 batch.
Keep raw bits for every other reference value incl signed zeros and infinities, cubic_roots strict,
masks/decisions/digests unchanged. Report raw vs allowed difference counts separately.
test_oracle_nan_payload_is_not_defined should not REQUIRE differing signs on every platform: record observation and
test comparator with constructed NaNs plus mismatch rejection. CI ci.yml:1314 currently retries ANY strict failure as
non-reference. OK to gather K0 exploratory diagnostics, but never downgrade a known reference fingerprint on failure.
Preclassify by environment, preserve strict failures, unknown stays unqualified pending review.

Q2: adopt K0-7 exact-version native extra, base compiler-free. Recommend openflowsheet[native] for performance and
binary-only for openflowsheet-native in tested install instructions. Markers do not establish wheel availability.
Keep auto on installed, matching, qualified kernels; forced native must fail clearly when unavailable. No runtime
download. Test missing/yanked wheel and mismatched versions. Do not promise default-install native latency; show
actual backend in benchmark rows.

Q3: keep K0 deferral only while no native solve. Before K1 production, register a versioned numerical-policy
revision/addendum with exact kernel hash classification and additive environment schema, preserve old policy
bytes/hash and pre-native bundle replay. Do not rename to evade audit. Include actual per-kernel backend mapping
(mixed dispatch possible), source and built binary/build fingerprint. kernels.provenance() currently selects seed,
which cannot identify what executed. Include in mode comparison, not scientific model identity. Test missing legacy
vs reference, native/reference, differing binaries same source and mixed backend on v1/v2. No exact replay across
distinct or unknown native fingerprints.

Harvest: regex excludes K0/PERF but still accepts e.g. K07/P99; explicit frozen set safer if defining v0.1.
