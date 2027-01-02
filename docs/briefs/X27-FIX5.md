# X27-FIX5: the repairs of review 2 (`opus-engineer`)

Worktree `.claude/worktrees/x27w4`, branch `wp/X27-WO4`. Input: `docs/reviews/X27-review2.md` (af4da5717); its labels are used here. Rules: `docs/LINE08_RULES.md`. Do not spawn sub-agents. Do not push. Context 250k planned, 350k hard stop.

## Task

1. **M1** with its three tests. Prove the class closed: every exception that can leave the session's `__call__` is an `ExternalFault`, a `KeyboardInterrupt` or a `SystemExit`.
2. **S1**, both callbacks. The pin of the compiler moves: own commit, with the control as in X27-WO4-PIN (old digest forced, all four samples keep their digests and `x_sha256`).
3. **S2, S3, S4, S5**, each with the reviewer's run as its test.
4. **Ruling (b):** `read_hello` takes `protocol` first. **Ruling (d):** the sentence in `session.py` and in the specification, and `ofs_unit.run` in the template, with its two tests. `child_process.py` does not change.
5. **S7:** a test for each of the seven survivors; run the seven again.
6. **S6, the template and its README:** the wrong sentence, and the six things that must be guessed, each said where a reader needs it. The README stays short: a page that a chemical engineer who knows Python reads in ten minutes. Then read it once as that person and run each line that it gives.
7. **Quantity kinds.** DECISION (orchestrator, 2027-01-02): add `length`, `area` and `mass`, with SI units. A new value of a registered list is an addition (FIT ruling R1). Own commit. Find every place that pins the list. If a kind needs more than its entry (a nominal, a policy, a schema that is frozen), stop at that one, log what it needs, and go on.
8. **N2** (`null` for the T of an outlet that flows is `j_not_finite`), **N3**, and N4's wrong reason in the log.

**Not here, for WO5:** rulings (a) and (c), S8, N1, N5, section 6. Put a short list "WO5 takes from review 2" in `docs/X27_DECISIONS.md`, by label.

## Checks

`tests/x27`, the backend and interrupt tests, message and generator checks, F0, ruff, mypy, codehealth against wp/X27. No wide run: CI does it. The tests must hold on macOS and Windows too: mark by platform only what the review names as POSIX, and say why. Root `.venv/bin` first on PATH, `PYTHONPATH=src`; runs through `~/.cache/line07/light.sh`, at most 2 cores. Stop only processes that you started. No absolute local path in committed text.

**Report:** at most 200 words: commits, tests with counts, mutants, pins, what is left.
