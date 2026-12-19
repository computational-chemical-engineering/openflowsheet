# W3 card batch: the texts the user is asked to accept before wp/W3 merges

Collected 2026-12-19 by the build lane (work order W3-CARD, brief `docs/briefs/LINE07-W3-card.md`) from wp/W3 at
484c0374 (read-only worktree `.claude/worktrees/w3`) and main. Every block quoted with `> ` is verbatim from the named
`file:line`; nothing is paraphrased inside a quote. "Rulings" below is `docs/derivations/W3-round1-rulings.md` on wp/W3.
Each item gives: id, source, the text, the default, and the action text of the default (`accept:`) and of the one
alternative (`alternative:`). Card-level options are at the end. The default for the whole batch is U-2 (a): one
card, wp/W3 does not merge before it is signed.

## 1. The ADR and K03 texts of the rulings

### 1a. §13.1 D2-1 (Rulings:403-466): the staged vapour slot is born on its declared branch

Source: Rulings:403-466. Text to accept: ruling (c) and (d) (the X08-ruling amendment and ADR 0064 64-c sentence); the design and identity paragraphs follow as context.

> **Ruling.**
> (a) *Cause.* §12 rule 5 path (ii) on a witness: a slot born at a one-root top state holds the storage index 0 and is
> carried into a three-root state, where 0 names the bottom branch. Successive substitution, the RR minimiser and τ_β
> did what they are specified to do. This corrects W3-R1-1-F1's reading ("not the root-labelling cause").
> (b) *Admission.* A bound on |tm*| is refuted by ruling 2's own evidence (tm* −8.2e22 at 8.1e-17 mol/s; |tm*| 0.1 to
> 1 in the window just above τ_β) and was rejected there; adding one would refuse X08's cases. What `within_tau_beta`
> lacks is its **premise**: the staged slot stays the witness's phase, on its density branch, through the solve. A drop
> after a branch change is a collapse onto the other phase, not an amount below τ_β. With the slot born on its declared
> branch, a held 2 cannot read a bottom root (rule 4: `root_absent`, a step back in Newton, a `FlashError` in SS,
> counted by D2-Q1), so the premise holds for every top-born witness. The residual case (a bottom-born witness reading a lone top root, rule 5 path (i)) is
> counted by D2-Q4. No threshold, no new tolerance.
> (c) *What the flash does.* A witness's slot is born holding the density branch its root has at W:
> `values.branch[root]` where the face declares branches (`cubic.pr-v1`), else the index. No re-stage, no change to SS,
> RR, τ_β, the report or the records. Openings are unchanged (§13.4).
> (d) *X08-ruling amendment* (round 3 ruling 2, reported as such): "stage its slot once (`_next` label, n = W, its
> root)" and check "(3) the witness has the same model and root" read "its root's declared branch at W (W3 rulings
> §13.1)". ADR 0064's 64-c sentence "(same model and root, W within τ_comp)" takes the same words on the W3 amendment
> card (U-2 (a)). X08's merge is not held: its cases must not move (acceptance below; a move is a STOP).
>
> **Design (normative for W3-D2-1).**
> - `phase/multiphase.py`, new `_born(face, model, t, p, w, root) -> int`: one `face.evaluate(model, [t], [p], w[None])`;
>   return `root` when `values.branch` is None or `values.branch[root, 0] < 0`, else `int(values.branch[root, 0])`.
> - `_tp` (1199-1217): with a witness, `born = _born(face, witness.model, t, p, W, witness.root)` once. `_within_tau_beta`
>   takes `born` and compares it with `staged.root` (replacing `witness.root != staged.root`); `_Staged(..., born, ...)`
>   and `Slot(label, witness.model, born, W)`.
> - `_closure_within_tau_beta` (1132): `Slot(label, witness.model, _born(...), W)`.
> - Unchanged: `Witness` and `TangentPlaneReport` (the report keeps the face index; no record carries a root),
>   `_opening`, the closure's root switch (it fires only at three-root states, where index = branch, §12), `_over_limit`,
>   warm slots, the `opening=` path.
> - Docstrings: multiphase module "Removal and merging" ("same model and declared branch") and "Unrestricted TP" ("a
>   witness adds a slot of its model seeded from W, holding its root's declared branch at W"); `_Staged`,
>   `_within_tau_beta`; `methods/phase_model.py` Roots paragraph, rule 5's sentence becomes "a slot opened at a one-root
>   state (`_opening`) holds 0 on either branch; a witness's slot holds its declared branch (W3 rulings §13.1)".
> - Cost: one face evaluation per staged witness.
>
> **Identity.** Only `cubic.pr-v1` declares `branch`; every other face is bitwise unchanged by construction. On
> `cubic.pr-v1` a witness born on a lone top root (a) stores 2 instead of 0, numbers bitwise wherever its slot stays at
> one-root states (p3: z = (0, 0, 60, 5, 20) at the same T, P: β 0.225925641531 before and after, vapour slot 0 → 2),
> and (b) moves numbers only where its slot reaches a three-root state, where today it reads the bottom root. The method
> is unreleased; F0 holds no `cubic.pr-v1` run (Q-6: F0 0 events). Provenance hashes that move by construction
> (`model_version`, `compiler_sha256`) are re-pinned in one commit and named (precedent DECISION W3-R1-3b-mv).

- Default: accept the ruling and the 64-c wording "its root's declared branch at W" (built on wp/W3 by W3-D2-1).
- `accept:` accept §13.1 (c) and (d): a witness's slot is born holding its root's declared density branch at W, and ADR 0064's 64-c sentence "(same model and root, W within τ_comp)" reads "(same model and its root's declared branch at W, W within τ_comp)".
- `alternative:` hold §13.1 and send it back to the design lane (the slot keeps the storage index; the VCM case fails as measured in §13.1).

### 1b. §14.3 D3-3 (Rulings:715-751): the near limitation names the claimed quantity

Source: Rulings:715-752. Text to accept: the ADR 0025 D3 sentence (the bullet at Rulings:738-740) and the F2 words (last paragraph); the design bullets are context.

