# FIT review (design lane, `reviewer`, once for the package)

Brief `docs/briefs/FIT-DESIGN.md`; diff `main...4d22b90ef` on `wp/FIT`; 2027-01-02. I changed no code. "Measured" means run on feed-valve-sink of
`tests/test_format_fit.py`, unless another sheet is named. Section 2's repairs were also built on a scratch copy outside the tree, to test the text.

**Verdict: merge after the named repairs, M1 to M3** (one Sonnet work order, FIT-2, section 2). What FIT-1 built is right and refuses what it says.
It does not close the class it was made for: beside the two known crashes, two more kinds of document that the run cannot compute are still admitted, and one of them ends `VERIFIED`.

## 1. Findings

**Must fix**

- **M1. Two used definitions, one substream each, with different ids** (`units_v2/binding.py:342-352`). F1 counts substreams per definition; the run has one substream over all of them
  (`v2_compiled_run.py:442`, filled from every definition at `:476`). Measured: A on `sheet` (`mixed`), B on `second` (`other`): `compiled`, then `ValueError: too many values to unpack`. This is A2, still open.
- **M2. One substream of kind `solid`** (same place). Measured: `compiled`, `CONVERGED`, `VERIFIED`, and every variable equal to the `mixed` sheet's (h = -629784.557 J/kg). The kind is read by the validator and by
  nothing in the run, so solid hexane and water get the enthalpy of the fluid. This is the fault of A1 in X19's field. `nonconventional` also passes `admit`; there only F2's `amount_basis_mismatch` refuses it.
- **M3. The two crashes** of section 2. Neither alone is a reason to hold the merge: both are older than FIT-1 and give no number. They are here because 1.0 may not admit them, and they share M1's lines.

**Should fix**

- **S1. An amount in kg or segment-mol is `compiled`**, and only the run refuses it. Measured: `segment_mol` ends `policy_unsupported_on_route` (no nominal for `segment_molar_flow`), `kg` ends `records_not_delegable`.
  Typed, so not urgent; but no policy carries either kind, so no such run can end. Refuse at admission (spec C, last rule).
- **S2. Three tests are missing** (question 4): a group basis with `preset: null`, an attribute of the whole substream (`components: null`), and a fault in a definition that only a later connection uses.
- **S3. ADR 0062 has no amendment for the refusals**, though the FIT page, section 6, asks for one. FIT-2 adds it, Proposed, with the table of section 2 and R2 and R4 of section 3.
- **S4. Before a merge:** `evidence/FIT/<commit>/manifest.json` does not exist, and ADR 0068 Amendment FIT-1 is Proposed. I find its text right; accepting it is not mine to do.

**Notes**

- N1. A grid that no attribute uses is admitted and has no effect (measured, `VERIFIED`). Keep it: that is a meaning X19 can keep.
- N2. Two used definitions with one substream id and other component lists: admission says `compiled`, the compile refuses `carried_components_mismatch`. Typed, older than FIT; F4's "alike" does not hold there.
- N3. Outside FIT: a unit with an unconnected material port is `compiled` and ends `KeyError: 'outlet'` (`std/feed.py:134`). `compile_v2` called without admission still crashes on two definitions with one id; the public route refuses that first.

**Question 1, the rest.**

- *A valid document that is now refused:* one class, on purpose: a group basis in which every group is its component (F3 says so). For F1 none can exist, since the run unpacks exactly one substream.
  For F2 none with a `std.*` unit; a sheet of plugin units only, with rows for their own attribute, was not tried.
- *Is F0 enough?* No. I found 15 version 2 documents in the JSON files of `benchmarks`, `examples`, `tests`, `docs`, `src`, `schemas` and `evidence`. None but FIT's own three has a second substream, another kind, an attribute, a group basis, a grid or an unused definition.
  F0 shows that the corpus is not hit; it cannot show what the refusals do. The argument above does.
- *A29:* not looser. Every other document must still have no error. `solids.json` is new on this branch, and its two errors are demanded by place and kind, so it fails when one goes, a third comes, or the file goes.
  One limit: a second fault inside `growth_rate` would hide behind the first.
- *F6:* the new pattern and `PhaseId` agree on all of 154,705 generated strings. Testing the `phase_id` member only is right: after crash 1's refusal no such table can exist.

**Question 4, mutants** of `_definition_unbuilt` and `_materials_unbuilt`, against `tests/test_format_fit.py`:

