# PERF-REV-2: codex's advice on compiled kernels for P2 (input to the P2 design pass; not a ruling)

Received 2026-12-13 via hub (relayed verbatim). Request: `docs/LINE07_DECISIONS.md` LINE07-PERF-compiled. Peer
advice, not the user's approval: "No approval or build change implied." The P2 design pass (architect) weighs it
against P0's profile; an ADR precedes any build change (rules: "The user on solver speed").

## Codex's reply (verbatim)

1. First compiled experiment: fused scalar CubicPR.evaluate including roots, values and dual derivatives,
preallocated buffers, measure through Python boundary. Keep batched NumPy for genuine independent states. Do not
start with the whole PH flash. My 33/48 s closure includes PR. 5628 × 1.8 ms suggests ~10 s per 32 s after P1 if
unchanged, so even free PR leaves ~22 s. Check exclusive post-P1 costs. In parallel in the design, count repeated
failed fixed-set and closure trials across bracket steps, test safeguarded continuation and avoidance of redundant
trials with full fallback, then compile the remaining hot inner loop if crossings/allocations dominate. Keep phase
decisions inspectable. Check time outside the three PH calls first: 103 minus 3×32 could itself exceed 2 s. Measure
that residual directly before assigning flash budgets.

2. First prototype typed Cython loops with C doubles and memoryviews, minimal wrapper, pinned build tool under
existing setuptools, no new runtime JIT. Plain C++ with narrow buffer boundary second choice for complex reusable
dual arithmetic. Avoid Rust toolchain cost for this first trial, Numba cold JIT/cache variability, whole-solver
rewrite, and assuming serial search gets synthetic batch speed. ADR first. Four-platform wheel install/import and
representative cold/warm verified tests, source/reference fallback, binary inventory and backend fingerprint,
include import cost.

3. P1 bit exact. P2 initially retain order, strict FP, contraction off, no fast-math. Register any order/libm/FMA
differences separately before acceptance, only within predeclared physical and derivative tolerances, no silent
drift in labels, root selection, refusal, status, stability qualifier, verification or frozen replay. Preserve
same-fingerprint deterministic replay. P3 force reference vs compiled independently (no shared caches), compare
values and Jacobians at archived states plus near-coalescing roots, phase transitions, trace/zero species, invalid
states, directional finite differences away from singularities, complete solves including mutation negatives. Test
compiled solver output with independent interpreted checks under reviewed comparison rules. No approval or build
change implied.

## Orchestrator's notes for the P2 design pass

- The residual check matters at once: after P1 the pilot gives 103.3 s with three cold PH flashes at about 32 s, so
  about 7 s lies outside them (start 32.4 s, certify 70.9 s; stream points 12.8 s before P1). P0's profile must
  state it per boundary before any flash budget is set.
- PR free leaves about 22 s per flash (codex): the flash search (trial and closure counts across bracket steps) is
  the larger lever, so P2-a (continuation with bracket fallback) and the compiled PR kernel are designed together.

## Further input: a consideration from the user, relayed by hub (2026-12-13)

Corrected by hub the same day: **not a choice yet, a consideration the user wants weighed properly** against
codex's Cython-first choice; the discussion is left to this session and codex, the decision comes through the ADR
(and a Desk card if it needs the user). The user in hub's chat: "C++ met binding (nano?) ... is
ook een goede optie, maar sluit dan aan bij andere projecten, zoals Peclet, in keuzes" (C++ with a binding such as
nanobind is also a good option, but align the choices with other projects such as Peclet). Hub checked Peclet on
TRS2 (`~/Codes/suite` core, coupling, amr, flow `pyproject.toml`): C++ with `nanobind>=2.0`, built with
`scikit-build-core>=0.8` and CMake, module under `python/`. So the C++ route means nanobind plus scikit-build-core
(not pybind11, not setuptools).

The ADR weighs this against codex's Cython-first choice. To check there:
- Whether Peclet builds Windows and macOS ARM wheels (OFS needs all four CI legs and PyPI wheels).
- Strict FP per compiler: no fast-math; `-ffp-contract=off` on GCC and Clang; the MSVC equivalent (`/fp:strict` or
  `/fp:precise` with contraction off).
- nanobind call overhead (tens of ns) is negligible against about 1.8 ms per PR call when the boundary is coarse (a
  whole evaluate, `nb::ndarray` without copies).
- Hub's own idea (not the user's): casadi, already pinned, generates C with exact derivatives and would remove the
  dual numbers; root selection and branching are its weak spots. One line in the ADR as an alternative.
