# LINE07-X17-WO4: exposure of the transport items, and the lint debt of the X17 scripts (X17 registration §13 row 4)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read "Pre-1.0 policy", "Code health", "Before any
push"). No push. **Never use `git stash`.** Budget about 150k context; at the cap, commit what is complete, write
where you stopped in `docs/X17_DECISIONS.md`, and end. Commit named paths only, trailers `Co-Authored-By: Claude Opus
5.5 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200
to 300 words. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts` and
`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no `-n`.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x17`, branch `wp/X17`, head **cd4da279** (X17-WO1,
WO1b, WO2, WO3 judged PASS; read `docs/X17_DECISIONS.md` first, especially X17-WO1-7 (only `list_models` carries the
kinds), X17-WO3-1 (`property_not_provided(<method>, <item>@<FAMILY>)`), the chain link c_18 `without_x17`).
Authority: `docs/derivations/X17-registration.md` decision 4 (exposure, line ~71), §8 E1-E3 (lines ~166-168), ADR
0068's X17 amendment (X17-A3) and ADR 0019 Amendment 20 (Accepted, on this branch).

## Task

0. **Lint debt, first commit.** Whole-tree `ruff check .` has 104 findings and `ruff format --check .` flags 2 files,
   all in `docs/derivations/scripts/x17_oracle.py` and `x17_reference.py` (specifier commit 692663e2): 52 E501, 35
   N806, 13 N803, 3 B905, 1 N817. CI fails on them. Fix: `ruff format` the two files; B905 `strict=True`; the naming
   rules (physical symbols) by a per-file-ignores entry in `pyproject.toml` with a comment in the form of the SYN-001
   entry (line ~145), not by renaming; any E501 left after formatting wrapped by hand. **Proof:**
   `python docs/derivations/scripts/x17_reference.py --check` passes and `benchmarks/x17/*.json` are byte-identical
   before and after (show the sha256s). Then `ruff check .` and `ruff format --check .` clean over the whole tree.
1. Exposure (decision 4): `Inspection.get_stream_table` gains keyword `transport: bool = False` on all four transports
   (MCP `get_stream_table` input schema; CLI `streams --transport`); when true each stream phase gains the optional
   `transport` object `{mu, lambda, D_ms}` with cells `{value, unit, kind, source}` or `{refused: <code>, params}`:
   `application/stream_table_format.py`, `application/cli_streams.py`, `schemas/stream-table.schema.json`,
   `application/bindings/mcp.py`. False: the document byte-identical to today's.
2. Extend `without_x17` (c_18) to strip the new input property, so it restores the pre-X17 served digest exactly;
   register the moved served digest with its cause. Avoid changing the `get_stream_table` description text; if it
   must change, its hash moves and `test_t08_w2_description_reviews` goes red pending reviews (record it `pending`
   as X11-WO2-4 did; no agent marks a review): report it.
3. Tests for E1 (X09's NH3 let-down is not on this branch: use the two-phase water flash), E2, E3.
4. Choices: isolated commit, DECISION X17-WO4-<n>. **STOP** if a numeric field of any job, a certificate or F0 moves.

## Acceptance (judged on this alone)

Step 0's proof (reference `--check` PASS, JSON sha256s equal) and whole-tree `ruff check .` and `ruff format --check .`
clean; E1, E2, E3 pass; `without_x17` restores the pre-X17 served digest exactly; `tests/x17` pass; F0 (`python
scripts/corpus_identity.py --check`) PASS; `scripts/registry_builtin.py --check` clean;
`tests/test_f1_builtin_identity.py` passes; the LINE07 surface suites (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`,
`tests/test_m07a_surface_chain.py`) pass at the final head (a description-review red only as step 2 allows); mypy on
touched files. Code health: `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base main
--head HEAD` summary line before the last commit; a rise needs a logged DECISION. Report the head SHA, counts and moved
digests.
