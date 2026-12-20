# F6WO6 review (A8): the capability-contract trial on F6-WO6

Design lane, `reviewer`, 2026-12-20. Brief `docs/briefs/LINE07-F6WO6-REVIEW.md` (main). Diff `9909ea50..1ce91f84` on
`wp/F6WO6`, against ADR 0065 D17 (E-F6-5, -6, -20, -21), the Proposed Amendment 10 and assertions 1-18 of
`docs/derivations/F6WO6-S1-ruling.md`, and `docs/briefs/CAP-PILOT-F6WO6.md` A1-A9. Advice and rulings only.

**Verdict.** The harness, the retirement rule and the admission guards are sound and honest: no false pass found, the
misses are recorded as misses. One must-fix (a user-facing refusal whose remedy points the wrong way). The v1 adapter
meets assertions 14-16 as registered, but only because the candidate owns no variable: for most adaptable units its
declaration and contribution disagree in a way the v2 compiler rejects (should-fix S1).

## What I ran (thread pins 1, `PYTHONPATH=src:scripts`, worktree head 1ce91f84)

- `f6_parity.py --check` PASS (3 families, closed []); `f6_legacy_adaptable.py --check` PASS (30 / 18 / 12).
- `tests/f6/test_adapter_v1.py test_coordinate_guard.py test_parity.py test_equivalence_map.py`: 24 passed.
- R2 probe (scratch, not committed): step 1 on GP-C1, GP-C2, TH-V1 with the balance-prefix filter removed. Shared
  check ids 8, 8, 4 either way (the filter hides nothing; every shared id is a balance check), 0 differ; all three
  `equivalent` as recorded. Each certificate has 38-97 ids the other lacks (phase checks are named differently on the
  two legs), so R2 compares balances only. That is the relation as ruled, not a harness defect.

Not run: F0, the full equivalence rerun, the surface suites, CI. Not examined: `f6wo6_corpus.py` (the design lane's
own script), the docs-site regeneration, the five generators the engineer could not run.

## Must-fix (blocks the merge)

**M1. `unit_coordinate_unsupported`'s text gives the wrong remedy on its new emission site**
(`units_v2/binding.py` `_coordinate_refusals`; catalogue `refusals.yaml:2037-2048`). A user who writes a `T` document
with `std.*` units now reaches this refusal on the compiled branch (`validation.py:580`), which was an untyped
`KeyError` before. The refusal's `why` says "in a revision whose thermal coordinate is 'h_mass', every unit must be a
std unit", and its `action` says "Use the thermal coordinate 'T', or replace {instance} by a std unit". The document is
already `T` and the unit is already `std.*`, so the user is told to do what they have already done. This is the likely
beginner mistake. Fix: keep the same code and args, and make `why` and `action` direction-neutral (legacy units on `T`,
`std.*` units on `h_mass`; "use a unit that supports {coordinate}, or change the document's coordinate"). Regenerate
`docs-site/messages`, re-pin the two `message_entry` fixtures and the catalogue sha256 in the same commit. The
catalogue already moves on this branch, so main still sees one move. This is the ruling on question 2.

## Should-fix (fix round, a fresh engineer)

