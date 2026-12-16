# LINE07-POL-1b: close POL-1's two gaps (D4.4 substitution, unmapped anchors) (opus-engineer)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md`. Base brief
`docs/briefs/LINE07-POL-1.md` binds (authority, rejected list). Worktree `.claude/worktrees/pol`, branch `wp/POL`, head
9b2cf8a1. Read `docs/POL_DECISIONS.md` there first (POL-1-1 to POL-1-8, F-1 to F-4). Budget **about 100k context**;
read by `sed -n` and `grep -n`. **Never run a bare `git stash`** (the stash stack is shared with other sessions; use a
WIP commit). Do not push. Report 200-300 words.

## Facts

- POL-1 passed its acceptance at 9b2cf8a1 (orchestrator spot-check: `--diff` on the unmodified head `F0 DIFF PASS: 0
  moved (M1 0/50 ... M6 0/131 ... M9 0/42)`; `--check` 40 s, `--diff` 41 s).
- Gap 1 (POL-1-4): ADR 0080 D4.4 is not implemented: the registry holds no `_identity` members, so a moved M6 sample
  key is always a STOP. RR1b (running, wp/RR, an edit to `src/openflowsheet/phase/multiphase.py`) will likely move
  `implementation_sha256`, which this tool must then judge by D4.4, not refuse.
- Gap 2 (F-2): runs that D4.2(c)'s table anchors show NO ANCHOR for want of a tested column map: SYN-001 once-through,
  high-recycle, all-liquid-310K, all-vapor-420K (k05 and g8; anchor `benchmarks/syn001/reference_values.yaml`) and
  `s11-th` x3 (anchor `benchmarks/s11/thermal_reference.yaml`; column maps in `tests/test_s11_thermal_solve.py`).
  The A02 family, T06 REF01-07, PC2, STA03 stay NO ANCHOR (outside the table or unregistered: correct as is).

## Task

1. **D4.4.** Record the identity members of every committed M6 sample key at the A0 commit (ad865028), without a
   re-pin of `corpus.json`: for example in `anchors.json` or a sibling file emitted by `f0_anchors.py`, with an
   assertion at emit time that recomputing each key from the stored members gives the registered key bitwise (the
   same guard as A0's `state_sha256`). `--diff` then substitutes the moved members (D4.4; Amendment 1 item 1: only
   explained provenance changes; never components, conventions, state definition, accuracy or phase signature) and
   judges the result bitwise. `--record` after a RE-PIN refreshes the stored members.
2. **Column maps** for the SYN-001 and `s11-th` runs above, taken from the tested comparators that already exist
   (reuse their code, invent no mapping); τ_A from the anchor's own registered tolerance with its citation. A run
   whose fields cannot be mapped by an existing tested comparator stays NO ANCHOR, with the reason logged.
3. DECISIONs and findings in `docs/POL_DECISIONS.md`.

## Acceptance (judged on this alone)

(a) Unmodified tree: `--diff` PASS, 0 moved; `f0_anchors.py --check` byte-identical. (b) Seeded on a copy:
`implementation_sha256` of one provider moved with the file that feeds it edited: RE-PIN-eligible on M6 (substitution
equal); the same move with no file edited: STOP; a substitution that would change a component list or the phase
signature: STOP. (c) The NO ANCHOR list shrinks by the SYN-001 and `s11-th` runs that an existing comparator maps (state
the count before and after); each newly anchored run passes its anchor at A0. (d) The POL-1 tests, the new tests,
`tests/test_f0_corpus_identity.py`, the surface suites, F0 `--check` PASS; ruff and mypy clean on touched files.
