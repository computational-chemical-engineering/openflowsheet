# LINE07-VS1-FIX: fix round of ADR 0081 (VS1) (specifier)

Design lane, `specifier`, fresh. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md`. Writes no
production code. Commit on `main` (docs, the reference scripts and their JSON; named paths only, another specifier
commits on main at the same time; do not push). Budget about 200k context; read by `grep -n`/`sed -n`. Report 200-300
words. Local runs: export `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1`; interpreter
`/home/eajfpeters/Code/OpenFlowsheet/.venv/bin/python`; current numerics at
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/rr` (wp/RR f7952f53); the verifier code on main.

## The task

Apply both checks of VS1 and STAB1's consequences to ADR 0081 (`docs/adr/0081-*.md`; sections by `grep -n '^#'`) and
its derivation (named in the ADR's header), in place. Another specifier amends ADR 0064 Amendment 4 (FL1) at the same time: do
not edit ADR 0064. Keep `docs/derivations/scripts/vs1_reference.py --check` passing
(83 claims now; regenerate its JSON if values are added). Log in `docs/VS1_DECISIONS.md` (create it; the FL1 fix
round writes `docs/F5_DECISIONS.md` at the same time, so do not touch that file). ADR 0064 Amendment 5 (STAB1, `docs/adr/0064-F5-phase-equilibrium.md` :462) is the trial
set; cite it, do not restate it.

## Inputs (read in full; they are short)

- Derivation-checker: `docs/reviews/VS1-derivation-check.md` (34 lines): claims 1-4 hold under added assumptions (M3
  for every pi; an azeotrope breaks Lemma 3; c_p^ig > R); claim 5 not established: the independence argument fails as
  stated (starts seeded from the claim; the audit's rediscovery is the solver's own discovery on a fresh instance);
  E-VS1-6.1 is vacuous.
- Codex: `docs/derivations/VS1-CHK-codex.md` (13 lines), seven amendments: bind the raw claim to x before refinement;
  certify one state (no repair of a wrong claim by Newton; `material/model.py:851` reuse must not short-circuit the
  fresh evaluation); restrict the uniqueness theorem ([X; h] injective over all feasible zero-TPD contacts; the PS
  analogue); the TPD search is a finite local multistart (unanswered, capped, non-finite never a pass; track
  intermediate witnesses; Wilson and overall-z starts in audit); routed inheritance only for a verified subset bound to
  routing at x; audit with injected disagreement; WO-VS1-2 moves `compiler_sha256` (ADR 0080 D7.12).
- VERIFY-1 (`docs/LINE07_DECISIONS.md`, grep "VERIFY-1 on the shipped certify path"): not live today because
  `v2_certificate.py:883-901` builds the PhasePoint from the verifier's own model and x; under VS1 the claim comes from
  the report, so the binding of T, P (and the feed, support, PH/PS target, component order, label/model/root mapping) to
  x is a requirement, with mutation controls (T + 1 K, P + 1000 Pa, wrong root, wrong label, non-finite, zero support).
- STAB1's consequences: `docs/derivations/STAB1-trial-coverage.md` §10 (:422-474) and codex STAB1-CHK item 4
  (`docs/derivations/STAB1-CHK-codex.md`): D4.1 takes F5-trials-v2's exp(d) start and witness retention; the verifier
  runs exp(d) with no skip (DECISION LINE07-STAB1-skip) and runs a superset of the solver's jobs; dedup by model, root
  policy and W; E-VS1-6.5 and E-VS1-6.6 exist from STAB1 and STAB1-FIX (keep them consistent); an explicit failure on
  WH-340 (single L1 must be rejected); recompute VS1's evaluation counts and audit mode with v2. Note: the 12 wrong
  single-L1 tests in F5's decanter run are the verifier's bracketed re-flash of a stream point (`stream_point.L`):
  say what VS1's D5 (stream points) does to them.

## Independence: state it honestly

Replace E-VS1-6.1. Either give a search independent of both the claim and the solver's trial set, or say exactly what
the default mode does not prove and what the audit mode adds.

## Output

ADR 0081 and the derivation amended in place, with a "Fix round (2026-12-16)" section listing each item above and
where it landed. Report: the restricted theorem in two sentences, the binding rule, the independence statement, the
recomputed evaluation count, new or changed exit ids, anything not applied and why, open questions for the user (keep
VS1-Q1..Q10 with defaults; mark those the fix round settles).
