# LINE07-X11-recon: location table for the X11-rest specifier brief (read-only)

Role: `recon`. Read-only: no edits, no commits, no builds, no test runs. **Do not spawn sub-agents yourself.** Budget
about 80k context. Read narrowly (`grep -n`, `sed -n` ranges); never read `docs/LINE07_DECISIONS.md`,
`docs/F3_DECISIONS.md`, `docs/F4_DECISIONS.md` or `docs/decision-register.md` whole: grep them. Repository
`/home/eajfpeters/Code/OpenFlowsheet`, branch main. Rules: `docs/LINE07_RULES.md`.

## Why

"X11 rest: data fetchers, regression, estimation flagged as estimated · F3, F4 · specifier" (roadmap
`docs/roadmap/roadmap.md:96`, 0.7; card `ofs-line07-scope` B) is next for a `specifier` pass. F3 (ADR 0061, component
data core: records v2, identity, store, data lock, rights register, importers, operations) is on main and names what
it unblocks for X11 rest (ADR 0061:616-619). X11's full scope is ADR 0056 Amendment 1 (`docs/adr/0056-capability-extension-plan.md:84`).
The specifier needs a digest.

## Question

Locate and quote (file:line, one-line quote or number each):

1. X11's prior text: ADR 0056:76-93; ADR 0061 every mention of "X11", "fetch", "fit", "estimated", "regression",
   "group contribution"; ADR 0057, 0060, 0062, 0063, 0066 mentions of X11; `docs/USER_FEEDBACK.md` FB-07; R-926 and
   R-706 in the register (grep). Anything deferred "to X11" anywhere in `docs/` (grep "X11 rest", "to X11").
2. What F3 built that X11 rest plugs into: the record provenance fields (ADR 0061 D4, `origin`, `derivation`,
   `fitted`, retrieval provenance at :77), the store API (D8), importers (D12: which exist, their interface and the
   module path in `src/`), operations (D13: which `Records` operations exist and which are reserved for `fetch` /
   `fit`), the rights register (D11) and how a web source would be registered.
3. Existing code paths for fetching, fitting or estimating: any HTTP client use in `src/` (urllib, requests, httpx),
   any NIST WebBook / PubChem / ThermoML / DIPPR / Joback / Constantinou-Gani / UNIFAC-group code, any least-squares
   fitting (`scipy.optimize.least_squares`, `curve_fit`) in `src/` outside the solver, any record with
   `origin: estimated` or `derivation: fitted` in `benchmarks/`, `data/` or fixtures.
4. Consumers that need X11 rest in 0.7: Seider VCM (W3; `docs/derivations/` Seider or W3 files: which component data
   it lacks or estimates), X09 (`.claude/worktrees/x09` branch wp/X09, its registration under `docs/derivations/`:
   does it need fitted k_ij or estimated parameters), X17 (wp/X17: "core record ids (X11)" deferred to 0.8), PrISMa
   (`docs/briefs/PrISMa-scoping.md`: isotherm fitting?).
5. Offline constraints: CI network policy (grep `.github/workflows` and `docs/` for "network", "offline",
   "no network"), how tests mock external sources today (fixtures of recorded responses?), and R-116-style rules on
   credentials.
6. Libraries in main's venv relevant to estimation or fitting (`.venv/lib/*/site-packages` directory names only:
   `thermo`, `chemicals`, `pubchempy`, `rdkit`, `scipy` version).

## Output

A numbered list matching the questions with anchors, then at most 8 lines on what X11 rest's smallest coherent 0.7
scope could be from what exists (and what Seider, X09, X17, PrISMa actually need from it). 300 words at most plus
anchors.
