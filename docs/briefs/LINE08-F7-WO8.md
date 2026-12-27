# LINE08-F7-WO8: trajectory, checkpoint, resume

Build lane, `opus-engineer`. Worktree `.claude/worktrees/f7`, branch `wp/F7` (head e8ef3e1a9). Other engineers work in other worktrees; touch none. Do not spawn sub-agents, do not push.
**Budget: 250k tokens planned, 350k hard stop**, at most 60k for reading before the first code (at the stop commit what is complete, write where you stopped, end). Rules: `docs/LINE08_RULES.md` and, through it, `docs/LINE07_RULES.md`.

**Task.** Row 8 of `docs/design/F7-refresh.md` section 4 (`:665`): a trajectory in chunks, a checkpoint envelope, resume of a dynamic run, and resume of `optimize`. After this order F7 has its review.
**Read:** ADR 0066 D12 to D15 (from `docs/adr/0066*.md:232`), E-F7-9 and E-F7-10 (`:320`), A-10 (`:479`) and what else Amendment 1 says of D13 and D14; `F7-refresh.md` 3.4 whole (`:379`); `docs/F7_DECISIONS.md` "## F7-WO7b" (route interface, "For F7-WO8", `:699`); `src/openflowsheet/dynamic/{stepper,run_state,opening,ledger}.py`, `runs/{route,registry,submit}.py`.
**What TX needs of you:** `git show wp/TX:docs/design/TX-design.md`, lines 62 to 69, 287, 309 and 320 to 322. It governs where 3.4 is silent. In short: a trajectory row has `t, s, order, x`, with `slope_length` at order 0; the checkpoint has `t_r` beside a `history` of 1 to 7 rows `{s, x, X, q}`, one of which may have s < 0; `write_checkpoint(state, ints, floats)` takes the integrator's names as data; at `record: {interval_s}` the polynomial goes through the new state and the k newest past rows. `s`, `X`, `t_r` and `slope_length` are in the schemas now, and absent where `bdf.fixed1` has none.
**wp/TX has already changed** `dynamic/{stepper,run_state,regroup,ledger,search}.py` (rows carry s for t). Keep your lines there few: the new modules take rows as data, and one small function turns a `RunState` into them. TX then replaces that function only.

**Work, in this order, one commit each.**
1. `dynamic/trajectory.py` and `schemas/trajectory-manifest.schema.json`: writer (`append`, `close_chunk`, `manifest(complete)`), reader by variable id and time, SHA per chunk, `trajectory_chunk_corrupt`.
2. `dynamic/checkpoint.py` with its schema: the envelope of D14, the `transient` body of 3.4, the write rule (re-open every point; at another signature restore the openings and try again after the next accepted step; else close the chunk, write, go on from the re-opened points), when it is due (`checkpoint_every`, and after an event group that restarts).
3. Resume of a dynamic run: `resume(body)`; every differing envelope field refused `checkpoint_incompatible(<field>)`; a path outside the project refused.
4. The registry rows (`checkpoint_schema`, `factory` as far as F7 can fill them), D12's artifact kinds in `job.schema.json` with their producers, `resume_from` checked for existence and kind. `transient` stays `declared`: the job path is shown with the probe kind in the tests.
5. `optimize`: a checkpoint per completed start, resume that checks the bundles' hashes and reuses them; the resumed report equals the uninterrupted one but for run ids and times.
6. Pins (surface, registry, catalogue, `compiler_sha256` if it moves) in one commit, by their generators, with the cause and a proof that no result moved.

**Acceptance.**
- E-F7-9: chunks of a probe run round-trip bitwise; one flipped byte gives `trajectory_chunk_corrupt`; chunks arrive as output events before the job ends.
- E-F7-10: the envelope round-trips; a changed input, model and extension set are each refused by field name.
- **Resume, the deciding check:** the resumed run's trajectory chunks are byte-equal to the uninterrupted run's, from three checkpoints, one of them the first after a phase event, at order 1 and with the test-only order 2. The resumed run is a new process. Run it on the drum with the cubic method and on one case without a property kernel.
- Falsifiers, each seen to fail in a scratch copy: a history row dropped, a watch's re-arm state dropped, the re-opening left out in the running job, a counter dropped.
- `optimize` killed after 2 of 4 starts computes exactly 2 again.
- The share of the running time that checkpoints take at the default cadence of 100, on the drum (question Q-7: above 5 % the default rises; report it, do not change it).
- `tests/f7` passes unedited.

**Stops.** Re-opening at a checkpoint does not give byte equality: find the state that is carried and not stored, for at most 60k tokens, then report; no tolerance in place of the bytes. A schema or interface that the ADR, 3.4 and the TX lines do not fix. A steady `model_version`, digest or certificate that moves.

**Checks.** `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH`, `PYTHONPATH=src:tests/f7:tests`, OPENBLAS, OMP and MKL threads 1; runs through `~/.cache/line07/light.sh`; at the end `ruff check .`, `ruff format --check .`, `mypy`, `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base e8ef3e1a9 --head HEAD`, `python scripts/doc_pages.py --check`, then once on the clean tree `tests/f7`, the schema, registry, catalogue, jobs, CLI, HTTP, MCP and surface suites and `tests/test_msg_*.py`. The optimisation tests that need Ipopt run by `scripts/m03_nlp_check.sh`. **The orchestrator does the wide run, F0 and the prepush.** Known red: `t07_reference`, `test_t08_w2_description_reviews`.
Faults only in scratch copies (own folder by `mktemp -d -p ~/.cache/line07`); no commits while tests run; stop only your own processes, by id; no waiting loop in a second shell. New files at code health 9.0 or higher. DECISION, MEASURED and FINDING lines in `docs/F7_DECISIONS.md`, part F7-WO8. Register numbers R-1319 to R-1326.
Commits prefixed `F7-WO8`, named paths, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`, `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. No em dashes.
**Report (200 to 300 words):** byte equality per checkpoint and order first; E-F7-9, E-F7-10; `optimize`; the time share; what moved; decisions; what TX-WO6 and WO7 must know; not verified.
