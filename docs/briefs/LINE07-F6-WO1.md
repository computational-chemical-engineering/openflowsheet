# LINE07-F6-WO1: `UnitModel` v2 types, `ModelManifest` v2, unit-owned ids (ADR 0065 D1, D2, D4)

Build lane, `opus-engineer` (types; the schema fixtures may be mechanical, but do them yourself: no sub-agents).
**Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first; it binds you). No push, merge,
tag or workflow dispatch. Budget about 150k context: at the cap commit what is complete, log where you stopped in
`docs/F6_DECISIONS.md`, and end. Commit named paths only, messages prefixed `F6-WO1`, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6`, branch `wp/F6` from main (base 64fa9c19; SL-03 of `docs/derivations/LINE07-slice.md`).
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src` (add `:scripts` where needed);
pytest-xdist is not installed (no `-n`).

## Task

ADR 0065 (`docs/adr/0065-F6-unit-model-framework.md`; read by section, `grep -n '^#'`) "## Work orders" row 1
(line 499): `src/openflowsheet/units_v2/{__init__,types,manifest}.py` (D1, the protocol and its types; D2's validation
rules); `schemas/model-manifest-v2.schema.json` and `schemas/unit-declaration.schema.json` (D2, closed objects; D3 for
the declaration's members, without the v2-compiled fingerprint's computation, which is F6-S1 (LINE07-slice)); the unit-owned variable
and parameter id fields of D4 appended to `src/openflowsheet/material/vid.py` (ADR 0062 D7 field table,
`docs/adr/0062-F2-material-model.md:188`; `vid.py:15-19` says these come by amendment; `CONNECTION_FIELDS` :49,
`POINT_FIELDS` :51) and to the generator `tests/f2/vid_parse.py`; F1 payload schemas for `unit_model` v2,
`semantic_role` (with its built-ins, D15) and `equipment_class` (kinds already in
`schemas/extension-descriptor.schema.json:30-50`; the existing payload pattern is
`payload_property_method_legacy` there, line ~729). Register every new schema where schemas are registered
(`schemas/registry.json`, R-213).

## Facts established (premise check P6, `docs/LINE07_DECISIONS.md` 2026-11-29)

- v1 protocol and types resolve: `UnitModel` `models/__init__.py:369`; `Contribution` :296, `UnitEvaluation` :319,
  `DerivativeDeclaration` :423; `Algebra` `compile/spec.py:43`, `EquationSpec` :112 (its `build: RowBuilder` field).
- ADR 0054's `semantic_role` v1 enum is in `schemas/process-revision.schema.json`, not in
  `model-manifest.schema.json` (v1, resolves). `units_v2/`, the three new schemas and `tests/f6/` do not exist yet.
- ADR 0065 is Proposed; build on it as written (rules file). Its "built in 0.6" is stale (R-1070).

## Acceptance (judged on this alone)

1. E-F6-2, schema part (ADR line 431): one valid manifest fixture per D2 shape and one invalid fixture per D2
   validation rule, each refused with its code (`tests/f6/test_manifest_v2.py`, fixtures under `tests/f6/fixtures/`).
2. E-F2-5 extended (`docs/adr/0062-F2-material-model.md:350`): the id generator test with the unit-owned fields
   (10^4 random structures, adversarial ids) passes; the existing E-F2-5 test still passes unchanged.
3. F0 `scripts/corpus_identity.py --check` PASS; the surface suites `tests/test_t07_*.py`, `tests/test_t08_w2_*.py`,
   `tests/test_m07a_surface_chain.py` pass; schema-registry tests pass (`grep -l "registry.json" tests/`).
4. No existing byte moves (v1 ids, v1 manifests, served digests). If a new F1 payload schema moves a builtin registry
   hash or a served digest, **stop and report**.

## Stops

As `docs/LINE07_RULES.md`; plus: a D2 rule whose refusal code is not in the catalogue and not in ADR 0065 "## New
catalogue codes" (line 487): log and stop on it, do not invent a code.

## Report

Commits; test counts per acceptance item; F0 line; surface-suite counts; DECISIONs; what is left for WO2/WO3.
