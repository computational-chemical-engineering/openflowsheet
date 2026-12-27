# LINE08-F7-WO2a: the compiler carries dynamic contributions (mechanism only)

Build lane, `opus-engineer`. Rules: `docs/LINE08_RULES.md` (and through it `docs/LINE07_RULES.md`). Worktree `.claude/worktrees/f7`, branch `wp/F7`. Do not
spawn sub-agents yourself. **Hard cap 150k tokens of context** (WO1 took 358k against 100k): at the cap commit what is complete, write in
`docs/F7_DECISIONS.md` where you stopped, and end. Save by reading `file:line` ranges, one summary line per run, and one wide run, not two.

**Task.** Row 2 of the table in `docs/design/F7-refresh.md` section 4, without the probe tank (that is WO2b). Section 3.1 of the note is the design; ADR 0066 D2 to D4 with
Amendment 1 (A-1, A-2, A-3, A-3b) is the authority. Build: the contribution members for holdups and rate states in `units_v2/types.py`, their manifest form and schema,
the dynamic branch in a **new** `units_v2/holdups.py` (not in `compile_units`, which only calls it), the map in `equation_ids` order in the metadata and in structure document v2,
bound 0 for `~N` columns, and the refusal `construct_unavailable(.., X26)` of a non-empty `transfers` or `zero_holdup_form`.

**Facts.**
- WO1 is judged PASS: `DifferentialPair`, `differential_map`, `state_rate`, the registry kind `holdup_kind` and `differential_map_invalid(<reason>)` exist (`compiled.py`, `serialize.py`).
- `serialize.check_metadata_document` recomputes the v1 structure digest, so the metadata of a v2-compiled problem cannot pass it (FINDING F7-WO1-8), and every dynamic problem is
  v2-compiled. Make it check a v2 model version by what the document can show, and do not weaken the v1 check. Reproduce the finding first.
- Editing `compiled.py` or `registry/descriptor.py` moves the `composed.*` methods' `implementation_sha256`, hence the `data_lock` and `unit` sources (RULING on STOP F7-WO1-A).
- Tools that measure this exist: `~/.cache/line07/f7wo1/{dump.py,iso.py,isoplug.py,site/sitecustomize.py}` (17 v2 cases; the last one reaches subprocesses). They read `~/.cache/line07/f7wo1/base`;
  for your base make your own copy of the tree at your start commit under `~/.cache/line07/f7wo2/` and point copies of the scripts at it.

**Pins.** You may re-take, in one commit after the code, with the cause and the isolated proof: `compiler_sha256`, `BASE_MODEL_VERSION` in `tests/f6/test_template_run.py`, the PERF-2 F1 and F5D
certificates (`F7_WO1_MOVED` in `tests/test_perf2_reconstruct.py`; the test stops at the first mismatch, so read all four samples), and the registry digest if a schema moves it. Any other pin is a stop.

**What not to do.** No `dynamic/` package, no phase contract change (WO4), no unit in `std/`, no change of a steady contribution. The new members are `()` and the map is `None`, not empty, for a steady problem.

**Acceptance.**
- E-F7-3 on a test-only probe with a PI integral and one holdup: the integral is a `state_rate` column; M's entries are exactly 1.0 on the map and 0 elsewhere.
- `std.pid` and `std.flash` declarations byte-equal to the start commit.
- 17 of 17 v2 cases equal in every member (structure, model version, states, verdicts, checks) with the module source hashes of the start commit; v1 documents 76, 0 differing.
- One fixture per refusal. F0 (`scripts/corpus_identity.py --check`), `tests/f6`, `tests/f7`, the surface suites, `scripts/registry_builtin.py --check`, `codehealth diff`, whole-tree ruff.
- Wide runs only through `~/.cache/line07/wide.sh`, in the background.

Decisions go into `docs/F7_DECISIONS.md`. **Report (200 to 300 words):** each acceptance number, every pin moved with its cause, DECISIONs taken, what WO2b needs to know.
