# REL070-L1: the 0.7 line file, design-lane fields

**Status:** final for the 0.7.0 cut once section 9's build work is done, 2026-12-23. **Lane:** design (`specifier`), RP
§13 (1), one pass. **Brief:** `docs/briefs/REL070-L1.md`. **File:** `release/lines/0.7.json`. **Authority:** RP
(`docs/derivations/release-procedure.md`) §3.1 to §3.7, §4.4, §6.1, §6.7, §6.11, §10, §13 and amendments A-3, A-10,
A-12, A-13, A-14; ADR 0055; R-1070 (ADR 0057 Amendment 3). Precedent: `docs/briefs/REL060-line-0.6.md`.
**Measured at** `wp/REL070` 6ab5da13a to 3fbc32803 (docs commits only between them), host SMM-TR09, one core.

This note changes no RP text, ADR or frozen interface. It **proposes** one RP amendment, A-15 (section 4). Until A-15 is
applied, RP §4.4 (:312) still names `v17-c2` and disagrees with the user's rule for 0.7.0; it is a precondition of K3.

## 1. What the line file establishes

| Field | 0.7 | Against 0.6 | Lane |
| --- | --- | --- | --- |
| `claimed`, `not_claimed`, `clause` | V11 to V20, W21 to W26, X31; W27; same grammar | equal | design (D-1) |
| `gates[*].tests`, `.rc`, `.criteria` | 0.6's, all seventeen gates | equal | design (D-2) |
| `gates.V17.documents` | `v17-c3`'s records, verdict and registration, and the c2 description files | changed | design (D-3) |
| `rc_items` | 0.6's eleven (`WHEEL-F2`'s text corrected) and seven new | changed | design (D-4 to D-6) |
| `changelog_what_it_is_not` | 29 phrases | changed | design (D-7) |
| `rc_steps` 1 to 17, `rc_last_step` 18 | 0.6's | equal | design |
| `acceptances`, `frank_items`, `rejudge_waits`, `links_item`, `specification_texts` | 0.6's | equal | carried |
| `name`, `covers`, `envelope_id`, `evidence_package`, `verdict_document`, `rc_record`, `packages`, `required_adrs` | section 3 | changed | build (proposals, D-8) |

## 2. `changed`, exactly (RP §3.2)

Eleven names: 0.6's ten and `gates` (for `V17.documents` alone). Computed and compared, section 8.

## 3. Decisions

**D-1. The claim set is 0.6's.** A new gate needs criteria in an RP amendment, a clause that parses it and the user's
re-dated `Claim set` row (RP §3.6 item 1, §3.7). F4, F5, F6, F8 and the X items ship as 0.4 to 0.6 shipped theirs:
under the inherited claim set, each evidenced by its manifest and step 1, and listed in the notes (RP §10). The 0.7 line
acceptance is judged by items (D-5), not by a gate. No claim-set question goes to the user.

**D-2. No criterion changes in the line file.** All seventeen `criteria` lists equal 0.6's (measured). What V17 (a) is
judged against changes only through A-15, which amends RP §4.4, already the first criteria path of every gate.

**D-3. G17 and the V17 record (question 1).**
- *Facts.* G17 is MET on `v17-c3`: 27 of 30, one-sided 95 % lower bound 0.761402, threshold 24, four zero terms 0 and
  established (`docs/reviews/V17C3-G17-verdict.md:13`; `docs/LINE07_DECISIONS.md:857`). All 33 `run.json` record the
  served digest `de241b22b436…` (`sha256.tool_descriptions`). That is the registered digest of link c_13, R-1076
  (`scripts/m07a_rc.py` `LINKS`). `LINKS` now has 21 links; c_14 to c_21 are R-1077, R-1078, R-1079, R-1081, R-1109,
  PRISMA-A2, R-1101 and F5-A11 (R-1131). (Corrected by the orchestrator, 2026-12-23: this note first said 20 links.)
- *Consequence.* 0.7.0 does not carry `v17-c2`. It does carry `v17-c3`, taken on 0.6.0's product, across eight links.
  The carry is therefore not gone, and `frank_items`, `links_item` and `rejudge_waits` keep `V17 carry`. The present
  row (`release/acceptances.md:32`) names `v17-c2` and thirteen links; it lapses and must be **replaced**, which is the
  user's answer (section 10).
