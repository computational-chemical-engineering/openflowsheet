# LINE07-PRISMA-WO3: isotherm records and refusals (PrISMa registration §11 row WO3)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read "Pre-1.0 policy", "Code health", "Before any
push"). No push. **Never use `git stash`.** Budget about 120k context. Commit named paths only, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 150 to 250 words. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts` and `OMP_NUM_THREADS=1
MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no `-n` (another engineer runs a reactor box job on wp/X09).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/prisma`, branch `wp/PRISMA`, head **b2467c1e**
(PRISMA-WO1 PASS: `methods/isotherm.py`; read `docs/PRISMA_DECISIONS.md` WO1-1..6 first, especially WO1-2: the
composition does not yet read an isotherm parameter set from the lock and needs this WO's property-name mapping).
Authority: `docs/derivations/PrISMa-registration.md` §1.4 (records and rights), §1.5 (validity and refusal), §3.1-3.2
(parameter sets, sorbent S1), §7 A16, A17, A19 (lines ~322-330), §8, §9.4 (ADR 0061 amendment, Accepted on this
branch).

## Task

1. Record validation for `isotherm_*` entries and the sorbent record as §1.4 and §9.4 state them; the property-name
   mapping between the record entries and the model's parameters (WO1-2's need) as an isolated, logged DECISION
   PRISMA-WO3-<n>.
2. `messages/catalogue/records.yaml`: `isotherm_parameter_invalid(<set>, <key>, <property>)`; catalogue sha re-pinned
   in its own commit (the message fixtures, as X11-WO1 did in 0b0b8e1b).
3. Refusals A16 (kg-basis sorbent: `construct_unavailable`) and A17 (a reaction naming a confined sorbent) as §7
   states; A19 each listed invalid value. Tests in `tests/prisma/`.
4. **Identity:** a registry or `COMPILER_MODULES` change moves digests: prove x, state values, checks, reasons and
   outcomes bitwise equal to b2467c1e (F5 cold/c1/c2, PERF fresh, FB-04) and re-take with cause, or **STOP** if a
   numeric field, reason or outcome differs. Do not wire the composition (WO2's, with a design ruling pending).

## Acceptance (judged on this alone)

A16, A17, A19 pass; catalogue tests (`tests/test_msg_*.py`) pass; the generator `--check` (registration §13) passes;
`tests/prisma` pass; F0 (`python scripts/corpus_identity.py --check`) PASS; `scripts/registry_builtin.py --check` and
`tests/test_f1_builtin_identity.py` pass; the LINE07 surface suites (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`,
`tests/test_m07a_surface_chain.py`) pass at the final head; whole-tree `ruff check .` and `ruff format --check .`;
mypy on touched files; codehealth diff summary line. Report the head SHA, counts and any moved digests.
