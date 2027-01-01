# LINE08 standing rules (every worker gets these; they decide nothing here)

`docs/LINE07_RULES.md` holds in full (the user's words, stops, lanes, agents, git, cores, runs, code health, fast lane, standing merge
approval), read with these replacements. Every brief names this file and that one.

- **Scope** (roadmap "### 0.8"): F7, TX, X13, X07b, the items moved from 0.7 that the roadmap lists there, SCALE-B, the code-health paydown
  and the 0.8.0 release. X26 and later packages do not enter without the user.
- **Files:** state `docs/LINE08_STATE.md`; decisions `docs/LINE08_DECISIONS.md`; ledger `docs/LINE08_WORKORDERS.yaml`; briefs
  `docs/briefs/LINE08-<WO>.md`; the run script stays `.claude/skills/line07/run.sh`, with its `LINE07_*` variables, and `~/.cache/line07/`.
- **Size of a work order (the user, card `ofs-08-workflow-limit` A, signed 2026-12-24 23:22Z, VERIFIED):** Opus engineer 300k planned and 350k hard
  stop, design and review agents 250k, Sonnet agents 200k. The weekly budget and the number of agents do not change.
- **One outcome-brief trial (the user, card `ofs-08-workflow-briefs` A, signed 2026-12-24 23:22Z, VERIFIED; valid to 2026-12-31 23:22Z, after that a new
  signature):** X13-WO4, WO5 and WO6 run as one outcome brief after X13-WO3b passes; its cost is reported against the F7 work orders (tokens, hours,
  handovers, defects found late). Method: `docs/briefs/CAP-PILOT-2-report.md`, "What to keep". `executed` goes on the card at the start.
- **Lapsed:** the two capability-contract trials (cards `ofs-line07-cap-pilot-1` and `-2`) are over; outside the trial above, per-work-order briefs stay
  the default. The v17-c3 bullet is done.
- **Unsigned ADRs:** ADR 0066 and X13's ADR are built on as Proposed after their derivation checks; nothing of theirs merges into `main` before
  the signed card. `std.pid.dynamic` waits for the user's signature on the anti-windup law (F7-rulings Q-S0-3).
- **Steady results never move:** no 0.8 work order changes a steady `model_version`, metadata document or digest, except pins that carry
  `compiler_sha256`, the registry digest or the served surface, re-taken in their own commit with the cause.
- **Code health (the user, 2026-12-21):** above 9.0, not gamed. A new or rewritten file lands at 9.0 or higher, or with a reason the reviewer accepts.

## Working rules that were kept outside the repository until 2027-01-01

They hold for the 0.9 line too, until the user changes them. "The user" marks what the user said; the rest is experience.

- **Gate in a worktree.** A worktree has no `.venv`: `PATH=<root checkout>/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. A full gate runs in a detached worktree in which nobody commits; a commit there moved HEAD and failed two tests.
- **Thread pins.** Every local test that replays a bundle needs `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1`, as CI sets them. Without them eight false errors appear.
- **Push only when CI must judge (the user, 2026-11-24).** No push for a backup or for documents alone; they ride along with the next push.
- **GitHub queries.** One loop for all runs, every 300 s; never `gh run watch` at its default interval. The quota is shared by all sessions.
- **Releases (the user, 2026-11-24 and 11-29).** The real dispatch waits until every run on the pushed head is green. The release merge goes straight to `main`, without a CI run on a `rel/` branch first. Step 18 is run when the RC record is judged, not only at the end (lesson of 0.8.0).
- **Speed of the solver (the user, 2026-12-13 and 12-17).** Speed is a first-class requirement, never bought with a looser check or a weaker certificate; compiled code is in scope through an ADR. An early aspiration is not a hard goal: stop at diminishing returns, say so, and name every known waste and where it is parked.
- **Platforms (the user, 2026-12-26):** "In general I want all features available everywhere." A scope serves all four platforms; if one is left out, say what it would cost to add it.
- **Interfaces (the user, 2026-11-13).** Outward interfaces may be redesigned, by ADR, without shims.
- **Calendar time (the user, 2026-12-16).** Report it per package. For solved problems take the method from the literature and test it against an independent open-source oracle; learn the algorithm, never copy code. One branch, one review, one CI run for related fixes.
- **Code health (the user, 2026-12-21).** No suppression, no change of scope or profile without a recorded decision, no split that only moves complexity. Report debt per kNLOC and the functions with debt beside the score.
- **Decision requests.** No A/B question in chat: a Desk card through hub. The text says "the user", never a name, and gives an exact action text for every option.
- **Shared procedures** (codex contact, job watch, Decision Desk, self-reset) live in hub's `procedures/` directory. Point to them, never copy them.