**S1. Adapter: the declared and contributed ids disagree** (`adapter_v1.py:114-119` against `:158-161`).
`declare` names owned variables `<inst>~x[<local>]` (the schema's `~` pattern), but `contribute` returns the v1 ids
`<inst>.<local>`. `units_v2/compile.py:656` (`_checked`) raises "owned variables differ from the declaration" for any
unit that owns a variable. Examples are `c1.tp_heater` (Q), `thermal.pump` and `thermal.compressor` (W), all
adaptable. `c1.feed_source` owns none (`() == ()`), so assertions 14 and 15 cannot see it. `declare` also wires every
bound port while `contribute` wires material ports only, so a unit with a duty or work port gets two different v1
wirings. Minimal correction: `LegacyAdapter.__init__` refuses (`LegacyNotAdaptableError` with a reason, or a sibling
error) a unit that owns variables or has a non-material port, until the bridge ADR reconciles the names. Add a test on
`c1.tp_heater` that asserts the refusal, plus one test that passes a non-owning unit's pair through `_checked`. Record
the limit in Amendment 10 (4). This is the ruling on F6WO6-9.

**S2. Parity is vacuous for a unit with no corpus case** (`f6_parity.py` `family_entry`). The code checks only the
cases that hold some unit of the family, so a mapped unit that occurs in no compared case passes "on all its corpus
cases" vacuously and closes with its family. It is unreached today. Add `no_case(<unit>)` to `blocking` when a unit
has no `compared` case, and record each unit's case count in `parity.json`.

**S3. The splitter's branch order follows the connections, not the map** (`f6_equivalence.py` `std_document`;
map header "in the order listed"; `syn001.stream_splitter` ports `{recycle, purge}`). TH-R1 lists S8 (recycle) before
S9 (purge), so the two orders agree by luck. Once GAP-3 is closed, a document that lists purge first would apply
`split_fraction` to the purge branch. Order a multiplicity-2 port's connections by the map, or assert the order.

**S4. A7: add one module entry** for `openflowsheet.units_v2.adapter_v1` above `openflowsheet.orchestrator` in
`.codehealth/config.toml` `repo-layers`, with a comment citing E-F6-1. This is the config's own "module entries where
a package straddles" pattern, and it makes the five edges downward. Nothing in `src/` imports the adapter. Rerun
`codehealth diff`. The ruling on question 4 explains why this is not gaming.

**S5. Assertion 5's "the std run's own state-point values"** is replaced by a fresh PH point on a detached sibling at
every connection (DECISION F6WO6-4). Where the run has its own point (feeds, drum outlets), add a cross-check that the
two give the same T and phase signature (D2.1), so that a detached-sibling divergence at a saturated outlet cannot be
silent.

## Notes

- N1. `test_e_f6_20_the_same_unit_in_a_v1_revision_runs_unchanged` asserts only `VERIFIED`. "Unchanged" would be the
  state compared bitwise with and without the forced closure. Cheap, optional.
- N2. `_legacy_refusal` returns `legacy_family_closed` before `legacy_unit_not_adaptable`. When `thermal` closes,
  `test_16` fails for the five thermal models. Either emit both refusals (they are independent facts) or let the
  closure commit update the test knowingly.
- N3. R1's near band `|Σn − τ| ≤ τ` includes a listed phase with exactly zero amount, which gives a false STOP, never
  a false pass. It is not hit today.
- N4. A6: `msg_identity_gate.py` is MSG's package gate (its baseline is MSG's branch point; F0 replaces its parts a
  and c; MSG stores no text, so a catalogue edit cannot move parts b and d). The precedent W3-MM5 (b99f16cb) moved
  the catalogue without it. Not required here. A6 is met.
- N5. The adapter's admission relies on each legacy signature declaring its outlet phase capability truthfully
  (`c1.tp_heater`, `syn001.adiabatic_mixer`, `thermal.pump` and `thermal.compressor` are adaptable on that basis).

## The integrated judgment, tested

| | orchestrator | review |
| --- | --- | --- |
| A1 | NOT MET, 4 of 9 | Agree. The 4 reproduce (GP-C1, GP-C2, TH-V1 rerun here). No false pass found: Π is checked, R2 is checked unfiltered, the controls are live. 3 of the 4 flashes sit in equivalent cases. |
| A2 | 1 of 9 | NOT MET. Under Amendment 10 (2) the denominator is the 4 composable cases (IAPWS-95, CoolProp). 1 of 4 passes, and the other 3 fail on step 1's std refusals. Wilson's 5 refusals are assertion 13, met. |
| A3 | met | Met. The `--check` passes and the tests pass. N1. |
| A4 | met | Met as registered (assertions 14-16 on `c1.feed_source`), qualified by S1. |
| A5 | F0 PASS | Not rerun here. |
| A6 | met with exceptions | Met (N4). The five unrunnable generators' inputs are untouched. |
| A7 | DIFF FAIL | Met by its own criterion: "each rise logged with a reason" (F6WO6-12), and debt stays 5.00 -> 5.00. S4 turns the diff to PASS. |

