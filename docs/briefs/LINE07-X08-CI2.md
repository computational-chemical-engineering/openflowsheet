# LINE07-X08-CI2: wp/X08 passes mypy (Opus)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 150k context: read narrow (`grep -n`, `sed -n`). At the cap commit what is complete, write where you
stopped in `docs/F6_DECISIONS.md`, end. Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08`, head 65393d1f. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`. Do not push. Long runs through
`/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh`, logs under `~/.cache/line07/`. W3 agents work in
`.claude/worktrees/w3`: do not touch it. Do not touch `numerics/newton.py` (X08-CID-2's, waiting for a card).

## Task

`scripts/check.sh` runs `mypy` (strict, `files = ["src", "benchmarks"]`, `pyproject.toml` about line 170-195) before
pytest, and a mypy error fails every `check` leg. CI run 48943788111 at f96ba631: every leg `Found 30 errors in 9
files`; on ubuntu-latest and windows-latest **pytest passed (0 failed)** and mypy was the only failure. `main` (and
its CI) is `Success: no issues found`. At 65393d1f locally: **29 errors in 9 files**, listed in
`~/.cache/line07/x08-mypy.txt` (`material/model.py` 13, `methods/native.py` 5, `phase/flash.py` 4,
`units_v2/reactivation.py` 2, `phase/multiphase.py` 1 (`_rr_direction` argument 5, X08-CID-1's), `std/machines.py`,
`std/splitter.py`, `verify/phase_check.py`, `application/v2_compiled_run.py` 1 each). Make `mypy` report no issues,
in the smallest change, **without changing runtime behaviour**: annotations, a `Protocol` (or widening a parameter type
to an existing one) where a function accepts several providers, narrowing, `Literal` types. The largest group
(`ComposedProvider` expected, `NativeProvider`/`DelegatedProvider`/`FaceProvider` given) is one design fact: say
whether a structural `Protocol` both providers already satisfy is the fix, and give it one name and one home.

Where an error is a real defect (a value of the wrong type reaching runtime, e.g. `reactivation.py:537-538` a `str`
where a `Mapping` is declared, `model.py:1189-1192` a float and an array swapping one name, `native.py:216` an
unreachable branch): do not change the behaviour; log it as a finding with the line and what runs today, and make the
annotation describe what runs (or a `cast` with a comment naming the finding). No `# type: ignore` without an error
code and a finding id on the same line; no new `mypy` override in `pyproject.toml`.

## Acceptance (the orchestrator judges on these alone)

- C1 `mypy` (repo root, as `check.sh` runs it): `Success: no issues found`.
- C2 runtime unchanged: `tests/f5 tests/f6 tests/x08` and the surface suites (`tests/test_t07_*.py`,
  `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`): 0 failed, counts against X08-CID-1's (f5+x08 391p
  13x; surface 2545p 28s) and X08-CI1's (f6 in its C2). `scripts/corpus_identity.py --check` PASS (F0);
  `scripts/coverage_matrix.py --check` 50 VERIFIED, 82 refused, rows byte-identical. `compiler_sha256` may move (a
  `src` byte change; precedent X08-WO6-3, X08-CID-1-a): name it, prove nothing else moved.
- C3 `ruff check .` and `ruff format --check .` clean (as `check.sh`). Commits prefix `X08-CI2:`, named paths,
  trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
  `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log `## X08-CI2` at the end of
  `docs/F6_DECISIONS.md`: each error group, its fix, findings `X08-CI2-F<n>`.

**Stops:** a fix that needs a runtime change (report it as a finding, fix the rest); a VERIFIED byte or F0 moves; a
change to `main`'s public interface beyond a type annotation.

## Report (200-300 words)

C1-C3 with numbers, the Protocol decision, findings, commits.
