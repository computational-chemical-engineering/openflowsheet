# LINE07-ST-V2b: the stream table for `std.*` runs, built (option A)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read first:
Pre-1.0 policy, Code health, Before any push, Host runs). Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/stv2`, branch `wp/ST-V2`, from dd96168e (the design half). No push. **Never use `git stash`.**
Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. Log choices as `DECISION ST-V2-n` (from 3 on) in `docs/F6_DECISIONS.md`, section ST-V2. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
OPENBLAS_NUM_THREADS=1`. Temporary files only in `~/.cache/line07/stv2/`. Several agents work at the same time, each in its own
worktree: touch no other worktree.

**Hard budget 130k context.** Read by function or section with `sed -n`/`grep -n`, never a whole large file or log. Commit at
each step. **Wide run:** once, at the final code head, only through `~/.cache/line07/wide.sh <tag> <test dirs and files>`, started
in the background from your worktree: it waits for one of two shared slots, runs two parallel parts plus F0 and prints one line
(details in `~/.cache/line07/<tag>/`). Before it, run only the test files you touch, one process.

**The design is section "ST-V2" at the end of `docs/F6_DECISIONS.md` on this branch.** Read it first. **Ruled by the orchestrator:**
- **Option A**, with the ADR 0068 amendment, written by you as "Amendment (Proposed)" at the end of `docs/adr/0068-stream-table.md`: `phase_rule` an enum with `st-phase-rule-v2`; optional `energy.connections`, root `signals`, and per substream an
  optional property method id (for F4's per-unit methods, wp/F4-WO4b; `basis.provider_id` stays). The user accepts it by card; nothing merges before.
- ST-V2-1 and ST-V2-2 as proposed: the table's states are the verifier's own (check (6)'s code), rebuilt from the bundle without a solve; integrity first, a missing or changed method, unit or record is a typed
  refusal before any number; a reopened phase set that differs gives no number.
- Question 1: the vapour fraction counts phases of character `vapour_like`. Question 2: the three-phase decanter is tested on the builder below the public route, and the record says so. Question 3: as v1.
- **Not wanted:** a second flash algorithm, a new schema, a change to the bundle or certificate. If `run_v2_compiled`'s split moves one digest or one byte of a run, STOP.

wp/F6-PUB (another engineer) edits `revision_v2/validate.py` and message texts at the same time: leave both alone. D5's own code for the stream table's refusal: only where a refusal remains.

**Acceptance (judged on this alone):**
1. From a **bundle on disk**, through `get_stream_table`: FB-04, the `_pid_loop` plant (compiled entry if the public one still refuses it), a template plant, a one-liquid decanter: T bitwise the certificate's stream
   point, phase sets equal; FB-04's S2 against the 50-digit 364.90799888540881 K; one composition and one phase fraction against the drum's own amounts. The energy connection and the signal show.
2. A gas on a `single` method has vapour fraction 1. A dormant stream shows as such. A run that is not VERIFIED says so in the table.
3. Refusals: a bundle whose method is absent, whose record is changed, whose recorded phase set was altered: typed, no number.
4. v1 tables byte-identical (named tests); bundle, certificate and run digests unchanged: `tests/test_perf2_reconstruct.py` and F0 PASS without a re-pin other than a compiler digest that your split forces (cause and proof).
5. CLI (text, CSV) and the HTTP or web-shell path show T and phases; their v1 output unchanged.
6. The guide page and the example can show temperatures: write the two or three lines they need in the log (wp/REL070-NOTES holds those files; do not edit them here).
7. Narrow tests only, no wide run: the stream-table, bundle, replay, CLI and web-shell tests, `tests/f6 -k "flash or decanter or template or signal or fb04"`, `tests/test_f8_*.py tests/test_f1_builtin_identity.py
   tests/test_package_imports.py`. Every script and test through `~/.cache/line07/light.sh` (one at a time). Whole-tree ruff check and format, `mypy`. `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base 7d981b9e --head HEAD`.

**Report (at most 250 words):** head SHA; items 1-7; one table in short; what it does not show; DECISIONs.
