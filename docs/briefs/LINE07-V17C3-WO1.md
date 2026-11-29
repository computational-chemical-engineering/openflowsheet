# LINE07-V17C3-WO1: the c3 reference document and its checks (`t07_reference.py --emit-c3`, GC-19)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first; it
binds you). No push, merge, tag, workflow dispatch, LLM session or billed call. Never read or touch
`~/.config/procsim/`; never copy the V17 login token (R-116). Budget about 150k context: at the cap commit what is
complete, log where you stopped in `docs/V17C3_DECISIONS.md` (create it), and end. Commit named paths only, messages
prefixed `V17C3-WO1`, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/v17c3`, branch `wp/V17C3`, HEAD 75864a47. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src` (add `:scripts` or `:.` where a test needs
it); pytest-xdist is not installed (no `-n`). **No edit under `src/` or to `pyproject.toml`** (registration §2: the
harness checkout carries the v0.6.0 tag's product bytes; A28).

## Task

The registration `docs/derivations/V17-c3-registration.md` (reviewed: `docs/reviews/V17-c3-registration-review.md`,
fixes applied 75864a47) is your specification. Build its §10 row WO-1: in
`docs/derivations/scripts/t07_reference.py` an `--emit-c3` mode that writes `t07_reference_c3.json` per §7.1 and §7.4's
task object, and the GC-19 check group in `--check` covering assertions A1 to A10 and A25 (§9; A25 reads the committed
`v17-c1` and `v17-c2` T10 records and `scores.json` under `benchmarks/t07/v17/runs/`). Read the registration by
section (`grep -n '^#'`): §2, §4, §7.1, §7.3, §7.4, §9, §10. The v17-c2 reference document and the existing
`--check` groups (GC-1 to GC-18) are the pattern; leave them byte-identical.

## Acceptance (judged on this alone)

1. `python3 docs/derivations/scripts/t07_reference.py --check` passes and its summary counts GC-19.
2. A1's four hashes unchanged (the c1/c2 reference documents and records are untouched; `git diff --stat 75864a47 --
   benchmarks/t07/v17/runs` empty).
3. A3's control fails as registered (show the failing control's output line).
4. The surface suites `tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py` and F0
   (`scripts/corpus_identity.py --check`) pass.

## Stops

As the rules; plus: an assertion of A1 to A10 or A25 that the committed records contradict (report the numbers, do
not amend the registration); anything needing `src/` changes.

## Report

Commits; `--check` summary line; A1 hashes; A3 control line; surface-suite counts; F0 line; DECISIONs.