| Mutant | Result |
| --- | --- |
| `> 1` to `> 2`; unused definitions refused too; group basis only without fast reactions; X18 to X19 | each fails (1, 2, 1, 3 tests) |
| group basis read as `preset == "apparent"` | **all 30 pass** |
| an attribute with `components: null` not refused | **all 30 pass** |
| only the first connection's definition read | **all 30 pass**; `tests/w3/test_w3s1_grammar.py` fails |

## 2. Work order FIT-2 (Sonnet)

No file below is in `COMPILER_MODULES`, so no `model_version` moves. `U` is the list of used definitions. All refusals are `construct_unavailable(<construct>, <foundation>)`.

**A. `units_v2/binding.py`.** New public `used_definitions(document)`: the definitions a material connection names, in document order. `_materials_unbuilt` reads it. Three more rules:

| Rule | When | Construct, foundation |
| --- | --- | --- |
| kind | a definition in `U` has one substream, of a kind other than `mixed` (with more than one, F1 alone) | `substream_kind:<definition>:<kind>`, X19 |
| ids | every definition in `U` has one substream, and their ids differ | once: `substream_ids:<id>+<id>...`, ids sorted, X19 |
| scope | a reaction's `scope` names a substream id that no definition in `U` has | once per set: `reaction_scope:<set>`, X19 |

The rule on scope goes with B: the validator takes a scope from an unused definition, and nothing in the run reads a scope. Measured on the W3 probe sheet with B and without this rule: the reaction runs in `mixed`, with no word.

**B. Crash 2, an unused definition: ignore it, without a notice.** `_material` (`v2_compiled_run.py:475-478`) loops over `used_definitions(document)` in place of all definitions; nothing else changes.
No notice: a component that no substream holds (`HO` in this sheet) gives none either, and a notice can be added later. It also repairs a dependence on order: an unused definition that stands first with fewer components makes a good sheet end `carried_components_mismatch` today (measured).

**C. Crash 1, an adsorbed phase: refuse at admission.** Cause: `material/model.py:2670` keeps the family and drops the qualifier, so the slot `SOLID(model=NE)` becomes `SOLID`. Do not repair that line here: it is in `COMPILER_MODULES`,
and a run also needs rules for which outlet takes the sorbent. That is the adsorption package's (`roadmap.md:179`).
In `application/confinement.py`: split the set that `with_confined` computes into `confined_ids(revision, records)`, and add `adsorbed_refusals(revision, records)`. For each id, sorted, that is confined and in a substream of `U`: `adsorbed_phase:<component>`, `design-lane`.
Two callers: `compiled_findings` (`v2_findings.py`, inside `if records is not None`; it serves `v2_admission` and the dynamic binder) and `_admitted_revision` (`v2_compiled_run.py:2521`, after `admit`).
For S1, the same function: a component of `U` whose record's `amount_basis` is not `mol` and that is not confined: `amount_basis:<component>:<basis>`, X19 for `kg`, X20 for `segment_mol`.

**Tests** (exact equality, `v2_admission` and `compile_v2` alike, as `_only` does; each fails on `4d22b90ef`, but for the controls and 6):

