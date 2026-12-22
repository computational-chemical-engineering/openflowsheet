# LINE07-F6-WO3: expression documents (ADR 0065 D12; E-F6-12)

Build lane, `opus-engineer` (a new package from an Accepted ADR; residual rows and their Jacobian, so a reviewer reads
it at F6's widening end). **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md`
(read it first: Pre-1.0 policy, Code health, Before any push). Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6wo3`, branch `wp/F6-WO3`, head = main 110e71a8 (or the
commit that added this brief). No push. **Never use `git stash`.** Commit named paths only, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log choices as `DECISION F6-WO3-n` in `docs/F6_DECISIONS.md`.
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`,
`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no xdist above `-n 3` (another engineer runs on
wp/F4-WO4b). Budget about 150k context: at 130k commit what is complete, write in `docs/F6_DECISIONS.md` where you
stopped and what is left, end. A second WO continues from your commits (the ledger expects that this may take two).

**Authority:** ADR 0065 D12 (`docs/adr/0065-F6-unit-model-framework.md` lines 356-377), E-F6-12 (line 547), the WO
table row 3 (line 598), D16 line 424 (std may import `openflowsheet.expressions`). Read by section only. ADR 0001 D1.2
(dimension exponent vectors), ADR 0002 (canonical floats) as the code below implements them.

**Facts (premise check LINE07-PC-B1, judged in `docs/LINE07_DECISIONS.md`):**
- Absent: `src/openflowsheet/expressions/`, `schemas/expression.schema.json`, the code `expression_dimension_mismatch`.
- `EquationSpec(equation_id, build: RowBuilder, ...)` at `compile/spec.py:113`; the `Algebra` protocol at
  `compile/spec.py:44` exposes only `exp`, `log`, `sqrt`; add/sub/mul/div/pow/neg ride on operator overloading of the
  backend's `Expr` (`spec.py:42`). **Reading (no STOP):** D12's "maps the AST onto the same Algebra" means the
  Algebra's functions plus the backend's operators, exactly as a hand-written row uses them.
- Backends: `_CasadiAlgebra` (`compile/casadi_backend.py:59`, used :327, :726) for value and Jacobian (symbolic);
  `FloatAlgebra` (`compile/reference.py:30`). No dual numbers on the v2 row path.
- A hand-written v2 row: `std/heater.py:151-168` (`row(x, o, p, a)`, `algebraic_row(...)` :164-168); constructor
  `units_v2/types.py:241`. Point outputs reach a row through the `o` Mapping (`units_v2/points.py:67` PointOutputs).
- `DomainError` `compile/spec.py:103`; invalid trial: `application/revision_run.py:1084`,
  `orchestrator/region_screen.py:150-156`.
- Dimensions: `units/__init__.py:68` `DIMENSION_ORDER`, :217 `dimension_of(kind)`. Use this one; `std/__init__.py:54`
  `_DIMENSIONS` is a duplicate table: do not touch it here (backlog note in your report).
- Canonical: `canonical.py:384` `canonical_json`, :399 `document_sha256`, :258 `_canonical_number`.
- Regimes: `zero_flow_form` is a registered discrete coordinate (`units_v2/types.py:137`, coordinates at
  `application/v2_compiled_run.py:910`); `controller_regime` exists nowhere yet (F6-WO7's). **Reading:** the
  `{regime, cases}` node selects its case from the coordinate's value, known when the row is built; test it on
  `zero_flow_form` or a test-only coordinate. Do not register `controller_regime`.
- The verifier imports the compiler today (`verify/certificate.py:30-33`, `verify/checks.py:23-25`); that stays.
  D12's rule binds the new `expressions/evaluate.py` only: it imports neither `openflowsheet.compile` nor
  `openflowsheet.expressions.compile`, and a test proves it.
- `tests/test_package_imports.py` (LAYERS about :14-46; std's allowed list about :67-71) has no `expressions`: add it
  as D16 line 424 allows.
- Catalogue: `messages/catalogue/refusals.yaml`, generator `scripts/msg_catalogue.py`, `tests/test_msg_coverage.py`,
  `messages/catalogue/released-codes.txt`. Schemas: `schemas/registry.json`, `tests/test_k05_schemas.py`,
  `scripts/k05_schema_fixtures.py`.

**Task:** `src/openflowsheet/expressions/{__init__,grammar,canonical,compile,evaluate}.py`;
`schemas/expression.schema.json` (registered, with fixtures in the existing pattern); the refusal
`expression_dimension_mismatch` in the catalogue; `tests/f6/test_expressions.py`. The grammar is D12's block verbatim:
`c`, `v`, `p`, `q` (+ `at`, `phase?`, `weighted?`), n-ary `add`/`mul` evaluated left to right as written, binary
`sub`/`div`/`pow`, unary `neg`/`exp`/`log`/`sqrt`, `regime`/`cases`. Canonical form: no reordering, folding or
simplification; `document_sha256` pins the evaluation order. Validation infers each node's quantity kind and dimension,
refuses `expression_dimension_mismatch` (`exp`/`log` argument not dimensionless; `add`/`sub` operands unequal; the
body's dimension not the declared `quantity_kind`'s; `regime` cases of unequal dimension). `compile.py` returns a
`RowBuilder`-compatible callable `(x, o, p, a)` that builds the expression with the backend's operators and `a.exp`,
`a.log`, `a.sqrt`. `evaluate.py` evaluates on plain Python floats and raises `DomainError`-equivalent invalid trial
(define the mapping and log it) on a domain violation. **Uses** (descriptors with expression rows, controller laws,
kinetics, events, reports) stay `preview` and are not built here; content_hash and structure-v2 `sources` take
expression documents only once a use holds them: not in this WO. Where D12 is silent, take the reading that changes no
existing byte, log it, carry on; a scientific ambiguity (an operator's meaning, a dimension rule not written): STOP and
report.

**Acceptance (E-F6-12, judged on this alone):** (1) round trip: every fixture document parses, canonicalises and
re-serialises byte-identical; `document_sha256` unchanged under any permutation of object keys (generated, at least
50 permutations); (2) dimension refusals: one test per refusal clause above, each the typed code with a pointer; (3) a
compiled expression row equals a hand-written row bitwise in value and Jacobian at 100 generated states, through the
casadi backend: take `std/heater.py`'s energy row (or another std row using `o` and `p`), write it as an expression in
the same operation order, compare value and every Jacobian entry with `==` on the float bits (`float.hex`), and the
same through `FloatAlgebra`; (4) `evaluate.py` agrees with the compiled value within 1e-14 relative at the same 100
states; (5) `log` (and `sqrt`) of a negative is an invalid trial on both the compiled and the evaluator path; (6)
`evaluate.py` imports no compiler (test); `test_package_imports.py` updated; (7) F0 (`python scripts/corpus_identity.py
--check`) PASS (F0 must not move: no existing case changes), surface suites (`tests/test_t07_*.py
tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`), `tests/f6` (no new failures),
`tests/test_f1_builtin_identity.py`, `tests/test_msg_*.py`, `tests/test_k05_schemas.py`, `tests/test_m07a_harvest.py`,
`scripts/msg_catalogue.py check`, `scripts/registry_builtin.py --check`, `scripts/doc_pages.py --check`, mypy on the
new package, whole-tree `ruff check .` and `ruff format --check .`. Every pin re-pinned once with its cause (catalogue,
schema registry, served digests, harvest). Codehealth: `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth
diff --base main --head HEAD` line; new modules small (health >= 9.0 each, or a logged reason).

**Report (200-300 words):** head SHA; each acceptance item with its number (states compared, max relative deviation
of the evaluator, refusal codes); pins moved (old -> new, cause); test counts; codehealth line; DECISIONs; what is left.
