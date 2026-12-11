# LINE07-W3-spec (W3.1a): the Seider VCM registration (specifier pass)

Design lane, `specifier`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first). Write
the registration, its reference values and the work-order table only; no production code, no push, no LLM session or
billed call. Budget about 150k context; at the cap commit what is complete, write where you stopped, end. Report at
most 30 lines.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3` (base 158c1dc6 = wp/X08's head:
main plus all 0.7 F4/F5/F6/X08 work; DECISION LINE07-W3-branch). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.` (mpmath 1.3.0 in that venv).

## Why

Step 3 of the 0.7 line (`docs/derivations/LINE07-slice.md` §7 step 3, lines 272-277; roadmap "### 0.7" line
acceptance: "Seider's vinyl chloride process against its Table 2.7"; user FB-07 `docs/USER_FEEDBACK.md:28`). Codex
review item 2 (adopted, LINE07_DECISIONS 2026-11-29 row 5; `docs/reviews/EXT-codex-project-review.md` line 108 on
branch `review/codex-2026-11`): one real published flowsheet registered with input sets, matching rules, start budgets
and acceptance tolerances **before** running; the ledger distinguishes refusal, failure, mismatch and verified
success. This pass is that published flowsheet. The row-5 panel (one hard recycle, one phase-boundary case) is a
separate, later specifier pass (W3.1b): name in §Findings what it should reuse from yours, nothing more.

## The source (never commit book text or page images; page and table citations and the individual numbers the
registration needs are fine, as in E01b)

