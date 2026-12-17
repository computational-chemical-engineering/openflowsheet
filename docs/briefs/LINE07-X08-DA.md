# LINE07-X08-DA: de-admit std.pump, std.flash, std.decanter on composed.pr-c1-v1 (card prc1-liquid-2, A)

Build lane, `opus-engineer` (admission path, registry identity). **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first). No push, no billed call. **Never use
`git stash`.** Budget about 120k context; read by line range (`grep -n`, `sed -n`). Commit named paths only, messages
`X08-DA: <what>`, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log each choice as `DECISION X08-DA-<n>` in
`docs/X08_DECISIONS.md` (existing format). Report 200 to 300 words.
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, cwd the worktree.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08`, base = its head at launch
(after X08-M2, a manifest-only commit on ff2b9b3a). Nobody else works in the tree.

## The user's decision (verbatim; card `ofs-line07-prc1-liquid-2`, option A, VERIFIED 2026-12-11)

"Amend ADR 0065 D5 so that std.pump, std.flash and std.decanter refuse composed.pr-c1-v1 at admission with a new
catalogued code (the method's liquid cannot hold its light components); the three triples leave the admitted set
(53 -> 50 with the compressor/turbine de-admission already proposed for the ADR 0065 card); the bases' omission becomes
the refusal's documented reason."

Exactly that, nothing more. Do not touch the compressor/turbine refusal (`capability_missing(vocab:s:1)`, F5-WO2b-5).

## Facts

- Admission: `admit()` `src/openflowsheet/registry/capability.py:61-105` (bindable check, then `conn:` own token, unit
  `requires`, method `requires`); per side `src/openflowsheet/units_v2/admission.py:55-91`. ADR 0065 D5 is
  `docs/adr/0065-F6-unit-model-framework.md:207-217`.
- pr-c1 keeps H2, N2, Ar, CH4 out of its liquid (ADR 0026; `limitations.yaml:367`). Grid re-measure
  (LINE07-F5-WO2b3b-judged, `docs/LINE07_DECISIONS.md`): 24/24 points two-phase, liquid lights +0.0: no pr-c1 liquid
  state exists. That fact is the refusal's reason.
- Refusal catalogue: `src/openflowsheet/messages/catalogue/refusals.yaml` (pr-c1 examples near lines 2134-2180).
- Matrix: `scripts/coverage_matrix.py`, `benchmarks/f6/coverage-bases.yaml` (pr-c1 `liquid` omitted with a reason),
  `benchmarks/f6/coverage-matrix.json`; CI test `tests/f6/test_coverage_ci.py` (`FINDINGS` line 54, the E-F6-4 strict
  xfail around line 158). At ff2b9b3a: 132 triples, 53 admitted, 50 VERIFIED, misses exactly pr-c1 pump, flash,
  decanter. `--check` exits 1 while an admitted miss exists.
- Unit descriptors: `src/openflowsheet/std/{machines,flash,decanter}.py` (`descriptor()` / `DESCRIPTOR`), registry built by
  `scripts/registry_builtin.py`, method descriptors in `src/openflowsheet/registry/builtin/methods.json`. Registry
  fixture and `tables.sha256` regenerate as in F5-WO2b-5 (grep `LINE07-F5-WO2b5-judged`).
- Battery at ff2b9b3a: 5867 passed, 47 skipped, 1 deselected, 16 xfailed, 0 failed; registry_sha256 26ea37e9...,
  compiler_sha256 a9e7a8a6... (`~/.cache/line07/x08-wo6.log`).

## Task

0. **Premise check (stop if it fails).** Grep tests, examples, benchmarks, scripts and `src/` for any use of
   std.pump, std.flash or std.decanter with composed.pr-c1-v1 other than the coverage matrix and the descriptor list
   in `tests/test_f1_legacy_builtins.py:580-600`. If a project, example or benchmark solves one of them on pr-c1, STOP
   and report it (the card did not weigh that).
1. **Mechanism.** The method declares the restriction; the three units declare their need; `admit()` refuses with
   the new code. Default form: a method descriptor `provides` token or payload field naming the liquid restriction
   (only composed.pr-c1-v1 carries it; also the legacy `pr-c1-v1` if it is admitted to the std units), a unit payload
   or `requires`-side marker on the three units, and one step in `admit()` after the bindable check returning
   `Coded("<new code>", {"unit", "method"})`. Choose the form that moves the fewest descriptor hashes and that the
   descriptor schema already permits; if every form needs a schema change, STOP and report the options. Code name:
   your choice in the catalogue's style (for example `liquid_components_excluded`), logged as a DECISION.
2. Catalogue the code in `refusals.yaml` (summary, params, the reason sentence of the card, one example), and in any
   message/coverage test that enumerates codes.
3. Amend ADR 0065 D5 with one paragraph "Amendment (card ofs-line07-prc1-liquid-2, 2026-12-11)" quoting the
   decision and naming the code and the mechanism. No other ADR text.
4. Regenerate the registry fixture, `tables.sha256`, and the matrix (`coverage_matrix.py --write`, twice, byte
   identical). Change the pr-c1 `liquid` omission reason in `coverage-bases.yaml` to cite the refusal code. Update
   `FINDINGS` and the E-F6-4 xfail: if 50/50 VERIFIED, E-F6-4's case half is met and the strict xfail is removed (a
   plain test asserts it); `coverage_matrix.py --check` must exit 0.
5. Update the tests that pin the admitted set, the descriptor hashes, `registry_sha256` or `compiler_sha256`, each
   with the DECISION id in a comment. No other expectation changes.

## Acceptance (judged on this alone)

- C1: the three triples refused with the new code; 132 triples, 50 admitted, 50 VERIFIED; `coverage_matrix.py
  --check` exit 0; two `--write` runs byte-identical; compressor/turbine still `capability_missing(vocab:s:1)`.
- C2: a unit test of `admit()`: pr-c1 with each of the three refused with the new code and params; the same unit with
  cubic.pr-v1 admitted; a unit without the marker on pr-c1 admitted.
- C3: battery `bash ~/.cache/line07/x08-wo6.sh` (copy to `x08-da.sh`, log `~/.cache/line07/x08-da.log`): GATE all
  0 (matrix=0 now), pytest 0 failed, xfailed 15 if the E-F6-4 xfail went, slice 8/8, F0 PASS; report
  registry_sha256 and compiler_sha256 old -> new.
- C4: `git diff <base> --stat` lists only the files the task names (plus regenerated fixtures); tree clean.
- Report: head, C1-C4 with numbers, DECISIONs, anything stopped on.
