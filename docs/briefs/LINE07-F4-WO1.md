# LINE07-F4-WO1: the vocabulary registry `vocab-v1` and the legacy adapters (ADR 0063 D1)

Build lane, `sonnet-implementer` (the ADR's lane). **Do not spawn sub-agents yourself.** Rules:
`docs/LINE07_RULES.md` (read it first; it binds you). No push, merge, tag or workflow dispatch. Budget about 150k
context: at the cap commit what is complete, log where you stopped in `docs/F4_DECISIONS.md`, and end. Commit named
paths only, messages prefixed `F4-WO1`, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f4`, branch `wp/F4` from main (base 64fa9c19; SL-02 of `docs/derivations/LINE07-slice.md`).
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src` (add `:scripts` where a test
needs it); pytest-xdist is not installed (no `-n`).

## Task

Build ADR 0063 D1 (`docs/adr/0063-F4-property-methods.md`, section "### D1", lines 14 to 33; read also "## Work
orders" line 193, row 1): the vocabulary registry `src/openflowsheet/methods/vocabulary.py` (version `vocab-v1`; item
fields `name, index, kind_by_basis {mol, segment_mol, kg}, phase_specific, reference_dependent, derivatives`; the
eleven items `h, s, g, v, Z, cp, lnphi[c], Psat, Tsat, h_ig, s_ig`; kinds per basis from D1's table), and the legacy
adapters `src/openflowsheet/methods/legacy_adapters/<provider>.py` for the providers `pr-c1-v1`, `wilson-ig-v2`,
`iapws95-v1`, `coolprop-heos-v1` (ids at `src/openflowsheet/resources.py:8`, `:11`, `:17`): map the legacy property
names (`h, s, v, Z, cp, lnphi_<c>, Psat, Tsat`) to items and convert `EvaluationState -> StreamState` (ADR 0062 D2;
`material/state.py:55` and `:22`). SYN-001's `lnK` is not mapped. A legacy provider that does not provide an item
maps nothing for it (e.g. `pr_c1` `PROPERTIES` at `thermo/pr_c1.py:226` is `h, Z, v, lnphi`: no `s`). Then install
the `vocab` validator in F1: `src/openflowsheet/registry/tokens.py:60-61` `VOCABULARY` is empty "until ADR-F4"; fill
it from `vocab-v1` so that a `vocab:` token naming a `vocab-v1` item validates (ADR 0060 D4, section "### D4.
Capability tokens and requirements", line 143). Add D1's new quantity kinds to ADR 0062 D1's table where the code holds
it (additive; "R2").

## Facts established (premise check P4, `docs/LINE07_DECISIONS.md` 2026-11-29)

`methods/` does not exist; `material/` holds basis, definitions, layout, phase_id, state, vid. `EvaluationState`
`material/state.py:55`, `StreamState` :22. F2-WO3 and F3-WO3/WO4 are on main.

## Acceptance (judged on this alone)

1. New tests `tests/f4/test_vocabulary.py` and `tests/f4/test_legacy_adapters.py`: every item and kind of D1's table;
   an adapter round trip per provider (legacy name -> item -> legacy name, and one `EvaluationState -> StreamState`
   conversion per provider whose `StreamState` equals the one the legacy path builds, bitwise); a `vocab:` token of
   a `vocab-v1` item validates and an unknown one stays `capability_unknown`.
2. F0 `scripts/corpus_identity.py --check` PASS (all nine checks); the surface suites `tests/test_t07_*.py`,
   `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py` pass; the registry and F1 tests touched pass
   (`grep -l "tokens\|VOCABULARY" tests/`).
3. No existing byte moves: if filling `VOCABULARY` moves a builtin registry hash, a served digest or F0, **stop and
   report** (do not register the move yourself).

## Stops

As `docs/LINE07_RULES.md`; plus: D1 silent on a mapping that changes a value (log the reading as a DECISION only if it
changes no byte, else stop).

## Report

Commits; test counts; F0 line; surface-suite counts; DECISIONs; anything left over.