> ### 14.3 D3-3: the near limitation names the claimed quantity (W3-R1-5b-F1, F2)
>
> **F1: fix.** ADR 0025 D3 defines a `near_threshold` entry as a copy of one `CheckResult`, `{check, value:
> check.value, threshold: check.tolerance}`, its value floored at the sibling threshold in a cross-platform comparison.
> On a stability row flagged from the claim (`verify/phase_check.py` `_near`) both halves are wrong: `value` is the
> verifier's trivial tm* (−1.1102230246251565e-16 at PB-A, B and C, round-off of 0, which a comparison with a null
> threshold compares relatively, so it compares noise) and `threshold` is null. The quantity the flag is about is the
> claim's tm_min (PB-C 4.5166315132405543e-11) against τ_tm = 1e-8 (the witness rule tm < −τ_tm; the C > 1 band
> |tm_min| ≤ 10 τ_tm, §4). Rejected: the claim's tm_min as the row's `value` (the row is the verifier's own
> measurement; ADR 0007 D2.2's audit triple would mix sources); a separate check row for the claim's margin (a solver
> claim is not a check, and `evaluated` would judge |tm_min| ≤ τ_tm as `pass`, the opposite sense); a `source` key in
> the entry (a new shape, not needed once D3 states the rule).
>
> **Design W3-R1-5c (normative).**
> - `verify/__init__.py` `CheckResult`: new last field `margin: tuple[float, float] | None = None`, documented "(quantity,
>   threshold) of a `near_threshold` flag whose quantity is not this row's `value` (W3 rulings §14.3); not in
>   `as_document`". `as_document` unchanged.
> - `verify/verdict.py` `grade`: the entry is `{"check": check.id, "value": q, "threshold": τ}` with (q, τ) =
>   `check.margin` when it is set, else (`check.value`, `check.tolerance`); key order as today.
> - `verify/phase_check.py` `_near`: `replace(check, near_threshold=True, margin=(entry.phase_stability.tm_min,
>   TAU_TM))`, `TAU_TM` from `phase.stability` (1e-8). The claim's flag implies a tm_min at both C
>   (`phase/stability.py:125`, `:399`); a flag with tm_min None is a `ValueError` (it cannot occur). Docstrings: `_near`
>   and the module paragraph at 78-79 say the entry names the claimed tm_min and τ_tm.
> - ADR 0025 D3's first sentence, on the W3 amendment card (U-2 (a)): "..., except that for a stability row flagged from
>   the phase report's claim (ADR 0007 D2.4; W3 rulings §14.3) the entry's `value` is the claimed tm_min and its
>   `threshold` τ_tm."
> - **Identity:** only entries of rows `_near` flags change, and no check document changes (the field is not serialized).
>   W3-R1-5b measured that no registered run carries such an entry (F0 M1-M9 identical), so F0 cannot move.
>
> **F2: accepted, with words.** At C = 1 the verifier's own tm_min and the claim's are the same quantity, the least tm*
> over the inactive candidates on the same face at the same converged state (inferred from `phase/stability.py:82-132`
> and `verify/phase_check.py:814-857`, not run): its own flag would differ from the claim's only where round-off
> straddles τ_tm. The flag only adds a limitation, so reading it from the claim can add a caution and never remove
> one, and after F1 the entry states the claimed number. A second source would put released C = 1 runs at risk of a flag
> flip (an F0 move) for no information. Words for the W3 decisions log: "At C = 1 the stability row's near flag is the
> claim's, as at C > 1; the verifier's own tm_min is the same quantity at the same state (W3 rulings §14.3, F2
> accepted)."

- Default: accept (U-2 (a); D3-Q3 default yes, one sentence).
- `accept:` accept ADR 0025 D3's added sentence for a stability row flagged from the phase report's claim, and the F2 words for the W3 decisions log.
- `alternative:` leave ADR 0025 D3 as it stands; the `near_threshold` entry of such a row keeps the verifier's trivial tm* and a null threshold (the defect of F1).

### 1c. §16.4 HR1-3 (Rulings:1098-1117): the ADR 0081 sentence

Source: Rulings:1098-1117. Text to accept: the sentence in quotation marks (Rulings:1111-1117).

