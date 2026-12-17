# LINE07-W3-WO1: the Seider VCM component records (Sonnet)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it
first). Budget about 100k context. Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3` (head 330e1248). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`. An architect agent commits a design note
on the same branch meanwhile: commit only your named paths; if `index.lock` exists, wait a few seconds and retry.
Do not push.

## Task

Write `benchmarks/w3/components.yaml`: the five component records C2H4, Cl2, EDC, VC, HCl for `cubic.pr-v1`, in the
exact format of `benchmarks/x08/components.yaml` (header comment, `schema_version`, `record_schema`, `data_set:
W3-vcm-pr-v1`, `synthetic: false`, `uncertainty`, per-component `identifiers` (InChIKey, formula),
`molecular_weight`, `elemental_composition`, `elemental_verification`, `parameters` with critical_temperature,
critical_pressure, acentric_factor, ideal_gas_cp_b0..b4, ideal_gas_cp_lower/upper_temperature, `rights`). Values:
exactly `benchmarks/w3/reference.json` `inputs.registered` (M, Tc, Pc, w) and `inputs.cp_b0_b4`; the c_p range is the
fit range 240 to 800 K (`docs/derivations/W3-seider-vcm-registration.md` §3). No k_ij set (k_ij = 0 for every pair:
no `pr_kij` entry). No formation data. Each value's `provenance` names its derivation as §3 states it (M: the S07
record; T_c, P_c: the reference EOS critical point in CoolProp 8.0.0, rounded to 0.001 K and 100 Pa; ω: by definition
on that EOS at 0.7 T_c, 4 decimals; b_k: least squares of the EOS ideal-gas part at 240..800 K, 6 decimals) and
carries the flag `derived` exactly as §3 and VCM.A15 ask (check `schemas/component-record.schema.json` for where a flag
may go; if the schema has no place for it, put `derived` in the provenance text and log a DECISION in
`docs/W3_DECISIONS.md` (create it, X08_DECISIONS.md's layout)). `rights` per R-715 (`docs/decision-register.md`, grep
"R-715"): CoolProp's MIT notice and each fluid's EOS source (take the EOS reference from CoolProp's fluid JSON or the
S07 records for that fluid). InChIKeys and formulas: from `benchmarks/s07/components.yaml` for the same fluids.

Add `tests/w3/test_w3_records.py` (create `tests/w3/__init__.py` only if sibling test dirs have one): (1) VCM.A15:
every value in the YAML equals `reference.json` `inputs` by float equality; (2) the records validate against the
record schema and compose `cubic.pr-v1` on one substream of the five components through a lock (follow
`tests/f4/test_x08_lock.py`'s `x08_lock` without the k_ij set); (3) the elemental composition matches the molar mass
to 1e-6 relative (use the repository's elemental check if one exists, as material_support's `ELEMENTAL`).

## Acceptance (the orchestrator judges on these alone)

- C1 `pytest -q tests/w3` all pass.
- C2 `pytest -q tests/f4/test_x08_lock.py tests/f6/test_record_admission.py tests/test_f3_legacy.py` and the surface
  suites `tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`: 0 failed.
- C3 `python scripts/corpus_identity.py --check` PASS; `python docs/derivations/scripts/w3_vcm_reference.py --check` PASS.
- C4 `ruff check tests/w3` clean. One or two commits, named paths, message prefix `W3-WO1:`, trailers
  `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>` and
  `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`.

## Report

C1-C4 with counts; the commit shas; any DECISION; anything in the YAML not taken from reference.json.
