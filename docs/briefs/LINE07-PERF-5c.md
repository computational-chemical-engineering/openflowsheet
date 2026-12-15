# LINE07-PERF-5c: codex PERF-5b-RES fix round on wp/PERF (8b skip false PASS; compiler_sha256 pin) (opus-engineer)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 100k context: read by `sed -n` range and `grep -n`; never read a log or a sample file whole.
Report 200-300 words.

Authority: card `ofs-line07-perf-gate` VERIFIED A. Ruling: codex PERF-5b-RES, verbatim in
`docs/derivations/PERF-5b-RES-codex.md` on main (binding; read it whole, it is 3 lines).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/perf`, branch `wp/PERF` (head 3eab503b, local). Run
with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts:tests OPENBLAS_NUM_THREADS=1
MKL_NUM_THREADS=1 OMP_NUM_THREADS=1`. Commit named paths only, one commit per item, prefix `PERF-5c:`, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. DECISIONs in a new section `## PERF-5c` appended at the end
of `docs/PERF_DECISIONS.md`. Do not push. No timing-mode run. Long runs through `.claude/skills/line07/run.sh <name>
<cmd>` in the background. Scratch only under
`/tmp/claude-1000/-home-eajfpeters-Code-OpenFlowsheet/4310e94e-938c-4dba-8026-4ad912e6a3f0/scratchpad/perf5c/`.
Do not touch `.claude/worktrees/k0` or any other worktree.

## Facts

- `benchmarks/perf/run.py`: `identity_tokens` (:1761) counts a sample with a `skipped` field or a `skipped` flag as
  absent (:1789-1799); `coverage_tokens` (:1907) counts the same sample as **held** (:1916-1917). So a head whose
  required F1/F2/F3 records are all replaced by `{mode, fixture, kind, index, flags: ['skipped']}` passes
  `identity_against_baseline` (:1933): codex's reproduction gives raw `absent_samples=20` but `PASS identity-baseline
  added=- lost=- extra=- crashed=- tolerated=pins:F5D:cold`, exit 0.
- Legitimate skips: a row registered `skipped` in the protocol, written by `add_skip` (:1333, :1345, :1457-1460) with
  `kind`/`index` None. The declaration of expected samples per file is built around :1721-1724 and :1889.
- `compiler_sha256()` today: `8746d30f1b835287f10ee8cab1698876a02858662cbb1bf1654a2f34fa8f13e4` (codex verified).
  `tests/f6/test_structure_v2.py:173-189` checks the module list and newline sensitivity but pins no digest.

## Task

1. **The skip false PASS (must-fix).** A sample counts as a legitimate skip exactly when the declaration expects an
   explicit skip for it (the protocol row is registered skipped, `kind`/`index` None). A `skipped` field or a
   `skipped` flag on any sample the declaration requires as a real sample is a failure token (name it, for example
   `skipped_required`, entries `<file>@<mode>:<row>:<kind>:<index>`), never coverage; and a declared skip that is
   absent or carries an outcome is also a failure. Make `identity_tokens` and `coverage_tokens` agree (one helper that
   classifies a sample). Keep the raw verdict line as it is. Tests (in `tests/test_perf5b_identity_baseline.py`,
   using `_head`): one required sample skipped fails; all 19 F1/F2/F3 records skipped fails (codex's case, exit 1);
   the legitimate protocol skips still pass; a `child_error` sample carrying a skip flag fails as `crashed` or the
   new token (not held).
2. **The compiler digest pin (PERF-5b-4 ruling).** Keep ADR 0060 D3 as it is (LF-normalized source bytes, comments
   and docstrings included; no AST stripping). Add a test in `tests/f6/test_structure_v2.py` (outside every hashed
   module) asserting `compiler_sha256()` equals the full 64-hex pin above, with a comment: an intentional change needs
   the reviewed old and new digest, a reason and the affected identity evidence, never an automatic refresh. Confirm
   the test runs in the CI selection (`scripts/check.sh`) on every leg; if F0 (`scripts/corpus_identity.py`) has a
   natural place to check the same pin cheaply, add it there too, otherwise log a DECISION saying why not.
3. **Re-prove.** F1 count-mode identity against count-run3 in baseline mode (command in `docs/PERF_DECISIONS.md`
   `## PERF-5b`, DECISION PERF-5b-3) still passes; `tests/test_perf5b_identity_baseline.py`, `tests/f6/test_structure_v2.py`,
   `tests/test_perf5_property_cache.py`; the surface suites and F0 through run.sh; ruff, format, mypy on touched files.

## Rejected (do not reopen)

AST-normalized or comment-stripped compiler hashing; relaxing the judge; treating any skip flag as coverage.

## Acceptance

Codex's all-skipped head and the one-skipped head exit 1 with the new token; legitimate skips pass; the child_error
with skip flag fails; the pin test passes at 3eab503b's digest and is in the CI selection; F1 baseline identity PASS;
surface suites, F0, lint green. Stops (report, do not choose): any digest moves; a test that passed at 3eab503b fails;
the declaration cannot tell a legitimate skip from a required sample.

## Report (200-300 words)

Commits per item; the token name and the four test outcomes; where the pin is checked (CI selection, F0 or not); the
F1 identity line; anything for codex.
