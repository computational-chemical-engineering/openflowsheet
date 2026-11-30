# LINE07-F5-S2a (SL-04): contract value `F5-phase-contract-v3`, the `phase_set` descriptor, dispatch (E-F5-1)

Build lane, `opus-engineer` (reviewer-adjacent: identity of the phase-decision corpus). **Do not spawn sub-agents
yourself.** Rules: `docs/LINE07_RULES.md` (read it first; it binds you). No push, merge, tag or dispatch, no LLM
session or billed call. Budget about 100k context: at the cap commit what is complete, log where you stopped in
`docs/F5_DECISIONS.md` (create it), and end. Commit named paths only, messages prefixed `F5-S2a`, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f5`, branch `wp/F5`, HEAD 3d4196d2 (SL-01's FB-04
registration; base 64fa9c19). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`
(add `:scripts` where a test needs it); pytest-xdist is not installed.

## Specification

- `docs/derivations/LINE07-slice.md`: §4 row SL-04 and its detail bullet "SL-04 F5-S2a" (lines ~182-184); §2 I8
  (registry moves registered in the same WO); line 46 (the legacy controller is not edited for the slice except where
  dispatch reads the new policy value). Split of ADR 0064 WO3 (`docs/adr/0064-F5-phase-equilibrium.md:145`); exit
  E-F5-1 (`:117`). Read ADR 0064 by section (`grep -n '^#'`).
- Build: (1) the enum value `F5-phase-contract-v3` in `schemas/solve-policy.schema.json`; (2) the `phase_set`
  descriptor (F1 built-in, the discrete coordinate); (3) the v1-path dispatch: T05b's code runs unchanged under the
  new value; a v2-compiled run whose policy names another value is refused
  `construct_unavailable(phase_contract:<value>, F5)` (a code already in the catalogue; if not, stop).
- The new built-in descriptor moves `registry_sha256` and possibly served digests: **register the move here** as I8
  says (`tests/test_t08_w2_surface_digest.py`'s `without_<pkg>` pattern; old and new hashes in `docs/F5_DECISIONS.md`).
  A move of F0 is a stop.

## Acceptance (judged on this alone)

1. `tests/f5/test_dispatch.py`: E-F5-1 over the phase-decision corpus run under `F5-phase-contract-v3`: identical
   attempt and event sequences, bitwise floats, only `policy_sha256` differs (print the count of cases and of
   compared events); the refusal for another value on a v2-compiled policy.
2. The registry and digest moves registered (old and new hashes logged); the schema and registry tests pass.
3. F0 `scripts/corpus_identity.py --check` PASS (nine checks); surface suites (`tests/test_t07_*.py`,
   `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`) pass; ruff, ruff format --check and mypy clean on
   touched files.

## Stops

As the rules; plus: an F0 move; any difference in E-F5-1 other than `policy_sha256` (report case and first differing
event; do not adjust the comparison); a need to edit `orchestrator/region.py` or T05b's controller beyond reading the
policy value.

## Report

Commits; E-F5-1's counts; registry and digest moves; F0 line; DECISIONs; what is left for SL-13.
