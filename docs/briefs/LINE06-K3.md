# LINE06-K3: harvest REL051's manifest, then K3 (version 0.6.0, envelope v0.6-envelope-1), and the P1-P6 checks

Do not spawn sub-agents yourself. Budget about 150k context. Rules: `docs/LINE06_RULES.md` (read it first; it binds
you). Commit named paths only, messages prefixed `REL060`, trailers on every commit:
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Do not push and do not merge (the
orchestrator does). No re-takes (J is a later work order). No tag, release or publish. Return about 30 lines.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/rel060`, branch `wp/REL060`. The orchestrator
states the HEAD in the dispatch message (it is wp/REL060 after its merge into main: main = the 0.6 packages plus
REL060's machinery). Python: `/home/eajfpeters/Code/OpenFlowsheet/.venv/bin/python` with `PYTHONPATH=$PWD/src`
(confirm `openflowsheet.__file__` points into this worktree). Host SMM-TR09, `t08_rc.machine_class()` =
`ref-x86-64`. Tests: never the full suite; `-n 8` is fine for the named files; long runs detached with the log in a
file.

Authority: RP `docs/derivations/release-procedure.md` §5.1, §5.2, §5.3, §7.1 (first two bullets only), §7.2, §12
(stops). Precedent, the newest first: 0.5.1's harvest `2b74e60d` and K3' `8f7ce045`; 0.5.0's `ad74470b` and K3
`8aaed3f2` with the RELEASE_PINS ruling (`docs/REL050_DECISIONS.md`, grep `RELEASE_PINS`). `git show` them and touch
the same kinds of files. The 0.5 brief `.git/codehealth/briefs/REL050-K3.md` is the long form of this one.

## Facts already established

- Working form on main today: `pyproject.toml` `0.6.0.dev0`; `benchmarks/t08/support_envelope.yaml` reads
  `envelope_id: v0.2-envelope-dev` / `release: 0.2.0.dev0`; `scripts/t08_support_matrix.py:522`
  `HARVEST_EXCLUDED = ("evidence/REL051/",)`. Check each before editing; if the file differs, follow the file and say so.
- `release/lines/0.6.json` already carries `envelope_id: v0.6-envelope-1`, `evidence_package: REL060`, covers
  `0\.6\.0(...)`, 28 `gate_set.packages`, 36 `required_adrs`. Do not edit the line file (LINE06-L1 settled it).
- The last released manifest is `evidence/REL051/ee934680d94879032b34ae8649baa31ff5a210c8/manifest.json`.
- 0.5.0's K3 hit an RP §12 stop at `tests/test_v03_v0_3_gate.py` `RELEASE_PINS` (hard-coded pairs); the orchestrator
  ruled it §7.2 bookkeeping, and 0.5.1's K3' extended `RELEASE_PINS` in the K3 commit itself. Do the same here
  (append `m07.A10_PINS_0_6_0`, both controls kept). This is pre-ruled; it is not a stop.

## Commits (one per item, in this order)

1. **`REL060: harvest REL051's manifest; HARVEST_EXCLUDED = ("evidence/REL060/",)`** (RP §5.2). Classify every item
   of the REL051 manifest in `benchmarks/t08/support_envelope.yaml` in the form 2b74e60d used; set the tuple; update
   `tests/test_m07a_harvest.py` (docstring history, the excluded-tuple assertion, `HARVEST_SIZE` with one comment
   line, measured, not guessed); grep the tests for other `evidence/REL051/` exclusion assertions.
   `scripts/t08_support_matrix.py --emit` then `--check`: 0 problems. `evidence/REL060/` must not exist (RP.S22).
   **Stop** (report, do not choose) if an item needs a scientific judgement to classify.
2. **`REL060 (K3): version 0.6.0 and the pinned envelope v0.6-envelope-1`**, as 8f7ce045 did, minus the line file:
   `0.6.0` (from `0.6.0.dev0`) in `pyproject.toml`, `src/openflowsheet/__init__.py`, the project_summary schema
   fixtures, `tests/test_m06_w27_coverage.py`; `README.md` status names the release (`tests/test_readme_current.py`);
   envelope `envelope_id: v0.6-envelope-1`, `release: 0.6.0`, one header comment line in the existing pattern;
   `t08_support_matrix.ENVELOPE_ID`; `docs/support-matrix.md` re-emitted; `A10_PINS_0_6_0` in
   `tests/test_m07_v0_2_gate.py` (appended after `A10_PINS_0_5_1` in the sum and the docstring), the same two pairs
   in `tests/test_m07a_v0_2_gate.py`'s loop, `RELEASE_PINS` in `tests/test_v03_v0_3_gate.py`; and whatever else
   8f7ce045 touched for the same reason (`tests/test_v02_main_version.py`: say what, if anything, applies).

## Tests (after each commit)

`tests/test_m07a_harvest.py tests/test_t08*.py tests/test_evidence_manifests.py tests/test_rel_*.py
tests/test_v02_main_version.py tests/test_readme_current.py tests/test_m07_v0_2_gate.py tests/test_m07a_v0_2_gate.py
tests/test_v03_v0_3_gate.py tests/test_m06_w27_coverage.py tests/test_release_workflows.py` (skip a name that matches
no file, and say so). F0 `scripts/corpus_identity.py --check` at K3; `ruff check` and `ruff format --check` on touched
Python files.

At K3, tests may fail **only because of the version**: the in-process G10 records hold it and J re-takes them. List
each failing id with its first error line and class it: (a) a G10 record or anything else J's re-takes replace;
(b) anything else: an RP §12 stop. Report it; do not edit an expectation.

## Preconditions at K3 (RP §5.3): measure and report, change nothing

- P1: for each of the 28 `gate_set.packages` in `release/lines/0.6.json`, the newest `evidence/<pkg>/<sha>/manifest.json`
  with status `tested` or `reviewed` whose `<sha>` is an ancestor of K3. One line per package; name any without one.
- P3: each `gate_set.required_adrs` entry with its status from `docs/adr/`; list any not Accepted (expected: none;
  0062, 0067, 0078 Accepted per card `ofs-line06-adr-clause`).
- P4: the loader check, `docs/briefs/REL050-line-0.5.md` lines 217-223 with `'0.5'` -> `'0.6'` and `<K3>` = your K3
  sha: it must print `RP.L01-L11: PASS`. A `LineError` is a stop.
- P6: `t08_rc.machine_class()` prints `ref-x86-64`.

## Report (about 30 lines)

The two shas (K3 in full), the REL051 items' classification counts and the `HARVEST_SIZE` move, test counts per
commit, failing ids at K3 with (a)/(b), the F0 line, P1/P3/P4/P6 results, anything you stopped on. Log your choices
and the K3 sha in `docs/REL060_DECISIONS.md` (one dated entry; commit it last, docs only).
