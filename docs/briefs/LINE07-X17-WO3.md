# LINE07-X17-WO3: S-CP and per-family routing (X17 registration §13 row 3)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read "Pre-1.0 policy", "Code health", "Before any
push"). No push. **Never use `git stash`.** Budget about 150k context; at the cap, commit what is complete, write
where you stopped in `docs/X17_DECISIONS.md`, and end. Commit named paths only, trailers `Co-Authored-By: Claude Opus
5.5 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200
to 300 words. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts` and
`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no `-n` (another engineer runs on wp/X11). Before your
last commit run `ruff check .` and `ruff format --check .` over the whole tree (CI does; a long comment line failed
X10G's CI).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x17`, branch `wp/X17`, head **36658eab** (X17-WO1,
WO1b, WO2 judged PASS; read `docs/X17_DECISIONS.md` X17-WO1-* and X17-WO2-1..7 first: S-KG returns its own `Refusal`,
which your router maps to the registry's `Coded` (X17-WO2-5); only S-KG's three codes are catalogued, S-CP's go in
here (X17-WO2-4); the perf2 reconstruction leaves new descriptors out (X17-WO2-7)). Authority:
`docs/derivations/X17-registration.md` decision 1 (S-CP scope, line ~34), decision 2 (c)-(f) (routing per (item,
phase family), `assign` keys, `source_conflict`, `property_not_provided`), §2 group P (CP1-CP7) and X, §6 (a) S-CP
tolerance (line ~133), §7 codes (line ~141), §8 A6, R2, R4, R5 (lines ~160-165); ADR 0063 D3 and its X17 amendment
(Accepted, on this branch).

## Task

1. `methods/transport/coolprop.py`: S-CP `transport.coolprop-v1`, μ and λ of a one-component phase (VAPOR, LIQUID,
   FLUID) via CoolProp 8.0.0, the branch fixed by the phase (CP3/CP4 differ x32.09); its `property_source` descriptor
   (registry regenerated with `scripts/registry_builtin.py`); S-CP's §7 codes catalogued.
2. `methods/compose.py`: per-(item, family) routing of decision 2 (d), lifting F4-WO2-5's
   `construct_unavailable(property_source:<id>, X17)` for the two registered sources only (R5: it still fires for an
   unregistered id); `property_not_provided(<item>, <FAMILY>)` for an unrouted phase. Reconcile with the existing
   `property_not_provided(provider, property)` signature (X17-WO2's question 2) by an isolated, logged choice; **STOP**
   if it needs a change to a frozen interface or an existing code's params.
3. `tests/x17/test_x17_coolprop.py`: A6, R2, R4, R5.
4. Identity: the new descriptor and catalogue entries move the registry and catalogue digests (own cause, as
   X17-WO2's re-take). Show x, state values, checks, reasons and outcomes bitwise equal to 36658eab for F5
   cold/c1/c2, PERF fresh (4) and FB-04 before re-pinning; **STOP** if a numeric field, reason or outcome differs, or
   anything moves through `compose.py` for a phase-property method (composed method descriptors and certificates are
   expected unmoved unless compose.py is hashed: if it is, name the cause and prove as above).
5. X17-WO2's question 1 (Lucas F_P undefined for a polar component with Z_c > 0.292): leave it for the reviewer;
   do not add a code.

## Acceptance (judged on this alone)

A6, R2, R4, R5 pass at the registered tolerances; `tests/x17` pass; `tests/f4` 0 failures; F0 (`python
scripts/corpus_identity.py --check`) PASS; `scripts/registry_builtin.py --check` clean;
`tests/test_f1_builtin_identity.py` passes; the LINE07 surface suites (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`,
`tests/test_m07a_surface_chain.py`) pass at the final head; `ruff check .`, `ruff format --check .`, mypy on touched
files. Code health: `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base main --head HEAD`
summary line before the last commit; a rise needs a logged DECISION. Report the head SHA, counts, moved digests and the
bitwise proof by case.
