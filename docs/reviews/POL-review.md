# POL review: wp/POL at 5945af0c (ADR 0080 D4 `--diff`, anchors, D4.4 substitution)

Design lane, `reviewer`, 2026-12-15. Brief `docs/briefs/LINE07-POL-review.md`. Scope: `git diff ad865028..5945af0c --
scripts tests benchmarks/f0/f0-diff.schema.json` and the generators' logic; not the JSON data. Read against ADR 0080
D2, D4, D7.10-D7.12, D11, OQ-1/OQ-2, Amendment 1, the POL-1 and POL-1b briefs and `docs/POL_DECISIONS.md`.

**Verdict: not ready to merge.** The numeric M4 path is sound: drift and anchor ratios, the fresh-process rerun, the
kept-exact STOPs, the hex A0 with its hash guard, and the M6 sample substitution. Two identity rules can return
RE-PIN where D4 says INVESTIGATE or STOP (1, 2), and `--record` does not bind what it writes to the report it cites (3).
**Counts: 3 must-fix, 6 should-fix, 8 notes.**

Evidence I ran, read-only. (i) `f0_diff.judge` on hand-built rows, with no solve and a rerun that reproduces them:
`structure term -> RE-PIN` with no reasons, and `trail of s11-th/TH-C1 with M9 src/openflowsheet/models/syn001/column_unit.py
-> RE-PIN`. (ii) A capture probe over all 61 runs: 15,625 state hashings, 0 negative zeros, 0 digests hashed with
two sign patterns. (iii) `git merge-tree` revert of 527f3d02 at the head: conflicts in `tests/test_f0_diff.py` and
the decisions log. (iv) `git diff --name-only 2a5f0322 ad865028`: 2,085 files, 235 under `src/openflowsheet/`.

## Must fix

1. **A moved v1 structure digest becomes a RE-PIN** (`scripts/f0_diff.py:459`). The v1 digest after `@` hashes only
   the structure document: schema, variable ids, equation ids, parameter ids and row accumulation
   (`canonical.py:481-499`). All of these are non-hash content, which D4.2(e) for M2 makes a discrete result. So
   any move of that digest is a discrete change, which means INVESTIGATE. `judge_m2` flags nothing as long as one
   file under `src/openflowsheet/` is edited, and under POL-1-2 that is always true (235 files since the registry's
   commit 2a5f0322). Scenario: a change renames an equation id or adds an unused parameter in a SYN-001 unit. M4 and
   M3 stay equal, M2 moves, and the verdict is RE-PIN. Fix: always pass a moved `structure` term through
   `row.discrete` (INVESTIGATE). Keep the current STOP for the case where no `src/` file is edited.
2. **Any run's M6 trail move is excused by any M9 move** (`f0_diff.py:559`, `:600-607`). `m9_explained` is one
   global boolean. Scenario: the change edits a syn001 source file that M9 hashes, and it also changes something
   that moves TH-C1's key trail but not its state, for example a runtime `accuracy_policy` (an `_identity` member
   that Amendment 1 never substitutes). Result: RE-PIN (demo (i)). Fix: explain a trail move only through **that
   run's own** M2 row, with a moved and explained `implementation` term (or `data_lock`, which gives INVESTIGATE). The v1
   label carries `implementation_sha256[:12]` of the run's provider (checked for all 5 providers against
   `m6-identity.json`). Otherwise apply POL-1-4's STOP.
3. **`--record` re-measures and writes the tree as it is now, not the tree the report judged**
   (`corpus_identity.py:1102-1137`, `repin_entries` :1139). It checks only the verdict, `registry_sha256` and the
   reason. Scenario: `--diff` gives RE-PIN at T1. The engineer then makes a further edit that would STOP and runs
   `--record --report`. The registry is re-pinned with a `repins` entry that vouches for it. The `--record` test
   replaces `measure_all` with a stub (`tests/test_f0_diff.py:206`), so it cannot see this. Fix: after
   `measure_all`, require every row to equal the registry's, except the report's moved rows, which must equal their
   `new` values. Also require `report.commit == HEAD`, `dirty` false, and a report made with no seam: add
   `seam: path|null` to the report and the schema, and refuse a report that has one.

## Should fix

4. **POL-1-2's base is too wide** (`f0_diff.py:245-256`). 2,085 files differ from 2a5f0322. That makes the
   "edits no file under src/" STOP unreachable, and it leaves `anchors.json` and `m6-identity.json` "edited" for
   good. For byte-computed hashes (M9, the D4.4 `implementation_sha256`) the test is almost a tautology, so it does
   not explain a sample move that the commit did not cause. Item 1 shows where it does matter. Fix: measure from
   `git merge-base HEAD main`, where F0 passes bitwise, or record that commit in the registry.
5. **A sign-only zero change inside a moved M4 row gives INVESTIGATE, not STOP** (`f0_diff.py:371`, while
   `sign_rows` skips judged runs at :651). Scenario: an intermediate iterate moves (`state_trail_sha256`) and a
   target +0.0 becomes -0.0 while the target hash stays the same. Amendment 1 item 1 makes that a STOP. Fix: in
   `judge_m4`, flag `stop` when the signed patterns differ and the unsigned ones agree. Put this in the Amendment 1
   commit.
6. **Amendment 1 does not revert alone** (evidence (iii)). Its reliance in POL-1b-2 (`M6_SUBSTITUTED`, and the
   components and phase-signature test) sits in 71ae8ecd. Fix: put all code and tests that depend on Amendment 1
   in one commit, with the tests in their own module, so that a declined card means one `git revert`.
