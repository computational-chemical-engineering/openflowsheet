# LINE07-X10G-review: reviewer pass on wp/X10G (coverage classes, admission step 0b)

Lane: design (`reviewer`), once for the package. Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md`.
**Do not spawn sub-agents yourself.** Do not edit source; write `docs/reviews/X10G-review.md` in the worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x10g` and commit that one path (trailers `Co-Authored-By:
Claude Opus 5.5 <noreply@anthropic.com>`, `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`).
No push. Never use `git stash`. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.:scripts` and `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`.

**What to review:** `git diff 14b6d69c..705d2ad9` on wp/X10G (the package alone; 14b6d69c is the merge base with
main). Code: `src/openflowsheet/registry/capability.py` (step 0b), `units_v2/manifest.py`, `schemas/model-manifest-v2.schema.json`,
`registry/builtin/methods.json`, `messages/catalogue/refusals.yaml`, `scripts/coverage_matrix.py` (+464),
`tests/f6/test_coverage_ci.py`, the re-pinned tests. Authority: ADR 0065 Amendment 8 (end of
`docs/adr/0065-F6-unit-model-framework.md`, Accepted), `docs/derivations/X10G-registration.md` (§2 rule and classes,
§5.3, §6 C1-C15, §7 M1-M6, §9, §13), R-1096..R-1099. Decisions: `docs/X10G_DECISIONS.md` (WO1-*, WO2-*, WO3-1..7,
rulings S1-R and S1-R2, WO3r, WO4-*). Evidence: `evidence/X10g/58875472.../manifest.json`.

**Facts (engineers; orchestrator spot-checked):** `coverage_matrix.py --check` clean, 132 triples, classes
50/3/13/44/22 (unchanged by WO3; table bytes equal, no admitted triple changes); M1-M6 each make the check fail; f6
622 passed 1 xfailed (F6-W5b2b-F1); F0 PASS; surface 2545; WO3r proof vs 90c1758d: x, state hex, check values,
reasons, outcomes bitwise equal (F5 cold/c1/c2, PERF fresh 4/4, FB-04); moved pins with causes (a) max_components,
(b) manifest.py bytes, (c) compiler_sha256; codehealth 12.0 -> 12.0.

**Questions, in this order:**
1. Admission (the package's risk): is step 0b placed and ordered as Amendment 8 (1) says (after 0a), and can it
   refuse or admit a triple other than by `min_components` vs `max_components`? Any default (absent
   `max_components`, absent `min_components`) that silently admits a single-component method for a multicomponent
   unit, or refuses a valid one? Admission is public: list any admitted-triple change.
2. The classifier: does `coverage_matrix.py` reproduce §2.2's rules as written in admission order, or does it encode
   the expected counts (a check that could not fail)? Do M1-M6 test what §7 says they test?
3. The re-pins (S1-R, S1-R2): is each moved digest explained by its named cause, under the pre-1.0 policy; anything
   re-pinned that is not identity (a number, a reason)?
4. The manifest: does it claim more than the evidence (status, exits met), and is `X10g` (schema pattern) right?

**Output:** must-fix / should-fix / note, each with `file:line` and a failing scenario; a verdict line "X10G review:
N must-fix". 200-300 words in your reply; detail in the file.
