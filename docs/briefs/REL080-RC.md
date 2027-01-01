# REL080-RC (K4): the RC job at C (0.8.0): runs by the orchestrator, records by a fresh engineer

Procedure: `docs/briefs/LINE08-REL071-RC.md` on `REL070-RC2.md` and `REL070-RC.md`, with the values and changes below; read REL071 as REL080
and line 0.7 as 0.8. Rules: `docs/LINE08_RULES.md`. No tag, release, publish or merge; an agent does not push either. A failure anywhere is a stop;
nothing is run again to pass. **Not started before REL080-J is judged.**

## Values (filled when J is judged)

- **C = `98d31112676514219dce7cabbb192b019e14a1b2`**, J = `f09ced914c11f995ac44e52634a6bc2205a12a36`, K3 = `614eecf6fb3da96cb621540f7c6e3b764af61797`. Branch `rc/98d3111`, C pushed alone (RP 6.2).
- CI at C: push run `53012390204`; dispatch `53012389189`, by `gh workflow run ci.yml --ref rc/<C7> -f release_rc=true`.
- Trees, new, detached at C, 0 lines with `--porcelain --ignored`: `.claude/worktrees/rc-c2-080` (the RC job only; J removes its own of that name first) and
  `.claude/worktrees/rel080-gate2` (full suite and T10). All else under `~/.cache/line07/rel080-rc2/{bin,logs,rc,tools}`.
- **The rows of the two signed cards must be written before 2027-01-06 22:00Z.**

## New against 0.7.1

- **21 items, not 18:** `L08-LINE` (126 cases on each of four legs, none skipped), `X07B-ENV` (dispatch job `environments`, three legs `success`) and
  `WHEEL-L08`. Step 8: **33** links, 26 checks at 0.7.1; G16-b 55 of 55 runs.
- Step 14 and `E01-G6-nlp` use the rebuilt `.venv-nlp` with the cache `.reference-downloads/m03-ipopt`. `m03_nlp_check.sh` now also verifies the environment,
  says which fixture comparison it made (must be `recorded class`) and runs `environment_inventory.py --check`. `venv-lca` is built by
  `python -m openflowsheet.environments build lca`, not by the old script.
- **A-18 condition (iv):** all seven "unsupported" answers of V17-T10 are asked at C, by `bin/rc_t10.sh`. The seven: `install_plugin`, `publish`, `resume`,
  `dynamic_simulation`, `delete_revision`, `mcp_oauth`, `other_policy`. The driver holds the lists of 42 operations and 38 tools, read one by one, so a new
  name fails; it asks a served project for OAuth metadata, asks for the policy in three ways, and runs the two tests on resume and on a run in time. Trial on
  2026-12-31 at 44322f3ab, whose code is K3's: 7 of 7, 15 s. The list of offered policies has six ids, as R-1082 registers for the surface since F8, and not
  v17-c3's five; that member is not one of the seven. The verdict document records the run at C.
- **The recorded miss of K3:** `tests/test_t07_conformance.py::test_the_budget_of_the_scenario_runs` (200.2 s against 120 s) must pass in the push run and in
  the full suite at C. If it fails in either, the miss stays open: stop.

## Part 1, the orchestrator (no agent)

1. `bin/retarget.sh <C> <J> <push run> <dispatch run>` writes the seven drivers from 0.7.1's; its last line must be PASS (trialled with dummy values).
2. Background, side by side, beside CI:
   - `bin/ci_wait.sh` (one poll per 300 s);
   - `bin/chain_a.sh`: preflight, then A `2,6,7,8,9,11,13`, 3 cores, about 20 min at 0.7.1;
   - in `rel080-gate2`: `LINE07_PARTS=4 LINE07_EXPECT=9000 bash ~/.cache/line07/wide.sh rel080-c3-full tests`, 5 cores. Two parts took 11948 s at K3, so four
     should take about 1 h 40. Then there, `bash ~/.cache/line07/rel080-rc2/bin/rc_t10.sh ~/.cache/line07/rel080-rc2/logs/t10.json`.
3. `bin/chain_bc.sh`: B `12,10` then C `14,15,16`, 8 cores, about 85 min at 0.7.1. **Alone:** after A and the full suite have ended, since they carry wall
   budgets, and with 8 of the 14 cores free (`jobq`). It need not wait for CI. Ask hub only if another session holds the cores.
4. With both CI runs `success`: `bin/rc_items.sh` (step 1, `ci`, step 17 with the 21 items), 3 cores.
5. Judge: the checks of steps 11 to 16; 21 of 21 items; the full suite against K3's (29624 passed, 123 skipped, 1 failed) and J's new tests; T10 7 of 7;
   the budget test by name in both places.

