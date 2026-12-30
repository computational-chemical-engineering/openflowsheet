# LINE08-CH08-REVIEW: the one review of package CH08

Design lane, `reviewer`. Rules: `docs/LINE08_RULES.md` and, through it, `docs/LINE07_RULES.md` (both in this worktree d08f7c, read-only for you). Object: branch `wp/CH08` at **772c8af80**, worktree `.claude/worktrees/ch08`, against its base `wp/TX-FIX-C` (3ea6d5d76, itself in CI). Do not spawn sub-agents yourself. Do not push. Change nothing in `ch08`: experiments go into an export (`git archive`) under `~/.cache/line07/ch08rev/`.
**Budget:** 150k tokens planned, 250k hard stop.

**What it claims to be.** (A, B) Six modules restructured with no behaviour change, so that the repository's code health goes above 9.0 "not gamed" (the user's words; 8.94 -> 9.01): `units_v2/reactivation.py`, `units_v2/compile.py`, `revision_v2/validate.py`, `verify/tpd_search.py`, `phase/stability.py`, `phase/contract.py`. (F7-WO11, R-1462) A new refusal, `carried_components_mismatch`. (F7-WO10) Test code: a tank on a group basis. (W3-VCKEY, R-1463) The right InChIKey of vinyl chloride and the digests that hold it. One identity commit for `compiler_sha256`.
**Originals.** The code: `git diff wp/TX-FIX-C 772c8af80 -- <file>`. The plan and orders: `docs/briefs/LINE08-CH08-A.md`, `LINE08-CH08-B.md`, `LINE08-F7-WO10.md`, `LINE08-F7-WO11.md`. The logs: in ch08, `docs/CH08_DECISIONS.md`, the last parts of `docs/F7_DECISIONS.md` and `docs/X13_DECISIONS.md`; the orchestrator's judgments: `docs/LINE08_DECISIONS.md`, entries of 12-30. The recorded comparisons: `~/.cache/line07/ch08a/`, `ch08b/`, `f7wo11/`.

**Questions, in order of weight.**
1. **Does any result, refusal, order of evaluation or message change?** Read `revision_v2/validate.py` in full: the orchestrator judged it by its comparisons only (2109 validations, 11,095 replays with mutants). The other five were read by the orchestrator against the base: attack where you doubt, not all again. Look for what a recorder cannot see: a branch that no recorded call takes, an exception's type or text, a mutable shared by two calls, a NaN or an empty input, state left behind after a refusal. `tpd_search.scan` has no planted control (35 calls equal).
2. **Is it honest structure?** Are the new parts named for something in the domain, or cut to please the metric? Anything that reads worse than before? One allow comment, one threshold or one configuration moved?
3. **R-1462.** Is the refusal at the right place, and complete? Connections without a compiled producer are not compared, nor connections with more than one substream; is there a public route on which a wrong order still answers? Can it refuse a right document? Is the message true and of use?
4. **W3-VCKEY.** New projects that name the old record digests validate INVALID. Is this right for a published record set, or does it need more than a line in the release notes?
5. **The identity commit.** Only the digest moved: is this shown?

Is each statement in the logs what the original itself says? A statement about a source must be what that source says, not an abstract or a summary of it. "Not found" is not "absent": say what you searched. Say how many statements you checked, of about how many, and which you could not decide.

**Known and accepted:** two timing misses of 1 to 3 us per opening without a seed (CH08-A); files that end below 9.0 with reasons; drifted line anchors in dated documents. Tests are not to be run again as a whole: F0 PASS, 447 and 353 test files, the nlp files, mypy and ruff are on record.
**Runs:** at most two processes at a time, one thread each, `nice`, logs in files.
**Output.** Write `docs/reviews/CH08-review.md` as a file in `~/.cache/line07/ch08rev/` (the orchestrator commits it): verdict (merge / merge after repairs / do not merge), findings with severity (blocking, repair, note), `file:line`, the smallest failing input where there is one. Report at most 250 words. No em dashes.