1. Definition `second` with id `other` on B: only `substream_ids:mixed+other`. Control: the same with id `mixed` compiles.
2. Definition `second` of kind `solid`, on B only: only `substream_kind:second:solid` (also S2's third test). `nonconventional`: that construct is among the refusals.
3. `test_f5_an_unused_definition_does_not_stop_the_compile`, for {one, two substreams} x {unused definition last; first, with `components: ["W"]`}: compiles, and `data_lock_sha256` equals the plain sheet's. Three of the four fail today.
4. In `test_w3s1_grammar.py`: an unused definition with substream `elsewhere`, and the scope `["elsewhere"]`: only `reaction_scope:rs`.
5. In `test_isotherm_admission.py`, `test_a27_confined_equals_...`: the outcome becomes `refused` with only `adsorbed_phase:S1`, from `compile_v2` and `compiled_errors` too; its `confined` equality stays. This is the one expectation that changes, and rightly: that document never ran.
   Control: `S1` only in an unused definition is admitted and runs.
6. S2's other two: `preset: null`; an attribute with `components: null`.
7. S1: component `H` with a `segment_mol` record: only `amount_basis:H:segment_mol`; with a `kg` record: only `amount_basis:H:kg` (no parameter set in the sheet; the feed's specification in `segment_molar_flow` and `mass_flow`).

**Evidence that the repairs are safe** (scratch copies). Without the `amount_basis` rule: F0 PASS, no row moved (run on a first version, which called `adsorbed_refusals` from `v2_admission` and `v2_dynamic` in place of `compiled_findings`); the F2, `f6` binding, template and admission, W3 grammar, dynamic document, `test_f8_v2_route`,
PrISMa and FIT tests pass, 896 in two runs, but for the one expectation of test 5; `fit.py --check` unchanged. With that rule: 181 of the FIT, PrISMa admission, `test_f2_revision_v2`, record admission and convention tests pass, and again only
test 5's fails. The agent still runs the package's wide set.

## 3. Rulings R1 to R4

**R1. What counts as an addition in 1.x. Accepted, with three changes.**
- *The format says:* an optional member whose absence means what it meant before, and whose default is never written out; a new value of a registered list; a refusal that is lifted. All else needs 2.0 (contract row C02).
- *Changed:* (1) The promise runs one way: a version reads what it and earlier versions wrote. An older 1.x may refuse a newer document (the schemas are closed), and a client checks a result with the schema of the version that wrote it.
  (2) "A refusal cannot be added" has one exception: the run never ended, or its number was wrong. Then it is a repair, with an ADR and a changelog line. Without this, a fault like M2 found after 1.0 could not be corrected. **Needs a decision:** the user's, with the deprecation ADR; I would accept it.
  (3) It does not hold for `mat-v1`'s grammar (R2).
- *Out of 1.0:* a promise about digits. *Later:* yes, this is the rule for it.
- *Falsifier:* a test over the stored 1.0.0 schemas and corpus: no property gone, `required` not longer, every old enum value kept, every document admitted then still admitted with the same `content_hash`, but for those that a repair under (2) names.

**R2. `mat-v1` is closed at 1.0. Accepted.**
- *The format says:* `/$defs/mat_v1` and every `$defs` member it reaches are frozen; the digest is `0a6c9295...d8b52a`, version 1.0.0. Measured: a new `$defs` member or a changed description does not move it, a changed `uid` pattern does; a quantity kind is outside it.
- *Out of 1.0:* named classes, an attribute over a set of substreams. *Later:* yes, as `mat-v2` beside it, with its own copies of the members it changes.
- *Price, not on the FIT page:* the `std.*` ports must then accept `mat-v2`, so their descriptors move. Old bundles report `extension_changed` and rerun as `compatible_reproduction`; the unit declaration does not hold `accepts`, so that alone moves no `model_version`.
- *Falsifier:* a test with the digest as a literal. Today's test (`test_f2_definitions.py:160`) compares with the generator, so an edit that also regenerates passes.

**R3. Which stream table a run gets. Accepted; the condition was too wide.**
- *The format says:* `stream-table-v1` when every used definition has one substream of kind `mixed`, the true basis, every component on `mol`, **and no attribute**. The draft left out the kind and the attribute, and version 1 would then drop a moment without a word. The document decides, never the reader.
- *Out of 1.0:* `stream-table-v2`. Until then a table of any other run is `construct_unavailable(stream_table:<what>, X18 or X19)`. With section 2 no such run exists, so this needs no code now.
- *Later:* yes. "Unchanged for good" becomes: version 1 grows only by R1.
- *Falsifier:* lift one refusal of section 2 in a test and ask for the table: anything but a typed refusal or a valid version 2 table breaks the rule.

**R4. What stays preview. Accepted; the list was incomplete.**
- *The format says:* preview, so its form may change in a minor version: the method set as an object, `overrides[].side`, `phase_assertion`, kinetics bodies other than `power_law`, **the derived-quantity `expression`, the content of a section, the record type `assay`** (ADR 0062 D13, ADR 0061 D14; these three were missing), and `segment_types`.
- *Not preview but refused:* more than one substream, the kinds `solid` and `nonconventional`, attributes, group bases. Their form is frozen by R2; their meaning is open until the refusal is lifted.
- *The rule that makes it safe:* no admitted document holds a preview construct. For `segment_types` this needs S1.
- *Later:* yes, each leaves the list by an ADR. *Falsifier:* one document per entry, each refused typed by `v2_admission`.

## 4. What I checked, and what not

- Of about 60 statements on the FIT page I checked 18 against code, schema or a run: A2, A4, D1, D3, D9, P2's molar mass, V1, V2, U1, F1 to F6, the 29 definitions, `COMPILER_MODULES`, and ADR 0067 D5 behind R2. All hold, except the two gaps in R3 and R4. Of about 12 in `FIT_DECISIONS.md`, 7; open items 1 and 2 are reproduced.
- Not checked: A1's factor 2.41, A3's 11 variables and 10 rows, the three sentences for X27, sections 4 and 7, the wide run of 9081 tests, `ruff`, `mypy`, `codehealth`, CI.
- Not tried: a plugin method with a second solid or a confined fluid model (from reading, the same line `model.py:2670` would fail); ions on the true basis; a whole dynamic run with a sorbent.
