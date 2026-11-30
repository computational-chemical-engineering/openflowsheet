# LINE07-F6-S2 (SL-15): `std.feed`, `std.sink`, `std.turbine` and the FB-04 revision, compiled and solved

Build lane, `opus-engineer` (numerics: the turbine rows, the solve). **Do not spawn sub-agents yourself.** Rules:
`docs/LINE07_RULES.md` (read it first; it binds you). No push, no LLM session or billed call. **Never use
`git stash`.** Budget about 150k context: at the cap commit what is complete, log where you stopped in
`docs/F6_DECISIONS.md`, and end. Commit named paths only, messages prefixed `F6-S2`, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6`, branch `wp/F6`, HEAD a30bd900 (F6-WO1, WO2,
F6-S1, SL-15a; wp/F5 merged through F5-S3: `phase/`, `phase/contract.py`, `verify/phase_check.py`; F4 through
FR1). Read `docs/F6_DECISIONS.md` first. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.:scripts`. Another agent works in the f4 and f5 worktrees: do not touch them.

## Specification

- The ruling note `docs/derivations/F6-S1-rulings.md` (9577854d): **§6 items 2 to 8 are binding for this WO** (the
  manifests' names, `in`'s outputs incl. `entropy_flow`, `benchmarks/f5/fb04/revision.json` with the feed T and P
  and the turbine's P_out and eta as instance parameters and one fixed specification on the feed outlet's n[H2O],
  the seeds `x[isen_s]` = S-dot at the inlet and `x[feed_t]` = t_spec, the `entropy_flow` kind rule, no
  `model_version` assertion here); §4 (FB-04 = 9 variables, 9 rows, 5 parameters); §8 gate G3 (b) to (f); §7 row R3.
- The std seed sheet `docs/derivations/F6-std-seed.md` (the turbine rows; F6S.A10; class (R), (S) tolerances §3).
- The slice note `docs/derivations/LINE07-slice.md` §4 row SL-15 (acceptance below) and §5 S-3 (the perturbed start:
  P_O = P_I, opening {VAPOR} at `isen`, >= 2 attempts, closing {VAPOR, LIQUID}; final h within tau_E/mdot and beta
  within 1e-10 of S-2's). The solve runs through `phase/contract.py` (D-S2), not the public run route (SL-17/18).
- FB-04: `docs/derivations/FB04-registration.md` and `benchmarks/f5/fb04/reference.json` (on this branch by merge);
  water on `composed.iapws95-v1` is s05's (ADR 0063 Amendment SL-09).

## Acceptance (judged on this alone)

1. `tests/f6/test_std_turbine.py`: FB-04 compiled (9 variables, 9 rows; `isen`'s block inputs exactly (inlet
   n[H2O], `turbine~x[isen_s]`, outlet P)) and solved: outlet beta within 1e-10, h_O within 1e-5 J/kg, T within
   3e-9 K, W within 1e-9 relative and W < 0, of the reference (numbers printed).
2. G3 (c) every row at the registered closed-form state |r| <= 1e-12 x the largest |term|; G3 (e) the mutation
   `isen` inputs `[{variable: isen_s}, {port: inlet}]` gives W = 0 within (S) and A4 fails.
3. S-3's perturbed start (G3 (f)): attempts printed, opening {VAPOR}, closing {VAPOR, LIQUID}, final h and beta
   within S-3's bounds.
4. F0 PASS (nine checks); surface suites, `tests/f4`, `tests/f5`, `tests/f6` pass once in full after the last change;
   registry/catalogue moves registered (I8); a served-digest move: **stop and ask**; ruff, ruff format --check, mypy
   clean on touched files. Tree clean.

## Stops

As the rules; plus: an F0 move; a served-digest move; a reference number missed (report it; do not loosen a
tolerance); a need to edit `phase/`, `material/` or `orchestrator/` (report: those are F5's and F4's).
