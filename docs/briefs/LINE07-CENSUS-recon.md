# LINE07-CENSUS-recon: what it takes to re-run the OpenIDAES-450 coverage census at 0.6.0

`recon`, read-only. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md`. No edit, no commit, no run
of anything billed; reading and `--help` / `--dry-run` of local scripts only. Never read or touch `~/.config/procsim/`.
Report at most 30 lines.

## Why

The user adopted (2026-11-29) re-running the OpenIDAES-450 census at each release, with separate counts: accessible,
representable, solvable, numerically verified, eligible for optimization; unmet capabilities ranked by cases unlocked.
The last census is `docs/m06-w27-coverage.md` (lines 11, 26: snapshot at 0.3.0.dev0, zero candidates). RP §4.6 says
W27's v1 `coverage.json` is not re-taken because "the v1 snapshot refuses this build".

## Find (with `file:line`)

1. The census tooling (W27/M06): scripts, entry points, inputs, outputs; where the archive is read on this host and
   whether it is present (path only; do not copy it).
2. Why the v1 snapshot refuses a current build (RP §4.6 and the code that refuses), and what a v2 snapshot would need.
3. Which of the five counts the tooling can produce today, which need new code, and roughly how much (files, functions).
4. Whether a ranked "unmet capability -> cases unlocked" list exists or can be derived from existing outputs.
5. Any registered rule (ADR, registration, test) that fixes the census's definition and would need an amendment.
