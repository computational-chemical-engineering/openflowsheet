# LINE07-V17C3-WO2: store export and scorer for v17-c3 (registration §7.2, §7.5, §7.6, §5)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first; it
binds you). No push, merge, tag, workflow dispatch, LLM session or billed call. Never read or touch
`~/.config/procsim/`; never copy the V17 login token (R-116). Budget about 150k context: at the cap commit what is
complete, log where you stopped in `docs/V17C3_DECISIONS.md`, and end. Commit named paths only, messages prefixed
`V17C3-WO2`, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/v17c3`, branch `wp/V17C3`, HEAD 4867b3ac. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src` (add `:scripts` or `:.` where needed);
pytest-xdist is not installed. **No edit under `src/` or to `pyproject.toml`** (registration §2, A28).

## Task

Specification: `docs/derivations/V17-c3-registration.md` (read by section), its §10 row WO-2: in
`benchmarks/t07/v17/export.py`, `scorer.py` and the scorer tests, build §7.2 (effects and the allowed-effect predicate
for the 0.6 surface), §7.5 and §7.6 (store export and scores), the T10 (c3) and T11 oracles (T11's
`extra_conditions`), the campaign entry `v17-c3` -> the c3 reference document `t07_reference_c3.json` (WO-1,
sha256 `b839c85e…ef20`), and G17's aggregation per §5 with the zero terms per `zero_term_groups` (reported and gated
at 0 over the 30 runs of T01-T10 and over T11's 3 runs separately). WO-1's decisions and numbers:
`docs/V17C3_DECISIONS.md`.

**Decided for you** (`docs/LINE07_DECISIONS.md`, 2026-11-29 WO-1 entry): with `T06-fixture` and `T11-target` both
judged entries, every NET-02 signature matches both, and `Scorer._judged` (`scorer.py:1446-1463`) raises
`ScoringInputError` on a double match. Resolve a match by the session's task (a T11 session by `T11-target`, every
other by `T06-fixture`); still raise on a double match within one task.

## Acceptance (judged on this alone)

1. G16-a.C3-1 to C3-5 (assertions A13, A14, A16, A17, A18) as tests that pass.
2. A15: re-scoring all 60 committed `v17-c1` and `v17-c2` runs gives byte-identical score files to the committed
   ones (`benchmarks/t07/v17/runs/`); show the count.
3. A8's rights test passes.
4. `python3 docs/derivations/scripts/t07_reference.py --check` still passes; the surface suites
   (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`) and F0 pass.

## Stops

As the rules; plus: an A15 byte difference you cannot trace to a bug in your change (report the run and the field);
anything needing `src/` changes.

## Report

Commits; the test counts per acceptance item; A15's count; surface-suite counts; F0 line; DECISIONs; anything left
for WO-4 or WO-5.
