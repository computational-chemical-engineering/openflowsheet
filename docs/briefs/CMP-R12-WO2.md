# CMP-R12-WO2: part D, our values and the comparison

Agent: `opus-engineer`, worktree `.claude/worktrees/cmp12`, branch `wp/CMP-R12`, from a8a46200e or later. Do not spawn sub-agents. Context: 200k planned, 300k hard stop (commit, write where you stopped, end).

**Read first, in this order:** `docs/briefs/CMP-R12-WO1.md` ("Rules that decide whether the result counts", part D and "Report"; they hold here), `docs/derivations/CMP-R12-registration.md` section 15 (Amendment 1) and then sections 5 to 8 and 10, `docs/CMP_R12_DECISIONS.md`. Parts A to C are done and committed. **No new tool run.** If you think that one is needed, stop and report; do not look at a difference first.

## Work, in this order

1. **Classifier before values.** Bring `scripts/cmp_r12_comparison.py` to Amendment 1: every limit from `rule_limits`; the T reference of C-IF97 for TESPy (A1.1); the void check of `B` (A1.2); only the quantities in `controls.C-IF97-TESPy` count for that control; the two added mutated copies of CMP.A10 (A1.4). Commit it with its tests before you compute any of our values, so that the order can be read from the log.
2. **Part D of WO1:** our values, `comparison.json` (with both floors per tool), `tests/test_cmp_r12.py`, the census entries.
3. **The evidence id.** `schemas/evidence-manifest.schema.json:23` does not admit `CMP-R12`. Add this one id, in the way the ids `SCALE-B` and `CH08` were added (find those commits with `git log -S`), with everything that pins the schema's digest. Widen nothing else. Then the manifest, `status: tested` only where the tests ran.
4. Update `docs/CMP_R12_DECISIONS.md`.

## Rules

- A pair that is `DISAGREE` or `NOT_COMPARABLE` is a result. Record it with its numbers and go on; do not tune, retry or explain it away. A design-lane verdict follows. No tolerance, case or quantity is changed or removed.
- The census counts a comparison only as its definitions say (`docs/roadmap/1.0-census-ruling.md` with Amendment 1). Counts per family go in the report.
- Runs: short ones through `~/.cache/line07/light.sh`, longer ones through `.claude/skills/line07/run.sh`, at most 2 cores, because other suites run now. No full suite: the tests you touch, `tests/test_generator_checks.py`, and the tests that pin the schema.
- Before each commit: `ruff check .`, `ruff format --check .`, root `.venv/bin` first on PATH, paths staged by name. Do not push. Do not wait for a long run at the end: start it, write its name and log in the report, and end.

## Report (at most 250 words)

Per pair: class and largest |Δ|/τ with its quantity. Each control: did it end as registered. Census numbers before and after. Tests and their result. Commits. What is not done.
