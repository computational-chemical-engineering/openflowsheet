# LINE08 standing rules (every worker gets these; they decide nothing here)

`docs/LINE07_RULES.md` holds in full (the user's words, stops, lanes, agents, git, cores, runs, code health, fast lane, standing merge
approval), read with these replacements. Every brief names this file and that one.

- **Scope** (roadmap "### 0.8"): F7, TX, X13, X07b, the items moved from 0.7 that the roadmap lists there, SCALE-B, the code-health paydown
  and the 0.8.0 release. X26 and later packages do not enter without the user.
- **Files:** state `docs/LINE08_STATE.md`; decisions `docs/LINE08_DECISIONS.md`; ledger `docs/LINE08_WORKORDERS.yaml`; briefs
  `docs/briefs/LINE08-<WO>.md`; the run script stays `.claude/skills/line07/run.sh`, with its `LINE07_*` variables, and `~/.cache/line07/`.
- **Lapsed:** the two capability-contract trials (cards `ofs-line07-cap-pilot-1` and `-2`) are over; per-work-order briefs are the default until
  a signed card says otherwise. The v17-c3 bullet is done.
- **Unsigned ADRs:** ADR 0066 and X13's ADR are built on as Proposed after their derivation checks; nothing of theirs merges into `main` before
  the signed card. `std.pid.dynamic` waits for the user's signature on the anti-windup law (F7-rulings Q-S0-3).
- **Steady results never move:** no 0.8 work order changes a steady `model_version`, metadata document or digest, except pins that carry
  `compiler_sha256`, the registry digest or the served surface, re-taken in their own commit with the cause.
- **Code health (the user, 2026-12-21):** above 9.0, not gamed. A new or rewritten file lands at 9.0 or higher, or with a reason the reviewer accepts.
