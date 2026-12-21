# LINE07-W3-WO6b: the new units' start rules (W4-F3), W3-WO6-F1, and the Q7 probe rerun

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md`
(read it first). Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, head **4f136cef**.
Environment, parallelism, `run.sh`, trailers and the 150k budget exactly as `docs/briefs/LINE07-W3-WO3b.md` paragraph 1
(read that paragraph only). No push. **Never use `git stash`.** At 130k: commit what is complete, write where you stopped
under `## W3-WO6b` in `docs/W3_DECISIONS.md`, end. Log choices as `DECISION W3-WO6b-n` there.

**Why.** W3-WO6 step 1's Q7 probe (`scripts/w3/q7_probe.py`, log `~/.cache/line07/w3-q7-probe.{log,json}`) failed P1:
49 exact-zero cells against the reference's 54; both reactors seed xi = 0 (outlet = inlet; e.g. stream 3 carries C2H4
and Cl2, VC/HCl zero at streams 7 to 14), the T-mode heaters seed ĥ_out = ĥ_in; worst fraction error 1.0; total ratios
2.0 (3, 11), 1.8 (4-6), 1.125 (7-10), 0.6 (12, 13), 0.0 (14) against 1.2. All 14 point signatures matched. By
`docs/derivations/W3-cycle-start.md` §6's decision rule this is a start-rule defect (finding W4-F3, §7 line ~285), fixed
before the probe reruns. Read §4.2 (the `new`-dict form) and W4-F3; nothing else of that file is needed.

**Step 1 (one commit, "W3-WO6b step 1: start rules"):** in `application/v2_compiled_run.py` `_start`, in WO4's
`new`-dict form, the three branches W4-F3's default states, verbatim:
- `std.conversion_reactor`: xi = X n_I,key / (-nu_key); n_O,c = n_I,c + nu_c xi in binding order; P = p_spec; ĥ from
  the outlet's TP point at t_spec, as the feed's.
- `std.component_separator` (if a branch already exists, check it against this and quote what differs):
  n_T,c = xi_c n_I,c, n_B,c = (1 - xi_c) n_I,c as the rows state them; P = p_top or p_bottom; ĥ from each outlet's
  PBETA point; a dormant outlet the label `+0.0`.
- `std.heater` T mode: `reseed` at t_spec.
Gates, each with a test in `tests/w3/test_w3_start_rules.py`: every new unit's material rows at x0 within 4 ulp of their
largest term; R-100's outlet C2H4 and Cl2 exactly `+0.0`; the WO4 identity harness `scripts/w3/start_digests.py`
against `evidence/W3/wo4/start-digests-head.json`: every case that has none of the three units bitwise unchanged
(report N and which cases moved, and why each moved).

**Step 2 (one commit):** FINDING W3-WO6-F1 (`docs/W3_DECISIONS.md` ~line 2190): after a failed solve the route
certifies and raises an untyped `numpy.linalg.LinAlgError` at `P-100#isen` (from `phase/multiphase._newton`). Make the
failed run end in its typed outcome (the solve's LINE_SEARCH_FAILED / a typed `DomainError`), never an untyped raise;
a test that reproduces it (the step-1-less start, or a direct construction). Name the mapping as DECISION W3-WO6b-1.
`phase/multiphase.py` and `material/model.py` are CH07 targets: grow only as needed, log codehealth.

**Step 3:** rerun the probe via `run.sh`. Report P1 to P4 with numbers against §6's table, and the six
`reaction_heat_datum` notices as emitted. Then apply §6's decision rule and **stop**: P1-P3 PASS: Q7 closed. A typed
refusal: name the construct. P2 or P3 FAIL with P1 PASS: Q7 fails, record it, stop (design-lane question). **Never
change the registered start, a tolerance or a budget to pass.**

**Acceptance (judged on this alone):** step 1's gates; step 2's test; step 3's P1-P4 numbers; `COMPILER_SHA256_PIN` re-taken
by measurement only if a step moves it (quote old -> new; at 4f136cef it is 0245b67b); suites against 4f136cef's
numbers: tests/f5 689/1s/13x; tests/f6+w3+f1 1038/2x; tests/x09+x08 160; surface suites 2555/28s; F0 PASS;
`registry_builtin.py --check`, `coverage_matrix.py --check`, `doc_pages.py --check` clean; whole-tree `ruff check .` and
`ruff format --check .`; codehealth against 4f136cef. A moved number, digest or outcome of an existing case is a STOP.

**Report (200-300 words):** head and commits; each gate with its number; start_digests N and moves; W3-WO6b-1; P1 to P4
and the decision-rule outcome; notices; test counts; codehealth; what is left.
