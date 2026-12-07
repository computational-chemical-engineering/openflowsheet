# LINE07-X08-R8 (W2): the phase check on a degenerate support (ruling 9, finding F6-W5b2b-F4)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
**Hard budget 150k context**: at the cap commit what is complete, write in `docs/F6_DECISIONS.md` `## X08-R8` where you
stopped, end. No push. Report 200 to 300 words. Read narrowly (`grep -n`, `sed -n`); read by function.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (base: the X08-R5 result,
**528ec6bb**; `git log -1` and state it). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.:scripts`. No other agent runs. Edits allowed: `src/openflowsheet/verify/phase_check.py`, tests under
`tests/`, registry/served-digest re-pins with their cause. Any other `src/` edit is a STOP (report it). Do not edit ADRs
or `docs/derivations/`. Scratch under `~/.cache/line07/x08-r8-scratch/` (not `/tmp`).

## What is binding (read these lines only)

- `docs/derivations/F6-X08-batch-rulings.md` on main (`/home/eajfpeters/Code/OpenFlowsheet/docs/derivations/`)
  §9, lines 317-345. Text 64-a is the orchestrator's (it rides on the ADR card; you do not edit ADR 0064).
- `docs/F6_DECISIONS.md` on wp/X08: finding F6-W5b2b-F4 at line 1678; FLS-B C1 at 1845.

## Facts established

- `verify/phase_check.py:153` `phase_check(...)`: `support` at :164 is `[c ... if amount]`; `len(support) > 1` goes to
  `_many` (:342) at :169-170; otherwise the C = 1 frozen-protocol path asks `evaluate_phase` for `lnphi_<c>` (:184),
  which a native composition does not serve (`SERVED = (h, s, v)`): pure B on the C = 3 sheet method gives
  `equilibrium`, `spec`, `stability` `unsupported` (`lnphi_H not served by a native composition`).
- `_many` already evaluates on the face (`face.evaluate`, :431; closed forms :518; stability :547). It refuses a method
  without a face at :369. Whether `_many` already keeps absent components out of trial phases, residuals and sums at a
  2-of-3 support is for you to establish and state; the ruling requires that no ln 0 is evaluated.
- Ruling 9: dispatch by the method, not the support size. A method with a phase-model face goes to `_many` at every
  support size >= 1, restricted to the support; a faceless method keeps the C = 1 path at support size 1 and stays
  `unsupported` at > 1, as today. Support test: `amount == 0.0` after signed-zero normalisation (D7's dormancy test),
  no threshold. Rejected: serving `lnphi_<c>` from native compositions (a second ln phi path in F4's provider).
- Tests carrying the finding today: `tests/f6/test_std_flash.py:174` strict xfail `test_f6s_a6_pure_b_drum_certifies`
  (FLS-B75 `VERIFIED`); `tests/f6/test_v2_certificate_routing.py:87-92` the `F4` frozenset of expected `unsupported`
  rows (feed#feed, flash#drum); `tests/f6/test_std_heater_modes.py:~180` (pure B at 359 K, HTR, grades `UNVERIFIED`).
  These turn into passing assertions; a strict xfail that starts passing is converted, not deleted.
- `tests/f5/test_phase_check_c1.py` holds the C = 1 path's pins, including `test_the_check_does_not_import_phase`
  (:285, the independence pin). It must hold unchanged.
- The mutation for the stability check: pure B claimed `LIQUID` above B's saturation temperature at the case's P.

## Rejected (do not reopen)

Serving `lnphi_<c>` from native compositions; any amount threshold for the support (ruling 9).

## Task (one commit per step, `X08-R8: ...`)

0. Before any edit: a before-dump of every `phase_check` result (id, result, reason, every recorded number, `repr` of
   floats) over `pytest tests/f5 tests/f6`, captured without editing `src/` (a pytest plugin or conftest wrapper kept in
   the scratch dir, loaded with `-p`). Say the count of results and how many are at a full support.
1. Dispatch per ruling 9 in `phase_check.py`; `_many` restricted to the support (absent components out of trial
   phases, residuals and sums; no ln 0 evaluated); tm* recorded.
2. Tests: pure B at 359 K (sheet method, F6-W5b2b-F4's case) `equilibrium`, `spec`, `stability` pass with claim
   `exact`, grade `VERIFIED`, tm* recorded; a 2-of-3 support case passes; the mutation gives stability `fail`; the
   three tests above converted.
3. After-dump as step 0; diff. Full-support results bitwise identical; every changed result listed with its cause
   (expected: only one-component and partial supports).
4. Digest re-pins if any (own commit, cause stated).
5. Log `## X08-R8` in `docs/F6_DECISIONS.md`: numbers, DECISIONs, the diff counts, the matrix count.

## Acceptance (judged on these alone)

- C1 pure B at 359 K: `equilibrium`, `spec`, `stability` pass, claim `exact`, certificate `VERIFIED`; tm* quoted.
  FLS-B75 (`test_f6s_a6_pure_b_drum_certifies`) `VERIFIED`, no longer xfail.
- C2 a 2-of-3 support case passes all six checks; no ln 0 evaluated (state how you know).
- C3 the mutation (pure B claimed LIQUID above T_sat at that P) gives stability `fail`.
- C4 step 3's diff: full-support results bitwise (counts quoted); every other change listed with its cause.
  `tests/f5/test_phase_check_c1.py` passes unchanged.
- C5 F0 PASS (`python scripts/corpus_identity.py --check`); every digest move registered with its cause; ruff check
  and format clean; the battery once at the end: copy `~/.cache/line07/x08-r5.sh` to `~/.cache/line07/x08-r8.sh`
  (GATE tag `x08-r8`, diff base 528ec6bb, the allowed-files exclusion list set to `verify/phase_check.py` and the
  registry), run it through `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh x08-r8 <cmd>` in the
  background, wait for its notice; report the GATE line, pytest counts (0 failed), slice SUMMARY (8/8), matrix count
  (from 20/50; a change is reported with its triples). Start it with at least 40k context left.

## Report (200 to 300 words)

Commits; C1-C5 with numbers; DECISIONs, escalations and findings; tokens used.
