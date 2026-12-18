# LINE07-X10G-WO3r: re-take the compiler digest and the digests that follow it (ruling X10G-WO3-S1)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read "Pre-1.0 policy", "Identity", "Code health"). No push.
**Never use `git stash`.** Budget about 80k context. Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.5
<noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 150 to
250 words. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts` and
`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no `-n`.

## Where and why

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x10g`, branch `wp/X10G`, head **361b82c4**. X10G-WO3
put ADR 0065 Amendment 8's step 0b into `src/openflowsheet/registry/capability.py`, a `COMPILER_MODULES` file
(`compile/structure_v2.py:123`), so `compiler_sha256` moved b85bace6 -> a5f4c18f and the digests derived from it moved.
Ruling (orchestrator, DECISION X10G-WO3-S1-R in `docs/X10G_DECISIONS.md`, which you write): a registered move under the
pre-1.0 policy, re-pinned in one commit with the reason, **after** the bitwise proof below. Precedent: commit fbff2b0f
(STAB1F, `git show fbff2b0f`), same cause and same files; follow its form (a `*_MOVED` constant with the reason,
compared on the pinned fields only as before).

Failing at 361b82c4, passing at 90c1758d (six):
`tests/f6/test_structure_v2.py::test_the_compiler_digest_is_pinned`; two in `tests/test_perf2_reconstruct.py`
(certificate digests, e.g. F1-cold-1 ad0e2180 -> 58e663f9, and the prior-registry pin); three in
`tests/test_f8_v2_route.py` (structure, r0, model_version pins).

## Proof first (judged)

For F5 cold, c1, c2 (direct route, as STAB1F did; `git show fbff2b0f` and `docs/STAB1_DECISIONS.md:236-240` say how)
and for every case the six tests cover: at 361b82c4 against 90c1758d (a detached worktree of 90c1758d under
`/tmp/claude-1000/...scratchpad` or `git worktree add --detach`; remove it after), `x`, every check's value (hex),
reasons, outcomes and (id, result) are bitwise equal. Only identity digests that carry `compiler_sha256` (directly or
via `model_version`) may differ. **STOP** (report, do not re-pin) if any numeric field, reason or outcome differs, or
if a digest moves that does not depend on `compiler_sha256`.

## Acceptance

The proof's comparison command and its output (counts of equal fields); one re-pin commit naming every old -> new
digest and the cause; the six tests pass; `tests/f6`, `tests/test_perf2_reconstruct.py`, `tests/test_f8_v2_route.py`
0 failures; F0 `python scripts/corpus_identity.py --check` PASS; `tests/test_f1_builtin_identity.py` and
`scripts/registry_builtin.py --check` pass; the LINE07 surface suites. Report the head SHA and counts.
