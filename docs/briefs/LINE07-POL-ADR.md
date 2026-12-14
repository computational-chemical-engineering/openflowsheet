# LINE07-POL-ADR: ADR 0080, the pre-1.0 numerics and certification policy (specifier)

Design lane, `specifier`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (the two new bullets
"Pre-1.0 policy" and "Standing merge approval" first). Docs only: **run no tests, builds or solves** (a timing run
is going on this host). Budget about 150k context; read ADRs by section (`grep -n '^#'`), never whole. Commit on
`main` in the main checkout, named paths only (other commits land on main while you work: never `git add -A`, never
reset), trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200-300 words.

## Authority and inputs

- Card `ofs-line07-pre10-policy` A (signed 2026-12-14T19:29:44Z): the policy text is
  `docs/briefs/LINE07-POL-card.md` "## The policy" (binding as written). The user's words:
  `docs/derivations/POL-1-question.md`; codex's answer verbatim: `docs/derivations/POL-1-codex.md` (binding where
  the card adopts it). Kernel rule: card `ofs-line07-k1-pilot` and the "bit equality of compiled kernels" bullet.
- The ADR's job is to record the policy, not to reopen it.

## Deliverable

`docs/adr/0080-pre-1.0-numerics-policy.md`, status `proposed`, sections Context, Decisions, Amendments,
Consequences, Acceptance evidence, Open questions (each with a default). It must:

1. State the kept-exact set and the relaxed set as numbered decisions, each naming the F0 measure, pin family or
   check it covers (F0 measures: `scripts/corpus_identity.py` module docstring and `docs/F0_DECISIONS.md`).
2. Define the re-pin rule for M2/M4/M9 and working pins: which numeric fields are compared, against which fixed
   independent anchors (name them per measure; where no independent anchor exists, say so and give the default), how
   tolerances are predeclared (field scales as ADR 0079 D4.3), what "discrete results" means per measure, and the
   diff report's content. Hashes are never compared by tolerance.
3. Replace ADR 0079 D4.1's E1 move machinery and D4.2/D7's bitwise kernel rules by codex Q4's suite (per change and
   cumulative against a fixed pre-P2 anchor; the targeted RR boundary, rank, tie, early-union cases kept).
4. Define the 1.0 equality scope now (codex Q3): what must be bit-equal at 1.0 (which backend, fingerprint, artifacts)
   and the 0.9 rehearsal's content and entry condition.
5. Design rules that hold from now (codex Q3): FP environment, backend and dispatch pinned and recorded; deterministic
   reductions and ties; **threads allowed** per the rules bullet "The user on threads" (results independent of
   thread count and schedule, or the thread count in the fingerprint; amends ADR 0079 D5); ordered ids; versioned schemas and hash rules; isolated exact caches; fresh verifier; a
   runnable reference backend; raw fixtures; bit-diff diagnostics; `compiler_sha256` per ADR 0060 D3, changes
   reported.
6. **Amendments**: a table of every ADR, plan or blueprint clause and rules bullet this conflicts with (grep
   `docs/adr/`, `docs/implementation-plan.md`, `docs/blueprint-v3.1.md` (do not edit the blueprint: record the
   departure here, as CLAUDE.md requires), `docs/LINE07_RULES.md`, `CLAUDE.md` "Scientific conduct"), each with the
   amended reading. Edit no other ADR's text; the table is the amendment.
7. The published 0.6 commitments (release notes, `docs/support-matrix.md`, replay guarantees): list each one this
   touches and whether it is preserved or amended, with the text for the 0.7 release notes.
8. The build-lane work orders it implies (for example an F0 diff-report mode in `corpus_identity.py`), each with an
   acceptance check, in a short table.

Also append one register entry to `docs/decision-register.md` (next free R-number: grep the file; the state file
says R-1087 was next) pointing at the ADR, status proposed.

## Report (200-300 words)

The ADR's decision list in one line each; the amendments count by document; open questions with defaults; the work
orders; anything that the policy text leaves ambiguous (name it, do not decide it).
