# REL070-REV: review of the 0.7 release checks before K3

Design lane, `reviewer`, 2026-12-23. Object: `git diff 4935f8ece..0b05fe389`. Brief: `docs/briefs/REL070-REV.md`.
Specification: `docs/briefs/REL070-line-0.7.md` (as amended 2026-12-23), L07-SPEC1 sections 2 to 4. Not a sign-off;
`reviewed` is not set. Probes and logs: `~/.cache/line07/rel070rev/` (one core, thread pins 1). Every fault below was
planted in a scratch process or a scratch worktree, since removed; none exists at 0b05fe389.

## Verdict

**K3 may follow after three small must-fixes.** Two of the seven new items still pass when the thing they name is broken
(`L07-EQUIV`, `VS1-AUDIT`), and one of the 29 phrases is false. `WHEEL-X17` is sound: it failed on two real broken
products. A-15, R-1134 and the V17 record test say what their originals say.

## Must fix

**M1. `L07-EQUIV` passes when step 2 compares a run with itself.** `scripts/f6_equivalence.py:1044` (`_eq3`) reads
only `step2.equivalent`. Fault: `methods.compose` gives zero shifts on `ELEMENTAL-ref-v1` (the second convention has no
effect; Wilson still refuses). `--check` prints EQ-1 to EQ-4 PASS, `equivalence check: PASS`, exit 0, while all four
step-2 cases have `non_vacuous: False`, `control_fails: [False, False]`, largest shift 0 W (`eq2.log`). The item then
states "the second step holds for 4 of 4" about nothing. *Correction:* in `_eq3` a registered case counts only when
`equivalent is True`, `non_vacuous is True` and `control_fails == [True, True]`; one flipped-record test per clause.
The committed record holds all three for the four cases, so the present product still passes. (CI's
`test_11_th_v1_step2_shift_is_p2s` and the TH-C2 test would see this fault; TH-C1's and TH-R1's step 2 run live only here.)

**M2. `VS1-AUDIT` passes when no audit row was evaluated.** `scripts/vs1_audit_preflight.py:120` counts a
certificate with any row. Fault: the verifier receives an empty phase report. Both registered certificates are then
`UNVERIFIED`, all 20 audit rows are `unsupported`, and the script prints `PASS: 2 v2 certificates audited`, exit 0
(`vs1a.log`). *Correction:* `unaudited` counts a registered case only when its default status is `VERIFIED` and at least
one `audit.rediscovery.*` row is `pass`. Today F5 has 2 and FB-04 has 3 (`vs1.log`). RP 6.11's rule that an
`unsupported` row is listed and is no STOP stays as it is; this only defines "audited".