7. **The set of `phase_branch` numeric leaves is not compared** (`f0_diff.py:363-377`). The labels exclude
   numerics, and the ratio loop runs over the intersection only. Scenario: a branch flow leaf such as `liquid[2]`
   appears or disappears, and no discrete result differs. Fix: make the full `phase_branch` key set a discrete
   result.
8. **D4.2(e)'s "count of state hashes per artifact" is compared only as a total** (`corpus_identity.py:322`).
   Scenario: one artifact gains a hash and another loses one, so the total is equal and the verdict is RE-PIN. Fix:
   store the per-artifact counts at the next `--record` and compare them. Until then, log the gap.
9. **The TH-C1 anchor and TH-R1's `P.W`.** See the ruling below. Fix: move `s11-th/TH-C1` to `NO_ANCHOR` with the
   reason, drop `P.W` from `th_r1_expected`'s anchor use, and run `--refresh`.

## Ruling on question 3 (S11.A59)

**NO ANCHOR for P.W, B.Q and T.W, so TH-C1 is NO ANCHOR.** S11.A59 (`S11-units-design.md:920-925`) registers one
tolerance on the flowsheet's values: the efficiency (−W_t − W_p)/Q_b within 1e-7 relative, which is a derived
quantity. D4.2(d) asks for "the tolerance the anchor's specification registers **for that field**". The per-column
1e-7 bounds are the test's own. They are neither implied by A59 nor imply it: with every column at its bound, the
efficiency can be off by about 2.0e-7 relative. S11.A61 likewise registers flows and T only, so TH-R1's `P.W`
(1e-6 relative) is not registered either. The rest of TH-R1 is a valid anchor. If a TH-C1 anchor is wanted later,
it should be a derived `efficiency` field with τ_A = 1e-7·η_ref, cited to A59. The change has no effect on the
verdict (note 10), but it stops the report from labelling TH-C1 "anchored" (validation) when the spec registers
nothing for those fields.

## Notes

10. **The anchors cannot change a verdict today.** τ_D·s_f is at most τ_A/5 for every current anchor (3.1e-8 against
    3.1e-7 mol/s, 1e-6 against 1e-5 K, 1e-2 against 0.1 Pa, 1.01e-3 against 5.5e-3 to 1e-2 W, relative 1e-9 against
    1e-7 or 1e-6), and A0 sits at most 2.8e-7·τ_A from its anchor. So a drift ratio of 1 or less bounds the anchor
    ratio at about 0.2. Anchors set only the label. They start to bind only if OQ-1 widens τ_D. One consequence:
    `--diff` reports `anchors_sha256` but compares it against nothing, so a τ_A relaxed in a test and then
    `--refresh` goes undetected. That is harmless now, but record the anchors' sha256 in the registry once anchors
    can bind.
11. **Question 4 / F-5.** `compiler_sha256` feeds only v2 `model_version` (`units_v2/compile.py:814`). It is not an
    `_identity` member (`thermo/cache.py:198-214`), and all 61 F0 runs are v1. So a `compiler_sha256` move (D7.12,
    wp/RR) moves no F0 measure, and the premise of the question does not arise. POL-1-4's STOP is **right** for a
    trail that moves while its run's state and its own identity terms stay put: the diff cannot tell a change in key
    semantics or accuracy/phase signature (D2.5, Amendment 1) from a change in trial points. The defect is in the
    other direction (item 2).
12. **Question 2.** D4.4 as built (`judge_m6_sample`) is a correct and complete reading under Amendment 1: the M9
    scan never narrows silently, the re-key is bitwise, an unmoved member with a moved key is a STOP, and the
    never-list is a STOP. The `provider_id` STOP is stricter than Amendment 1, which is conservative and fine.
    `data_sha256` giving INVESTIGATE matches D4.3's input terms.
13. **The capture keeps the last raw tuple per digest** (`corpus_identity.py:391`). A digest hashed first from the
    solver's -0.0 and later from a canonical round trip would lose the sign. Probe (ii) shows this is latent today.
    The `sign` seam injects -0.0 after the capture, so no test exercises the capture path. Fix: keep the first
    capture, or refuse when the captures of one digest disagree in sign.
14. A finite-to-infinite change is skipped by the ratio loop (`f0_diff.py:382`) and is not in `zero_pattern`. Add
    `"inf"` to the pattern.
15. **Test gaps.** `test_the_report_of_the_unmodified_tree_validates` checks only the schema's `$id`. The real
    validation happens in the `diff()` helper for every seeded case, which is fine, but the name overclaims. Every
    seeded fault does go through both processes (the default `rerun=second_run`, with the seam read from the
    environment): verified. No test covers `judge_m2`, the trail rule, or a realistic `edited` set (all tests pass
    `set()` or a hand-picked set), and items 1 and 2 sit exactly there. Add one test per must-fix.
16. **The SYN-001 variants' τ_A needs a decision.** T02 §6.4 registers its per-kind allowance for the nominal state
    (A21) and for A02 (A28). No test applies it to the four variants' solved states: K02's `reference_state` tests
    residuals at the reference. The column map is tested; the τ_A is an extension. I would keep it, cite it as an
    extension of §6.4, and leave it there, since it cannot change a verdict (note 10).
17. D4.2(c)'s "plus the case's own registered self-consistency checks" for NO ANCHOR runs rests on M5 being kept
    exact (the verifier's balance checks). Record that reading in `POL_DECISIONS.md`. F-3's relative-only kinds
    (`sat.V`, `sat.L`, `W`, `xi`) are stricter than a scaled check and can never relax one, so POL-1-8's reading of
    Amendment 1 item 4 holds.

Not examined: the JSON data files' contents beyond the counts above; `_hashed_files`' completeness beyond its
contract; M7 and M8 internals; CI legs.
