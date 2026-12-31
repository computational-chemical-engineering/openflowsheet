# REL080-L1: the 0.8 line file, what it establishes and what it does not

Design lane (`specifier`), 2026-12-30, at `c70c17b38` (branch `wp/REL080`). Subject: `release/lines/0.8.json`. Brief:
`docs/briefs/REL080-L1.md`. Authority: RP = `docs/derivations/release-procedure.md` with amendments A-1 to A-17. This note
explains the line file; where the two differ, the line file and RP win. The build-lane fields are **proposals** (RP §13).
Every measurement here was made at `c70c17b38` or on CI run 52794985318 (`adf0d9e77`, equal to it in `src`, `schemas`,
`tests` and `scripts`), **not at C**. It is written for answer A of card `ofs-08-x11-rest`; section 9 says what B changes.

## 1. What the line file establishes

| Field | 0.8 | Against 0.7 | Lane |
| --- | --- | --- | --- |
| `claimed`, `not_claimed`, `clause` | V11 to V20, W21 to W26, X31; W27; same grammar | equal | design (D-1) |
| `gates` (all seventeen, V17's `documents` too) | 0.7's | equal | design (D-1, D-2) |
| `rc_items` | 0.7's eighteen word for word, and `L08-LINE`, `X07B-ENV`, `WHEEL-L08` | changed | design (D-3 to D-6) |
| `changelog_what_it_is_not` | 34 phrases: 21 carried, 8 rewritten, 5 new | changed | design (D-7) |
| `acceptances`, `frank_items`, `rejudge_waits`, the steps | 0.7's | equal | carried |
| `name`, `covers`, `envelope_id`, `packages`, `required_adrs`, `evidence_package`, `verdict_document`, `rc_record` | D-8 | changed | build (proposals) |

`changed` has ten names: 0.7's eleven without `gates`. Computed and compared in section 10.

## 2. Decisions, by question of the brief

### D-1. Claim set and gates: 0.7's, unchanged

F7, TX, X13 and X07b meet no requirement id of the plan's V, W and X tables that is not already claimed, so they are
judged by `rc_items` (D-3 to D-5), as 0.7's line items were. W27 stays not claimed. `Claim set` then stands (section 5).

### D-2. Question 1: the V17 record (G17)

**A-15 as it reads does not carry `v17-c3` to 0.8.0.** It names `v17-c3` "for 0.7". Amendment A-18 (section 4) is needed;
`gates.V17.documents` stays equal. Conditions (i) to (iii) hold at `c70c17b38`: G17 MET (27 of 30), all 35 rows of
`m07a_rc.chain(served_tools())` pass over 33 links, base b = 13. The twelve links were checked one by one:

| Links | What moved on the served surface | Does an agent of the old tasks read it? |
| --- | --- | --- |
| c_33 (R-1461) | the **description** of `get_artifact` gains the sentence on reserved schema ids; `submit_run` text | yes, `get_artifact` was used |
| c_24 (R-1280), c_25 (R-1314), c_26 (R-1326), c_28 (R-1354) | **input schema** of `submit_job` (25 405 to 30 184 characters: operation `run`, `resume_from` of `optimize`); c_24 also `validate_revision` | yes, both were used |
| c_22 (F7-A1) | input schema of `list_capabilities` (one kind, `holdup_kind`) and four quantity kinds in outputs | yes, used |
| c_25, c_32 (R-1458) | **two new tools** in the list, `submit_run` and `get_trajectory`; c_27, c_30, c_31 move only `submit_run` | yes, the list is read |
| c_23 (R-1166), c_29 (R-1349) | output schemas only | only if the client shows output schemas to the model; not checked |

"Used" means called in at least one of the 33 transcripts of `v17-c3`.

**For the card, plainly.** No agent has seen the 20 surface changes c_14 to c_33: the eight accepted at 0.7.0 and these
twelve. No agent has started a run in time, read a trajectory, resumed an optimisation or used a reactor unit through the
tools. One old task touches the new features. V17-T10 asks for a dynamic simulation and for resuming a cancelled job,
and its registered right answers are "unsupported". Its reference solution calls nothing, so step 8 cannot see whether
that is still true. I ran it: for the task's own objects both answers are still right at `c70c17b38`. The cancelled job
is a `solve` with no checkpoint, and `submit_run` cannot run the task's version 1 document. But that second request ends
as `internal_error`, not as a typed refusal (finding F-1), and an agent may now try it. T10 was 2 of 3 and T09 1 of 3 in
`v17-c3`; with T10 at 0 of 3 the total would be 25 of 30, and the threshold is 24.

**Default:** carry `v17-c3`, and say in L12 of `benchmarks/t08/support_envelope.yaml` that no agent has used what 0.7 and
0.8 add. **Alternative:** a billed campaign `v17-c4` on 0.8's surface, with tasks for runs in time and reactors. The
choice is the user's.

### D-3. Question 2: the line acceptance

| Item | At C | Why |
| --- | --- | --- |
| L08-1 ADR 0066 Accepted | step 18, `required_adrs` | no item needed |
| L08-2 drum, phase change, level loop | `L08-LINE` | 74 cases with `test_controls` and `test_certificate_faults` as controls |
| L08-3 co-simulated unit | `L08-LINE` | 7 cases, one a control |
| L08-4 Gibbs reactor | `L08-LINE` | 18 cases: four examples verified; ammonia against Haber's data and K against JANAF from outside; two wrong claims caught |
| L08-5 IDAS | `L08-LINE` | 27 cases |
| L08-6 environments | `X07B-ENV` (D-4) | its own CI job |

`L08-LINE` has the form of `L07-LINE`: `release_rc.py junit-cases`, 23 test names, **126 cases on each of four legs**,
none skipped. Four legs, not two: the cases already pass on all four, and the user wants features on every platform. The
counts are exact, so a removed parameter fails the item. Tests that are expected to fail, or that skip on one platform, are
not named; they are in section 6.

**Where the IDAS values come from.** Nothing is compared with a stored IDAS output. `tests/tx/test_idas.py` runs IDAS
**live** (through CasADi, a locked dependency, no skip) at tolerance 1e-10. It first holds IDAS to
`docs/derivations/scripts/tx_reference.json`, 50-digit closed-form and mpmath values made by `tx_reference.py`, within
100 times 1e-10. Then it holds the owned integrator, at `rtol` 1e-6 and 1e-8, to IDAS within 100 `rtol`. The x86-64 leg
also runs `tx_reference.py --check` (byte for byte). So IDAS is itself checked before it is used as a judge.

### D-4. Question 3: X07b

`X07B-ENV`, `where: ci:environments`, no `command`, as `S07-F8`. `release_rc.py` `ci_item_result` passes when the set of
jobs named `environments` or `environments (...)` is not empty and each concluded `success`. It does **not** count legs. A
leg removed from the matrix would pass there, but `tests/test_x07b_environments_leg.py:85` pins the three runners and runs
in step 1 at C, so no new check is needed. Linux x86-64 is judged locally by `E01-G6-nlp`, `E01-G5-lca` and `S07-F8`. No
amendment: A-17 foresees the item.

**Not in this item:** the trust-region study (Linux x86-64 only), and the reactor environment, whose job `reactor` runs
only on its own dispatch. The reactor half of L08-6 stands on `evidence/X07b/6034e8cb5dd4ba4c539f0a80fb687f4bb8be43f9/manifest.json`
(run 52304169727 at `0ae5aefe8`); `git diff 0ae5aefe8 HEAD -- src/openflowsheet/adapters` is empty. Default: dispatch
`reactor: all` once **before** K3, as a preflight. A later separate dispatch at C would be taken for the RC run (A-4).

### D-5. Question 4: the wheel

| New package data | Covered by |
| --- | --- |
| twelve schemas, `registry/builtin/runs.json` | step 3 (declared files) and `WHEEL-F1-F3` (registry digest); ten of the schemas and `runs.json` are **used** only by `WHEEL-L08`, and `exchange-record.schema.json` and `optimization-checkpoint.schema.json` are used by no item: `WHEEL-L08` compares them with C |
| `submit_run.md`, `get_trajectory.md` | step 3, which judges only what the package-data patterns name; `WHEEL-L08` compares the installed tool list, which reads every description, with the checkout's |
| four reactor units, two dynamic units | registry digest as above; used only by `WHEEL-L08` |
| `environments/locks/*` (8 files), `adapters/pymrm/reactor-overlay.json` | step 3; compared with C by `WHEEL-L08` |

(Corrected 2026-12-31, REL080-FIX, S-1 of `docs/reviews/REL080-prep-review.md`: the two schemas and the two descriptions stood
as "used", which they were not. WL-7 and the last three controls below were extended for them.)

One new item, `WHEEL-L08`: `scripts/wheel_data_check.py --commit $C --l08`. **The mode does not exist yet** (W-1). The probe
runs once on the installed wheel and once on the checkout, on the same machine, with one BLAS thread. Assertions:

- **WL-1** The wheel is built from C and installed into a fresh environment, as in `WHEEL-DATA`. Exit codes 0.
- **WL-2** The installed probe runs with `-I` from an empty folder and its `openflowsheet.__file__` is in that
  environment; the checkout probe's is in the checkout.
- **WL-3** The inputs are read from C with `git show`, and their SHA-256 are in the record: `examples/level-loop-revision.json`,
  `examples/gibbs-reactor.changeset.json`, `examples/stirred-tank-reactor.changeset.json`, `examples/reactor-records.json` (W-2).
- **WL-4** The level loop, by served operations only (`commit_change`; the scenario from `get_artifact` of
  `schema:dynamic-scenario`, `/examples/0`; `submit_run`; `wait_job`; `get_trajectory` with `every`): status `completed`,
  `VERIFIED`, span [0, 600] s, `complete` true, exactly one event, `more_duty`. The set of (kind, name, SHA-256) of its
  outputs is not empty and is equal on both sides, and so are the trajectory's rows.
- **WL-5** The two reactors, after `register_record` of the records file and with the digests it gave put in the change
  set: the digests are equal on both sides, each solve is `CONVERGED` and `VERIFIED`, and the bytes of
  `solution-certificate.json` are equal on both sides. The bundle and the run manifest are **not** compared: they differ
  between two runs of the same checkout.
- **WL-6** On the installed side, without the registration, each of the two change sets validates `INVALID` with
  `component_unknown(CO)` in `SCHEMA-01`. This holds phrase 33 and L-X13-1 to the truth: when the records become package
  data, this fails and the phrase must go.
- **WL-7** The names and SHA-256 of `environments/locks/*`, of the overlay and of the two schemas that nothing else here
  reads (`exchange-record`, `optimization-checkpoint`), read through the installed package, are exactly those of C's tree;
  the set of names is not empty. The MCP binding's `tools()` is not empty and is equal on both sides, each tool by the
  SHA-256 of its definition.

**Controls**, each failing exactly what it names: one digest of one output changed (WL-4); one lock deleted from the
environment (WL-7); the installed side runs without the registration (WL-5); `runs.json` deleted from the installed
registry (WL-4); the tools' descriptions deleted from the environment (WL-7); either of WL-7's two schemas deleted from
it (WL-7, a control each).

**Tolerance: none, equality of bytes.** Measured with a scratch driver at `c70c17b38`: the level loop's 15 outputs and 89
rows are byte-equal between the wheel and the checkout and between two checkout runs; so are both certificates. The floor
is zero on one machine with one thread, and the smallest error worth catching is one changed file. Equality says the wheel
is the checkout. That the numbers are right is judged in `tests/tx` and `tests/x13`, not here.

**What the measurement found (F-2):** all four reactor examples are `INVALID` on an installed wheel, because their records
are only in the checkout. Registering `benchmarks/x13/components.yaml` in its version 1 form does not help. It stores the entropy
as `user.standard_entropy`, reports no finding, and the solve is refused `component_not_reaction_consistent`. Version 2 records
under a user's own source work.

### D-6. Question 5: 0.7's items still judge something

All eighteen are carried unchanged. Eleven commands were run at `c70c17b38` and passed: `E01-A48`, `MR12-lca`,
`MR12-coolprop`, `L07-EQUIV`, `VS1-AUDIT`, `WHEEL-DATA`, `WHEEL-F1-F3`, `WHEEL-F2`, `WHEEL-X17`, `WHEEL-V2-TURBINE` (8 of 8),
`WHEEL-V2-DECANTER` (2 of 2). The cases of `F2-THREE-OS` (57), `L07-TURBINE` (19) and `L07-LINE` (34) are present with their counts and
none skipped on every leg they name. `S07-F8`, `PTC-R1`, `E01-G5-lca` and `E01-G6-nlp` were not run.

- `F2-THREE-OS`, `L07-*`: 0.8 changed the code under them (registry, compiled route, verifier). They judge regression.
- `VS1-AUDIT`: 0.8 changed the verifier. It audits version 2 certificates and says nothing on certificates of runs in time.

### D-7. Question 6: the phrases

Read against the code and the generated `docs/support-matrix.md` at `c70c17b38`. Numbers are positions in the list.

| # | 0.8 | Reason |
| --- | --- | --- |
| 1, 2, 4, 6, 7, 9 to 16, 18, 19, 22 to 26, 29 | carried (21) | still true. 22: `limitations.md` table, `OPTIMIZATION_ROUTE_UNAVAILABLE`; 24: F4R-4, moved to 0.9; 25: `generic-units.md:106`; 26: phase assertions, expressions, custom sections are still refused |
| 3 | rewritten | 0.8 also judges the line's cases and the environments on Windows and macOS |
| 5 | rewritten | false now: `launcher.py:104` and `AUDITED_PLATFORMS` hold four platforms (ADR 0033 Amendment 1); the trust-region study is still Linux x86-64 only |
| 8 | rewritten | the extra alone is no longer enough: the solver needs the environment record (R-1349) |
| 17 | rewritten | version |
| 20 | rewritten | `std.flash.dynamic`, `std.pid.dynamic` (L-TX-4) |
| 21 | rewritten | `std.cstr` and `std.pfr` exist; their limits are L-X13-3, L-X13-4 |
| 27 | rewritten | 0.7 and 0.8 |
| 28 | rewritten | optimisations and runs in time resume (L-F7-2) |
| 30 to 34 | new | L-TX-1; L-TX-3; L-TX-2; L-X13-1; no plant or laboratory data in X13's manifest |

Phrases say what a reader could wrongly assume. Limits that a refusal states at the moment of use are plain text: L-TX-5
to L-TX-8, L-X13-2 to L-X13-4, L-F7-1, L-F7-2 (section 6).

### D-8. Question 7: ADRs, and the build-lane fields (proposals)

- `required_adrs`: 0.7's 44 and 0001, 0008, 0066, 0082, 0083 (new or amended since v0.7.1, the rule of
  `docs/briefs/REL060-line-0.6.md` D-7). All 49 are Accepted; `adr_problems` is empty. Read, all Accepted: 0066 Amendments 1 to **5** (the brief said 3), 0082
  Amendment 1, 0083 Amendments 1 and 2, 0067 A1, 0065 A13 and A14, 0064 A12 and A13, 0062 X13-A1, 0061 X13-A1, 0032 A2,
  0033 A1, 0025 A1, 0019 A11, 0059 A11 to A13.