Non-zero by design, as at 0.7.1: `step14-nlp-collect-all` (2), `step16-dryrun` (1). CI's `codehealth` job is informational; name it if it is red.

## Part 2, `sonnet-implementer`, fresh, only after part 1 passed

Do not spawn sub-agents yourself. Worktree `rel080`, branch `wp/REL080`. As part 2 of `LINE08-REL071-RC.md`: `records`, `docs/REL080-rc-record.md`, the tree
record, the lapse report **after** the records' commit, the log entry `## REL080-RC` in `docs/REL080_DECISIONS.md`. Commit only under `evidence/REL080/`,
`release/rc-trees/`, `docs/`; before each commit `git diff --name-only <C> HEAD` holds no D2.4 path. Do not edit `release/acceptances.md`. No push.
You run no step, item or test again; a record that is missing or does not agree is a stop.
- `tools/cited.txt` and `tools/make_record.py.txt` are 0.7.1's copies: change ids and paths, and take **every value in the text from the records at C**.
  The script holds 0.7.1's numbers as text (links, digests, counts); none may stay unchecked.
- Add to the cited list: the record, log and `junit-cases.json` of `L08-LINE`; the record and log of `WHEEL-L08`; the record of `X07B-ENV` and the reports under
  `step17/X07B-ENV/` that show build, verify, tests and inventory per leg; `t10.json`, copied to `artifacts/rc/step8/` first and cited as a supplement, not as a
  check of step 8. A record over 1 MB is gzipped (RP 6.9).
- Compare every step and item with `## REL071-RC` of `docs/REL071_DECISIONS.md` by check id and result, and say each difference with its cause.
- `ci/job-logs/identity.log` may be missing from the fetched set: download it as that entry says.
- **Lapse report, predicted** (`docs/briefs/REL080-line-0.8.md` section 5): Claim set and X31 (c) stand; V17 carry, M02 N1 and V14 (b) lapse; M03 N1 and the
  licences cannot be evaluated. Any other line: report it verbatim and first.
- Copy `artifacts/rc` into the `rel080` worktree and compare (`diff -rq`); the orchestrator removes the trees at C.
- **Facts of part 1** (passed 2026-12-31 21:20Z at the third candidate; C in this brief is it). The first candidate `a354224b3` was stopped by CI (two faults in the
  setup of one test) and the second, `a977d5f2b`, was never pushed: `docs/REL080_DECISIONS.md` REL080-C2 and REL080-C3. No value may come from `rc-c-080` or
  `~/.cache/line07/rel080-rc/`, which belong to the stopped one. Everything is in `rel080-rc2/{bin,logs,rc,tools}` and `.claude/worktrees/rc-c2-080/evidence/REL080/<C>/artifacts/rc`.
  Push run and dispatch `success`, `codehealth` too. Every invocation of the drivers exit 0, porcelain lines at the end 0; times in `logs/rc-driver.txt`,
  `logs/rc-items-driver.txt`, `rc/summary.txt`, load in `logs/uptime-rc-*.log`. The orchestrator read: preflight PASS; checks of steps 11 to 16, 25 of 25 `pass`;
  surface 38 of 38; step 17, 21 of 21 items. `step14-nlp-collect-all` shows 226 collected and **15** errors (12 at 0.7.1): all 15 are "No module named 'mpmath'",
  as designed. Full suite at C 29642 passed, 123 skipped, 0 failed; T10 7 of 7. The budget test passed by name in the junit of all four legs of the push run and in
  the full suite (no wall time in either record; the cause of K3's 200.2 s is unknown). `ci/job-logs/identity.log` is missing from the fetched set.
- **Planned 150k tokens, hard stop 200k:** at the stop, commit what is complete and end. Commit trailers as the launch message gives them.
- Report, at most 20 lines: per step and item the result and count, commits, each lapsed or unsupported line verbatim, any stop.

## After part 2 (the orchestrator)

1. Verify both cards again (`~/.cache/line07/desk_check.py`): `ofs-08-rel080-v17-carry` A and `ofs-08-rel080-standing` A.
2. Their conditions at C: step 8 passes with the 33 links; T10's run in time still refused; the files in the scopes of M02 N1, M03 N1 and the licences equal
   to those at `a572b1d0e`, or records taken again whose licence lists are equal.
3. Then the four rows in `release/acceptances.md` with the scopes of A-18 part (3), and `executed` on the cards after the rows.
4. The verdict brief, from `docs/briefs/LINE08-REL071-VERDICT.md`: condition (iv) names `docs/reviews/REL080-verdicts.md`, which must record the T10 run at C.
   `V14 (b)` goes to the user after the verdicts; the tag, the dispatch and PyPI need their own card.
