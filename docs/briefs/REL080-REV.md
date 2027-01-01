# REL080-REV: the one `reviewer` pass over the preparation of 0.8.0

Do not spawn sub-agents yourself. Planned 150k context, hard stop 250k: at the stop write what is complete and end. Read `docs/LINE08_RULES.md` and through it `docs/LINE07_RULES.md`.
Worktree and branch: given at launch. No edit of code, tests or texts under review: you write `docs/reviews/REL080-prep-review.md`, commit it, and do not push. A planted fault goes in a scratch clone outside the repository. No em dashes.

**Question.** May the release candidate (K3) follow? Range: `a572b1d0e^..HEAD` (`git log --no-merges`). The packages of 0.8 (F7, TX, X13, X07b, CH08) had their own reviews and are not reviewed again. In this order:

1. **Release checks** (RP section 13 (3)): `scripts/wheel_l08.py`, `scripts/wheel_data_check.py`, `tests/test_rel_wheel_l08.py`, `tests/test_rel_v17_record.py`, `tests/test_rel_junit_cases.py`, `tests/test_rel_evidence_manifest.py`,
   `release/lines/0.8.json`, amendment A-18 in `docs/derivations/release-procedure.md` (parts 1 to 3 are accepted by the user's cards: judge whether the text and the tests do what they say, not whether to accept them). For each new check: can it pass while the thing it guards is broken? At 0.7.0 two checks could (`docs/reviews/REL070-prep-review.md`, M1 and M2). Plant such faults.
2. **To confirm or revert: T08.A32's v2 clause** (926980b4a, `tests/test_t08_w2_inventory.py`): it passes an exact copy of a vetted component under one `user.*` source, for `examples/reactor-records.json`. The rejected alternative is a register row, which would tell users that their own source is permitted. The reason is in `docs/LINE08_DECISIONS.md` (`grep -n 926980b4a`).
3. **The refusal of a run in time of a version 1 revision** (71f01afda): `application/validation_service.py`, `validation.py`, `v2_dynamic.py`, `v2_scenario.py`, `tests/tx/test_transient_version_1.py`. Can another path still give `internal_error`? Does any steady or version 1 answer change?
4. **Statements to users: is each statement what the original itself says?** `docs/briefs/REL080-notes-draft.md` (originals: code, schemas, tests, evidence manifests, ADRs) and the changed pages (`git diff a572b1d0e^ HEAD -- docs-site README.md examples/README.md`). A sample is enough: `docs/REL080_DOC_AUDIT.md` checked 594 statements. Take first:
   - four claims of the notes that rest on a log or a review only: the figures of `ipopt.opt`, the zero-feed fix, case N1, the old digests of the W3 records (FINDING W3-VCKEY-OLD);
   - the new text on the replay of an older bundle (`docs-site/guide/concepts.md`), its last sentence on version 1 included, and the resume text of `docs-site/guide/optimisation.md`;
   - the audit's six undecided statements: `optimisation.md` (thermal ports, "a fix is queued", zero flows, assessment regimes) and `install.md` (Windows).
   A statement about a source must be what that source says, not an abstract or a summary of it. "Not found" is not "absent": say what you searched. Say how many statements you checked, of about how many, and which you could not decide.
5. **Rule on these, each with a default:** (a) row U08 of the support matrix (`benchmarks/t08/support_envelope.yaml`) says that only an optimisation resumes; default: corrected in the fix round. (b) The messages `event_location_failed`, `reinitialisation_failed` and `checkpoint_incompatible` lack a hint; default 0.9. (c) `environments verify` says "as locked" while packages in the user's `~/.local` shadow the audited ones; `install.md` warns; default 0.9. (d) Defaults Q-3 to Q-7 of `docs/briefs/REL080-line-0.8.md` section 8.

**Established, do not repeat:** at the head F0 PASS; WA's 776 tests and `scripts/prepush.py` 16 of 16 at 926980b4a; WD's 505 tests of messages, pages, examples and surface; the 34 phrases once each in the notes draft. The served surface ends at link c_33.

**Output:** verdict in one line; must-fix (each with a failing case), should-fix, rulings, what the review does not establish. **Report, 200 to 300 words**, with the count of statements.
