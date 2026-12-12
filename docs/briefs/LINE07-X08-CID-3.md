# LINE07-X08-CID-3: K03 §5.3 (d), crossing-tie landing (Opus)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 150k context: read narrow (`grep -n`, `sed -n`). At the cap commit what is complete, write where you
stopped in `docs/F6_DECISIONS.md`, end. Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08`, head fae3066f. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`; kernels via
`OPENBLAS_CORETYPE=Prescott|Nehalem|Sandybridge|Haswell`. Do not push (the orchestrator pushes after judging). Long
runs through `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh`, logs under `~/.cache/line07/`. Do not
touch `.claude/worktrees/w3` (another engineer works there).

## Task

Work order **X08-CID-3** exactly as ruled in `docs/F6_DECISIONS.md` `## D5` (line 4019 ff.): the ruling in
`### Item 1` (line 4027-4138) and the row X08-CID-3 of `### Work orders` (line 4173 ff.): scope (i)-(iv), tests (a)-(c),
acceptance (1)-(7). Authority: card `ofs-line07-x08-f1-overshoot` VERIFIED A. The D5 prototype and probes are in
`~/.cache/line07/d5/` (`plug/d5rule.py` rule B is the prototype of (d); `probe_heater.py`; `plug/perturb_step.py` is
the ±k falsifier; `gates.sh` is how D5 ran the gates; reuse them, do not commit them).

Facts: register numbers in use: main R-1084, wp/X08 R-1085, wp/W3 R-1083, so (d) takes **R-1086**. The orchestrator
reproduced on Haswell at fae3066f: `CASE=dormant D5_UNEVEN=5:4` gives with rule off CONVERGED, form `absent`,
labelled [], ĥ_O 999999.9999999999; with rule B `present`, labelled `O~h`, ĥ_O -298149.99999999994. That is the
(b) pattern {5: +4}; your test (b) must show the same pair (without (d) via the mutation of acceptance (3)).
Q-D5-7: the empty `/tmp/.git` seen by D5 is gone now. If it reappears and `test_t07_w7a_harness.py` errors, count
those errors as environment only if they are the same three with the same message; report it, do not remove it.

## Acceptance (the orchestrator judges on these alone)

D5's acceptance (1)-(7) verbatim, with the numbers it states (767 passed and the G7 line identical; coverage
132/50/82 rows byte-identical; F0 PASS M1-M9; firings 0 in coverage, F0 and pins, 1 in the Newton files, any firing
in coverage/F0/pins is a STOP; 0 xfailed in the new file; mutations recorded). No VERIFIED byte moves; no re-pin (a
moved value is a STOP, reported with the run and the value). Commits prefix `X08-CID-3:`, named paths, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log `## X08-CID-3` at the end of
`docs/F6_DECISIONS.md`.

## Out of scope

D5 items 2 and 3 (W3-D5-1, another engineer), Q-D5-1 (no rule for ties outside T), the push and CI run.

## Report (200-300 words)

Items (1)-(7) PASS/MISS with numbers; commits; the firing counts; decisions; findings.
