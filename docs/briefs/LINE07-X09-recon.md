# LINE07-X09-recon: location table for X09's specifier brief (read-only)

Role: `recon`. Read-only: no edits, no commits, no builds, no test runs. **Do not spawn sub-agents yourself.** Budget
about 80k context. Read narrowly (`grep -n`, `sed -n` ranges); never read `docs/LINE07_DECISIONS.md` or
`docs/decision-register.md` whole: grep them. Repository `/home/eajfpeters/Code/OpenFlowsheet`, branch main; also
`git -C .claude/worktrees/w3` for wp/W3.

## Why

X09 (roadmap `docs/roadmap/roadmap.md` "### 0.7": "PR liquid regime, pure-ammonia flash, wider reactor box · F6 ·
specifier") is next for a `specifier` pass. Its origin: ADR 0056 row 10 (`docs/adr/0056-capability-extension-plan.md`
:36): "Peng-Robinson liquid regime deferred; reactor domain a narrow box | M02 N5, N7 (R-315) | X09 domain widening |
The PR liquid regime and pure-NH3 flash; a wider reactor inlet box with a start strategy (needs the reactor owner's
model behaviour outside today's box)". The specifier needs a digest, not the repository.

## Question

Locate and quote (file:line, a one-line quote or number each):

1. M02's N5 and N7: where they are defined (the M02 specification or findings), their text, and R-315's register
   entry text (decision-register.md, grep `R-315`).
2. The ammonia loop case: its benchmark files, its property method(s), the reactor unit and its inlet "box" (the
   domain limits: where coded, the bounds, `hard_domain`, `inert_min`), and its start strategy today.
3. Peng-Robinson today: `methods/cubic_pr.py` (`cubic.pr-v1`) root selection and liquid handling (what "liquid regime
   deferred" meant then and whether it is still refused anywhere: grep for refusals or `construct_unavailable` naming
   PR liquid, X09, or N5); W3-WO5's PR-liquid checks on wp/W3 (`tests/w3/test_w3_pr_states.py`, VCM.A9-A11) and
   X08's PR use; the K1P / FL1 oracle fixture for PR (`thermo`), if any.
4. Pure-component (C = 1) flash on PR: is a pure-NH3 PH/PS/TP flash at saturation supported, refused, or untested
   (grep `phase/flash.py`, `phase/multiphase.py`, tests naming ammonia or NH3 with one component).
5. Which E-F5-*, E-F6-* exit tests or coverage-matrix triples mention PR liquid, pure components or the reactor box.
6. Any other note that says what X09 must or must not include (grep `X09` across docs, except the files above).

## Output

A numbered list matching the questions, each answer with its anchors, then at most 8 lines on what looks already
done by W3, X08 or F5 and what looks genuinely open. 300 words at most plus anchors.
