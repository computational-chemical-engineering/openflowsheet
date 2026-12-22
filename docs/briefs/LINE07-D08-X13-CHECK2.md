# LINE07-D08-X13-CHECK2: second derivation check of the reactor specification

Design lane, `derivation-checker`. Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (cores: every script through `~/.cache/line07/light.sh`). Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/d08x13`, branch
`wp/D08-X13`. Scratch in `~/.cache/line07/d08x13c2/`. You did not write the text or the first check.

**Read:** `docs/derivations/X13-spec.md` (section 13 lists what changed), then `docs/reviews/X13-derivation-check.md`. The kernel is `docs/derivations/scripts/x13_kernel.py`; write your own solver for what you test, do not reuse it.

**Claims to check, each re-derived and attacked with its cheapest falsifier:**
1. **2.4, the substitution step always lowers G** (Mine and Fukushima 1981): its conditions; whether it needs concavity of the non-ideal part, and if so where a `cubic` phase breaks it; the point where the least root switches; the spacer-step argument (Newton accepted only on a fall of G gives a stationary limit).
2. **2.4, the inner solve:** the step-length lemma, and its behaviour with an element at 1e-20 of the feed.
3. **2.4, what the limit is:** stationary or a minimum; what the phase test adds; one case where it stops at a wrong stationary point, or the argument why none exists.
4. **2.2:** the condition bound with traces, with the basis from the largest current amounts.
5. **2.5:** largest entropy at (h, P); H_eq(T) monotone (also over a phase appearing and for `cubic`); regularity of (2.4) at E + 1 phases.
6. **3.3:** the three-grid estimate: when it is wrong in the unsafe direction, with a number.
7. The six findings of the first check: each closed in the text, or not.

Verdict per claim: HOLDS, HOLDS WITH CONDITIONS (state them), or FALSE (counterexample with its number). Say which work orders (WO1 to WO6) each blocks.
**Deliverable:** `docs/reviews/X13-derivation-check-2.md`, committed on the branch (named path; trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`). No push, no edit of the
specification. No em dashes. Budget 150k. **Report (at most 250 words):** the verdicts, what must change before WO2 and WO3, what you did not check.