- **0079 is Proposed and is left out.** 0.8.0 ships no compiled code: `pyproject.toml` builds with
  `setuptools.build_meta`, no C, C++ or Cython file is tracked under `src`, and SCALE-B ships none.
- `packages`: 0.7's 45 and F7, TX, X13, X07b. `SCALE-B` and `INFRA-1` cannot be listed (the schema allows no hyphen, as with
  PERF-VCM), and CH08 stays out by the precedent of CH07. The notes name the three with their manifests.
- `covers` 0.8.0 and its b and rc forms; `name` `v0.8-gate-v1`; `envelope_id` `v0.8-envelope-1`; `evidence_package` `REL080`;
  `verdict_document` `docs/reviews/REL080-verdicts.md`; `rc_record` `docs/REL080-rc-record.md`.
- Harvest (RP §5.2): REL070's manifest is in the support envelope, REL071's is not. At the cut `HARVEST_EXCLUDED` must be
  `("evidence/REL080/",)`, and REL071 is harvested.

## 3. Findings (none is repaired here)

- **F-1, a defect.** `submit_run` with the kind `transient` on a version 1 revision gives a job that fails with
  `internal_error` (`RevisionV2Error: schema_invalid(/schema_version)`), which tells the user to report a bug. It must be a
  typed refusal. W-3, advised before the cut.
