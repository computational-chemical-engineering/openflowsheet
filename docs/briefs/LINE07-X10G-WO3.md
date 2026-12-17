# LINE07-X10G-WO3: step 0b, `min_components`, bases `units` (X10G registration §13 row 3)

Build lane, `opus-engineer`; a `reviewer` pass on admission follows at X10G's end. **Do not spawn sub-agents yourself.**
Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first, including the new "Code health"
rule). No push. **Never use `git stash`.** Budget about 150k context; at the cap commit what is complete, write where
you stopped in `docs/X10G_DECISIONS.md`, and end. Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.5
<noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to
300 words. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts` and
`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no `-n`. Long runs: log to a file, read the summary.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x10g`, branch `wp/X10G`, head **90c1758d** (WO1 and
WO2 done; ADR 0065 Amendment 8 now Accepted at the end of `docs/adr/0065-F6-unit-model-framework.md`, card
`ofs-line07-adr0065-am8` A). Do not merge main yourself.

## Task

Implement row 3 of `docs/derivations/X10G-registration.md` §13 exactly, as ADR 0065 Amendment 8 (1) to (4) states:
D5 step 0b in `registry/capability.py` (after step 0a: a unit with `coverage.min_components: k` is refused on a method
with `max_components: m < k` as `too_few_components(<unit>, <method>)`); optional `min_components` (integer >= 1,
default 1) in `units_v2/manifest.py` and `schemas/model-manifest-v2.schema.json`; `max_components: 1` in the payloads
of `composed.iapws95-v1` and `composed.coolprop-heos-v1`; `too_few_components` in
`messages/catalogue/refusals.yaml` (ADR 0058 C3); in `scripts/coverage_matrix.py` the `{from: bases}` coverage
parameter, the bases `units` sub-entries and checks C10-C12. Read §2, §5.3, §6 (C4, C10-C12), §7 (M4, M5), §9 and §13
first. Registry and catalogue digests move by (1) and are re-pinned in the same commit with the reason (pre-1.0
policy in LINE07_RULES); no legacy byte moves.

Turn the two strict xfails in `tests/f6/test_coverage_ci.py` (M4 at about :355, M5 at about :370; DECISION
X10G-WO2-3) into real passing tests: each mutation must make the check fail. Add a test: a unit with
`min_components: 2` is refused `too_few_components` on both single-component methods and admitted on a multicomponent
one.

**STOP** (report, do not choose) if a base row's class or admission would change (counts must stay 50/3/13/44/22), if
the schema change touches a frozen field beyond the optional `min_components`, or if the digest re-pin moves anything
other than the registry and catalogue digests.

## Acceptance (judged on this alone)

`python scripts/coverage_matrix.py --check` exit 0, counts 50/3/13/44/22 unchanged; C10-C12 checked; M4 and M5 real
tests that pass (each mutation shown failing the check); the `min_components` test; `tests/f6` 0 failures, 0 xfail
for M4/M5 (give both counts against 90c1758d); `tests/test_f1_builtin_identity.py` and `scripts/registry_builtin.py
--check` pass at the head; F0 `python scripts/corpus_identity.py --check` PASS; the LINE07 surface suites; ruff and
mypy on touched files; the code-health ratchet line (`codehealth diff --base main --head HEAD`) with any rise
explained. DECISION X10G-WO3-<n> entries in `docs/X10G_DECISIONS.md`. Report the head SHA, the counts, the digests
moved (old -> new) and the admitted-triple delta (expected none).