> ### 16.4 Finding HR1-3: verifier reads of the held integer
>
> §12 rule 2 ("wherever a held root is read against a face evaluation, the slot reads `held_root(values, r)`") is not
> applied at three verifier paths (not in §12.1 step 3's list):
> 1. `verify/v2_certificate.py` claim check, cause 6 `root` (475-476): `present[slot.root, 0]`.
> 2. `verify/phase_check.py` `_many`: the `phases` list (591-596) carries `point.roots`, the stored integers, into
>    `_stability_many`'s reference (`recheck_witness`), `_closed_forms` and the `ClaimedPhase`s that `tpd_search` indexes
>    (`tpd_search.py` 260, 460, 661, 674); `_claimed` (969-1012, the audit's stability) the same.
> 3. `verify/audit.py` `_same` (71): stored-integer equality between the rediscovered or re-flashed state and the claim.
>
> A W3 defect: before §12 a held integer absent as an index raised `root_absent` in the flash, so no claim reached the
> verifier holding 2 at a lone root; since §12 the core produces one (§16.1, p6), and paths 1 and 2 grade it false
> (`claim_unbound(root)`, then FAILED; `unsupported`). Path 3 is the same class (a claim carried from a three-root
> opening against a cold rediscovery that opens at one root), inferred, not run. **ADR 0081 needs one sentence**
> (Accepted text: D1 "held root (a `single` method's root index ...)", D1.1 test 6 "the slot's root index is one the
> fresh face reports present", D6 "match ... by model, root and composition"). Proposed for the W3 amendment card
> (U-2 (a)), not written here: "Under `single` a held root names a density branch (ADR 0064 Q4.R6, W3 rulings §12):
> test 6 holds iff the held root reads a present root at the slot's (T, P, x_j) (`held_root`), and D6's matching compares
> the branch each slot reads at its own state (W3 rulings §16)." No number, schema, certificate field or frozen interface
> changes; a check outcome changes only where a held integer is absent as an index and read on its branch.

- Default: accept (HR1-Q1: yes, one sentence on U-2 (a); the work order is built on wp/W3).
- `accept:` add the quoted sentence to ADR 0081 (held root names a density branch under `single`; test 6 and D6 read the branch each slot reads at its own state).
- `alternative:` do not amend ADR 0081; the verifier paths of §16.4 stay as the finding states (a claim holding 2 at a lone root grades FAILED or `unsupported`).

### 1d. §17.5 S1-d (Rulings:1342-1371): ADR text for the beta/P point

Source: Rulings:1342-1371. Text to accept: the three-part "ADR text" bullet (ADR 0064 Amendment 6 items; ADR 0065 Amendment 9 erratum: row 3, row 5 order, 9-7; the one-sided beta column clause). Item 4 below is the Amendment 6 text itself.

> ### 17.5 Ruling S1-d: X09-WO2-1, identity, certificate, ADR
>
> - **X09-WO2-1 extended.** The character token stays the name of β's phase on a `single` face. It was built at
>   C_active = 1 (every β, X09's route, unchanged); it is now built at C_active > 1 for β* ∈ {0, 1}. The refusal for an
>   interior β at C_active > 1 keeps its code and params. Nothing of X09's route changes.
> - **Identity (measured on the tree at 2bb3f34b).** (i) No existing flash or rows call changes bits: the character
>   count runs only under a token on a non-pure `single` face, which raises today; the sign rule is bitwise on the only
>   incipient caller (§17.2 item 7); the C_active = 1 union runs only where `set_change` raises today. (ii) No test pins
>   `set_change` or a token refusal at C > 1 (`grep` over `tests/`: none); the refusal `state_point_spec:vapor_fraction/P`
>   is pinned only by the three tests named in the brief. (iii) No served surface names it: `grep` of `schemas/`,
>   `benchmarks/t08/`, `src/openflowsheet/messages` and the surface suites (`tests/test_t07_*`, `tests/test_t08_w2_*`,
>   `tests/test_m07a_surface_chain.py`) finds no `vapor_fraction/P`, `PBETA` or `set_change`; the support envelope's
>   four "strict xfail, F6-W5b2b-F1" notes are text of existing manifests, which no WO here rewrites.
>   (iv) `docs/interfaces-frozen.md` names no spec table, `FaceFlash`, `FaceRows` or `implicit_rows`; their fields and
>   signatures do not change. (v) `phase/multiphase.py`, `phase/flash.py`, `phase/types.py` and `material/model.py` are
>   in `COMPILER_MODULES`: `compiler_sha256` and every `model_version` move by construction, a registered re-pin of
>   `COMPILER_SHA256_PIN` in the WO's commit (precedent DECISION W3-R1-3b-mv); `units_v2/` and `verify/` are not. F0
>   holds no v2 `cubic.pr-v1` run (§13.1, §16.5): F0 is expected to pass unchanged, and a move is a STOP.
> - **Finding S1-F1 (certificate).** `v2_certificate.point_checks` builds a spec flow only for `h` and `s`; any other
>   first quantity gets `flow = None`, and `phase_check` then writes `phase_admissibility.<point>.spec` as
>   `not_applicable(TP_POINT)`. A βP point would be certified with nothing checking β, and at an edge nothing fixes T:
>   a subcooled liquid at any T below the bubble point has β = 0, one phase (equilibrium vacuous) and passes stability.
>   S1-c item 5 makes it `unsupported` in W3-WO3a-R; W3-WO3c builds the rows (§17.7).
> - **ADR text (findings; not written here).** ADR 0064 Amendment 6 (Proposed, W3's, rides the W3 card U-2 (a)) takes:
>   S1-a items 1 to 3 and 7 (β's phase on a `single` face at C_active > 1; the incipient sign), S1-b, the table of S1-c
>   item 2, and §17.7's two rows (they extend Amendment 1 D7's phase_check spec row). ADR 0065 Amendment 9 (Accepted)
>   takes an erratum on the same card: row 3 reads W3-WO3a-R and W3-WO3c (§17.6, §17.7), row 5's order gains WO3c, and
>   9-7's "built by W3-WO3a" reads "by W3-WO3a-R (W3 rulings §17)". Row 3's acceptance (3) as written asks for central
>   differences in every column; at β* ∈ {0, 1} the β column has no other side, so it is one-sided (this document
>   amends that clause; F5-W2c2-2 already measured it one-sided).

- Default: accept (Q-S1-1: yes, on the W3 amendment card, U-2 (a)).
- `accept:` accept the §17.5 ADR text: ADR 0064 Amendment 6 takes S1-a items 1 to 3 and 7, S1-b, the S1-c item 2 table and the two §17.7 rows; ADR 0065 Amendment 9 takes the erratum on rows 3, 5 and 9-7, and row 3's acceptance (3) reads one-sided for the beta column at beta* in {0, 1}.
- `alternative:` hold §17.5's text; wp/W3 does not merge and the beta/P point stays unspecified in the ADRs.

### 1e. §19.5 F1-d (Rulings:1724-1743): the C = 1 stability row

Source: Rulings:1724-1743. Text to accept: the three bullets (Amendment 6 new item; decision 1 correction; ADR 0065 Amendment 9 erratum, step 0b).

> ### 19.5 Identity and ADR (F1-d)
>
> | What | Moves? | Evidence |
> | --- | --- | --- |
> | `compiler_sha256`, `model_version`, `COMPILER_SHA256_PIN` | no | `verify/` is not in `COMPILER_MODULES` (§17.5 (v)) |
> | Stored certificates and served documents | no | `f1_stored_scan`: no C = 1 witness-fail row is stored, at any tm*; surface suites on the patched tree 2555 passed, 28 skipped, as W3-WO3c's gate (served digests unchanged) |
> | Test outcomes (`tests/f5`, `tests/f6`, `tests/w3`, `tests/x09`, `tests/x08`) | no | patched tree: f5 689 passed / 1 skipped / 13 xfailed, f6 + w3 886 / 2 xfailed, x09 + x08 160, all as W3-WO3c's gate: f5 689 passed / 1 skipped / 13 xfailed, f6 + w3 886 / 2 xfailed, x09 + x08 160 |
> | F0 | no | PASS on the patched tree (§19.1) |
> | Rows that change | only C = 1 `stability` rows with tm_min in [−1e-8, 0): `fail` becomes `pass` (value tm_min, reason `stable`, flagged by F1-b); none exists in the repository | as above |
>
> ADR text for the W3 card batch (not written here; default: on the W3 amendment card, U-2 (a), beside §17.5's texts):
>
> - **ADR 0064 Amendment 6 (Proposed, W3's), new item:** "At C = 1 the verifier's scalar test takes Q5.R3's witness
>   rule, as the solver's one-component test on a phase-model face does: a witness iff tm* < −τ_tm. An evaluated
>   `stability` pass with tm_min < 0 carries `near_threshold` (W3 rulings §19, F1-a, F1-b)."
> - **Amendment 6 decision 1, correction (W3-F1-F1):** "C = 1 keeps |tm| ≤ τ_tm" reads "C = 1 keeps |tm| ≤ τ_tm on a
>   method without a phase-model face (`phase.stability`); on a face the one-component report is `tangent_plane`'s and
>   is flagged at |tm_min| ≤ 1e-7, as at C > 1."
> - **ADR 0065 Amendment 9's erratum (beside §18.5's line):** "row 5 (W3-WO3b) carries W3-R5-WO and W3-F1-WO (W3
>   rulings §18, §19) as its steps 0 and 0b, before its `{derived: vapor_fraction}` solves."

- Default: accept (Q-F1-1: the W3 amendment card, beside §17.5's).
- `accept:` accept §19.5's three sentences.
- `alternative:` hold; the verifier's C = 1 scalar test keeps |tm| <= tau_tm and fails a stated witness at a beta edge (W3-WO3c-F1).

### 1f. §20.6 (Rulings:1911-1922): ADR 0081 D2 paragraph and the Amendment 9 erratum

Source: Rulings:1911-1922.

> ### 20.6 ADR text for the W3 card batch (not written here; default: the W3 amendment card, U-2 (a), beside §17.5's and §19.5's)
>
> - **ADR 0081 D2, new paragraph:** "At a βP point on a `single` face at β\* ∈ {0, 1} (W3 rulings §17), the opening
>   completes the claim with the incipient slot, which the claim does not carry and which adds nothing to any value: at
>   one component the feed's composition on root 2 (β\* = 0) or 0 (β\* = 1); at more, the tangent-plane stationary point
>   at the claim's (T, P) against the claimed slot, from the Wilson start of the incipient's side and held on that root.
>   No claimed float moves and nothing else is solved; the incipient enters only the implicit-function rows. A completion
>   that finds no stationary point or lands on the claimed slot, and any claimed opening whose rows are singular, refuses
>   the fresh evaluation (`state_point.<point>`: `claimed_incipient(<point>: unsolved | trivial)`,
>   `claimed_rows(<point>: singular)`) (W3 rulings §20)."
> - **ADR 0065 Amendment 9's erratum (beside §18.5's and §19.5's lines):** "row 5 (W3-WO3b) carries W3-S2-WO (W3
>   rulings §20) as its step 1b, before its VERIFIED items."

- Default: accept (Q-S2-1: the W3 amendment card, beside §17.5's and §19.5's).
- `accept:` accept §20.6's two texts.
- `alternative:` hold; the claimed opening at a beta edge has no ADR text and the fresh evaluation cannot complete the claim.

### 1g. §21.6 (Rulings:2129-2143): ADR 0062 D2 sentence, errata to ADR 0060 D4, ADR 0065 Am. 9 row 5, Am. 8 / X10G section 6

Source: Rulings:2129-2143. Four texts: the ADR 0062 D2 sentence; the ADR 0060 D4 erratum; the Amendment 9 erratum (row 5 item (6)); the Amendment 8 / X10G registration section 6 erratum. Register row R-1122 is item 5.

> ### 21.6 ADR text for the W3 card batch (not written here; default: the W3 amendment card, U-2 (a), beside §17.5's, §19.5's and §20.6's)
>
> - **ADR 0062 D2, appended after "only `TP` is a provider capability.":** "A property method's descriptor provides
>   `flash:<spec>` for a specification other than TP when the material layer serves that specification's state points on
>   the method's face (ADR-F5's service over the method, not the provider's own flash); value-dependent refusals at such a
>   point stay typed run refusals. Today `flash:PBETA` is provided by `cubic.pr-v1` and required by
>   `std.component_separator` (W3 rulings §21)."
> - **ADR 0060 D4, erratum to the `flash` row:** "a static table owned by ADR-F2/F5 (ADR 0062 D2: `TP, PH, PS, TV, PBETA,
>   TBETA`)" in place of "(`TP` today)".
> - **ADR 0065 Amendment 9's erratum (beside §18.5's, §19.5's and §20.6's lines):** "row 5 item (6): E-F6-4 rows `built`
>   on `cubic.pr-v1` and `limitation` (`capability_missing(flash:PBETA)`, X10G §6's move rule) on the four delegating v2
>   methods (W3 rulings §21)."
> - **ADR 0065 Amendment 8 (proposed) and X10G registration §6, erratum:** "0.7.0 counts 54 / 5 / 19 / 52 / 26 of 156
>   after the move rule (W3 rulings §21: the separator's four delegating rows on `flash:PBETA`); the projection 58 / 5 /
>   15 / 52 / 26 stays X10G's." The registration's §5.4 and Q1 get a one-line pointer to §21 (this commit).

- Default: accept (Q-S3-1: the W3 amendment card, beside §17.5's, §19.5's and §20.6's).
- `accept:` accept §21.6's four texts (the separator's four delegating rows are `limitation` on `flash:PBETA`; 0.7.0 counts 54 / 5 / 19 / 52 / 26 of 156).
- `alternative:` hold; the matrix counts and the separator's admission on the four delegating methods stay as X10G registered them (58 / 5 / 15 / 52 / 26).

### 1h. K03 section 5.4 and the cycle-start amendment (ADDED: not in the brief, but U-2 texts)

Sources: Rulings:963-967 (K03 section 5.4 sentence, §15.8; also `docs/derivations/W3-U2-card-text.md`:8-11), `docs/derivations/W3-cycle-start.md`:314-338 (the ADR 0065 amendment, W3-WO4), Rulings:196-200 (§8: the two sentences joining it). Whether these are already on a card or accepted: NOT FOUND in the ADRs (grep "Declared tear seeds" in `docs/adr/0065-F6-unit-model-framework.md` on wp/W3: no match; K03 section 5.4: see the grep result noted by the orchestrator, one "trial map" hit in `K03-solver-spec.md` on wp/W3 to be checked). The orchestrator decides whether they belong on this card.

> **ADR.** D-S2 is not reopened: the run stays one EO solve driven by `phase/contract.py`, and Q7's own condition ("only
> if Seider VCM's recycle fails as one EO solve") is answered no for HR φ 0.1 and 0.01. K03 §5.4 takes one sentence on the
> W3 amendment card (ADR 0065's U-2 card, with §14.3's): "A problem may supply a trial map; the trial point is then the
> map's image of §5.3's landed x + αd. A v2 compiled problem with a cycle uses the enthalpy-flow path (W3 rulings §15.4)."
> No new ADR.

ADR 0065 cycle-start amendment (W3-cycle-start.md:326-338):

>
> > **Amendment (card `<id at filing>`, W3-WO4).** *Declared tear seeds on the v2-compiled route.* A material
> > connection of a v2 revision whose `initialization_hint` is a non-empty object is a declared tear: the start sets its
> > state from the hint before upstream propagation and never overwrites it with its source unit's propagated outlet; a
> > revision without one starts byte-identically. The hint's keys are the connection's own rendered variable ids (ADR
> > 0062 D7): each carried amount's id (omitted: `+0.0`), `<connection>~T` and `<connection>~P` (both required), read in
> > SI as instance parameters are. The seed is (n, ĥ, P), ĥ = Ḣ(T, P, n)/ṁ from a TP point under the connection's method
> > with the method's equilibrium candidates on the problem model's `detached()` sibling (D8's Q1.R6 (2) mechanism:
> > never compiled, never touching the problem's openings); every amount zero: dormant, ĥ the label `+0.0`, no point.
> > The tear is a start only: the solve stays one EO block (LINE07 slice D-S2). A hint the seed cannot represent (not a
> > one-substream `h_mass` material connection without attributes) is `construct_unavailable(initialization_hint:
> > <connection>, unassigned)`; a key or value it cannot read is `initialization_hint_invalid(<connection>, <key>)`. A
> > cycle with no declared tear stays `construct_unavailable(initializer:cycle, F6-WO5)`. The hint is part of the
> > revision's `content_hash` and of the v2 configuration source (D3), so replay reproduces the start. ADR 0070 D1
> > ("a start is method, not problem") governs starts declared in a solve request; the connection hint is the
> > revision's own labelled guess (ADR 0001 D3.1), read as a start and never as a constraint.
> > **New catalogue codes** (added): `initialization_hint_invalid`.

The two sentences of Rulings §8 that join it (Rulings:196-200):

> **ADR text.** Both rules are route semantics under ADR 0065: they join the W3-WO4 amendment text of
> `docs/derivations/W3-cycle-start.md` §8 (one card, U-2) as two sentences: "A routed drum whose ĥ is pinned by a derived
> specification starts at that specification's state: ĥ_D from the XP point at (n_D, X*, P_D) on the detached sibling,
> Q from the drum's energy balance." and (if R1-4 is built) "On the lifted path, a terminal `BOUND_BLOCKED` whose
> blockers are one slot's amounts at a point the kernel still holds is read as that slot's disappearance when the kernel

- Default: accept (O1 to O3 of W3-cycle-start.md section 9: hint on the revision; public name `initialization_hint_invalid`; omitted amounts `+0.0`).
- `accept:` accept the K03 section 5.4 sentence and the ADR 0065 Declared-tear amendment with its two joining sentences.
- `alternative:` hold; the cycle start (HR phi 0.1 / 0.01, Seider VCM) is built on wp/W3 with no ADR text.

## 2. Open questions with their recorded defaults

Each row is verbatim from Rulings (line given). Columns: Id, Question, Needs, Default. For every row: `accept:` the recorded default; `alternative:` take the other reading (the question stated the other way).

### Q-R5-1, Q-R5-2 (§18.8, Rulings:1616-1617)

| Q-R5-1 | Amend `F6-compiled-v1` in place, or register `F6-compiled-v2`? | user preference (record form) | In place (R5-b; X08 ruling 4's precedent). Reversible by one commit that registers v2 with this document and restores v1's two entries |
| Q-R5-2 | At β* ∈ {0, 1} on a `single` face (WO3b's T-100/T-101 tops and bottoms), does every Newton iterate keep x[β] bitwise β*? An iterate at 1e-20 instead of 0 opens the XP point as an interior β and is refused `state_point:PBETA:single_interior`, whatever the tolerance | fact: WO3b's x[β] at every iterate of the four edge targets (the route starts x[β] at β*, `_start`) | WO3b asserts x[β] == β* bitwise at each solution and reports any iterate that differs; a miss is a STOP to the design lane, never a clamp or a looser tolerance (measured here: bitwise at an interior β on the sheet from four starts) |

### Q-F1-1, Q-F1-2, Q-F1-3 (§19.8, Rulings:1803-1805)

| Q-F1-1 | Which card carries §19.5's three sentences? | user preference (record form) | The W3 amendment card (U-2 (a)) beside §17.5's; W3-F1-WO is built on `wp/W3` before it (reversible: one commit) |
| Q-F1-2 | Should the solver's faceless scalar test (`phase/stability.py:144`) take −τ_tm too, for one rule at C = 1? | fact: F0 and `tests/f5` with that line changed (a moved flag, witness or registered run) | No: it is phase logic on a path no β edge reaches, and the verifier fails its stated witnesses either way. Revisit if a faceless C = 1 claim is FAILED by a sign disagreement |
| Q-F1-3 | Should F1-b's flag also apply to a C > 1 `stability` pass with a negative value? | fact: whether any C > 1 verifier pass row carries a value < 0 without the claim's flag (the claim flags at 1e-7) | No; C > 1 rows unchanged |

### Q-S1-1, Q-S1-5 (§17.9, Rulings:1445 and 1449); Q-S1-2 to Q-S1-4 are build-lane scope questions with defaults and are not asked here

| Q-S1-1 | Do §17.5's ADR texts go on the W3 amendment card (U-2 (a)) beside §13.1's, §14.3's and §16.4's? | user preference (record form) | Yes; the WOs are built on `wp/W3` before the card (reversible), and W3 merges only after it |
| Q-S1-5 | Is a split face's edge needed in 0.7 (quality 0 or 1 on a sheet or other split method)? | user preference (scope) | No; refused typed (S1-c); building it amends D6 or Q5.R7 for an incipient slot and the claim (ADR 0081) to carry W |

### Q-S2-1, Q-S2-2, Q-S2-3 (§20.9, Rulings:1976-1978)

| Q-S2-1 | Which card carries §20.6's two texts? | user preference (record form) | The W3 amendment card (U-2 (a)) beside §17.5's and §19.5's; W3-S2-WO is built on `wp/W3` before it (reversible: one commit) |
| Q-S2-2 | Does a C_active > 1 dew edge (β\* = 1) certify inside a flowsheet? | fact: the first run with one (W3-WO6, or a T-100 variant with a C_active > 1 top) | A1 at stream 7 stands for it; a refusal or FAILED there is a finding to the design lane, not a re-pin |
| Q-S2-3 | Should the completion also test the incipient's character at W (Π), as the solver's extra-slot test does? | user preference (scope) | No: the `saturation` row judges the character from the verifier's own search (§17.7); a second test in the opening would duplicate it |

### Q-S3-1, Q-S3-2, Q-S3-3 (§21.9, Rulings:2199-2201)

| Q-S3-1 | Which card carries §21.6's four texts? | user preference (record form) | The W3 amendment card (U-2 (a)) beside §17.5's, §19.5's and §20.6's; W3-S3-WO is built on `wp/W3` before it (reversible: two commits) |
| Q-S3-2 | Accept that the separator's T mode is refused at admission on the four delegating methods in 0.7 (the price of a unit-level token)? | user preference (scope) | Yes: it certifies there only on the two single-component methods (§21.1), where the unit is degenerate; revisit with S3-c's foundation |
| Q-S3-3 | Is FINDING W3-S3-F1's untyped `DomainError` also reached by `std.heater`'s T mode on `composed.wilson-ig-v2`? | fact: the heater's coverage case with `{derived: T}` on that method through `run_case` | A build-lane item, not in W3-S3-WO: the TP point's unknown-property failure becomes the typed `construct_unavailable(property:v:composed.wilson-ig-v2, F4-WO4)` that X10G.C15 already pins for the pump |

Action text for the rows:

| Id | `accept:` (default) | `alternative:` |
| --- | --- | --- |
| Q-R5-1 | amend `F6-compiled-v1` in place | register `F6-compiled-v2` (one commit, restores v1's two entries) |
| Q-R5-2 | WO3b asserts x[beta] == beta* bitwise at each solution; a miss is a STOP to the design lane (closed by §22: not in a 16-stream LU, answered no) | allow a rounding band on x[beta] (a tolerance; rejected by §22 S4-b) |
| Q-F1-1 | §19.5's three sentences go on the W3 amendment card | a separate card |
| Q-F1-2 | the solver's faceless scalar test (`phase/stability.py:144`) keeps its rule | take -tau_tm there too (a phase-logic change; F0 and `tests/f5` must be rerun) |
| Q-F1-3 | no flag on a C > 1 stability pass with a negative value; C > 1 rows unchanged | extend F1-b's flag to C > 1 |
| Q-S1-1 | §17.5's ADR texts on the W3 amendment card | a separate card |
| Q-S1-5 | no edge on a split face in 0.7; refused typed | build it (amends D6 or Q5.R7 and ADR 0081 so the claim carries W) |
| Q-S2-1 | §20.6's texts on the W3 amendment card | a separate card |
| Q-S2-2 | A1 at stream 7 stands for a C_active > 1 dew edge; a refusal or FAILED there is a finding, not a re-pin (see item 6) | build a T-100 variant with a C_active > 1 top |
| Q-S2-3 | no second test of the incipient's character in the opening; the `saturation` row judges it | add the Pi test at W to the completion |
| Q-S3-1 | §21.6's texts on the W3 amendment card | a separate card |
| Q-S3-2 | the separator's T mode is refused at admission on the four delegating methods in 0.7 | build beta/P on the delegated face now (two foundations, outside 0.7) |
| Q-S3-3 | the heater's untyped `DomainError` is a build-lane item outside W3-S3-WO, no card needed | fold into W3 |

## 3. The R5 erratum line (§18.5, Rulings:1573-1575)

Source: Rulings:1573-1575 (the sentence "ADR text: none for the values ..." ends in the erratum line). Also §19.5 and §20.6 and §21.6 repeat it for their steps (items 1e to 1g).

> history, not a pin (no test reads it against the registry).
>
> ADR text: none for the values (X08 ruling 4's finding: ADR 0065 names the policy, not its values; the solve-policy
> schema's `scales` and `residual_tolerances` are open maps; `docs/interfaces-frozen.md` names no policy value). One line
> joins §17.5's erratum to ADR 0065 Amendment 9 on the W3 card: "row 5 (W3-WO3b) carries W3-R5-WO (W3 rulings §18) as
> its step 0, before its `{derived: vapor_fraction}` solves."

- Default: accept (Q-R5-1: in place).
- `accept:` the line "row 5 (W3-WO3b) carries W3-R5-WO (W3 rulings §18) as its step 0, before its `{derived: vapor_fraction}` solves" joins the ADR 0065 Amendment 9 erratum; no ADR text for the policy values; the four re-pins MV1 to MV4 stand.
- `alternative:` register `F6-compiled-v2` (Q-R5-1) and re-take MV1 to MV4 against it.

## 4. ADR 0064 Amendment 6 (Proposed; `docs/adr/0064-F5-phase-equilibrium.md`:902-975 on wp/W3)

Action text is in `docs/derivations/W3-U2-card-text.md`:23-26: "accept ADR 0064 Amendment 6 (the C > 1 near band contains 0; STAB1.A2's vanishing state is near_threshold)". Decision 1 and the A2 bullet, verbatim (ADR:911-923):

>
> 1. **Q5.R3's near band at C > 1** (adopts W3 rulings §4, W3-R1-5, as ADR text): `near_threshold` at C > 1 is set iff
>    tm_min is defined and |tm_min| ≤ 1e-7 (10 τ_tm). The band contains 0. Q5.R3's "|tm*_min| ∈ [1e-9, 1e-7]" is
>    withdrawn at C > 1. C = 1 keeps |tm| ≤ τ_tm, which already contains 0. τ_tm, the witness rule (tm* < −τ_tm) and the
>    result words do not change. `phase/stability.py` on wp/W3 implements this (`near = tm_min is not None and
>    abs(tm_min) <= NEAR_BAND[1]`). `NEAR_BAND[0]` decides nothing.
> 2. **STAB1.A2 as amended** (the full bullet, replacing Amendment 5's):
>    - **STAB1.A2** *Stable side and the vanishing state.* WH-338: `pass`, `local`, tm_min within 1e-10 of
>      `….expected.v2.tm_min` (0.0137120896, the vapour), and not `near_threshold` (tm_min above 1e-7); v1 forced:
>      tm_min of `….expected.v1` (0.5274583469). At z of WH-340 and T = `bubble.T_double`: `pass`; job 2 runs and sets
>      tm_min, |tm_min| ≤ 1e-12 (the reference −1.34e-16; the floor about 3e-15); `near_threshold` (the phase boundary
>      lies inside the C > 1 band |tm_min| ≤ 1e-7, Amendment 6).
>

It also takes the items of items 1d and 1e (§17.5, §19.5) when those are accepted; they are Amendment 6 text of the same ADR.

- Default: accept (A6-Q2: the W3 amendment card; wp/W3 does not merge before it).
- `accept:` accept ADR 0064 Amendment 6 (the C > 1 near band contains 0; STAB1.A2's vanishing state is near_threshold). Nothing pinned moves.
- `alternative:` reject it; the C > 1 band keeps Amendment 5's lower edge [1e-9, 1e-7], wp/W3's code (`NEAR_BAND`) and the two test lines revert, and PB-C prop loses its flag.

## 5. K03 section 5.3 (e) and the register rows R-1123 and R-1122

### 5a. K03 section 5.3 (e) (§22.3, Rulings:2279-2289) and R-1123

Source: Rulings:2279-2289 (the Proposed text); built text in `docs/derivations/K03-solver-spec.md`:170-172 on wp/W3; `docs/decision-register.md`:21330-21345 on wp/W3.

Text of §22.3, verbatim:

> > *Amended 2026-12-19 (Proposed; design lane, W3 rulings §22; register R-<next>; W3 card batch).* **(e) Pinned
> > components (R-<next>).** After the step is solved and unscaled, and before α_max is computed, every component `k`
> > for which some row `r` has exactly one nonzero Jacobian entry, `J_rk` (the unscaled `J`, duplicate entries summed),
> > and `F_r(x) == 0.0` bitwise, takes `d_k := +0.0` when `d_k ≠ 0.0`, and the step record's entry `+0.0` with it.
> > `J` is nonsingular (its factorization just succeeded), so row `r` alone fixes the exact Newton step on `k` at zero;
> > only the factorization's rounding is discarded, as R-064 discards it on `Z*`. No tolerance: a row with `F_r ≠ 0.0`
> > or a second nonzero entry is untouched. α_max, the landing, the release, (c) and (d) read the direction so taken. A
> > component that opens an attempt on such a row therefore stays bitwise at its value at every trial and iterate of
> > the attempt unless the problem's `trial_map` moves it.

RESTRICTION to be restated (S4-a'): the build did not apply the generic rule. `docs/derivations/K03-solver-spec.md`:172, verbatim:

> *Build note (W3-S4-WO, 2026-12-19; DECISION W3-S4-WO-3; not part of the Proposed text).* Built under W3 rulings §22.5's pre-ruled fallback S4-a′: the generic rule moved F0 M4 (two SYN-001 state trails) and five pinned tests, so (e) applies only to the components a problem lists in `Problem.exact_columns` (default empty: the core without (e), bit for bit); the v2 compiled problem lists its derived `vapor_fraction` X inputs. Whether this paragraph is restated with that restriction is the design lane's (W3-S4-WO report).

R-1123 "Chosen" (decision-register.md:21335-21340), verbatim:

> **Chosen.** K03 §5.3 (e): a row with exactly one nonzero entry `J_rk` of the unscaled `J` (duplicates summed) and
> `F_r == 0.0` bitwise fixes the exact Newton step on `k` at zero, so `d_k := +0.0` with its step-record entry, before
> `α_max`. Built under §22.5's pre-ruled fallback **S4-a′** (DECISION W3-S4-WO-3): only the components a problem lists in
> `Problem.exact_columns` (empty by default; the v2 compiled problem's derived `vapor_fraction` X inputs), because the
> generic rule moved F0 M4 (two SYN-001 state trails) and five pinned tests. Falsifier: the specifier's scratch patch
> (§22.1, VCM probe CONVERGED VERIFIED). Gates: W3S4.A2, the Q7 probe at the WO's head, `P1 PASS P2 PASS P3 PASS P4 met |

The text to accept, restated with the S4-a' restriction (the build lane's proposal; the design lane words it): "(e) applies only to the components a problem lists in `Problem.exact_columns` (default empty, which is the core without (e), bit for bit); the v2 compiled problem lists its derived `vapor_fraction` X inputs. For a listed component k with a row r whose only nonzero unscaled Jacobian entry is J_rk and F_r(x) == 0.0 bitwise, d_k := +0.0, and the step record's entry +0.0 with it." The sentence of §22.3 without this restriction would move F0 M4 (two SYN-001 state trails) and five pinned tests (W3-S4-WO census, DECISION W3-S4-WO-3).

- Default: accept the restricted rule, status Proposed, with R-1123 as registered (Q-S4-3: the W3 amendment card).
- `accept:` accept K03 section 5.3 (e) restated with the S4-a' restriction (`Problem.exact_columns`) and register row R-1123.
- `alternative:` reject (e); the VCM case stays FAILED (W3-WO6b-F1) and the exactness of the beta/P edge under a rounding-level Newton step is unresolved.

### 5b. R-1122 (decision-register.md:21315-21328 on wp/W3)

> `flash:PBETA` (the material layer serves its beta/P points) and `std.component_separator` requires it, so the separator
> on the four delegating methods is `capability_missing(flash:PBETA)` at admission and its four matrix rows move `built`
> to `limitation` (X10G section 6's move rule; counts 54 / 5 / 19 / 52 / 26 of 156). The price is that the separator's T
> mode is refused with it on those four methods.
>
> **Rejected.** beta/P on the delegated face now (two foundations, outside 0.7); re-specifying the case in T mode (not
> VERIFIED on two methods, needs a grammar extension); a new token name or a sixth class.
>
> **What would reopen it.** A delegated-face beta/P registration and a beta edge on a `split` face (ADR 0064 amendment).

- Default: accept (it is the register form of item 1g's four texts; Q-S3-2 asks the price).
- `accept:` keep R-1122 as registered.
- `alternative:` reopen it by a delegated-face beta/P registration (R-1122's own "what would reopen it").

## 6. Q-S2-2: the fact (Rulings:2333-2339, §22.6)

> The default stands; no variant is needed for W3. This case has no C_active > 1 dew edge (stream 7 is T-specified).
> With (e) it certifies a C_active = 2 bubble edge inside a flowsheet (beta_12, every row `pass`) and two C_active = 1
> dew edges (beta_11, beta_14), so S1-a's incipient rows at both signs `s = ±1` are exercised in the flowsheet; what
> stays untested in one is the extra-slot character test at β\* = 1 with C_active > 1, for which §17.1's stream-7 unit
> check (A1) stands. Q-S2-2 stays open with its default.

The fact: beta_12 is a bubble edge (C_active = 2); the dew edges beta_11 and beta_14 are C_active = 1; the case has no C_active > 1 dew edge. The statement is pinned by the S1 test of W3-WO2/RV2 (W3 review 2 S1: "asserted but not checked by a test"; W3-RV2 adds the assertion, brief `docs/briefs/LINE07-W3-RV2.md`). Q-S2-2 stays open with its default.

- Default: A1 at stream 7 stands for the C_active > 1 dew edge.
- `accept:` the statement as restated here, pinned by W3-RV2's S1 test; Q-S2-2 stays open.
- `alternative:` require a measured C_active > 1 dew edge in a flowsheet before merge (a T-100 variant with a C_active > 1 top).

## 7. The separator's dormant h_I against W4-F3's +0.0

Source: `docs/W3_DECISIONS.md`:2227-2231 on wp/W3 (section W3-WO6b), verbatim:

> - **Separator against W4-F3** (the branch existed, DECISION W3-WO3b-1). Equal: amounts ξ_c n_I,c / (1 − ξ_c) n_I,c,
>   P = p_top / p_bottom, ĥ from each outlet's derived XP point (PBETA for a β spec). Differs: (1) a dormant outlet
>   takes ĥ_I, not W4-F3's `+0.0`: the forms `top_dormant`/`bottom_dormant` label the outlet `first_inlet` (ĥ = ĥ_I),
>   so ĥ_I is the label row's root; `+0.0` is the feed's D7 `zero` label (a feed has no inlet). (2) An outlet without a
>   derived spec (duty mode) takes ĥ from `sep_energy`, and Q is written (W4-F3 names neither). Kept as built.

- Default: kept as built (the outlet label is `first_inlet`, so h_I is the label row's root; `+0.0` is the feed's D7 `zero` label).
- `accept:` keep the separator's dormant outlet at h_I and the duty-mode energy from `sep_energy`, as built.
- `alternative:` change the start rule to W4-F3's +0.0 for a dormant outlet (a code change in W3-WO3b's separator branch; the form labels would also change).

## 8. Code health

Sources: `docs/reviews/W3-review-2.md`:40-46 (S2, verbatim below); `docs/W3_DECISIONS.md`:2607-2610 on wp/W3 (the close figures). CH07 is the paydown (`docs/LINE07_STATE.md`:55: restructures multiphase.py, phase_check.py, v2_certificate.py, v2_compiled_run.py, material/model.py; `contract.py` is not on its list).

> - **S2: code health has no paydown item for `phase/contract.py` (+28.5).** Over main the debt rises 1830.30 ->
>   1934.20 (+103.9; measured: `v2_compiled_run.py` +35.0, `contract.py` +28.5, `multiphase.py` +18.1 and a new
>   `huge_file` at 2023 NLOC, `material/model.py` +10.9, `phase_check.py` +7.1, the rest +7.3 less −9.0 in
>   `structure_v2.py` and `binding.py`). CH07 (`docs/LINE07_STATE.md:55`) restructures five modules. `contract.py` is not
>   one of them, and W3_DECISIONS logs no DECISION for its rise. W3-WO3b-2's paydown names `application/v2_start.py`,
>   which does not exist (codehealth's doc warning on W3_DECISIONS.md:1905). Correction: add `contract.py` to CH07's
>   list, or log a DECISION naming its paydown, and point WO3b-2's paydown at CH07's `v2_compiled_run.py` item. Nothing

Figures: wp/W3 against main, debt 1830.30 -> 1934.20 (+103.9; DIFF FAIL); `phase/contract.py` +28.5 (no DECISION logged; paydown to be added: S2); `v2_compiled_run.py` +4.0 in the start-rule work order, `_reactor_start` +2.0, `_heater_start` +2.0, `_target_flow` +1.0 less 1.0 (W3_DECISIONS.md:2258-2262; the brief names this "W3-WO7", the log places it in W3-WO6b). Paydown: CH07, one start context for the five start branches (-10.0).

- Default: accept the rise as logged, with `phase/contract.py` added to CH07's list (or a DECISION naming its paydown) and WO3b-2's paydown pointed at CH07's `v2_compiled_run.py` item; the paydown runs before REL070.
- `accept:` merge wp/W3 with debt 1830.30 -> 1934.20 and CH07 as the paydown (contract.py included).
- `alternative:` pay the rise down on wp/W3 before the merge (a split of contract.py and the start branches; delays the merge).

## 9. ADR 0065 Amendment 9-5: check (7) misgrade (NEW; DECISION LINE07-W3-RV2-M1, review M1)

Source: `docs/adr/0065-F6-unit-model-framework.md`:887-889 on wp/W3; `docs/LINE07_DECISIONS.md`:5173 on main; `docs/reviews/W3-review-2.md`:18-30. The Accepted text:

> - check (7): `bounds_and_domain.<unit>.outlet_amounts`, value max(0, −min over the unit's outlet carried amounts) (0.0
>   when every amount is ≥ 0), tolerance `KIND_TOLERANCE["molar_flow"]`. A miss grades the run UNVERIFIED; it is not a
>   refusal.

The code grades a check (7) miss FAILED (`verify/verdict.py:233`: a `fail` in `bounds_and_domain` is a FAILING category; on a CONVERGED run `false_success_detected`), as the turbine's rows do.

Erratum text: "A miss grades the run UNVERIFIED" becomes "A miss grades the run FAILED (`bounds_and_domain`, as the turbine's rows)".

- Default (a): the erratum.
- `accept:` (a) the erratum to ADR 0065 Amendment 9-5: a check (7) miss grades the run FAILED (`bounds_and_domain`, as the turbine's rows); W3-RV2 adds the pinning test.
- `alternative:` (b) change the code so a check (7) miss grades UNVERIFIED (move the row out of `FAILING_CATEGORIES`'s reach in `verify/verdict.py`; a design-lane change), and flip W3-RV2's test.

## 10. X11-FD1

Sources: `docs/derivations/X11-registration.md`:345-352; `docs/derivations/W3-U2-card-text.md`:28-30; `docs/LINE07_DECISIONS.md`:4160; `docs/LINE07_STATE.md`:82 ("X11-FD1 pending"). The W3-U2 text says: "X11-FD1 (`docs/derivations/X11-registration.md` §9 on wp/X11): profile `w3`'s `ideal_gas_cp` origin {computed} -> {measured} (ADR 0061 D12), five record SHAs re-pinned; a W3 work item before the merge, covered by the X11 card."

Belongs on this card: NO. It is a W3 work item (one line in `legacy_profiles.yaml`, `records_legacy_index.py --write`, five record SHAs re-pinned) covered by the X11 card (ADR 0061 D12, accepted 2026-12-17, `ofs-line07-x11-adr`), not an ADR text to accept here. It matters to this card only as a sequencing fact: it is pending, and if W3 merges first it becomes X11-WO4 on the X11 branch (X11-registration.md:433). The orchestrator may list it on the card as a note, not as an item.

## Summary

| # | Item | Default | One-line consequence |
| --- | --- | --- | --- |
| 1a | §13.1 witness slot born on its declared branch; ADR 0064 64-c wording | accept | VCM flash holds the right branch; X08 cases must not move |
| 1b | §14.3 ADR 0025 D3 sentence (near entry names claimed tm_min) | accept | near entries carry the claimed number, no document changes |
| 1c | §16.4 ADR 0081 sentence (held root names a branch) | accept | verifier reads the held root on its branch |
| 1d | §17.5 ADR 0064 Am. 6 items and ADR 0065 Am. 9 erratum (rows 3, 5, 9-7) | accept | beta/P point semantics recorded; beta column one-sided |
| 1e | §19.5 C = 1 witness rule, near flag, Am. 9 step 0b | accept | C = 1 rows take Q5.R3's rule; no stored row moves |
| 1f | §20.6 ADR 0081 D2 paragraph, Am. 9 step 1b | accept | claimed incipient completion has ADR text |
| 1g | §21.6 ADR 0062 D2, 0060 D4, Am. 9 row 5 (6), Am. 8 / X10G 6 | accept | four separator rows become limitation; counts 54/5/19/52/26 |
| 1h | K03 5.4 sentence and cycle-start ADR 0065 amendment (ADDED) | accept | cycle start has ADR text; orchestrator decides if on this card |
| 2 | Q-R5-1, Q-R5-2, Q-F1-1..3, Q-S1-1, Q-S1-5, Q-S2-1..3, Q-S3-1..3 | the recorded defaults | no variant is built; each stays reversible |
| 3 | R5 erratum line (Am. 9 row 5 step 0) | accept, in place | policy v1 amended in place, MV1 to MV4 stand |
| 4 | ADR 0064 Amendment 6 (Proposed) | accept | C > 1 near band contains 0 |
| 5 | K03 5.3 (e) with S4-a' restriction, R-1123; R-1122 | accept restricted | VCM beta/P edge exact; F0 unmoved; generic rule rejected |
| 6 | Q-S2-2 fact (beta_12 bubble edge; no C_active > 1 dew edge) | A1 at stream 7 stands | pinned by W3-RV2's S1 test |
| 7 | Separator dormant h_I vs W4-F3's +0.0 | keep as built | no change |
| 8 | Code health +103.9 (contract.py +28.5, v2_compiled_run.py +4.0) | CH07 pays down | merge with a debt rise, contract.py added to CH07 |
| 9 | Erratum to Am. 9-5: check (7) miss grades FAILED | (a) erratum | code stays; (b) would change verdict.py |
| 10 | X11-FD1 | not on this card | a W3 work item under the X11 card |

Counts: 10 items (item 1 has 8 parts, 1a to 1h; 1h is added); 0 NOT FOUND of the brief's sources. Two points are not as the brief states them: the "+4.0 in W3-WO7" is logged under W3-WO6b; and 1h's status on a card is NOT FOUND.

## Card-level options

- **A)** accept every item at its default and merge wp/W3 into main after CI is green on all four legs.
- **B)** hold the W3 merge and send items back to the design lane.

## Orchestrator note (2026-12-19)

1h checked on wp/W3 484c0374: K03 §5.4 (`docs/derivations/K03-solver-spec.md:174-184`) has no trial-map sentence, and
ADR 0065 has no cycle-start text; both are still only in the rulings and `W3-cycle-start.md` §8. 1h therefore stays on
this card (U-2). Item 8's "contract.py added to CH07" widens card `ofs-line07-codehealth` A from five modules to six;
option A of this card accepts that widening.
