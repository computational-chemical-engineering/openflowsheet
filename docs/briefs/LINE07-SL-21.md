# LINE07-SL-21: slice close-out: four evidence manifests `tested` (slice scope), forward merges

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first;
it binds you). No push, no LLM session or billed call. **Never use `git stash`.** Budget about 80k context. Commit
named paths only, trailers `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts` and
`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no `-n`; long jobs through
`.claude/skills/line07/run.sh <name> <command...>`.

## Where

Four worktrees under `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/`: `f4` (wp/F4 cc827962), `f5` (wp/F5
bc6bbfc5), `f6` (wp/F6 ab11af66), `f8` (wp/F8 eca9f965). All clean. The slice row: `docs/derivations/LINE07-slice.md`
§4 SL-21 and D-S7 (about line 124): "Each package's manifest is `tested` for its slice scope, its unbuilt exits
listed under `limitations` (the F8 precedent, `evidence/F8/1867631335f9f13eb86ab24d1c9a460950c433a8/manifest.json`)."

## Task

1. For each package P in F4, F5, F6, F8, write `evidence/P/<tested commit>/manifest.json` on `wp/P`, following the
   F8 precedent's keys exactly (`work_package, commit, requirements, status, inputs, commands, checks, artifacts,
   limitations, review`) and `tests/test_evidence_manifests.py`'s schema. `status: tested`; never `reviewed` (rules).
   - `commit`: the branch head you tested (before the manifest commit).
   - `checks`: the slice exits the package delivers (its ADR's "## Exit tests" ids met in the slice, with the test
     files and the commands you actually ran and their counts). Sources for what was met: `docs/LINE07_DECISIONS.md`
     (each SL and FR entry), `docs/{F4,F5,F6,F8}_DECISIONS.md`; for F8 also the slice exit
     `scripts/slice_e2e.py` (S-1 to S-8 PASS 8/8 at eca9f965, `docs/F8_DECISIONS.md` section FR2).
   - `limitations`: every exit of the package's ADR not built in the slice (F4: ADR 0063; F5: 0064; F6: 0065; F8:
     0067 WO4, WO6 and Amendment F8-1), one line each, plus for F8: "a project-registered record does not validate
     on the public route in the slice (SL19-5); owner F4, in 0.7 before REL070" (SL-20 ruling 2). For F6 at ab11af66:
     "`tests/test_v03_semantic_roles.py::test_a31_a` fails on wp/F6 alone; closed on wp/F8 by 340ad118 (SL-20
     ruling 1), merged after wp/F6 in D-S7's order".
   - `review`: the slice review file (`docs/reviews/F4-slice-review.md`, `F5-slice-review.md`,
     `F6F8-slice-review.md` for F6 and F8) and its fix-round result, as data; not a `reviewed` status.
   - Run each package's own test set at its head and record real counts: F4 `tests/f4` and `tests/test_f1_*.py`;
     F5 `tests/f5`; F6 `tests/f6`; F8 the FR1 brief's set (`docs/briefs/LINE07-F6F8-FR1.md`, Acceptance). Plus F0
     (`scripts/corpus_identity.py --check`) once at wp/F8's head.
2. Forward merges, docs only, so that wp/F8's head carries all four manifests for CI: on wp/F5 merge wp/F4; on wp/F6
   merge wp/F5; on wp/F8 merge wp/F6 (merge commits, `--no-ff`, message "<P>: merge wp/<Q> (SL-21 manifests)").
   Each merge must bring only the manifest commits and wp/F4's docs commit cc827962; if any merge brings a source,
   test or schema change or conflicts, stop and report.

## Acceptance (judged on this alone)

`tests/test_evidence_manifests.py` 0 failed at wp/F8's head after the merges; each manifest's counts are from runs you
made (say which log); F0 PASS 9/9 at wp/F8's head; the four trees clean; no angle-bracket value in any manifest.