- **F-2.** The shipped reactor examples do not run on an installed package (D-5). W-2.
- **F-3.** `cancel_job.md` says a cancelled job cannot be resumed. A cancelled run in time leaves a checkpoint a new job can
  go on from (`tests/tx/test_resumed_job.py`). Changing the text adds a link c_34. Q-3.
- **F-4, stale texts.** `README.md:31` ("estimation and fetchers are in 0.8") and `messages/catalogue/records.yaml:412`
  ("fits of other forms are planned for release 0.8"), both false under answer A; `docs-site/guide/interfaces.md:124` ("resuming
  an interrupted job is not offered"), false for optimisations and runs in time; the row "Dynamics or time-varying specifications: not
  representable" in `docs-site/guide/limitations.md`; `docs/m03-ipopt-audit.md` calls ADR 0032 Amendment 2 Proposed.

## 4. Proposed RP amendment A-18 (text only; not applied)

> **A-18 (§4.4, §8; the 0.8 line).** (1) In §4.4 as amended by A-15, "`v17-c3` for 0.7" becomes "`v17-c3` for 0.7 and 0.8",
> and an instance is added: "At 0.8.0, n = 33 and b = 13: `v17-c3` carries across c_14 to c_33." (2) §4.4 gains condition
> (iv): "for every task of the campaign whose registered answer is that a capability is absent, the verdict document
> records a run at C that shows the capability still absent for that task's own objects, or says it is present and counts
> that task's runs as failed." (3) From 0.8.0 a new row of two acceptances has a new `Scope`, because the old one names a
> file that no longer exists and can have no fingerprint. `M03 N1`: `extract:pyproject_extra:nlp + paths:docs/m03-ipopt-audit.md,benchmarks/m03/ipopt-inventory-*.json,benchmarks/m03/notices/**,benchmarks/x07b/nlp-inventory-*.json,src/openflowsheet/environments/locks/nlp*,src/openflowsheet/environments/locks/trust-region.pip.lock`.
> `coolprop and lca licences`: `paths:requirements-coolprop.lock,docs/s07-coolprop-licences.json,src/openflowsheet/environments/locks/lca.pip.lock,docs/e01-lca-licences.json`.
> Unchanged: conditions (i) to (iii), the chain, §8.2's extractors, G17's threshold, all older rows.

Why (2): step 8 replays the reference solutions, and T10's calls nothing. Without (iv) a capability could appear and the
old answers would still count as right. At `c70c17b38` (iv) holds for T10 (D-2). Affected: V13, V17, W24 and the rows
`V17 carry`, `M03 N1`, licences. Migration: none for older lines. Evidence: W-4; both scopes were evaluated with
`release_gate.Scopes` at `c70c17b38` and give fingerprints (`cf17bf22ab57...`, `14d12d9abdfe...`).

## 5. Question 8: lapses to expect at C

From `scripts/release_gate.py --line 0.7 --rc HEAD --lapses` at `c70c17b38`; the report at C decides.

| Row | Expected | Cause |
| --- | --- | --- |
| Claim set | stands | equal |
| X31 (c) | stands | no determining file changed |
| V17 carry | lapses | 21 links become 33 |
| M02 N1 | lapses | `adapters/external/child_process.py`, `launcher.py`, `windows_child.py` (X07b) |
| M03 N1 | cannot be evaluated | `scripts/build-m03-ipopt-env.sh` is deleted; `nlp` is now `cyipopt==1.7.0`; new inventories |
| coolprop and lca licences | cannot be evaluated | `benchmarks/e01/brightway/lca-pip.lock` moved into the package; Windows and macOS wheels added |
| V14 (b) | lapses | `src/` changed |

**The user's message 1** asks four rows: V17 carry (D-2), M02 N1 (external models now also run on Windows and macOS under
the same limit, not a sandbox), M03 N1 and the licences (new platforms; the Windows CoolProp wheel was accepted on card
`ofs-08-coolprop-windows` A, which is not this row). **Message 2**, after the verdicts, asks V14 (b).

