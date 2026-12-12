# LINE07-W3-R1-8: a compile refusal after admission reaches the caller typed (Sonnet)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 100k context: read narrow (`grep -n`, `sed -n`). Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3-r18`, branch `wp/W3-R1-8`, base e4d14463 (wp/W3).
W3-R1-4 (opus-engineer) works beside you on wp/W3 in `.claude/worktrees/w3` (`phase/contract.py`,
`numerics/newton.py`, the message catalogue): you do not touch that tree. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`. Do not push. Long runs through
`/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh`, logs under `~/.cache/line07/`.

## Task

Ruling: `docs/derivations/W3-round1-rulings.md` §7 "Item 8" (lines 148-153) and §9 row W3-R1-8 (line 219).
`run_v2_compiled` (`application/v2_compiled_run.py:1526`; the compile call is at about line 569, `compile_units(`)
converts a `CompileRefusedError` into `V2RunRefusedError` (class at line 122) carrying the **same** `Coded` refusals
in the same order (`raise V2RunRefusedError(...) from refused`). `_refused_typed` (`application/revision_run.py:1045`)
then reports it exactly as it reports an opening refusal (no change needed there; confirm it). Re-pin:

- `tests/f6/test_modes_refused.py:103` (`pytest.raises(CompileRefusedError)` around `run_v2_compiled`): now
  `V2RunRefusedError`, same refusals list `[Coded("mode_unsupported", {"mode": "dynamic"})]`. Check the module's other
  tests that catch `CompileRefusedError` from `run_v2_compiled` and re-pin them the same way; leave tests that call
  the compiler directly.
- `tests/f4/test_q9_route.py:84` (`except CompileRefusedError` in a helper): now `V2RunRefusedError`, the `(coded,)`
  unpacking unchanged, so the callers keep asserting the same code (`derived_stream:<S>`).

Update the `run_v2_compiled` docstring's refusal sentence. Log `## W3-R1-8` at the end of `docs/W3_DECISIONS.md`
(decisions `W3-R1-8-<n>`, findings `W3-R1-8-F<n>`, the gate numbers).

## Facts established

- Baseline at e4d14463: `tests/w3` 92 passed, 14 xfailed; `tests/x08` 18 passed; `tests/f5` 371 passed, 13 xfailed;
  `tests/f6` 555 passed, 2 skipped, 2 xfailed; surface 2546 passed, 28 skipped; F0 PASS; coverage 50 VERIFIED.
- No VERIFIED run and no served digest is expected to move (§7: a public outcome of a failure path changes).

## Acceptance (the orchestrator judges on these alone)

- C1 both re-pinned tests pass and assert the typed refusal with its codes (`derived_stream:<S>`,
  `mode_unsupported(dynamic)`); `python scripts/msg_catalogue.py check` PASS.
- C2 `tests/f4`, `tests/f6`, `tests/w3`, the surface suites (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`,
  `tests/test_m07a_surface_chain.py`; they pin the served tool-list digests): 0 failed, counts against the baseline,
  each difference named. `scripts/corpus_identity.py --check` PASS (F0).
- C3 `ruff check`/`ruff format --check` clean on touched Python. Commits prefix `W3-R1-8:`, named paths, trailers
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
  `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`.

**Stops:** a served digest or a VERIFIED byte moves; a test outside the two named files changes outcome for a reason
other than the typed refusal (report it); a loosened assertion or removed case.

## Report (200-300 words)

C1-C3 with numbers (tests/f4 baseline counts too: run it at the base first), commits, decisions, findings.
