# LINE08-CH08: the repository's health above 9.0 for 0.8.0; order A (`units_v2`, `revision_v2`)

## The plan of CH08 (for A and B)

Measured at TX's head e0a4d7f7f (`codehealth scan`, python@0): health 8.94, debt 3102.5, 160,432 lines, 3 functions of the "brain" class. The score is the mean over files weighted by lines. The user wants it above 9.0, **not gamed**.
Chosen by real debt, not by gain per edit (`~/.cache/line07/ch08_gain.py` gives the gain if a file's complex functions become clean):

| Order | File | Debt | Worst functions | Gain |
| --- | --- | --- | --- | --- |
| A | `units_v2/reactivation.py` | 116.1 | `reactivate` 99.1 (cognitive 104, 101 lines) | 0.010 |
| A | `units_v2/compile.py` | 83.7 | `compile_units` 74.7 (cognitive 70, 177 lines) | 0.023 |
| A | `revision_v2/validate.py` | 144.0 | `state_refusals` 51, `signal_rules` 23, `attribute_rules` 22, seven more | 0.019 |
| B | `verify/tpd_search.py` | 74.9 | `_judge` 22, `_job` 21.9, `scan` 14 | 0.011 |
| B | `phase/stability.py` | 46.3 | `tangent_plane` 18.3, `_claim_v2` 15, `stability` 11 | 0.007 |
| B | `phase/contract.py` | 21.1 | `_reopen`, `solve`, `_Run.converged` | 0.022 |

Together about 0.09: 8.94 -> 9.03. Not chosen: `verify/v2_certificate.py` and `application/v2_compiled_run.py`, whose gain comes from functions one point above the limit; to split those for the score is what "gamed" means.
B starts from A's head. One `reviewer` pass over both, one identity commit (the pins that carry `compiler_sha256`) at the end of B, one CI run.

## Order A

Build lane, `opus-engineer`. Rules: `docs/LINE08_RULES.md` and, through it, `docs/LINE07_RULES.md`. Worktree `.claude/worktrees/ch08`, branch `wp/CH08`, base e0a4d7f7f. Do not spawn sub-agents yourself. Do not push.
**Budget.** 170k tokens planned, 300k hard stop: at the stop commit what is complete, write where you stopped, end.

**Task.** Restructure the three files of A so that each function says one thing. Structure only: same results, same refusals with the same codes, messages, order and payloads, same order of evaluation and of every floating-point sum, same calls to the property method.
One file per commit, the largest function first. `compile_units` and `reactivate` each have stages that share state: name the stages and what passes between them (a small frozen dataclass where three or more values travel together) rather than cutting at a line count.
In `validate.py` a rule's checks may become one function per rule with the loop left to one place.

**Not allowed** (this is the "not gamed" part; the reviewer looks for it): a helper that only moves lines and takes the caller's locals as six or more parameters; a file split only for its line count; an allow comment, any edit of `.codehealth/*`; a new abstraction with one user and no name from the domain; docstrings
or comments dropped. If a function is honestly one long decision, leave it and say so.

**Read.** The three files; `docs/CH07_DECISIONS.md` by `grep "RULE\|RISK\|hazard"`; `.codehealth/playbook.md`, "Rules for new code".

**Facts.**
- None of the three is in F0's frozen set (`scripts/codehealth_frozen.py`). At least `compile.py` feeds `compiler_sha256`: tests that hold that pin go red with your first commit. They stay red until B's identity commit; list them by name, and show that `compiler_sha256` is the only cause.
- `reactivate` runs at each opening of a dormant stream and `compile_units` at each compilation; neither is in the Newton loop. No measurable slowdown is allowed all the same.
- wp/F7-WO10 runs beside you in its own worktree and changes tests only. The two light slots are shared.

**Acceptance.**
1. **No result moves.** Before the first edit, record at the base; after the last, at the head; compare: (a) for `reactivate` and `compile_units`, inputs and outputs of every call during `tests/f6`, `tests/f7` and `tests/tx`, the compiled specification included, arrays bit for bit; (b) for `validate.py`, the full list of findings, in order, for every document in the fixtures of
   `tests/` that reaches it, valid and invalid; (c) the run hashes of `tests/tx` and `tests/f7` against `~/.cache/line07/txend/out` (the battery of this base; `cmp.py` of `~/.cache/line07/txwo14/` compares). Give counts compared and equal. One planted change per file shows that the comparison sees it.
2. F0 (`scripts/corpus_identity.py --check`) PASS.
3. Every test file that reads one of the three modules, plus the surface suites of the rules, by exit code; the reds are only those of the pin.
4. mypy, whole-tree ruff and ruff format, `registry_builtin.py --check` (red only by the pin, if it carries it).
5. `codehealth diff --base e0a4d7f7f --head HEAD`: the debt of the three files falls from 343.8 to at most 90, no other file rises, no brain function left in them, and the sum of the cognitive numbers does not rise (else it was moved, not reduced). `codehealth scan`: the repository's health before and after.
6. Time of one large `compile_units` and one `reactivate` before and after, best of 10: ratio at most 1.03.

**Stop and report, do not choose:** an output that differs in a bit; a refusal that would change; a public name or signature that would change.

**Runs.** `/home/eajfpeters/Code/OpenFlowsheet/.venv/bin` first on PATH, `PYTHONPATH=src:.:scripts:tests:tests/f7:tests/tx`, OPENBLAS, OMP and MKL threads 1. At most two processes, through `~/.cache/line07/light.sh`: split the battery into independent files and run them side by side, the longest first, once, after the last code commit; one background
command to wait on, no polling. Your own check scripts should end in about a minute. Logs in `~/.cache/line07/ch08a/`. Stop your own processes by PID only; leave none.
**Log:** `docs/CH08_DECISIONS.md` (new), part CH08-A: what moved where and why, before and after per function, DECISIONs, what was left alone. Commits prefixed `CH08-A`, by named path. No em dashes.
**Report (at most 250 words):** debt per file before and after, health, counts compared and equal, F0, tests, reds with cause, timing, head, stops, what was not verified.