**M3. Phrase 14 is false.** `release/lines/0.7.json:168`, `docs/briefs/REL070-notes-draft.md:224`: "the thermal.* units
do not discover phases; **only the std.* units do**". The `syn001.*` and `c1.*` units find their liquid and vapour phases
too (T03's controller). Shown on `m02/C1-FLASH-F1-M02-v1` (version 1, `c1.tp_flash`, no `phase_assertion`): `VERIFIED`
with vapour and liquid outlets as registered, and `VERIFIED` with a dormant liquid outlet at 400 K and 1 MPa, only the
specification values changed (`v1phases.py`). *Correction:* "the thermal.* units take declared stream phases and do not
discover them", as `docs-site/guide/limitations.md:54` says, in both files.

## Should fix

- **S1. `L07-LINE` leaves out one frozen slot.** `release/lines/0.7.json:552`. FR.1 asks for rows 1, 2 and 7 (templates),
  and row 7 is confirmed (`docs/reviews/F6-review.md:92`); `test_preview_slots.py` has no row 7. If the template tests were
  skipped or removed, the item would still say L07-7 holds. Add
  `tests/f6/test_templates.py::test_the_schema_closes_the_template_slot=6` and
  `::test_a_two_level_template_flattens_to_the_hand_written_document=1`, after reading both counts in the CI junit files.
- **S2. `VS1-AUDIT` leaves no audit rows in the record.** `release/lines/0.7.json:614` has no `--json`, which RP 6.11's
  command has; the record then holds one summary line, though D-6 calls the item "the run of record". `$RC_OUT/<file>`
  does not substitute (`release_rc.py:460`), so give the script an `--rc DIR` option as `junit-cases` has.
- **S3. The notes cite `v17-c3` alone.** Draft `:167`. The registration's "Watch for" names "`v17-c3` cited without
  `v17-c1` and `v17-c2`" (`docs/derivations/V17-c3-registration.md:622`). Add L12's sentence: v17-c1 19/30 (failed),
  v17-c2 25/30 (met).
- **S4. L12's evidence does not hold all its numbers.** `benchmarks/t08/support_envelope.yaml:669`. The verdict on
  `v17-c3` gives 24 and 19 of 27 for the earlier campaigns, not 25/30 and 19/30. Those are in
  `docs/reviews/T07-verdicts.md:32` and `:44`, which this diff removed as evidence. List both documents. The numbers are right.
- **S5. "E-F5-3 and E-F5-5 are met in part"** (draft `:125`). The manifest records both as `fail` (E-F5-5 "not met as
  recorded") and ADR 0064 Amendment 10-2 says "Not met in 0.7". Write: "are not met; three of their items are open and
  moved to 0.8". The two recorded misses of `evidence/STAB1/633ac45a...` (STAB1.A12, E-VS1-10.7-ambiguous) are nowhere in the draft.
- **S6. "The built-in methods agree within 2.7e-9 J/mol"** (draft `:106`). ADR 0063 F4R-4 says the *registered pairs*
  agree: `cubic.pr-v1` with `composed.pr-c1-v1`, `composed.iapws95-v1` with `composed.coolprop-heos-v1`.
  `composed.wilson-ig-v2` is in neither pair. Write "the two registered pairs of built-in methods".
- **S7. The adsorbed phase** (draft `:147`). "A gas can be flashed" omits the limit that its own page and manifest state:
  no test runs it through a `std.flash`; the compiled route was exercised through one `std.heater`, without a certificate.
- **S8. RP section 10 asks for each new package with its manifest.** The entry names no manifest for F6GAP, F6WO6, RR,
  V17C3, CH07, POL, PERF and PERF-VCM; D-8 of the note promises the last four.

## Notes

- **S-8** compares the wheel's table with the checkout's, not with a reference. With the temperatures of S1 and S2 swapped in both,
  `stream_table_problems` returns no problem. WA-1's reason ("S-2 judges the same state") covers the state, not the
  table; `tests/test_st_v2.py` covers the table in CI. Acceptable for a wheel item.
- **A-15** says `gates.V17.documents` names `v17-c2` "for the lines 0.3 to 0.6"; `0.3.json` has no `gates`, so this holds
  for 0.4 to 0.6. The scope of a `V17 carry` row (links, served digest) does not hold the campaign's name, so no script
  notices a row that names the wrong one: the verdict must read it. Of A-15's clauses only (iii) has a test.
- **EQ-1** does not compare the corpus digest that G4.1 names (`7dd98273...`). It is equal now.
- **X17.B1** (reported, not gated) measured up to 31 % on the thermal conductivity of polar gases against CoolProp. A user
  of `transport=True` would want that number; the draft gives none.
- When a `WHEEL-X17` check fails, several of its controls fail too, because they ask for an exact set. Read `x17.packaged_*` and `x17.unpackaged_refused` first.

## Rulings

- **(a) WB-2:** the bound is right, its reading of "audited" is too weak: M2. **WB-3:** accepted. **WB-4:** accepted; without it an empty `controls` would pass.
- **(b)** Yes, `--check` must judge step 2's `control_fails` and `non_vacuous`: M1. They are already computed in the
  live run, and no tolerance or case changes.
- **(c) WA-3:** the transport refusal may lack `detail.foundation` at 0.7.0. ADR 0068 A5 fixes the code and the message, and the
  message names `unassigned`. The clause belonged to the refusal that A1 to A4 removed. S-8 stays as built. For
  0.8: other `construct_unavailable` refusals (`application/admission.py:246`) carry `construct` and `foundation`; make this one alike.

## What was attacked

| Check | Wrong product | Result |
| --- | --- | --- |
| `WHEEL-X17` | X17's M1 put back in `stream_transport.py` | FAIL, `x17.unpackaged_refused` |
| `WHEEL-X17` | `x17-transport-v1.json` undeclared in `pyproject.toml` | FAIL, WX-3 and WX-4 (`wheel.built` passes) |
| `L07-EQUIV` | convention ignored for all methods | FAIL, EQ-3 (Wilson cases gained) |
| `L07-EQUIV` | convention without effect where it is served | **PASS** (M1) |
| `VS1-AUDIT` | empty phase report | **PASS** (M2) |
| TB.2 | assertion as an object on a connection | found; `changeset.json`, which the wheel item reads, equals the revision |
| V17 record | one run with D_14 | that run is listed |
| S-8 (judge function only) | S1 and S2 temperatures swapped in both trees | no problem (note above) |

The registered counts of `L07-TURBINE` and `L07-LINE` equal the collected ones (34 test functions).

## Statements checked

- Line file: 12 of 29 phrases against the tree (the new or changed ones, 3, 13, 14, 17, 20 to 27; one false) and 28 and 29.
  The other 15 are 0.6's strings; I did not re-check them.
- A-15, R-1134, D-3 and L12: about 20 of 20. Digests recounted from the 93 `run.json` files; 21 links; b = 13.
- Notes draft: about 60 of about 80 outside the phrases. TB.3's and G4.5's sentences are word for word; each phrase stands once.
- Undecided: "two heaters in series" (draft, controllers; the finding says "the sheet case ... in series").

## Not examined

The full `slice_e2e.py` runs and the wheel items on the unbroken head (run by others); Windows and macOS; the junit reader (`release_rc.py`),
reviewed at 0.6; the claims on VR, templates' depth and run evidence in the notes beyond their manifests; any gate verdict.