- *Fields.* `gates.V17.documents` only. `tests/fixtures/t08/v17_c2_descriptions` stays: it is the end of the surface
  chain, D_0 (R-133), which `tests/test_t08_w2_surface_digest.py:199` reads. It is no longer agent evidence.
- *L12 must quote `v17-c3`* (audit D9 confirmed). L12 (`benchmarks/t08/support_envelope.yaml`) gives lower bound 0.681,
  T09 0/6 and T10 1/3, with `docs/reviews/T07-verdicts.md` as evidence. The envelope would then state limits of a record
  the release does not carry. Text: "Agent evidence: campaign v17-c3 on the 0.6.0 product, one pinned model and
  configuration, MCP only, not out of sample: 27 of 30 (lower 95 % bound 0.761); T09 1/3, T10 2/3; no agent has used the
  operations 0.7 adds. Earlier campaigns: v17-c1 19/30 (failed), v17-c2 25/30 (met)." Its evidence: `doc:docs/reviews/V17C3-G17-verdict.md`.
  The registration forbids citing `v17-c3` without the other two (`docs/derivations/V17-c3-registration.md:622`). L12's
  clause "INJ-4 never exposed" is kept only if the build lane finds it in `v17-c3`'s records; its verdict document does not name INJ-4 (searched), the records were not searched.

**D-4. The wheel (question 2).** RP §3.6 item 4 asks for an item when a release ships package data beyond the previous
one's. New since `v0.6.0` (`git diff --name-status`): schemas `expression`, `model-manifest-v2`, `unit-declaration`;
built-in descriptors `methods.json`, `phase.json`, `std.json`, `units.json`; `_data/benchmarks/s05/components.yaml`;
`_data/benchmarks/x17/x17-transport-v1.json`; `fit_record.md`; one PyMRM variant. Step 3 proves that *declared* files
are in the wheel. `WHEEL-F1-F3` compares `registry_sha256`, so it covers the four descriptor files unchanged. Neither
can see a file that is read but not declared, and that defect occurred twice: the installed wheel could not run FB-04
(`docs/F8_DECISIONS.md:1164`), and `transport=True` raised `FileNotFoundError` (`docs/LINE07_DECISIONS.md`, 2026-12-17
21:26Z, X17 review M1). REL060-line-0.6 D-5 also promised an item with the first `src/` writer of a v2 bundle.

- `WHEEL-V2-TURBINE`: `scripts/slice_e2e.py` (S-1 to S-8 of `docs/derivations/LINE07-slice.md` §5). **Measured now: exit
  1, 7 of 8, 161 s.** S-1 to S-7 pass. S-8 fails on one stale expectation: it still expects `get_stream_table` of a v2 run
  to be refused, and ADR 0068's amendment of 2026-12-23 (:292) serves it. Build-lane fix, section 9 W-1. Until then the
  item fails, visibly.
