# LINE07-W3-WO3b: `std.component_separator` and the heaters' T mode (ADR 0065 Am. 9 row 5), steps 0 and 0b first

Build lane, `opus-engineer` (unit model from design-approved equations; certificates; `reviewer` at W3's review).
**Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it
first). Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, head **6c910e65** (or later
docs-only). Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. No push. **Never use `git stash`.** Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
OPENBLAS_NUM_THREADS=1`; at most 3 parallel pytest processes; long runs through `.claude/skills/line07/run.sh` (a
withdrawn job is stopped with `jobrun --cancel NAME`, never `kill`). Budget about 150k context: at 130k commit what is
complete, write where you stopped (which step, which item of row 5's acceptance) under `## W3-WO3b` in
`docs/W3_DECISIONS.md`, end. Log choices as `DECISION W3-WO3b-n` there.

**Order (each a separate commit, in this order):**
- **Step 0, W3-R5-WO:** W3 rulings §18.6 (assertions W3R5.A1 to A6; registered moves MV1 to MV4 of §18.5, and no other).
  One isolated commit named "W3-R5-WO" before any WO3b code.
- **Step 0b, W3-F1-WO:** W3 rulings §19.6 (assertions W3F1.A1 to A7 and the three mutation runs). One isolated commit
  named "W3-F1-WO" after step 0. Identity: nothing moves (§19, measured by the specifier).
- **Step 1, WO3b proper:** ADR 0065 Amendment 9 "Work orders" row 5 (`docs/adr/0065-F6-unit-model-framework.md` line
  ~1016): files and acceptance items (1) to (7) as written there. Read Amendment 9 by section
  (`grep -n '^#' docs/adr/0065*`), and W3 rulings §17 (the βP point, S1-c), §18, §19.

**Facts:** prerequisites in row 5's "After" column are met: WO2a, WO3a (as W3-WO3a-R, 62c68f7a), X09-WO2 and X10G-WO3
are in wp/W3; W3-WO3c PASS (3e41fe8c: the β rows; streams 11/14/15 tm* 5.3e-16 / −4.16e-17 / 2.4e-16, stream 14
fails stability today, which step 0b fixes). W3-R5 PASS (ca4675d8): `dimensionless` nominal 1.0, tolerance 1e-9 abs;
policy digest bff135db -> 21cc1f66; the `beta_policy` test fixture goes. Baseline at 3e41fe8c (= 666b6083's gate): f5
689/1s/13x, f6+w3 886/2x, x09+x08 160, surface suites 2555/28s, F0 PASS.

**Two measurements the design lane asked for (quote them in the log):**
- **Q-R5-2 (§18):** at T-100's and T-101's tops and bottoms (β* ∈ {0, 1}, `single` face), does every Newton iterate
  keep x[β] bitwise equal to β*? Assert it in a test. A miss is a **STOP** (report the iterate value), not a fix.
- **Q-S1-2 (§17.9):** the VCM case's wall clock per unit solve, and the number of TP flashes per edge opening.

**Constraints:** `verify/v2_certificate.py`, `verify/phase_check.py`, `material/model.py`, `phase/multiphase.py` are
CH07 targets: grow them only as needed, log each codehealth rise. Code-health rule and pre-push lint rule as in
LINE07_RULES (whole-tree `ruff check .` and `ruff format --check .`, DECISION LINE07-PUSH-LINT-1). The new unit's
registry entry moves `tests/fixtures/registry/builtin-sha256.txt` and the coverage matrix by construction: regenerate
with `scripts/registry_builtin.py` and `scripts/coverage_matrix.py`, and quote old -> new. A scientific ambiguity in
row 5's equations is a STOP to the design lane, not a choice.

**Acceptance (judged on this alone):** step 0: W3R5.A1 to A6; step 0b: W3F1.A1 to A7 and the three mutations; step 1:
row 5's items (1) to (7) with every number quoted against its registered value; Q-R5-2 asserted; Q-S1-2 quoted;
`tests/f5`, `tests/f6`, `tests/w3`, `tests/x09`, `tests/x08` no new failures against the baseline; surface suites
(`tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`) 2555/28s or more passed; F0
(`scripts/corpus_identity.py --check`) PASS; `COMPILER_SHA256_PIN` unchanged unless row 5 moves it by construction
(then quoted as a registered re-pin); `scripts/registry_builtin.py --check`, `scripts/coverage_matrix.py --check`,
`scripts/doc_pages.py --check`; whole-tree ruff; codehealth line (`/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth
diff --base main --head HEAD`, and against 6c910e65). A moved number, digest or outcome of an existing case beyond
MV1-MV4 and the new unit's registrations is a STOP.

**Report (200-300 words):** head SHA and the three commits; W3R5 and W3F1 results in one line each; row 5 items (1)
to (7) each with its number; Q-R5-2, Q-S1-2; test counts; codehealth lines; DECISIONs; what is left.
