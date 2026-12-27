# LINE08-X07B-R3: the estimate of the inverse's norm in the comparison of two certificates

Design lane, `specifier`. Worktree `.claude/worktrees/x07b`, branch `wp/X07b`. X07B-5 may still commit in the same tree (CoolProp's lock, `scripts/environments_leg.py`, `ci.yml`): commit with `git commit -- <your paths>`. No production code. Do not spawn sub-agents, do not push. **Budget: 120k tokens planned, 200k hard stop.** Rules: `docs/LINE08_RULES.md` (worktree d08f7c). Registers: R-1393, R-1394.

**The question.** A sound optimisation record of OPT-A3 replays to MISMATCH when another processor kernel of the same platform computes it again. On one platform identity we claim replay (ADR 0032 Amendment 2 (c)). What must the comparison of two certificates ask of `inverse_one_norm_estimate`, so that a sound record passes and a wrong one still fails?

**Measured (FINDING X07B-14-1, `docs/X07b_DECISIONS.md`, part X07B-14).** The estimate is 385348684086.948 with `OPENBLAS_CORETYPE` unset and 385348641695.886 with `Sandybridge`: 1.1e-7 relative, against 1e-9 allowed. The matrix is nearly singular (an optimum on the phase boundary; a slack of 2.4e-11), and the estimate goes as the reciprocal of that slack. It fails in step 2 (the certificate in `resolve/`) and in step 3 (V1's `target_regularity`), on this member only. OPT-A2 matches everywhere. FINDING X07B-14-2: at such an optimum the split's regime and the rank could in principle be decided by roundoff too; in OPT-A3 the rank is 230 times away from it.

**Texts in force.** ADR 0007 D2.2, line 62: `rcond_1`, `one_norm` and `inverse_one_norm_estimate` have the absolute floor 1e-14 (meaningless for a number of 4e11). ADR 0025, line 95 and row 13 of its table, and Q1 (line 335), which says that path independence of these numbers is not established. `src/openflowsheet/verify/regularity.py`.

**The engineer's proposal, to be judged and not assumed:** compare the reciprocal of `one_norm` times the estimate, which is `rcond_1` and has its floor already, and check the estimate for kind where both `rcond_1` are below `tau_ill`.

**Decide, with reasons:**
1. The rule, and where it holds (the optimisation replay only, or every comparison under the policy). Is anything lost? Name each thing the estimate alone catches today. A certificate whose estimate was altered while `rcond_1` was not must still fail: say by which check.
2. X07B-14-2: a rule now, or a named limitation with the condition under which it can happen.
3. Which text changes: a new policy version or an amendment, what happens to records that name policy v2, and whether any stored verdict changes. **Whether it needs the user's signature,** by the texts' own rules on amendments.
4. What it costs to build (files, tests), and whether 0.8.0 should wait for it. Your default.

**Falsifiers, run before you conclude:** the pairs of OPT-A3 (scripts and records of X07B-14, see its log; the nlp environment of X07B-13-8) judged by your rule as a prototype outside the repository: all kernels match; at least four faults still refused (the estimate altered alone; `rcond_1` altered alone; both, consistently, by 1e-6 relative on a well conditioned matrix; `one_norm` altered). And every committed certificate under `tests/fixtures` that holds the three members: `rcond_1` equals 1 / (`one_norm` times the estimate) to rounding, or the exceptions named.

**Output.** Section 11 of `docs/derivations/X07b-ruling-1.md`, the amendment's text as a proposal (Status: Proposed; nothing marked accepted), the register entry. No em dashes.
**Runs.** `.venv/bin` of the root checkout first on PATH, `PYTHONPATH=src:scripts`, threads 1, at most 1 process, through `~/.cache/line07/light.sh`.
**Report (at most 200 words):** the rule; what is lost; signature needed or not and by which text; falsifiers with numbers; wait or not; head; not verified.
