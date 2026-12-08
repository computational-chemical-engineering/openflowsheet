# LINE07-X08-WO3 (W2): the decanter case on the public route (X08.A22 to A25)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` on main (read it
first). **Hard budget 150k context**: read by line range, never whole files. Three parts with commit points; if you reach
about 110k after a part, commit, write where you stopped in `docs/F6_DECISIONS.md` `## X08-WO3`, and end; the rest runs
from this brief as X08-WO3-B. No push. Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08`, base **18571326** (X08-WO3a3's
head; clean; amended 2026-12-08 by design round 5 §5, `docs/derivations/F6-X08-round5-rulings.md` lines 114-125). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. Scratch
`~/.cache/line07/x08-wo3-scratch/`. Nobody else works in the tree.

## Binding (read these lines only)

- `docs/derivations/X08-decanter-registration.md` (worktree): §4 lines 122-154 (the unit, the case, the outlet table,
  "VERIFIED route"); §5 tolerances (lines 155-172, for τ_E and class S); §6 X08.A22 to A25 (lines 243-252); §12 row 9
  (line 338: files `benchmarks/x08/changeset.json`, `revision.json`; `tests/x08/test_decanter.py`;
  `scripts/slice_e2e.py --case`).
- `scripts/slice_e2e.py`: arguments lines 95-112; the FB-04 documents and commit lines 277-410; S-1 lines 415-462;
  S-5 lines 663-737; the check dependency table near line 1444. S-1 and S-5 are the pattern for the case (O3's
  default: a `--case x08-decanter` selection in this script, not a second script).
- `tests/f6/test_std_decanter.py` lines 175-300: the case as it runs today, **on a patched route**
  (`decanter_route` monkeypatches `route._material` with the test double `_PrMaterial`
  (`tests/f6/test_v2_certificate_routing.py:428`), `route._facts`, and the unit map). `decanter_revision()` and
  `_check_case` hold the case and its checks; reuse them, do not restate the numbers.
- `src/openflowsheet/application/v2_compiled_run.py:213` (`_material`) and `:1385` (`_facts`): what the public route
  resolves without the patches.

## Facts

- X08-WO2d (a952bdb5): the case on the patched route is CONVERGED and VERIFIED (`test_x08_case_through_the_route`, its
  strict xfail converted). Battery: `GATE x08-wo2d registry=0 records=0 matrix=1 zeroflow=0 ruff=0 format=0 docpages=0
  pytest=0 slice=0 f0=0`; pytest 4986 passed, 28 skipped, 7 xfailed, 0 failed; slice 8/8; matrix 26/55 (`matrix=1` is
  E-F6-4's standing miss, owned by F5-WO2); `compiler_sha256` 276e03ae; `registry_sha256` 04e2648c.
- `std.decanter` is in the registry (`scripts/registry_builtin.py` STD_UNITS, `std.json`) since X08-WO2.
- Since X08-WO3a/a2/a3 (design round 5 ruling 1, DECISION LINE07-X08-WO3a-ii): the public route admits the case with
  the project's record stack. X08-WO3a3's premise run (scratch `~/.cache/line07/x08-wo3a2-scratch/premise2.py`, HO last):
  commit READY, solve CONVERGED and VERIFIED on checkout (399.1 s) and wheel (404.5 s). Each public solve takes about
  6.5 min (finding LINE07-X08-WO3a-F1); S-1 plus S-5 solve it several times: run them in the background.
- Round 5 ruling 2: HO is listed last in `component_set`, in no substream and with no feed (the `pr_kij` set names it);
  C = 2.

## Rejected (do not reopen)

A second e2e script; declaring any phase in the change set; editing τ_E, class S or the outlet table; editing the
stability layer, the RR, or the decanter unit (X08-WO2 to WO2d are final).

## Task (commits `X08-WO3: ...`)

**Step 0 (premise check, at most 10k context; commit nothing but the log).** Rows (a2) must now read yes; new row
(d): each of the four X08 records is embedded in the case's v2 bundle (every source `permitted`, ADR 0061 D11), since
the wheel's replay reads them from it (`served_stack`). Original text: Without the test patches, can the public
route (CLI `api`: init, commit the change set, `solve` with the registered default policy) (a) take components W, H from
records in the project, (b) resolve `cubic.pr-v1` with the W-H k_ij set at C = 2, (c) dispatch `std.decanter` and the
sinks? Write a table (item, yes/no, `file:line`). Every row yes: continue. Any row no: **STOP**: log the table under
`## X08-WO3` with what each gap needs (files, size estimate), commit the log, report. Do not build a gap.

**Part A.** 1. `benchmarks/x08/changeset.json` and `revision.json` by the frozen schemas, the §4 case exactly (the
double Q_spec 1 155 601.09751954 W; no phase anywhere); `component_set` = W, H, HO in that order with their full SHAs
(765dbd4e..., 6c56a69a..., d904f165...), `parameter_sets` = the `pr_kij` set (4b1ea5b2...); substreams and the feed name
W and H only. A22's test also asserts HO is in no substream and has no feed entry, and every composition in the
solution state names exactly W, H. 2. `tests/x08/test_decanter.py`: X08.A22 (asserts the change set
declares no phase; signature, routing, amounts, ĥ, T, Q per A22's tolerances) and A23 (energy, plus its "not alone"
counter-case) on the public route from the committed files. Commit.

**Part B.** 3. X08.A24 mutations as test doubles (manifest swap light/heavy fails A22 by n_total 7.89 mol/s; slot-ordinal
router sends FLUID.2 to `light`; T spec read as ĥ fails A22): each a test that the mutated run fails the named check.
Commit.

**Part C.** 4. `scripts/slice_e2e.py --case x08-decanter`: S-1 (public route on the wheel) and S-5 (v2 bundle replays
from the wheel and from the checkout in both directions, replay class `identical`, bitwise floats) for the case = A25.
The default run (no `--case`) must stay S-1..S-8 and print `SUMMARY slice_e2e PASS 8/8` unchanged. 5. Log `## X08-WO3`.

## Acceptance (judged on these alone)

- C0: step 0's table, every row yes (else STOP as above, which ends the order and is judged on the table).
- C1: A22 and A23 pass on the public route from the committed change set, numbers quoted (worst relative amount error,
  worst ĥ error against τ_E/ṁ_port, T error, energy residual against τ_E) and the solve's wall time.
- C2: A24's three mutations each fail as stated, with the failing quantity quoted.
- C3: `slice_e2e --case x08-decanter` prints PASS with A25's replay class `identical` both directions on the wheel.
- C4: identity: `compiler_sha256` 276e03ae and `registry_sha256` 04e2648c unmoved; F0 PASS; `git diff 18571326 --
  src/openflowsheet` empty (a needed src edit is a STOP: log it, do not make it).
- C5 battery: copy `~/.cache/line07/x08-wo3a3b.sh` to `~/.cache/line07/x08-wo3.sh` (GATE tag `x08-wo3`, diff base 18571326,
  **no** src exclusions; add the `--case x08-decanter` run), run it through
  `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh x08-wo3 <cmd>` in the background, wait for the
  notice. Report the GATE line (`matrix=1` standing; everything else 0), pytest counts (0 failed), slice SUMMARY 8/8,
  the case's SUMMARY, matrix count. Start it with >= 40k context left. Remove `/tmp/slice-e2e-*` afterwards.

## Report (200 to 300 words)

Commits; C0-C5 with numbers; DECISIONs (logged in `docs/F6_DECISIONS.md` as X08-WO3-n); STOPs; tokens used.
