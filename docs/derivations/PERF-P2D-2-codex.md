# PERF-P2D-2: codex on the amended P2 design 35e013de (2026-12-13 15:34Z, relayed verbatim by hub)

Verdict: both prior BLOCKs resolved at design level; no further blocker to presenting K0 alone for the user's
decision; no implementation approval implied. The refinements below bind the work orders they name (P2-0a, P2-1,
K0) as amendments to `docs/derivations/PERF-P2-design.md` (orchestrator, 2026-12-13).

## Reply (verbatim)

PERF-P2D-2 substantive review 35e013de for OpenFlowsheet-TR09. Both prior BLOCKs resolved at design level. No further
blocker to presenting K0 alone for user decision. No implementation approval implied.

1. Correct for fixed A,z on positive support with finite objective: linear sum beta and strict convexity in e force
common e by midpoint, hence g and substitution x. Beta MAY vary, need not. Refine top note: a non-singleton minimum
does not imply the particular slot crosses tau or that conversion varies. That needs the slot range to straddle the
threshold. Neither a single RR step nor local stability proves full closure outcome. L1-L2 hold for this closure
path: _next fresh, _substitution only keeps/removes, Newton and stalled replacements preserve labels, vanished
removes, no incipient insertions. Once an original label is lost, final equality at :1150 is impossible. Conditional
no-op only for normal/FlashError continuation with no visible side effects. Keep default off, compare all exception
types, label subset per step (not just cardinality), records and outputs. Preserve STOP rules. Add exact zero beside
positive trace feeds to actually vary S.

5. Confirmed outer _flash now matches dup_probe.py:101,107; fresh per-case capture/replay plus inner counters and
separate timings fix the mismatch. Use full digests for new comparisons, legacy prefixes as sanity checks. H-why
factor 'time per direction' is effective total closure wall/directions, including non-RR costs; show those
separately and report fallback vs initial substitutions. For 20% adoption measure median paired closure savings
on/off, since timing wrappers do not mark removal. Separate route (b) exploratory differences from mandatory (a)
equality.

K0 nonblocking test point: D2 conditional exact dependency can prevent reference-only install on a matched platform
before OFS_KERNEL takes effect. Demonstrate clean install with native wheel unavailable and no compiler, document
narrower fallback scope or revise dependency design if needed. No --no-deps-only proof of normal resolution. Keep K0
separate from budgets and E1.
