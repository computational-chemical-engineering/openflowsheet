# LINE07-F5-S3 (SL-14): the certificate's `phase_report` and the C = 1 phase check (split of ADR 0064 WO4)

Build lane, `opus-engineer` (identity: the certificate and R0; verification). **Do not spawn sub-agents yourself.**
Rules: `docs/LINE07_RULES.md` (read it first; it binds you). No push, merge, tag or dispatch, no LLM session or billed
call. **Never use `git stash`.** Budget about 120k context: at the cap commit what is complete, log where you stopped
in `docs/F5_DECISIONS.md`, and end. Commit named paths only, messages prefixed `F5-S3`, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f5`, branch `wp/F5`, HEAD 0f9b20ec (F5-S2a, S1, S2b;
F4 through FR1). Read `docs/F5_DECISIONS.md` first. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.:scripts`. Another agent works in the f6 worktree: do not touch it.

## Specification

- The slice note `docs/derivations/LINE07-slice.md` §4 row SL-14 and its detail bullet (lines ~189-191):
  `SolutionCertificate.phase_report`, **omitted when `None` from every serialization and from the module-level
  `run/identity.py` `r0_projection`** (the P5 open row's default: no existing certificate, R0 or replay byte moves);
  `verify/phase_report.py` (the type); `verify/phase_check.py` at C = 1 (an independent check: it must not import
  `phase/`). Not here: D5's local-Newton indicators, C > 1 witnesses, Q5.A8, A9, E-F5-7. Decision D-S6 (§3: the v2
  certificate's fixed check list) for what the phase check contributes.
- ADR `docs/adr/0064-F5-phase-equilibrium.md` Work orders row 4 (the N4 AST test: no `asdict`/`astuple` of
  `SolutionCertificate` appears) and the certificate decisions it cites; F0's M3 and M5 sets must stay bitwise.

## Acceptance (judged on this alone)

1. `tests/f5/test_phase_report.py`: the field round-trips; absent when `None` in every serialization and in R0
   (an existing v1 certificate and R0 byte-identical, shown on at least one F0 case).
2. `tests/f5/test_phase_check_c1.py`: the check passes on E-F5-6's converged FB-04 isentropic point and on a
   one-phase point; it does not import `phase/` (an import test); a mutated amount or beta fails it.
3. The N4 AST test passes.
4. F0 PASS (nine checks; M3 and M5 in particular); surface suites, `tests/f4`, `tests/f5` pass (once in full after
   the last change); any registry or catalogue move registered (I8); a served-digest move: **stop and ask**; ruff,
   ruff format --check, mypy clean. Tree clean.

## Stops

As the rules; plus: any F0 move; any existing certificate, R0 or replay byte changing.
