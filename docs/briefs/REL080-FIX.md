# REL080-FIX: the fix round after the review of the preparation of 0.8.0 (opus-engineer)

Do not spawn sub-agents yourself. Planned 150k context, hard stop 250k: commit what is complete, write where you stopped, end. Read `docs/LINE08_RULES.md` and through it `docs/LINE07_RULES.md`.
Worktree and branch: given at launch. Commit named paths, prefix `REL080`, one commit per item, no push, no version bump. No em dashes.

**Task.** Repair S-1 to S-7 of `docs/reviews/REL080-prep-review.md`, "Should-fix, before C" (read that section; it holds each failing case and the repair). The rulings there are settled. Per item:

- **S-1** `scripts/wheel_l08.py`: `l08.data_files` also compares the installed `mcp.tools()` with the checkout's, and `exchange-record.schema.json` and `optimization-checkpoint.schema.json` by digest. New control: a wheel without `descriptions/*.md` must fail the assertion named for it; a wheel without either schema too. Correct table D-5 of `docs/briefs/REL080-line-0.8.md` where it claims more than the item does. If the text of the item or its assertions in `release/lines/0.8.json` names the count of controls or files, move it along.
- **S-2** `benchmarks/t08/support_envelope.yaml`, U08: "Resume of anything but an `optimization` or a `transient` job"; both resumes named, each with its operation read from the code. Then the generated pages through their generators. If a digest or a fixture reads this file, take it again by its generator and say which.
- **S-3** the comment in `release/lines/0.8.json:18-25`.
- **S-4** the three sentences in `docs-site/guide/optimisation.md:126-128`, the first also in `runs-in-time.md:113-114`. Read the code and the tests that the review names before writing.
- **S-5** `docs-site/guide/optimisation.md:191`: no release is planned for a repair.
- **S-6** a test in `tests/tx/test_transient_version_1.py`: a run in time whose revision is the id of its own scenario ends with a typed error. Prove that it fails with `parsed_revision` in `application/v2_dynamic.py:263` replaced by the plain parser, then restore.
- **S-7** register entry R-1465 in `docs/decision-register.md` for T08.A32's v2 clause (926980b4a; reason in `docs/LINE08_DECISIONS.md`, `grep -n 926980b4a`; confirmed by the review): the choice, the rejected alternative (a register row), what would reopen it, and the known width that the review names. Follow the form of R-1464.

**Not changed:** served descriptions and schemas (c_33 stays the last link), files in the scopes of A-18 part (3), anything under `src/`, the message catalogue.

**Acceptance:** `WHEEL-L08` PASS at your head with every control failing exactly its own assertion; `wheel_data_check.py` in its other modes PASS; `tests/test_rel_*.py`, `tests/test_t08_w2_support_envelope.py`, `tests/test_t08_w2_surface_digest.py`, `tests/test_t08_w2_inventory.py`, `tests/test_t08_w4_package_data.py`, the doc page tests and `tests/tx/test_transient_version_1.py`; `scripts/prepush.py` whole; ruff check and format; `codehealth diff` against the start (`~/Code/cce-code-health/.venv/bin/codehealth diff --base <start>`).
**Report, 200 to 300 words:** per item the commit and the proof; every check with its real result; the health line; decisions, each with its alternative.