Seider, Lewin, Seader, Widagdo, Gani, Ng, *Product and Process Design Principles*, 4th ed., Wiley 2017: Example 2.2
(process synthesis, reactions, conversions), Figure 2.16 (block flow), Figure 2.17 (PFD: E-100, R-100, E-101, F-100,
V-100, E-103, T-100, V-101, E-104, T-101, E-106, V-102, pump(s), valves), **Table 2.7 p. 43** (16 streams: T, P,
vapour fraction, mass and molar flows, five component molar flows). Text: "the conversion in the direct
chlorination reactor is assumed to be 100%, while that in the pyrolysis reactor is only 60%. Furthermore, both
towers are assumed to carry out perfect separations, with the overhead and bottoms temperatures computed based on dew-
and bubble-point temperatures, respectively." Extracted text (ch. 2, about 2000 lines, `grep -n` it, do not read
whole): `/home/eajfpeters/.cache/line07/seider4/ch2_vcm.txt`; the stream table is near its end (grep "Table 2.7
Stream"). Full PDF: `/home/eajfpeters/Zotero/inbox/done/seider2017product.pdf` (`pdftotext -f N -l N -layout`).
Find what the book says about the property method used for Table 2.7 (if nothing, say so: then T, vapour fraction
are a comparison against an unknown model, and the tolerance must say that).

## Facts at 158c1dc6 (recon `docs/briefs/LINE07-W3-recon.md`, corrected by the orchestrator)

- **No recycle on the v2 public route today:** `application/v2_compiled_run.py:1058` refuses a flowsheet whose
  start cannot be seeded in topological order, `construct_unavailable(initializer:cycle, F6-WO5)`; the start rules
  are in its module docstring :20-40. Slice decision D-S2 (`LINE07-slice.md:72-78`) and open question Q7 (:337):
  one EO solve is assumed enough for Seider's recycle; an `architect` question only on a measured failure. The legacy
  route has a tear solver (`numerics/anderson.py:174 solve_recycle`; tests `tests/test_t02_recycle.py`).
- **No reactor on the v2 route:** `src/openflowsheet/std/` has feed, sink, mixer, splitter (`split_fraction`, two
  outlets), heater, valve, flash, decanter, pump/compressor/turbine (`machines.py:80-82`). Legacy:
  `models/syn001/conversion_reactor.py:104` (rows RX-mole, RX-conversion, RX-pressure). Roadmap X10 gaps
  (`docs/roadmap/roadmap.md:92`) and the "basis-independent conversion reactor" (`docs/adr/0056-capability-extension-plan.md:89`)
  have no implementation. No component splitter with per-component fractions on v2.
- **Specs:** TP, PH, PS (`phase/types.py:35`) plus TV, PBETA, TBETA (`phase/multiphase.py:2, :73`, F5-W2b; refused
  on the delegated face :89). Bubble/dew points are PBETA/TBETA with β = 0 or 1.
- **Components:** all five have CoolProp HEOS pure-fluid entries (`thermo/_coolprop_heos_fluids_b2.py:38` ethylene,
  `_b1.py:278` chlorine, `_b1.py:594` dichloroethane, `_b6.py:530` vinyl chloride, `_b2.py:225` hydrogen chloride)
  and S07 records with molar mass (`benchmarks/s07/components.yaml`). No ω, vapour-pressure coefficients, ideal-gas
  cp or formation enthalpy for them was located in any v2 method. Methods: `wilson-ig-v2`
  (`thermo/wilson_ig_v2.py:66`), `coolprop-heos-v1` (`thermo/coolprop_heos.py:76`), `pr-c1-v1`
  (`thermo/pr_c1.py:199`), `cubic.pr-v1` (`methods/cubic_pr.py:60`). Check each one's component set and domain.
- **Template:** `docs/derivations/X08-decanter-registration.md` (§0-§13; §12 the WO table `# | WO | Files |
  Assertions / exits | Identity | Lane`), reference script `docs/derivations/scripts/x08_reference.py` (`--check`),
  case files `benchmarks/x08/{changeset.json, components.yaml, reference.json, revision.json}`.

## Read by section (grep -n '^#' first)

`docs/derivations/LINE07-slice.md` §3 (D-S2), §7, §10; ADR 0065 `docs/adr/0065-F6-unit-model-framework.md`
Decisions D6-D9, D16-D17, Work orders (:558-578), Exit tests; ADR 0064 Decisions (specs); ADR 0063 Decisions (methods,
composed properties, provenance of data); `docs/derivations/F6-std-seed.md` §4 (the unit equations pattern).

## Deliverable

1. `docs/derivations/W3-seider-vcm-registration.md`, numbered falsifiable assertions `VCM.A1..`, each with its
   tolerance and what it serves:
   - **The case as OpenFlowsheet will run it:** units mapped from Figure 2.17 (which become `std.*` units; which
     need new units, and their equations in the std-seed style: a conversion reactor with a stated key component and
     conversion, a component separator for the "perfect separation" towers with outlets at their dew/bubble points,
     the pump, the valve, the quench), the specifications per unit, the recycle (stream 15/16 EDC into the pyrolysis
     feed: where it closes, what is fixed so the balance is square), feeds 1, 2.
   - **Property method:** which method and data carry the five components across 6 to 500 C, 1.5 to 26 atm
     (vapour-liquid at the towers, condensers and quench; ideal gas in the furnace). Name every constant and its
     source (data rights; X11 "estimated" flag if any is estimated). Decide whether the method exists, needs data
     only, or needs a new provider, and say which roadmap X item (X01 selectability, X09, X10 gaps, X11 rest) each
     piece belongs to. Prefer the smallest set of new pieces.
   - **Matching rules against Table 2.7:** per quantity class (component molar flows: exact by stoichiometry and
     perfect splits; mass flows: from registered molar masses; T and vapour fraction at bubble/dew and after the
     pump/valve/quench: computed by the registered method, compared with the book with a stated tolerance and a
     reason; rounding of the book's numbers). Separate the two expectations: (a) our independent reference under the
     registered method (the correctness bar, 50-digit where closed forms exist), (b) the book's numbers (the
     published-flowsheet comparison, an empirical tolerance). Mismatch against (b) beyond its tolerance is recorded
     as a mismatch, not a failure of (a).
   - **Start budget:** the initial guess (or tear seed) policy, the iteration and wall-time budgets, fixed before the
     run; what counts as refusal, failure, mismatch, verified (Codex item 2's four outcomes).
   - **The route:** public route, v2 bundle, replay from the wheel as `scripts/slice_e2e.py`; the ledger row format.
2. `benchmarks/w3/reference.json` from `docs/derivations/scripts/w3_vcm_reference.py`: independent (not importing
   `openflowsheet`), mpmath where it matters, `--check` recomputes and compares; plus the book's numbers as a
   separate block with page/table citation.
3. A work-order table (last section, X08 §12 layout): new units, method/data, the cycle initializer
   (`initializer:cycle`, F6-WO5) or the EO start for the recycle, the case files, the run and ledger, close-out; each
   with files, assertions, identity (none may move F0), lane (Opus/Sonnet). Mark any WO whose design is not
   settled by your text as "architect first" with the question.
4. **Findings:** every place where ADR 0063/0064/0065 or the std seed is silent, contradicts this case or would need
   a change, numbered, each with a default. Do not amend an ADR.
5. One commit on `wp/W3`, message `W3: Seider VCM registration (specifier, W3.1a)`, named paths only, trailers
   `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
   `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`.

## Acceptance (the orchestrator judges on these)

`python docs/derivations/scripts/w3_vcm_reference.py --check` passes; every one of the 16 streams' T, P, vapour
fraction, molar and mass flows and component flows has an assertion or an exclusion with a reason; every assertion
has a number and a tolerance; the four outcomes are defined; `scripts/corpus_identity.py --check` still PASS.

## Report (at most 30 lines)

Unit map in three lines; the property method and its data sources; assertion counts by class; `--check`; F0; the
commit sha; the WO count with lanes and "architect first" marks; findings one line each; what W3.1b should reuse.
