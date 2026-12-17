# LINE07-W3-R1-5c: the near limitation names the claimed quantity (Sonnet)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 100k context: read narrow (`grep -n`, `sed -n`). Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3-r15c`, branch `wp/W3-R1-5c`, head 06c302a2 (wp/W3:
W3-D2-1, R1-5b, R1-8, rulings §14, R1-4 continued, R1-6 revised). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`. Do not push. Long runs through
`/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh <name> <cmd>` (one summary line; log
`~/.cache/line07/<name>.log`, PID in `<name>.pid`; name yours `r15c-*`). W3-D3-1b (opus-engineer) works beside you in
`.claude/worktrees/w3-d31b` (`phase/multiphase.py`, `tests/w3/test_w3_flash_totality.py`): touch neither. Wait on your
own job's PID, never on `pgrep -f pytest` (it matches other agents' runs). A tests/f5 + tests/w3 run takes about 1 h
wall under load.

## Task

Build rulings `docs/derivations/W3-round1-rulings.md` §14.3 "Design W3-R1-5c (normative)" (lines 715-752; read it
whole, it is the spec) and §14.5's row **W3-R1-5c** (line 787), whose scope and acceptance numbers are binding:

- `src/openflowsheet/verify/__init__.py` `CheckResult` (class at 108, `near_threshold` field 125): new last field
  `margin: tuple[float, float] | None = None` with the docstring §14.3 gives; `as_document` (about 148) unchanged.
- `src/openflowsheet/verify/verdict.py` `grade` (222; the `near_threshold` entry at about 240): entry
  `{"check": check.id, "value": q, "threshold": τ}` with (q, τ) = `check.margin` when set, else (`check.value`,
  `check.tolerance`); key order as today.
- `src/openflowsheet/verify/phase_check.py` `_near` (613-620): `replace(check, near_threshold=True,
  margin=(entry.phase_stability.tm_min, TAU_TM))`, `TAU_TM` imported from `openflowsheet.phase.stability` (1e-8); a
  flag with tm_min None raises `ValueError`. Docstrings of `_near` and the module paragraph at about 78-79 say the entry
  names the claimed tm_min and τ_tm.
- A test that pins the PB-C entry exactly, in `tests/w3/test_row5_pb.py` beside R5.A4 (about line 500; the module
  fixture `runs` at 324 already builds `runs["PB-C", "prop"]`), and asserts no `near_threshold` entry for PB-A and PB-B
  prop. Cite "W3 rulings §14.3 (W3-R1-5c)".

Do not edit the ADR: its D3 sentence goes to the user on the W3 amendment card (D3-Q3).

## Facts established

- Today PB-C prop's entry is `{'check': 'phase_admissibility.D#drum.stability', 'kind': 'near_threshold', 'threshold':
  None, 'value': -1.1102230246251565e-16}` (`docs/W3_DECISIONS.md` line 716): the verifier's trivial tm*, not the
  claim's tm_min 4.5166315132405543e-11.
- W3-R1-5b measured that no registered run carries such an entry, so F0 cannot move.
- Base counts at 06c302a2: tests/f5 393 passed, 13 xfailed; tests/w3 95 passed, 11 xfailed; tests/x08 18 passed;
  tests/f6 555 passed, 2 skipped, 2 xfailed; surface suites (`tests/test_t07_*.py tests/test_t08_w2_*.py
  tests/test_m07a_surface_chain.py`) 2546 passed, 28 skipped; F0 (`scripts/corpus_identity.py --check`) PASS M1-M9;
  `scripts/coverage_matrix.py --check` 132 triples, 50 VERIFIED.
- wp/W3 has 31 pre-existing mypy errors (main's fixes are not merged in yet): judge mypy as "no new errors on the
  touched files" against the base, by diffing the error lists.

## Rejected (do not reopen)

The claim's tm_min as the row's `value`; a separate check row for the claim's margin; a `source` key in the entry;
verifier-side flagging at C = 1 (§14.3 F2: accepted with words).

## Acceptance (the orchestrator judges on these alone)

- A1 PB-C prop VERIFIED with exactly one `near_threshold` entry, equal to `{"check":
  "phase_admissibility.D#drum.stability", "kind": "near_threshold", "value": 4.5166315132405543e-11, "threshold":
  1e-08}`, `value` bitwise (`==`) the phase report's `phase_stability.tm_min` at D#drum; PB-A, PB-B prop: no such
  entry. Print the entry in the report.
- A2 no check document moves: dump every PB run's certificate `checks[]` (canonical JSON, sorted keys) at the base
  and at your head (a scratch script under `~/.cache/line07/r15c/`; the base from a detached scratch worktree of
  06c302a2 that you remove after) and report the SHA-256 of each pair: all equal.
- A3 F0 PASS with M1-M9 identical; coverage matrix 132/50; tests/w3, tests/f5, tests/f6, tests/x08 and the surface
  suites at base counts, each move named (expected: tests/w3 +1 or +N for the new test ids, nothing else).
- A4 `ruff check`, `ruff format --check` on touched files clean; mypy on touched files no new errors. Commits prefix
  `W3-R1-5c:`, named paths, trailers `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>` and
  `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log `## W3-R1-5c` at the end of
  `docs/W3_DECISIONS.md` (decisions, numbers, and §14.3's F2 sentence verbatim: "At C = 1 the stability row's near
  flag is the claim's, as at C > 1; the verifier's own tm_min is the same quantity at the same state (W3 rulings
  §14.3, F2 accepted).").

**Stops:** a check document's hash changes; a VERIFIED byte of F0 or the matrix moves; a verdict changes on any PB
run; a loosened tolerance or removed case. Report and stop.

## Report (200-300 words)

A1-A4 PASS/MISS with numbers, the PB-C entry, the hash pairs, commits, decisions, findings.
