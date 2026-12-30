# REL080-WA: a typed refusal, the reactor records, and the wheel item (opus-engineer)

Do not spawn sub-agents yourself. Planned 180k context, hard stop 250k: commit what is complete, write where you stopped, end. Read `docs/LINE08_RULES.md` and through it
`docs/LINE07_RULES.md`, then `docs/briefs/REL080-line-0.8.md` D-5, F-1, F-2 and section 7: they are the specification. Worktree and branch: given at launch (from wp/REL080).
Commit named paths, prefix `REL080`, no push. Log choices in `docs/REL080-WA_DECISIONS.md`. Runs through `~/.cache/line07/light.sh` or `.claude/skills/line07/run.sh`
with `LINE07_CORES`; independent test files side by side (`parfiles.sh`, at most 4 workers). No commit while tests run in the tree. No em dashes.

One commit per item, in this order:
1. **W-3 (F-1).** `submit_run` with the kind `transient` on a stored version 1 revision ends today as `internal_error` (`RevisionV2Error: schema_invalid(/schema_version)`). It becomes a typed refusal,
   before a job starts if the route allows it, with an existing message code if one fits. Precedents that catch the same error: `application/revision_run.py:277`, `application/capabilities.py:409`.
   Test: V17-T10's own document, and a version 1 document that is otherwise solvable; never `internal_error`; the text says what to do. The served digest must not move; if it must, stop and report.
   Also a test with T10's two requests (a dynamic run; resuming its cancelled `solve`): both still refused (A-18 part 2).
2. **W-2 (F-2).** `examples/reactor-records.json`: version 2 records under the source `user.x13`, equal to the shipped test records in every value but the source, so that a user of an installed package can
   register them and solve the four reactor examples. A test that does this through the public operations and finds `VERIFIED`, and the comparison of values. `examples/README.md` and
   `docs-site/guide/generic-units.md:54` say how. **Check X13-Q9 first** (`evidence/X13/*/manifest.json`, limitations: whether `benchmarks/x13/components.yaml` may ship in a wheel or an sdist). If the
   file would be shipped in either, stop at this item and report what decides it; a file in the repository only is not shipped.
3. **W-1.** `scripts/wheel_data_check.py --l08`, WL-1 to WL-7 and the four controls, as D-5 fixes them, with `tests/test_rel_wheel_l08.py`. Equality is of bytes. A check that ran nothing is a FAIL.

Acceptance: the item's command prints PASS at your head and each control fails exactly the assertion named for it; the touched test files, `tests/test_t07_*.py`, `tests/test_t08_w2_*.py`,
`tests/test_m07a_surface_chain.py`, `tests/test_f1_builtin_identity.py`, F0 (`scripts/corpus_identity.py --check`) and `scripts/registry_builtin.py --check` pass; ruff over the tree; `codehealth diff` line.
A moved pin that carries `compiler_sha256` or a digest is taken again in its own commit with the cause. Report 200 to 300 words: commits, last lines of the acceptance runs, what you did not check.