- `WHEEL-V2-DECANTER`: the same script with `--case x08-decanter` (X08.A25). **Measured: PASS 2/2, 33 s.**
- `WHEEL-X17`: `scripts/wheel_data_check.py --commit $C --x17`, to be built (`--x17` is refused today, exit 2). States,
  assertions and controls amended 2026-12-23 (Q-3). Two states; both documents are built in the checkout and read by both
  probes as data. Each side solves each and calls `get_stream_table(transport=True)`:
  - **State (a)**: `m02/C1-FLASH-F1-M02-v1` changed as `vapour_bundle` does (`tests/x17/test_x17_exposure.py:108`):
    components declared CH4, NH3, H2, Ar, N2; every pressure 1.0e6 Pa; the temperature of S2 and S3 240 K (S1 stays at
    673.15 K). Its records and the `x17-transport-v1` set are package data, so the wheel must answer as the checkout does.
    S1 and S2 are one VAPOR phase each, S3 one LIQUID phase.
  - **State (b)**: `g8/SYN-001-T06-NET02`, unchanged: 2 VAPOR and 6 LIQUID phases, 3 component pairs. Its record file
    `benchmarks/syn001/components.yaml` is not package data, the class in which M1 failed. There an installed package
    refuses by design (DECISION X17-FIX-1, `docs/X17_DECISIONS.md`), so its answer differs from the checkout's.
  - *The part* of a state on a side is the list `[stream id, phase id, transport]` over every listed phase, in document
    order, of a table that is whole (not truncated) and `VERIFIED`. A side that raises, or answers with an error, has no
    part, and every assertion that reads that part fails.
  - **WX-1** the wheel is built as in WV-1. **WX-2** the two probes run as in WV-2, with CoolProp made unimportable on
    both sides before the first `openflowsheet` import, and each probe records that `import CoolProp` failed: the
    optional extra would otherwise answer S3 in the checkout only.
  - **WX-3**, state (a): the canonical JSON of the two parts is equal, as strings (no float comparison, so no tolerance).
  - **WX-4**, state (a), each side: `mu`, `lambda` and all 10 `D_ms` cells (5 components) of S1 and of S2 are numbers,
    finite and above zero: 24 numbers, so an empty answer cannot pass.
  - **WX-5**, state (a), each side: in S3 `mu` and `lambda` are refused `dependency_missing` with `id`
    `transport.coolprop-v1`, `extra` `coolprop`, and all 10 `D_ms` cells `property_not_provided` with `provider`
    `pr-c1-v1`, `property` `D_ms@LIQUID`.
  - **WX-6**, state (b): the canonical JSON of the wheel's part equals, as a string, that of the checkout's part in which
    each cell that ADR 0068 X17-A3 routes to a source is replaced by `data_unavailable` with `params` `{"sha": <sha>}`
    (a `D_ms` cell keeps its `pair`). These are `mu` and `lambda` of all 8 phases and `D_ms` of the 2 VAPOR phases, 22
    cells. The other 18, `D_ms` of the 6 LIQUID phases, stay the checkout's `property_not_provided` (`syn001`,
    `D_ms@LIQUID`). The phase counts 2 and 6 are asserted. `<sha>` is the SHA-256 of component `A` (the first in provider
    order) of that file in `src/openflowsheet/records/legacy_index.json` at C, read by `git show`, never from the wheel's
    answer; at 390fc6f7d it is `03a4bfc4f7534c756f4d5ebc7404eb40de63e139ab4de83c817e6cc9ca7c283e`.
  - Controls, each failing exactly the assertions named: (1) the installed `x17-transport-v1.json` deleted before the
    wheel's probe (WX-3, WX-4); (2) one number of the wheel's part altered by one unit in the last place (WX-3); (3) every
    number set to null on both sides (WX-4); (4) the wheel's answer for state (b) replaced by a raised
    `FileNotFoundError`, which is what M1 gave (WX-6).
  - **Measured** at 390fc6f7d by a scratch driver, with the wheel of `scripts/t08_dist.py` in a fresh venv
    (`requirements.lock`, then `--no-deps`) against the checkout: WX-3 to WX-6 met; the four controls fail exactly as
    listed. The checkout's own answer given as the wheel's also fails WX-6, so a probe that read the checkout is caught.
  - *What was wrong.* This row put WX-3 to WX-5 on state (b) without running it. The checkout itself gives no number there
    (SYN-001's fictitious components carry no critical constants), so WX-4 could not pass; and WX-3 demanded the
    checkout's answer where the product is specified to refuse. All 50 `g8` cases use that same record file, so Q-3's
    default, another `g8` case, could not have met it either.
  - *Why this is not a relaxation.* No assertion is dropped and no tolerance enters. WX-3 is unchanged and now runs where
    it can hold. WX-4 and WX-5 go from "at least one" to every cell. State (b) stays, with an exact expected answer for
    all 40 cells taken from the ADR, the decision and the committed index: M1's path, which no check ran on a real wheel.
- Not added: an item for the Seider case. `slice_e2e.py --case w3-seider-vcm` appends to `evidence/W3/` in the tree
  (its docstring), so it would make C's tree dirty; `L07-LINE` reads the case from CI. PrISMa and X11 need no item: no
  package data beyond the registry's and one description file (step 3).
- `WHEEL-F2`, text only: N is refused `construct_unavailable(specification_target:legacy, design-lane)`. The script has
  expected this since F8 CI1-3 and F6WO6-11 (`scripts/wheel_data_check.py:140`); 0.6's text named the old string. State,
  route and exactness are unchanged: it is still one typed refusal compared as a string. Nothing is relaxed.
- Kept unchanged: the other ten items, `F2-THREE-OS` included (its 56 + 1 cases passed on four legs in run 51290307404).

**D-5. The line acceptance at C (question 3).** Three items; two read the push run that step 1 judged and cost no CI.

| Line item | At C | Why |
| --- | --- | --- |
| L07-1 ADRs Accepted | `required_adrs`, step 18 item 7 | no new check |
| L07-2 Seider | `L07-LINE`: the case runs, `test_vcm_a13_table_2_7`, the negative control A17 | step 1 proves "no failure", not "ran": a skip would pass it |
| L07-3 turbine | `L07-TURBINE`: the whole of `test_fb04_verified.py` on **four** legs; `WHEEL-V2-TURBINE` | TB.1 asks for four legs, not skipped |
| L07-4 decanter | `L07-LINE`: X08.A22, A23; `WHEEL-V2-DECANTER` | as L07-2 |
| L07-5 matrix | `L07-LINE`: `test_coverage_matrix_check_on_the_builtin_registry`, one mutation control, E-F6-9 [gen] | that test is `coverage_matrix.py --check` at C on both Linux legs; no separate local run. Run here: clean, 168 triples, 61 admitted, 56 cases VERIFIED, 107 refused |
| L07-6 equivalence | `L07-EQUIV`, live | the tests judge the *committed* record; G4.5 asks for the RC head. Run here, 47 s: corpus 87, compared 9, skipped 0, pending 78, step 1 equivalent 8, step 2 4 |
| L07-7 preview slots | `L07-LINE`: the seven functions of `test_preview_slots.py`, 18 cases (FR.1, FR.2), and for FR.1's row 7 (templates) `test_the_schema_closes_the_template_slot=6` and `test_a_two_level_template_flattens_to_the_hand_written_document=1` of `tests/f6/test_templates.py` | `LINE07_DECISIONS.md:6284`; row 7 was missing here and the review asked for it (S1) |
| G17 | `gates.V17` with A-15 | D-3 |

The counts after `=` were measured in run 51290307404 (27f273dd9): equal on every named leg, none skipped. A changed
count at C fails TO-3 and is a design-lane edit. TB.2 ("a test reads both") has no test yet: I searched `tests/` and
`scripts/` for `phase_assertion` and `phase_capability` and found no reader of `benchmarks/f5/fb04/revision.json`. The
item therefore names `test_tb_2_no_phase_is_declared=1`, to be written (W-3), and fails until it exists.

`L07-EQUIV` runs `scripts/f6_equivalence.py --check` in the coolprop environment (TH-C2 is skipped without CoolProp).
Without `--write` the script exits 0 whatever it finds, so `--check` is to be built. It exits 0 if and only if:
**EQ-1** corpus 87, compared 9, pending 78, skipped 0, and the nine ids and `document_sha256` are the frozen ones;
**EQ-2** step 1: `equivalent` 8, `legacy_refused` exactly {GP-M2}, `not_equivalent` 0, `refused` 0; **EQ-3** step 2
equivalent for exactly TH-C1, TH-C2, TH-R1, TH-V1, and in each of the four `non_vacuous` is true and `control_fails` is
`[true, true]`; **EQ-4** each control in `controls` has `fails: true`; **EQ-5** a last
line `equivalence check: PASS|FAIL`, exit 1 on any miss. Its test shows a FAIL for one flipped record per EQ-1 to EQ-4.
The numerical criterion inside `equivalent` is the script's registered one, unchanged; no tolerance is added here.
EQ-3's second clause was added 2026-12-23 because the review asked for it (M1): without it the check passed on a product
whose second convention shifts nothing, so that step 2 compared a run with itself.

**D-6. The RC preflight (question 6): an item, not a step.** RP §6.1 fixes steps 1 to 18, and a new step is an RP
amendment. RP §6.11 requires the audit once per candidate at C, but nothing in the manifest or the gate would notice
that it was skipped. As `VS1-AUDIT` it is a record under RP.S13. The early run before the local full gate stays, because
a failure found there costs least; the item is the run of record. Measured: PASS, 2 certificates, 20 rows, 0 fail, 41 s.
The two certificates are the registered cases; the corpus issues none (as §6.11 says). The script would also print PASS
over 0 certificates, so W-4 adds the lower bound that the item's text states. Two changes of 2026-12-23, both asked for by
the review. M2: a registered case counts as audited only if its certificate is `VERIFIED` by default and at least one
`audit.rediscovery.*` row is `pass`; before, 20 `unsupported` rows on two `UNVERIFIED` certificates passed. RP §6.11's rule
that an `unsupported` row is listed and is no STOP is unchanged. S2: the command passes `--rc $RC_OUT`, and the script
writes every audit row to `step17/VS1-AUDIT/vs1-audit.json` of the record; before, the record held the summary line only.

**D-7. The phrases.** 29. A phrase states a limit of the whole release that a reader would otherwise assume away; a
number, or a limit of one package, is plain notes text (section 5). Phrases 1, 2, 4 to 12, 15, 16, 18, 19, 28 and 29 are 0.6's.

| # | Change | Why |
| --- | --- | --- |
| 3 | the turbine case joins v2 lowering | `L07-TURBINE` reads Windows and macOS |
| 13 | restated | a second liquid exists now, for `cubic.pr-v1`; the old text would read as a release-wide limit |
| 14 | "the thermal.* units take declared stream phases and do not discover them" | phase discovery exists now for the `std.*` units, so the old text would read as a release-wide limit. The first restatement ended "only the std.* units do", which is false: the `syn001.*` and `c1.*` units find theirs too. The review asked for this text (M3) |
| 17 | 0.7.0 | RP Q-14 |
| 20, 21, 22 | new, in place of "solve only on the legacy route" (false now) | every `std.*` manifest is `steady`; no such units in `registry/builtin/std.json`; `docs-site/guide/limitations.md`, "Optimisation of ... `std.*` units" |
| (0.6's 21) | dropped | false: the decanter solve reads its records from the project (X08.A22) |
| 23 | restated | X01-SEL: plugin units and methods are selectable on `h_mass` (`docs-site/guide/plugins.md:15`, `:279`) |
| 24 | new, in place of 0.6's 23 (false now) | F4R-4, card `ofs-line07-f4-adr-review` A |
| 25 | new, in place of 0.6's 24 (false now) | REL070N-F2; F6 review ruling 9 |
| 26 | new | L07-SPEC1 §3.2, O-FR-1: the reading of "frozen" is disclosed |
| 27 | new | D-3 |

**D-8. Build-lane fields, proposed.** `name` `v0.7-gate-v1`; `covers` 0.7.0 and its b/rc forms; `envelope_id`
`v0.7-envelope-1`; `REL070` and its documents. `packages`: 0.6's 28 plus E0, F4, F5, F6, F6GAP, F6WO6, PrISMa, RR, STAB1,
V17C3, VR, W3, X08, X09, X10g, X11, X17; each has a `tested` manifest. Left out: CH07, POL and PERF, which claim nothing of
the product's results (as 0.5 and 0.6 left out S13 to S19), and `PERF-VCM`, whose id the line schema refuses (`^[A-Z][A-Za-z0-9]*$`); the
notes still list all four with their manifests (RP §10). `required_adrs`: 0.6's 36 plus 0063, 0064, 0065, 0080, 0081 (new)
and 0025, 0059, 0068 (amended since `v0.6.0`, the rule of REL060-line-0.6 D-7). `adr_problems`: none. **0079 is left out:** it is Proposed.

## 4. Proposed RP amendment A-15 (text only; not applied)

> **A-15 (§4.4; the V17 record of a line).** §4.4's first sentence is replaced by: "The **V17 record** of a line is the
> agent campaign whose run directory `gates.V17.documents` names: `v17-c2` for the lines 0.4 to 0.6, `v17-c3` for 0.7
> (0.3 carried `v17-c2` too; its line file has no `gates`). Its
> **base** b is the index of the link whose registered digest D_b every judged run of the campaign recorded as its served
> tool descriptions: b = 13 for `v17-c3` (R-1076), and b = 0 for `v17-c2`, whose runs recorded `6d13e13d…`, the digest that the chain's last row `(3,None)` reaches from D_0 (R-133, R-137). The record's evidence carries to C if and
> only if (i) its verdict document says G17 is MET, (ii) step 8 (`scripts/m07a_rc.py surface`) passes at C with `LINKS`
> unchanged, and (iii) every judged run recorded D_b (for `v17-c2`, that last row's digest)." In the sentence on the `V17 carry` row, "it names the register entry
> of every link" is kept, and gains "and the campaign it carries, with the links after b that no agent has seen". Where the
> alpha spec §5.4 (V17 (a)) and T08 §4.7 say `v17-c2`, the line's V17 record is read. An instance is added: "At 0.7.0,
> n = 21 and b = 13: `v17-c3` carries across c_14 to c_21." Unchanged: the chain and its rows down to `(3,None)`, RP.S14,
> §8.2's extractors, T08.B50's surface comparison (which runs over c_1 to c_n), and the threshold of G17.

(Corrected 2026-12-23 at the review's request, `docs/reviews/REL070-prep-review.md`, Notes: the text said "0.3 to 0.6",
but `release/lines/0.3.json` has no `gates`. That 0.3.0 carried `v17-c2` is in `docs/reviews/V03-verdicts.md`, row V17.)

Why: the user, 2026-11-29 (`docs/LINE07_RULES.md`): 0.7.0 never carries `v17-c2` again. Read literally, §4.4 would have
the verdict judge exactly that. It is stricter than the old text: (i) and (iii) were not written. Affected: V13, V17,
the `V17 carry` row; no assertion number changes. Migration: none for 0.3 to 0.6 (same record, b = 0). Evidence: W-2.
If c_14 on had been judged to change what an agent does, the alternative is a campaign `v17-c4` at C (billed; the user's).

## 5. Plain notes text, not phrases

These must stand in the 0.7.0 entry: E-F5-2 not met (75 of 82) and E-F5-3, -5 partly, with the three items moved to 0.8
(card `ofs-line07-f5-adr-am10` A); the F6 amendments' limits (card `ofs-line07-f6-adr`): the second start is not recorded,
the scaling exponent against 1.3, F6-SATB-4 and -5, no transport in a `std.*` stream table (ADR 0068 A5), no legacy
family closed; F6 review ruling 9's limits; the trace-flow check (F6-FIX M1); X17 Q1; the `wilson-ig-v2` hash; G4.5's and
TB.3's allowed sentences, word for word; the preview slots by name; replay of a v2 bundle across architectures is not judged at C.
**The draft has errors to fix:** it says the iteration exponent is 1.261, the F6 manifest says 1.254; it says the stream table
refuses `std.*` runs, which ADR 0068's amendment ended; its PENDING on REL070N-F1 and L07-6 are closed.

## 6. Questions 4 and 5

- **"Frozen" (question 4).** At 0.7.0 it means registered: the ADR states the shape, a fixture pins it, a change needs an
  amendment (L07-SPEC1 §3.2). Phrase 26 states it, `L07-LINE` checks it. **No field pins the registered schema bytes**, and
  none should: the byte-level freeze is the 0.9 rehearsal's. `WHEEL-F1-F3` compares wheel with C, not with a pin.
- **Compiled kernels (question 5).** None ship. `pyproject.toml` builds with `setuptools.build_meta` and no extension;
  `src/` tracks no C, C++ or Cython file; ADR 0079 is Proposed (:3). The wheel stays pure Python, and no wheel, platform or
  licence row changes: the extras and locks are unchanged since `v0.6.0`.

**What 0.6.0 taught.** Its first C stopped at step 14 and `E01-G6-nlp`, and a second candidate followed from K3'
(`docs/REL060_DECISIONS.md:98`, `:145`). The remedy was a re-take at K3, which is procedure, so no line field follows. Two
lessons do apply: run every item command before K3 (done here for four of seven; it found S-8), and run step 17 after step 1 and `ci`, since three items read them.

## 7. What this does not establish

- No verdict on any gate, and no lapse: predictions only (section 10). That A-15 is accepted: it is a proposal.
- That `WHEEL-X17`, `--check` of the equivalence script or the TB.2 test exist: they do not. `WHEEL-X17`'s two states were
  run once, by a scratch driver at 390fc6f7d (D-4), not by the item and not at C.
- By `WHEEL-X17`: that a transport number is right (`tests/x17` judges state (a)'s cells in the checkout; the item carries
  that to the wheel by equality only); any CoolProp-served cell on the wheel; the other record files that are not package
  data (l01, s07, x08, s10's verification records), which take state (b)'s branch but are not run.
- That an agent works on 0.7's surface. That anything but the named cases passes on Windows or macOS at C.
- Validation against a plant or an experiment, by any item. Measurements here are at 6ab5da13a to 3fbc32803, not at C.

## 8. The loader's check

A scratch driver as in REL060-line-0.6 §7 (`release_gate.load_line("0.7", read)`, `tree_problems`, the computed
`changed`, the phrase rules, `v0_2_gate.adr_problems`), through `~/.cache/line07/light.sh`:

    changed == computed: True 11
    phrases 29 distinct True substring pairs []
    line_release 0.7.0 evidence_package REL070
    RP.L01-L11: PASS
    gates that differ ['V17'] criteria equal True
    adr_problems []

RP.L05 and RP.L08 passed too, read at the worktree's paths; P4 re-reads them at K3.

## 9. Build-lane work before K3

| # | File | Check |
| --- | --- | --- |
| W-1 | `scripts/slice_e2e.py` S-8 (:1039 to :1092): the table of a v2 run is served, and `transport=True` is refused `construct_unavailable(stream_table:transport, unassigned)` (ADR 0068 A5); every other refusal unchanged; the move logged with that reason | `python scripts/slice_e2e.py` prints `SUMMARY slice_e2e PASS 8/8` |
| W-2 | RP A-15 and its register entry, after the design lane's or the user's word; a test `tests/test_rel_v17_record.py`: every `run.json` under the line's V17 directory records D_b, b = 13, and one altered digest fails it | the test passes; `tests/test_rel_*.py` pass |
| W-3 | `tests/f6/test_fb04_verified.py::test_tb_2_no_phase_is_declared` (TB.2) | passes; one planted `phase_assertion` fails it |
| W-4 | `scripts/vs1_audit_preflight.py`: a full run that audits fewer than the registered cases, or misses one of them, is FAIL | a test with an empty list gives exit 1 |
| W-5 | `scripts/f6_equivalence.py --check` (EQ-1 to EQ-5) | exit 0 in the coolprop environment; its four controls fail |
| W-6 | `scripts/wheel_data_check.py --x17` (D-4 as amended 2026-12-23: states (a) and (b), WX-1 to WX-6) | PASS at the head; each of its four controls fails exactly the assertions D-4 names for it |
| W-7 | `benchmarks/t08/support_envelope.yaml` L12 (D-3), then the generated `docs/support-matrix.md` and `docs-site/messages/limitations.md` | the generators' `--check`; `tests/test_t08_w2_support_envelope.py` |
| W-8 | `docs/briefs/REL070-notes-draft.md`: section 5 and the 29 phrases, each once | RP.S10 at the cut |
| W-9 | `tests/test_rel_*.py`: name the 0.7 line where a test lists the lines by hand (`test_rel_junit_cases.py:234` reads 0.6 only; 280 tests pass with and without the 0.7 file, so the count shows no 0.7 case) | the added cases pass |

W-1, W-5 and W-6 change release checks, so RP §13 (3)'s `reviewer` pass is advised, scoped to these scripts and this note.

## 10. For the user's message 1

Predicted, the lapse report at C deciding: `V17 carry` lapses. Proposed new row: "carry `v17-c3`'s agent evidence (G17
met, 27 of 30, on 0.6.0's product) to 0.7.0 across the eight surface changes since: R-1077, R-1078, R-1079, R-1081, R-1109,
PRISMA-A2, R-1101, F5-A11 (R-1131), with no new agent run; T08.B50's surface across all twenty-one links". Alternative: a new billed campaign on
0.7's surface. `V14 (b)` lapses (`src/` changed, 205 files) and is asked after the verdict. `M02 N1`, `M03 N1`, the
licences and `X31 (c)` are predicted to stand; a re-take of `benchmarks/m03/ipopt-inventory-*.json` at K3 would lapse `M03 N1`, as at 0.6.0.

## 11. Open questions, each with a default

- **Q-1 (needs the user's preference): the carry of `v17-c3`** instead of a new campaign. Default: carry, section 10. Whether the signed presign card covers this answer is the orchestrator's check.
- **Q-2 (needs a decision before K3): A-15.** Default: apply it as written, as A-12 was, under the user's 2026-11-29 words. Without it V17 (a) cannot be judged on `v17-c3`.
- **Q-3, closed 2026-12-23: does `SYN-001-T06-NET02` meet WX-4 and WX-5?** WX-5 yes, WX-4 no: 0 numbers in 8 phases
  (`docs/REL070-WA_DECISIONS.md` WA-2). WX-3 to WX-5 move to state (a); NET02 stays as state (b) under WX-6 (D-4).
- **Q-4 (preference): `L07-LINE` on two legs.** Default: Linux, as the release is judged. The matrix check is skipped on Windows and macOS.
- **Q-5 (preference): `PERF`, `POL`, `CH07` in `packages`.** Default: out (D-8). Adding them makes P1 stricter and nothing fails today.
