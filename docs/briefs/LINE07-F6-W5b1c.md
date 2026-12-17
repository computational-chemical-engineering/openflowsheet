# LINE07-F6-W5b1c (W2): the v2-compiled run route at C > 1 for unrouted units (F6-W5b1-F1, F2, F5)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
**Hard budget 150k context**: at the cap commit what is complete, write in `docs/F6_DECISIONS.md` where you stopped,
end. Items are ordered by priority; drop from the end, never from the acceptance runs. No push. Report 200 to 300
words. Read narrowly (`grep -n`, `sed -n`); read by function. Do not read whole test files; read the one you copy.

F6-W5b1 (`docs/F6_DECISIONS.md` `## F6-W5b1`, findings F1, F2, F5) found that no C > 1 run with a state point
certifies, and that the run route cannot carry the new `std.*` units; W5b1 and W5b1b therefore assembled problem,
solve and certificate by hand in their tests. Every later F6S (S) check (A2, A4, A6-A9) is at C = 3 with a state
point, so this order fixes the route first (DECISION LINE07-W5b-split, amended 2026-12-06). Routed outlets (finding
F6-W4b2b-F1, the certificate's check (1) on routed rows) are **not** yours (W5b-5), nor F3 (`mole[<c>]`, F5-WO2's F-8)
nor F4 (valve P check, design-lane batch).

Located by the orchestrator (verify each before you act on it):
- **F1.** `verify/phase_check.py` handles C > 1 (`_many`, 342-; the refusal "the state gives no per-phase
  compositions" at 370-374) when `PhasePoint.compositions` (119-139) is filled. Its one production caller,
  `verify/v2_certificate.py` 391-403, never fills it. `material/model.py` `PointEvaluation.phase_amounts` (254) looks
  like the source. Expected fix: pass the active phases' component amounts, signature order, method's component
  order. If `phase_amounts` is not that (or is empty for a `split` point), stop on F1 and record what it holds.
- **F2.** `application/v2_compiled_run.py` `_phase_report` (872-) raises `ValueError("phase_report: stable reason
  'zero_flow'")` on a dormant point (strict xfail `test_f6s_a1_feed_z_certifies`). Read ADR 0065 D6 / sheet C4 for
  what a dormant point's report is (`not_applicable(zero_flow)`, null in reports); do not invent a new status.
- **F5.** `_start` (760-) propagates `std.feed` and `std.turbine` only (a valve or splitter outlet ends
  `initializer:cycle`); `_topology` (264-282) refuses any layout carrying more than one component
  (`flash:multicomponent`, F5-WO2; DECISION F8-SL18e-7). Lift the refusal for revisions with no routed outlet; keep it
  typed where a routed outlet is present at C > 1 (W5b-5).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (head: W5b1b's last commit;
`git log --oneline -3`). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`.
No other agent runs. Edits: `verify/v2_certificate.py` (the `PhasePoint` call only), `application/v2_compiled_run.py`
(`_topology`, `_start`, `_phase_report`), tests under `tests/f6/`, un-xfailing W5b1's strict xfails that now hold.
`verify/phase_check.py`, `phase/`, `units_v2/`, `std/`, legacy `models/` read only. A change to what the certificate
checks (beyond feeding it the state) is a stop.

## Defaults (record each as DECISION F6-W5b1c-n)

- (i) `_start` gets a generic rule: a unit whose outlets are copies (`copy_inlet`) propagates the inlet state; other
  units through their `initialize` hook where they have one; log which units reach the route after this order.
- (ii) Served digests: a route change that moves `compiler_sha256` or a served digest is registered in this order
  (the `without_<pkg>` pattern in `tests/test_t08_w2_surface_digest.py`); F0 must not move.

## Task (one commit each, `F6-W5b1c: ...`)

1. F1, with a C = 3 test: FEED-1 (`tests/f6/test_std_feed.py`) VERIFIED; un-xfail `test_f6s_a1_feed1_is_verified`.
   A negative control: a shifted per-phase composition at a two-phase point fails `equilibrium` or `balance`.
2. F2: FEED-Z certifies; un-xfail `test_f6s_a1_feed_z_certifies`.
3. F5: the route at C > 1 for unrouted units; F6S.A1 FEED-1 and F6S.A5 VLV-2 through `run_v2_compiled` from a v2
   revision on the sheet method, VERIFIED, matching the hand-assembled results bitwise in ĥ and T.

## Acceptance (judged on these alone)

- C1: FEED-1 VERIFIED, its phase checks passed (print them); the negative control fails naming its row.
- C2: FEED-Z VERIFIED (or `not_applicable` rows as D6 states), no point evaluated (count 0).
- C3: FEED-1 and VLV-2 through the route: VERIFIED, ĥ and T bitwise the hand path's; a routed revision at C > 1
  still refused typed.
- C4: `git diff <start> -- src/openflowsheet/verify/phase_check.py src/openflowsheet/phase/ src/openflowsheet/units_v2/
  src/openflowsheet/std/ src/openflowsheet/models/` empty; `compiler_sha256` and served digests stated, moves
  registered; F0 PASS.
- C5: `ruff check .`, `ruff format --check .`, `pytest -q tests/f5 tests/f6` clean first; then once the battery
  through `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh x08-w5b1c <cmd>` (copy the latest
  `~/.cache/line07/x08-w5b1*.sh`; read run.sh's usage line): `tests/f4 tests/f5 tests/f6 tests/test_f1_*.py
  tests/test_f2_*.py tests/test_f3_*.py tests/test_f8_*.py`, the surface suites (`tests/test_t07_*.py
  tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`); `python scripts/slice_e2e.py` SUMMARY PASS 8/8;
  `scripts/registry_builtin.py`, `coverage_matrix.py`, `records_legacy_index.py --check`, the message catalogue's
  check, `scripts/doc_pages.py --check` clean; F0 `scripts/corpus_identity.py --check` PASS. Start it in the
  background, **wait for its notice and report the summary line**.

## Report (200 to 300 words)

Commits; C1 to C4 with the numbers; C5's GATE line and counts; DECISIONs and findings; tokens used. Next work order
(not yours): F6-W5b2 (`std.mixer`, `std.heater`), which uses this route.