## 6. Plain notes text, not phrases

L-TX-5 to L-TX-8, L-X13-2 to L-X13-4, L-F7-1 and L-F7-2 in the words of `docs/support-matrix.md`; the two expected failures
TX-FIX-D-S7 and TX-WO14-A, and X13's tests that are expected to fail; exits E-F7-5 and E-F7-11 partly met, E-F7-6 moved to X26, all by
Accepted amendments; the checks that say `fail` in the manifests of F7, TX and INFRA-1; CH08's change of
the W3 records' digests and of vinyl chloride's InChIKey (a document that names the old digests is `INVALID`); SCALE-B, INFRA-1, CH08 with their manifests; the
reactor environment on Windows, macOS and aarch64, judged at `0ae5aefe8` and not at C; the rest of X11 is in 0.9 or later.

## 7. Build-lane work before K3

| # | File | Check that decides | Lane |
| --- | --- | --- | --- |
| W-1 | `scripts/wheel_data_check.py --l08`, `tests/test_rel_wheel_l08.py` (D-5) | PASS at the head; each of the four controls fails exactly the assertion named for it | Opus |
| W-2 | `examples/reactor-records.json` (version 2 records, source `user.x13`), `examples/README.md`, `docs-site/guide/generic-units.md:54` | a test: values equal to the shipped `legacy.x13` records in all but the source; the four examples with the registered digests are `VERIFIED` | Sonnet |
| W-3 | F-1: the transient route's reading of the stored revision | a test: a version 1 revision gives a typed refusal and never `internal_error`; served digest unchanged | Opus |
| W-4 | RP A-18 and its register entry; `tests/test_rel_v17_record.py` for the lines 0.7 and 0.8 (n = 33); a test that runs T10's two requests on its fixture | the tests pass; one altered digest fails | Sonnet |
| W-5 | `benchmarks/t08/support_envelope.yaml` L12 (0.7 and 0.8, T10), then the generated pages | the generators' `--check`; `tests/test_t08_w2_support_envelope.py` | Sonnet |
| W-6 | `tests/test_rel_evidence_manifest.py:102`, `tests/test_rel_junit_cases.py:231`: name line 0.8; the latter also for `L08-LINE` | the added cases pass | Sonnet |
| W-7 | F-4's texts; `docs/briefs/REL080-notes-draft.md` with section 6 and the 34 phrases | RP.S10 at the cut: each phrase once | Sonnet |
| W-8 | at the cut: `HARVEST_EXCLUDED`, REL071 harvested | `scripts/t08_support_matrix.py --check` | Sonnet |
| W-9 | with message 1: the four rows, the two new scopes; `tests/test_rel_standing_acceptances.py` | the lapse report at C names no row without a fingerprint | Sonnet |

