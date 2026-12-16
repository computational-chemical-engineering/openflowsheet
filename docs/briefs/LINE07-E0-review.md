# LINE07-E0-review: reviewer pass on wp/E0 (cold start)

Lane: design (reviewer), once for the package. Rules: `docs/LINE07_RULES.md`. Do not spawn sub-agents yourself. Do
not edit source; write `docs/reviews/E0-review.md` in the worktree `.claude/worktrees/e0` and commit that one path.

**What to review:** `git diff dafaaa97..8d41ab21` on wp/E0 (21 files, about 1 400 lines). Brief:
`docs/briefs/LINE07-E0.md`; design `docs/derivations/PERF-P2-design.md` §10.3 (lines 530-537); decisions E0-1, E0-2,
E0-3 in `docs/PERF_DECISIONS.md` (heading "E0"); evidence `evidence/PERF/*/E0-0.md` and the acceptance evidence of
8d41ab21.

**Facts (engineer, orchestrator spot-checked the last two):** F5 cold 3.562 -> 2.539 s, F1 cold 2.110 -> 1.069 s,
store 0.817 -> 0.001 s, import 0.856 -> 0.640 s; `start` (1.03 s) is the drum's initial flash, also in the warm
process, left alone. Every digest equals the base run's; surface/replay/VR suites per test equal to dafaaa97.
Orchestrator rerun: `tests/test_e0_cold_start.py` 10 passed; F0 PASS (M1 50/50 .. M9 42/42).

**Questions, in this order:**
1. Integrity: does the lazy store keep the guarantee "a record whose bytes do not match fails, before any of its
   content is used"? E0-1 moved a stale-index refusal from open to first read; is any path able to use a record, an
   index entry or a digest from a file not yet verified? Thread safety of the first-read parse (threads are allowed,
   LINE07_RULES "the user on threads").
2. Equality: libyaml vs the Python loader on the store's records: any construct (timestamps, merge keys, duplicate
   keys, floats like `1e3`, `.inf`, octal-looking strings, unicode) where the two differ? The test compares the 153
   shipped records; is that the right population, or can a user-installed record reach the C loader?
3. E0-2 (user-file loader stays Python because the C loader segfaults on deep nesting): agree or not.
4. E0-3: the registry_sha256 re-take; is the reason sufficient under the pre-1.0 policy?
5. The deferred scipy.stats import and anything else that changes behaviour (error type or timing of an import error).

**Output:** must-fix / should-fix / note, each with `file:line` and a failing scenario; a verdict line "E0 review:
N must-fix". 200-300 words in your reply; detail in the file.
