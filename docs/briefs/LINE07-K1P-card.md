# LINE07 K1 pilot: card (DECISION-REQUEST to hub, 2026-12-14)

Card id: `ofs-line07-k1-pilot`. Asked by the user in chat (2026-12-14): "Is it possible to move on in an efficient
way, get the C++ in and see if there is a significant speedup e.g. of the decanter?"

## Facts for the card

- C++ today: only on wp/K0 (pushed; ADR 0079 Step 0; `native/`, nanobind, a seed `cubic_roots` kernel, wheels on four
  platforms, CI 49346250271 kernel jobs green, check legs running). Not wired into the solver (K0-1). ADR 0079
  proposed; K0e (AVX-512 diagnostic, stable-ABI fix) and K0f (llvm-mingw probe) still open.
- Decanter (F5) cold: P0 395.5 s; after P1 (pure Python exact reuse) about 110 s (count mode); PERF-6 timing now.
- PERF-P2-design §11 scenario (estimates, not measurements): PR evaluate is about 53 % of solver time, 1.76 ms per
  call, about 25 us native. K1 alone on the P1 head: F5 cold roughly 110 s -> 50-60 s (about 2x). The bigger lever is
  algorithmic (P2-2..4, fewer bracket steps: 25-45 s), then K1 13-23 s, K2 3-4.5 s, K3 2.5-3.5 s; the 2 s aspiration
  needs the whole chain plus cold-start work.
- Plan order today: P1 merge, P2-0b measurement, P2-1..4, then K1 after K0 merges and ADR 0079 is accepted.

## Action texts (verbatim; re-worded 2026-12-14 after the user's bit-equality directive, before signing)

A: "Run a K1 pilot as one Opus work order after PERF-6's timing run ends: a local pilot branch from wp/PERF 65c67bcd
with wp/K0 merged in; a lean, fast C++ CubicPR.evaluate (any formulation, analytic derivatives allowed) behind
OFS_KERNEL, TR09 only; deterministic (the same bits on repeated runs and in fresh processes); agreement with the Python
path reported by tolerance (largest relative field differences over captured states; F5 and F1 outcomes, phase sets
and VERIFIED certificates equal, x within the solver tolerance), not bitwise; F5 cold N=3 native vs Python; nothing
merged or pushed; ADR 0079 amended before any kernel merges."

B: "Keep the design order: K1 only after K0 merges, ADR 0079 is accepted and P2-1..4 are done."
