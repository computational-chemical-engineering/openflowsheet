# LINE07-X10G-spec: X10 gaps and "a complete coverage matrix" (specifier pass)

Design lane, `specifier`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first). Write
the registration and the work-order table only; no production code, no push. Budget about 150k context; at the cap
commit what is complete, write where you stopped, end. Report at most 30 lines.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x10g`, branch `wp/X10G` (base: main, SHA given at
launch). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`.

## Why

Card `ofs-line07-scope` B (the user, 2026-12-17): 0.7.0 keeps "X10 gaps: every physically meaningful unit x basis pair
built or refused with a reason · F6" (roadmap `docs/roadmap/roadmap.md:92`), and the line acceptance names "a complete
coverage matrix", which has **no numeric definition anywhere** (recon `docs/briefs/LINE07-X10-recon.md`). Your pass
defines "complete" as a falsifiable criterion with a number, decides which gaps are built and which are refused with
a reason, and writes the work orders. This is the definition the release verdict will judge 0.7's line item by.

## Facts (recon, spot-checked by the orchestrator on `benchmarks/f6/coverage-matrix.json`)

- Generator `scripts/coverage_matrix.py` (`--write`/`--check`; `_counts` :449, `verdict_rows` :98); output
  `benchmarks/f6/coverage-matrix.json` (row keys: admitted, case, definition, method, method_version, refusal, unit,
  unit_version); bases `benchmarks/f6/coverage-bases.yaml`. A row is a triple: v2 native unit x property method x
  accepted definition (all rows today `mat-v1`; ADR 0065 D16 accepts `mat-v1` and `nTP-v1`).
- 132 rows = 11 units (`std.{compressor, decanter, feed, flash, heater, mixer, pump, sink, splitter, turbine, valve}`)
  x 12 methods. 50 admitted, all VERIFIED. 82 refused: 77 `capability_missing(conn:mat-v1)` = exactly the seven legacy
  methods (`coolprop-heos-v1`, `iapws95-v1`, `pr-c1-v1`, `pr-lib-v1`, `syn001`, `wilson-ig-v1`, `wilson-ig-v2`) x 11
  units; 2 `capability_missing(vocab:s:1)` (pr-c1 compressor, turbine); 3 `liquid_components_excluded`
  (`composed.pr-c1-v1` at decanter, flash, pump; card `ofs-line07-prc1-liquid-2` A, signed by the user).
- The five v2-capable methods: `cubic.pr-v1` and four `composed.*`. Refusal catalogue
  `src/openflowsheet/messages/catalogue/refusals.yaml`; admission `src/openflowsheet/units_v2/admission.py:94`.
- No rule or table defines "physically meaningful". Exit tests that touch coverage: ADR 0065 E-F6-4 (:505; recorded a
  "standing miss" in `docs/F6_DECISIONS.md`, grep "standing miss"), E-F6-9 (:512), E-F6-10 (:516); slice note
  `docs/derivations/LINE07-slice.md:281`. ADR 0065 D17 (v1 adapter rows) and ADR 0056 row 9 (:35, X10 basis coverage)
  are the nearest authorities. X10, X10a, X10b, X10c are merged with manifests `tested`; `docs/X10_DECISIONS.md`.
- Coming in 0.7: W3 adds `std.conversion_reactor` and `std.component_separator` (wp/W3, registration §2.1-2.2) and the
  heater T mode; X09 adds no unit (wp/X09, `docs/derivations/X09-registration.md`). The matrix must stay complete when
  they land: define it so that a new unit or method cannot leave an unclassified row.

## Deliverable

`docs/derivations/X10G-registration.md` (style of `docs/derivations/X09-registration.md` on wp/X09 and W3's): decide
and register, each with its argument:

1. **The meaningful-pair rule**: which unit x method x definition triples are physically meaningful (e.g. a method
   with no liquid model on a liquid-only unit is not; a decanter needs two liquid phases), stated as a rule the
   generator can evaluate, not a hand list. A row that is not meaningful is refused with a typed reason saying why.
2. **The 77 legacy rows**: are they gaps to build (a `conn:mat-v1` connection or adapter for the legacy methods, ADR
   0065 D17's v1 adapter path) or principled refusals (legacy methods reach v2 only through `composed.*`)? Per method.
3. **"Complete"**: a numeric, falsifiable criterion over the generated matrix (every row admitted-and-VERIFIED or
   refused with a catalogued reason that the meaningful-pair rule or a named capability justifies; zero untyped or
   catch-all refusals; the count expected at 0.7.0 including W3's units), and the `--check` that enforces it.
4. The `vocab:s:1` and `liquid_components_excluded` rows under the rule; E-F6-4's standing miss: what closes it.
5. Whether an ADR 0065 amendment is needed (if the rule changes a decision there, say so and draft the amendment text
   as a proposed section, Status: Proposed).

Work-order table: files, assertions, acceptance numbers, lane (Opus for admission and generator logic, Sonnet for
fixtures and docs). Register entries proposed from the next free id (R-1096 unless the X09 branch's R-1092..R-1095
changed: check).

## Acceptance (the orchestrator judges on these)

The registration committed on wp/X10G; items 1-5 decided with arguments; "complete" stated with a number and the
check that measures it; a run of `scripts/coverage_matrix.py --check` at the base recorded (state the result); a
work-order table with acceptance numbers; register entries proposed.

## Report (at most 30 lines)

Head SHA, files, the rule in two lines, the legacy-row decision per method, the "complete" criterion and its expected
count at 0.7.0, the work orders, open questions with defaults.
