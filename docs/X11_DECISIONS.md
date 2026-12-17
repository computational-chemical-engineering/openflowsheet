# X11 decisions

Purpose: the DECISIONs of X11 rest (0.7 line) on `wp/X11`, design lane and build lane, each isolated and reversible.
Append-only. Authority: `docs/derivations/X11-registration.md` (the section named in each entry governs).

## X11-spec (specifier, 2026-12-17; base d9afa91f)

- **DECISION X11-S-1** 0.7 scope -> regression (`fit_record` for `cp_ig_poly4_theta`) and the estimated flag; group
  contribution estimation, web fetchers, X17's core record ids and other fits to 0.8. Alternative: Joback (B) or one
  fetcher (C) in 0.7 as well. Reason: no 0.7 consumer needs an estimator or fetcher (W3's data are CoolProp-derived,
  none estimated; X17 defers fetchers and ids to 0.8; X09 and PrISMa need none). Reversible by: the user's answer to
  Q1 on the card (registration 10.3); WO6 is written. Registration 1.1; R-1105.
- **DECISION X11-S-2** W3's "derived" -> no new origin; mapped per value onto D4's derivation axis (direct with a
  rounding note, generated, fitted), origin by D12's source rule. Alternative: an origin `derived` (needs an ADR 0061
  amendment and moves the closed origin set). Reversible by: a new ruling and the W3 profile rows. Registration 1.2;
  R-1106.
- **DECISION X11-S-3** (ruling asked by W3-WO5-1) c_p^0 fitted to a reference EOS's ideal-gas part -> origin
  {measured}, as D12's "evaluated with a reference EOS" and s10's vapour-pressure fit. Alternative: {computed} (W3-WO5-1,
  by analogy with NASA TM-4513, whose source is a computed table). Reversible by: one line in `legacy_profiles.yaml`
  profile `w3` and a re-pin of five W3 record SHAs. Registration 1.2a, finding X11-FD1; R-1106.
- **DECISION X11-S-4** Fit arithmetic -> exact rational OLS on c_p/R, R the exact decimal 8.31446261815324, θ = T/1000
  exact, one correctly rounded conversion (optional half-even decimal rounding first); coefficients judged bitwise.
  Alternative: binary64 least squares with a tolerance (measured 98 to 42 400 ulps off, platform-dependent bits, so
  platform-dependent record SHAs). Reversible by: an amendment of the fit format (`openflowsheet-fit-v2`).
  Registration 1.3, 4, 5; R-1107.
- **DECISION X11-S-4a** Fit input identity -> `{scheme: file, sha256: document_sha256(normalised table), path: null}`;
  table files stored as exactly their canonical bytes. Alternative: `path` = the repository path (the same data
  fitted from a file and inline would give two SHAs). Reversible by: the fit format version. Registration 1.3; R-1107.
- **DECISION X11-S-4b** Fit statistics -> in `provenance.transformation` as canonical JSON text; no schema change.
  Alternative: a structured `provenance.fit` member (a `record-v2` schema change and a registry SHA move for no
  added capability). Reversible by: a later additive schema member. Registration 1.3; R-1107.
- **DECISION X11-S-4c** A legacy base record -> refused `reserved_namespace(legacy)`. Alternative: the fit re-sources it
  (silently rewrites the base's provenance). Reversible by: Q3. Registration 1.3, 9; R-1107.
- **DECISION X11-S-5** The estimated flag -> `RecordPage.items[].origins` and the run-evidence notice
  `estimated_data_read(<component>, <entry>)`; certificate, verdict and `RunResult` unchanged. Alternative: a
  `RunResult` warning (a frozen result change, and origin is validation, not verification, ADR 0067 D14).
  Reversible by: removing the notice and the member (additive both). Registration 1.4; R-1108.
- **DECISION X11-S-6** Operations -> one new operation `fit_record` (right `draft`, `POST /v1/records/fit`, the
  existing `RecordRegistrationResult`). Alternative: a `fit` mode of `register_record`; `estimate_record` and
  `fetch_record` stubs. Reversible by: ADR 0019 amendment. Registration 1.5; R-1109.
- **DECISION X11-S-7** Offline and replay -> identity is parsed content; replay resolves by SHA and never fetches; CI
  never opens a connection (injected transport, recorded responses); a failed fetch is typed; rights before
  embedding. Alternative: none considered that keeps replay identity. Registration 1.6; R-1110.
- **DECISION X11-S-8** CLI shape of `records fit` -> `--request <file.json>` (the HTTP body). Alternative: one flag
  per request member. Reversible by: CLI-only change. Registration 1.5.
