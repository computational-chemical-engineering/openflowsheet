# LINE07-SL-19b: the defects the slice harness found (wheel data, v2 reproduce reasons, v2 inspect)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first; it
binds you). No push, no LLM session or billed call. **Never use `git stash`.** Budget about 120k context; at the cap
commit what is complete, write where you stopped in `docs/F8_DECISIONS.md`, and end. Commit named paths only, one
commit per item, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`; pytest-xdist is not installed
(no `-n`); run long jobs in the background through `.claude/skills/line07/run.sh <name> <command...>`.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f8`, branch `wp/F8`, HEAD 3d4ff4b8 (tree clean).

## Facts established (SL-19 at 14911c8f; `docs/F8_DECISIONS.md` section "SL-19", line 1140 on)

`scripts/slice_e2e.py` gives `SUMMARY slice_e2e FAIL 4/8`: S-1, S-3, S-4, S-7 PASS; S-2, S-5, S-6, S-8 FAIL.
Log `~/.cache/line07/sl19-e2e.log`. Causes, measured by the SL-19 engineer:

- **F-1 (S-2, S-5 wheel->checkout, S-8's stream-table part):** the installed wheel's run ends `internal_error`
  `DataLockError`: `benchmarks/s05/components.yaml` (the water record, `models/revision_flowsheet.py:132`
  `IAPWS95_RECORDS`) is not packaged: not in `resources.PACKAGED` (`src/openflowsheet/resources.py:56`), not in
  pyproject package-data, no `_data` link. Falsifier: a scratch copy of 44c622a1 with those three additions gave 7/8,
  S-2 numbers beta |d| 4e-16, h 2.2e-10 J/kg, T 1.1e-13 K, W rel 7e-16. The precedent is S05's coefficient file
  (R-616, one file entry, `resources.py:63-65`). The rights entry (`records/rights-register.json:40`) requires IAPWS
  attribution: check `NOTICE` carries it. The change moves `resources.py`'s self-hash.
- **F-2 (S-6):** reproduced without the record, the v2 path reports reasons
  `[data_unavailable(<sha>), "no rerun was supplied"]`; S-6 requires exactly `[data_unavailable(<sha>)]`. The v1 path
  strips the entry (`application/revision_replay.py:143` and `:586`); the v2 path (`run/replay_v2.py:79` `NO_RERUN`,
  `_reproduce_v2`) does not.
- **F-3 (not an S-n, but slice S-8's erratum says no operation on a v2-compiled job ends `internal_error`):**
  `openflowsheet inspect` on a real v2 bundle ends `internal_error` (missing `solve-events.json`).
- **SL19-5:** a revision naming a project-registered record validates `component_unknown(H2O)`, because
  `validation.revision_context` knows legacy records only, so S-6 runs `run_v2_compiled_session` internally.

## Task

1. **F-1.** Package `benchmarks/s05/components.yaml` exactly as S05's coefficient file is packaged (`PACKAGED` entry
   with a comment naming this WO, package-data, `_data` link, `NOTICE` attribution if missing). Then find every
   identity that reads `resources.py`'s bytes or the packaged set (the X05 runtime-closure lock, `model_version`,
   served digests, T08's package-data check, F0) and measure each before and after. Register every move: a served
   digest as c_18 with R-1083 in the `without_<pkg>` pattern of `tests/test_t08_w2_surface_digest.py`; any other
   registered pin by its own committed generator, with old and new values in `docs/F8_DECISIONS.md`. Also measure
   whether the 0.6.0 wheel (main's v1 IAPWS-95 route) has the same defect (build the wheel at `main`'s head in a
   scratch detached worktree, run one IAPWS-95 revision from it); record the answer, change nothing on main.
2. **F-2.** Make the v2 reproduce strip `"no rerun was supplied"` from an `inspected_archived_results` report's
   reasons where it adds its own reason, as the v1 path does at `revision_replay.py:143`. Test: S-6's reasons exactly
   `[data_unavailable(<sha>)]` in a new test in `tests/test_f8_v2_public.py` (or `tests/test_f8_replay_v2.py`).
3. **F-3.** DECISION SL19b-1 (default, as LINE07-SL-18-R2 §12.4 ruled for the stream table): `inspect` on a v2
   bundle is refused `unsupported` with `construct_unavailable(inspect:openflowsheet-bundle-v2, unassigned)`,
   checked on the manifest's `bundle_format` before anything else is read; alternative: a v2 inspect (not in 0.7).
   If `inspect` already has a working v2 branch that only lacks a guard for an optional file, fix that instead and log
   it. Test on a real public v2 bundle; audit `refused`/`unsupported` if `inspect` is audited.
4. **SL19-5.** Measure only: which ADR (0067 D4, 0060, 0062) says whether a project-registered record must validate
   on the public route. Record the answer with `file:line` in `docs/F8_DECISIONS.md` for the reviewer. Change no code
   for it.

## Acceptance (judged on this alone)

- `run.sh sl19b-e2e python scripts/slice_e2e.py --work <scratch>` ends `SUMMARY slice_e2e PASS 8/8`, and the CI form
  `--only S-1,S-2,S-4,S-5,S-6,S-8` run with a clean interpreter as `.github/workflows/ci.yml`'s step does ends PASS.
- FB-04's G17 strings (`docs/F8_DECISIONS.md` section SL-18f) unchanged, or every change explained by F-1 and
  registered.
- F0 PASS 9/9; `tests/test_f8_*.py`, `tests/f6/`, `tests/test_t07_*.py`, `tests/test_t08_*.py`,
  `tests/test_m07a_surface_chain.py`, `tests/test_t05b_literal.py`, `tests/test_sl19_slice_e2e.py`, `tests/test_x05*`
  (if present) 0 failed; ruff check and format --check; mypy on `src/openflowsheet/application`; tree clean.

## Stops

A numeric value moving (any float in FB-04's state or any S-2 number beyond the falsifier's); F0 moving; a served
digest or pin moving that F-1 does not explain; the rights entry forbidding redistribution in a wheel.
