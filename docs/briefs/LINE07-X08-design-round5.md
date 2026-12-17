# LINE07-X08-design-round5: design round 5 (the public route does not admit X08's components)

Design lane, `architect`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` on main. Writes no
production code. Output: one ruling file `docs/derivations/F6-X08-round5-rulings.md` on **main** (at most about 140
lines, in the format of `docs/derivations/F6-X08-round4-rulings.md`), committed on main (named path, message
`LINE07: X08 design round 5 ruling`), not pushed. Report 200-300 words. Budget about 150k context: read by line range.

## The question

X08-WO3 (the decanter case on the public route, X08.A22 to A25; brief `docs/briefs/LINE07-X08-WO3.md`) stopped at its
premise check. The case runs CONVERGED and VERIFIED only on a patched route. Without the patches, the CLI route commits
the revision INVALID and `solve` refuses it (`revision_not_ready`, SCHEMA-01 `component_unknown(W, H, HO)`), on the wheel
and on the checkout. Rule on:

1. **Admission of record-defined components.** How the validation context learns a component that the project's records
   define (W, H from `benchmarks/x08/components.yaml`, registered by `api register_record`), given that
   `revision_context` (`src/openflowsheet/application/validation.py:579-593`) knows components only through the v1 basis
   table `component_basis` (`src/openflowsheet/models/revision_flowsheet.py:230-238`), which falls back to SYN-001's
   basis (A, B, C). The run path already reads component facts from the locked records (DECISION S3-6,
   `docs/F6_DECISIONS.md:486` on main; `_facts`, `application/v2_compiled_run.py:1385` in the worktree).
   `validate(revision, task)` takes no store today. **Registered decision in the way:** R-569
   (`docs/decision-register.md:11720`, 2026-10-22, design lane, S04 ruling Q2) made the `record_source` route a typed
   refusal (`components_unsupported`, U02). Say whether the ruling narrows or reverses R-569, and write the new register
   entry's text if it does. Say whether a frozen interface (plan §2.1, §2.2) or a served digest changes, and whether an
   ADR is needed or an existing ADR's acceptance card can carry the text (0063, 0064, 0065 cards are still open).
2. **HO in the parameter set.** §4 of the X08 registration says "components W, H", but the registered pr_kij parameter
   set also has rows naming HO; ADR 0061 D10 then forces HO into `component_set` or the lock refuses
   (`parameter_set_component_missing`). The engineer's default: list HO in the change set, unused (no byte moves). The
   alternative: a W-H-only set record (moves the legacy index). Rule whether an unused, zero-feed or absent HO changes
   the case's problem (C, the signature, A22's checks) and pick one.
3. **The work order.** Files, acceptance checks with numbers, identity expectations (`compiler_sha256` 276e03ae,
   `registry_sha256` 04e2648c, F0), and how X08-WO3 resumes after it (its brief stays; say what changes in it).

## Facts (measured)

- X08-WO3's premise table and anchors: worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch
  `wp/X08` head 6cf34660, `docs/F6_DECISIONS.md` lines 3188-3218 (`## X08-WO3`). Rows: (a1) records register in the
  project: yes; (a2) public route accepts W, H: **no** (above); (b) `run_v2_compiled` called directly with the default
  stack, no monkeypatch: CONVERGED and VERIFIED, only `phase_admissibility.feed#feed.spec` `not_applicable`; (c)
  `std.decanter` and sinks dispatch through the registry factory (`v2_compiled_run.py:291-316`): yes.
- The wheel does not package `benchmarks/x08`; on the wheel the project store is the only source of the records.
- The engineer's size estimate: about 30 lines in `validation.py`, 40 lines of store plumbing (commit validation,
  `admission.py:181`, v2 admission), 80 lines of tests. Digest impact not established.
- The unpatched solve is slow: still running after 6 min 13 s CPU (end not timed); the patched test runs in seconds.
  Not a question for this round; note it if the ruling bears on it (S-5 replays the case twice on the wheel).
- wp/X08 battery at a952bdb5: 4986 passed, 7 xfailed, 0 failed; slice 8/8; matrix 26/55.

## Rejected (do not reopen)

Running the case on the patched route as the A22 evidence (§4 requires the public route); declaring phases in the
change set; editing the decanter, the stability layer or the RR (X08-WO2 to WO2d are final); a second e2e script.

## Report

The three rulings in one line each, the register/ADR consequence, the WO's acceptance in brief, tokens used.
