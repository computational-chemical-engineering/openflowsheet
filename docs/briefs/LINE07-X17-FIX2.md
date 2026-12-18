# LINE07-X17-FIX2: X17 fix round, part 2 (M2 routing per card A; the two ADR sentences)

Build lane, `opus-engineer`, fresh agent. **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md`. The task, identity rule and acceptance are
`docs/briefs/LINE07-X17-FIX.md` "Task, part 2", "Identity" and "Acceptance" (read that brief's header for run settings;
no `-n`: an engineer runs on wp/X09). Part 1 is done and judged PASS: worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x17`, branch `wp/X17`, head **dc6b5284** (manifest at 09e4ef56,
decisions X17-FIX-1..5). The review: `docs/reviews/X17-review.md` (M2 and ruling 5).

**The card's outcome:** `ofs-line07-x17-routing` signed **A** (2026-12-18T00:59:55Z, VERIFIED by the orchestrator).
Its action text, verbatim: "ADR 0068 X17-A3 gains the sentence: 'With no sources declared, the table routes mu and
lambda of a phase with one component present to transport.coolprop-v1 and of any other VAPOR or FLUID phase to
transport.kinetic-gas-v1, D to transport.kinetic-gas-v1; each cell names its source.' ADR 0019 Amendment 20's sentence
on the served tool list is replaced by the review's corrected text. A fix round implements the routing on wp/X17."
No fallback: a pure fluid CoolProp does not know is refused (hub's note, confirmed). Add the sentence verbatim to ADR
0068 X17-A3, replace the Amendment 20 sentence with ruling 5's text, implement the routing with tests (one-component
phase -> CoolProp; a gas mixture -> kinetic-gas; D -> kinetic-gas; the refusal of an unknown pure fluid; each cell's
source named).

**Also, after the code:** re-take the manifest at the new head (evidence/X17/<sha>/manifest.json, `tested`) with the
rules file's harvest step; run `python scripts/doc_pages.py --check` and `pytest tests/test_doc_pages.py
tests/test_m02_schemas.py tests/test_m04_study_job.py` (X11's CI went red on all legs on exactly these). Out of scope:
the c_18 chain-link renumbering against X11 (done when main is merged into wp/X17 after X11 lands).

**Report (200-300 words):** head SHA; the routing table as implemented (one line per case); tests and counts against
the acceptance; digests moved (old -> new, with cause); codehealth summary line; DECISIONs logged.
