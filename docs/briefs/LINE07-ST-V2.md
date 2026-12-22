# LINE07-ST-V2: a stream table with temperatures and phases for `std.*` runs

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read first:
Pre-1.0 policy, Code health, Before any push, Host runs). Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/stv2`, branch `wp/ST-V2`, from 7d981b9e (wp/F6-FIX, code complete). No push. **Never use `git stash`.**
Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. Log choices as `DECISION ST-V2-n` in `docs/F6_DECISIONS.md` (new section at the end). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
OPENBLAS_NUM_THREADS=1`. Temporary files only in `~/.cache/line07/stv2/`. Several agents work at the same time, each in its own
worktree: touch no other worktree.

**Hard budget 130k context.** Read by function or section with `sed -n`/`grep -n`, never a whole large file or log. Commit at
each step. **Wide run:** once, at the final code head, only through `~/.cache/line07/wide.sh <tag> <test dirs and files>`, started
in the background from your worktree: it waits for one of two shared slots, runs two parallel parts plus F0 and prints one line
(details in `~/.cache/line07/<tag>/`). Before it, run only the test files you touch, one process.


**Why.** `get_stream_table` refuses a v2-compiled run (`application/stream_table.py:1138`), and the state holds enthalpies: a user of the new units cannot read an outlet temperature. The audit is `docs/REL070_DOC_AUDIT.md` on wp/REL070-NOTES, read with `git show wp/REL070-NOTES:docs/REL070_DOC_AUDIT.md` (lines 12 to 40): D4.
Another engineer works on wp/F6-PUB from the same base (validation, messages, public tests): do not touch `revision_v2/validate.py` or the texts of its codes.

**Read:** ADR 0068 by section (what a table row holds, its tolerance and provenance rules, identity); `verify/stream_point.py` and check (6) in `verify/v2_certificate.py` (the verifier already finds each stream's T and phase
set from (n, h, P)); `application/stream_table.py`; `run/bundle_v2.py`; `application/v2_heat_curve.py`.

**Task.** The table for a v2-compiled run: per material connection the amounts, T, P, molar or mass flow, enthalpy flow, the phases present with their fractions and compositions, dormant streams as such; energy
connections (Q or W) and signals (value, kind) as the ADR's form allows. T and phases are not solver unknowns: take them from what the run or its certificate recorded where it is recorded, else
evaluate once at the bundle's state with the bundle's locked methods, and say in the row which (ADR 0068's provenance). One source of truth: the table's T equals the certificate's. Per-unit property methods and a temperature jump at a
method boundary (F4, wp/F4-WO4b, merges later) must not be precluded: say where it plugs in.
**STOP after the design half** if it needs a new field in the bundle, the certificate or a frozen schema: write the options with their identity cost and end; the orchestrator decides.
Heat curves on the public contract: only if the table is done and it is a thin binding.

**Acceptance (judged on this alone):**
1. FB-04's turbine, a VLLE decanter case, the `_pid_loop` plant (through the compiled entry if the public one still refuses it) and a template case: tables through `get_stream_table`, T equal to the certificate's stream
   temperature bitwise or within 1e-9 K with the reason, phase fractions against the drum's own amounts. One value checked by hand or against an independent reference (FB-04's 50-digit outlet).
2. Existing v1 tables byte-identical (named tests). Bundle, certificate and run digests of v2 runs unchanged.
3. A replayed or inspected bundle without its method gives a typed refusal, not a wrong number. A failed run's table says it is not verified.
4. CLI and web-shell or HTTP output show it (existing tests extended).
5. **Narrow tests only** (cores are scarce): the files you touch and their neighbours, `tests/f6 -k "public or signal or template or energy"`, `tests/test_f2*.py tests/test_f8_*.py
tests/test_msg_*.py tests/test_package_imports.py tests/test_f1_builtin_identity.py tests/test_perf2_reconstruct.py`, and `python scripts/corpus_identity.py --check`. No wide run: the orchestrator runs one on
the merged stack. Every file under 100 lines wide, whole-tree `ruff check .`, `ruff format --check .`, `mypy`.

**Report (at most 250 words):** head SHA; items 1-5; one table pasted in short; design choices; what it does not show.
