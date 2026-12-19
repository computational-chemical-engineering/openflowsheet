# LINE07-W3-S3: ruling, the separator's PBETA points on the delegating methods (STOP W3-WO3b-S2, X10G Q1)

Design lane, `specifier` (capability tokens, coverage policy; a ruling with a work order). **Do not spawn sub-agents
yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first). Write no production
code. Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, head **2cdd8a8c** (or later
docs-only). Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. No push. **Never use `git stash`.** Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1
MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; at most 3 parallel pytest processes; long runs through
`.claude/skills/line07/run.sh` (stop a withdrawn job with `jobrun --cancel NAME`, not `kill`). Budget about 120k
context: at 100k commit what is complete, write where you stopped, end.

**The question.** W3-WO3b-3 (Opus) finished row 5 of ADR 0065 Am. 9 except E-F6-4's four delegating VERIFIED rows of
`std.component_separator`. The separator's PBETA state points are native only (`phase/flash.py` `beta_phase`;
`material/model.py:1669`), so its case refuses on the four delegating v2 methods with
`construct_unavailable(state_point_spec:beta/P, design-lane)`; only `cubic.pr-v1` is VERIFIED. X10G Q1's default
(`docs/derivations/X10G-registration.md:277-280`) is "a capability `requires` token in an existing space and a table
entry (move rule, line ~204); if no token names the missing capability, STOP". The `flash` space's static source is
`FLASHES = frozenset({"TP"})` (`src/openflowsheet/registry/tokens.py:49`, verified by the orchestrator): no token
names βP. Rule: how the four rows are classed, and what (if anything) the token space gains.

**Facts (log `docs/W3_DECISIONS.md`, entry "STOP W3-WO3b-S2" ~line 1999 and "Where WO3b-3 stopped" ~2022):**
- `coverage_matrix --check` at 2cdd8a8c (orchestrator reproduced): FAIL, 156 triples, 58 admitted, 54 VERIFIED;
  classes built 58, not_meaningful 5, limitation 15, built_as 52, internal 26 (X10G §6's 0.7.0 projection exactly);
  1 problem: the four separator cases on the delegating methods not VERIFIED.
- Waiting tests: `test_coverage_ci::test_coverage_matrix_check_on_the_builtin_registry`,
  `test_coverage_cases::test_e_f6_4_every_admitted_case_is_verified` (MISSES 4), `test_vr2_reconciliation::rc10` (53
  not re-pinned); 4 strict xfails `test_6_the_delegating_rows_are_verified`; pins re-taken with a STOP note
  (`len(ADMITTED)` 58; X10G-M3 "9 admitted cases not VERIFIED").
- F0 PASS at 2cdd8a8c; `registry_builtin --check` clean (97 descriptors); no `src/` touched by WO3b-3.
- The engineer's options: (a) `flash:PBETA` added to `FLASHES` (ADR 0060 D4 amendment), provided by the native
  methods, separator `requires [[conn:mat-v1], [flash:PBETA]]`, the four rows `built` -> `limitation` one for one with
  table entries in `benchmarks/f6/coverage-limitations.yaml` (built 54, limitation 19, sum 73 holds); (b) PBETA on the
  delegated face (new foundation). Engineer's default (a).
- Unrelated, for your awareness only (build-lane FINDING W3-WO3b-F1): `material/model.py:1418` raises `KeyError 's'`
  instead of a typed refusal at an X-form βP point with tiny negative amounts. Say only whether it blocks your ruling.

**Constraints.** The move rule (X10G line ~204) and ADR 0065 Am. 8 as proposed; any other change to the 0.7.0 counts is
a STOP. A token added to a static space moves registry digests or `tests/fixtures/registry/builtin-sha256.txt`:
measure which (descriptors, pins, F0 rows, `COMPILER_SHA256_PIN`) and say so; identity moves are recorded, never
silently re-pinned. CH07 restructures `material/model.py` later: keep the footprint small. ADR 0065 Am. 9 must still
be satisfiable as written, or give its erratum text.

**Authority by section:** ADR 0060 D4 (`docs/adr/0060-F1-extension-registry.md:143`) and the D2 normalisation; X10G
registration §5, §6, §9 (Am. 8), §11 Q1; ADR 0065 Am. 9 row 5 (~line 1016); W3 rulings §20 for the form
(`docs/derivations/W3-round1-rulings.md:1805`).

**Deliverable:** §21 in `docs/derivations/W3-round1-rulings.md`: measured (what refuses, where), the ruling ((a), (b)
or another; token spelling; which descriptors provide it; whether a delegated method could ever provide it), the
identity moves measured or "none", rejected alternatives with reasons, and work order W3-S3-WO with numbered
assertions (W3S3.A1...) that include: `coverage_matrix --check` PASS with the classes you rule; the three waiting
tests pass; the strict xfails resolved (removed or turned into a test of the refusal's typed reason); the STOP-noted
pins re-taken by the stated rule; F0 PASS. ADR sentences (ADR 0060 D4 amendment, Am. 8/9 errata) go to the W3 card
batch as text with a default. Log `DECISION W3-S3-n` under `## W3-S3` in `docs/W3_DECISIONS.md`.

Report in 200-300 words: the ruling, the WO, identity moves, the commit SHA, questions for the card.