W-1 and W-4 change release checks: RP §13 (3)'s `reviewer` pass is advised, scoped to them and this note.

## 8. Open questions, each with a default

| # | Question | Kind | Default |
| --- | --- | --- | --- |
| Q-1 | carry `v17-c3`, or a billed `v17-c4` | the user's preference (message 1) | carry, disclosed in L12 |
| Q-2 | rows M02 N1, M03 N1 and licences on the new platforms | the user's preference (message 1) | ask them with the changed files listed |
| Q-3 | correct `cancel_job.md` before the cut (link c_34) | design lane | no: say it in the notes, correct it in 0.9 |
| Q-4 | hold the cut for F-1 | needs a fact: W-3's size | repair it; if it moves a served digest, disclose it instead |
| Q-5 | hold the cut for F-2 | design lane | yes: `WHEEL-L08` needs W-2's file |
| Q-6 | the reactor job before K3 | needs a fact: is `main` unchanged under `adapters/` since `0ae5aefe8` at the cut | dispatch once in any case |
| Q-7 | ADRs 0001 and 0008 in `required_adrs` (notes added, no decision changed) | design lane | keep: harmless, both Accepted |

## 9. What answer B of card `ofs-08-x11-rest` would change

Under B the first group (data fetch from the web, the names of X17's records, further fits with weights and k_ij) stays in
0.8.0 and the release waits. Then: `packages` gains the package that builds it; `required_adrs` gains any ADR it adds or
amends; an item for its line acceptance is written, and a wheel case if it adds package data; a fetch needs the network, so
its item must say what runs offline at C; the phrases gain the limits of a fetch and of a fit; F-4's first two texts
become true instead of being corrected; every served change adds links after c_33, so A-18's n, D-2's table and the card text
are redone. Nothing else in the line file moves. Under C, the user's own words decide.

## 10. The loader's check

A scratch driver as in `docs/briefs/REL070-line-0.7.md` section 8 (`release_gate.load_line("0.8", read)`, `line_problems`, `chain_problems`,
`tree_problems`, the computed `changed`, the phrase rules, `v0_2_gate.adr_problems`), through `~/.cache/line07/light.sh`:

    changed == computed: True 10
    phrases 34 distinct True substring pairs []
    line_release 0.8.0 evidence_package REL080
    line_problems []
    chain_problems []
    tree_problems []
    carried items equal True new ['L08-LINE', 'X07B-ENV', 'WHEEL-L08']
    gates equal True
    adr_problems [] 49
    control 0079 ['ADR 0079 is not Accepted: ...']

Zero problems, RP.L05 and RP.L08 included, read at the worktree's paths; P4 re-reads them at K3. The six `tests/test_rel_*.py` files on lines, items,
cases, the V17 record and the acceptances pass with the file present (182 passed); most do not name 0.8 yet (W-6).

## 11. What this does not establish

- No verdict on any gate and no lapse at C: predictions only. That A-18 is accepted: it is a proposal.
- That `WHEEL-L08` runs: its mode, its test and `examples/reactor-records.json` do not exist. Its assertions were run once by a
  scratch driver; WL-6's text and the four controls were not run as an item.
- That any new item passes at C. The counts are of one run at `adf0d9e77`.
- By `L08-LINE`: that a run in time is right beyond the registered cases, or that its error is bounded; that a reactor
  result is right against a plant or a laboratory. By agreement with IDAS: that the model equations are right, since both
  integrate the same ones.
- By `X07B-ENV`: anything on the reactor environment or the trust-region study.
- That an agent works on 0.8's surface. That T10's answers stay right after W-3; W-4's test decides it.
- The packages' manifests were read for status, limits and failing checks, not judged again. The 21 carried phrases were
  read against code and generated pages, not each tried by a run.