## Rulings on the five batched questions

1. **GAP-1** (`state_point_spec:beta/P` on a delegating method, `material/model.py:1719`): a std capability gap to
   close in 0.7. A β-specified saturated point is the canonical Rankine specification, and `thermal.heater` has it.
   The design lane amends W3 rulings §17.4 item 2 for a delegating pure-fluid face: at fixed P, β fixes T = Tsat(P),
   the Gibbs-degenerate case. Opus then builds it in `material/model.py`, a CH07 module, sequenced with CH07.
   **GAP-2** (`flash:PS:zero_amount`, `phase/flash.py:467`): a std capability gap to close in 0.7. Until then the
   refusal is legitimate and typed. The design lane (`specifier`) rules the structural-zero treatment: a component
   at exactly `+0.0` takes no part in the PS point (its ds/dn column is structurally absent rather than NaN). Opus
   builds it in `phase/flash.py`, which is not a CH07 module unless the present set must enter the point.
   **GAP-3** (`initializer:cycle`): not a std defect. std starts a cycle from a declared tear (`initialization_hint`,
   W3-cycle-start W4-D1). The harness drops the hint because the v1 TH-R1 document has none. This is a build-lane
   harness fix: declare a tear on the recycle connection, seeded by the legacy route's own tear-start rule from
   document data, never from the legacy run's solution. It needs one line in Amendment 10, ruling 2.1: "the map also
   declares a tear where the legacy route tears". Automatic tear selection stays F6-WO5's user-level gap.
   **GAP-4**: not the same verdict. Two different typed refusals are different verdicts, and a pair of refusals has
   no Π to compare. GP-M2 stays `not_equivalent` in A1's denominator, because there is no re-registration after the
   results. **Needs a decision** for the retirement rule. GP-M2 will block `thermal` parity forever, since the
   legacy turbine is the weaker leg. My lean: Amendment 10 prospectively adds the status `legacy_refused` (the legacy
   leg is a registered typed refusal in its own suite, S11.A81). Such a case is reported with both outcomes, and it
   neither counts toward parity nor blocks it.
2. **F6WO6-2**: fix the text, an identity move on this branch, not a new code (M1).
3. **F6WO6-7** upheld. The vapor_liquid-outlet criterion reads the same signature registry, refuses more rather than
   less, and E-F6-21 needs it so that `thermal.flash` is refused. Write it into Amendment 10 (4) as the definition of
   "phase-selecting point". **F6WO6-9**: the block-limit refusal is upheld. The id naming is not upheld as it
   stands (S1). **F6WO6-10** upheld: failing rather than claiming parity on part of the rule is correct, plus S2.
   "Its matrix triples" is ruled when a family first passes the other legs. **F6WO6-11** upheld: it is a probe
   string, its control is inverted correctly, and nothing served moves.
4. **A7**: not a layering defect. The adapter is E-F6-1's one sanctioned `units_v2 -> models` importer, and the
   edges are its purpose. The package placement of `units_v2` stays the open F8 CI1-1 question (the graph has a
   `registry <-> units_v2` cycle). The adapter alone is settled now by the module entry (S4).
5. **support_envelope** (`10430`, `10481`): fix it on this branch, in the same commit as
   `evidence/F6WO6/<commit>/manifest.json`. The harvest rule already forces a `support_envelope.yaml` edit and a T08
   digest move in that commit, so this is one registered move (the `without_<pkg>` pattern). The F6 slice manifest's
   historical text is not edited.

**Merge view (the user decides).** A1's miss should not by itself hold the branch. Merge needs: Amendment 10 accepted
on a card (required anyway); M1 done; the manifest records E-F6-5 and E-F6-6 as not met, with counts and the GAP
route; F6-WO6 is not marked done; and the 0.7 line item "`std.*` proved equivalent" stays open. The GAP work needs
the harness on main to measure progress.
