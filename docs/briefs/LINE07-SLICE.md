# LINE07-SLICE: the 0.7 vertical slice (FB-04 turbine end to end first), the minimal work-order path

Design lane, `architect`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first). Design
only: one committed note, no production code, no push, no LLM session or billed call. Budget about 200k context.
Report at most 30 lines.

## Why

The user adopted (2026-11-29, `docs/LINE07_DECISIONS.md` entry "Codex review triage") the external review's first
recommendation (`docs/reviews/EXT-codex-project-review.md` §6 item 1, §3 second paragraph; on branch
`review/codex-2026-11`, read with `git show review/codex-2026-11:docs/reviews/EXT-codex-project-review.md`): 0.7 is
built as a vertical slice. The FB-04 turbine with no declared phases goes end to end first: F4 composed properties
(`composed.iapws95-v1`), F5's PS state point with candidates from the method, F6's `std.turbine`, the certificate,
a **native v2 bundle** (F8) and replay from the **installed wheel**. Only then are methods and units widened: the VLLE
decanter next, then Seider VCM. This changes the order, not the scope: every 0.7 acceptance clause stays
(`docs/LINE07_STATE.md` "Objective").

## Facts

- ADRs, Accepted: 0063 F4 (Decisions :12, Exit tests :170, Work orders :193), 0064 F5 (:11, :115, :139), 0065 F6
  (:44, :427, :495), 0067 F8 (WO4 after F4-WO4, WO6 after F6-WO4). The turbine's exits: E-F5-6/E-F5-7
  (0064:126, :150: "the full FB-04 turbine `VERIFIED` is ADR-F6's exit"), E-F6-16 (0065:466).
- Today's order (`docs/LINE07_STATE.md` "Order and gates"): F4 WO1-WO6, F6a WO1-WO3 in parallel, F5 WO1-WO6 after
  F4-WO4, F6b WO4-WO9, F8b WO4/WO6, then X items. Critical path F4 WO1-4 -> F5 WO1-3 -> F6 WO4-6 -> X10, X08 -> REL070.
- Premise checks P4-P6 PASS against main after 0.6 (log 2026-11-29; open rows carried to F5-WO4, F6-WO4, F6-WO6).
  Ready briefs, not started: `docs/briefs/LINE07-F4-WO1.md`, `docs/briefs/LINE07-F6-WO1.md`.
- Review facts (verified by Codex at the v0.6.0 tree): production solves write v1 bundles
  (`src/openflowsheet/application/revision_run.py:905`); v2 revisions run through `revision_v2/lower.py` onto the legacy
  path; the v2 writer and replay exist (`run/bundle_v2.py:111`, `run/replay_v2.py:140`) but no production solve emits
  a v2 bundle.
- At most two agents at a time; work orders of about 150k context; Sonnet for bounded items, Opus for numerics.

## The question

What is the smallest ordered set of work orders, across F4, F5, F6 and F8 (and any X slice), that brings E-F6-16 (the
FB-04 turbine `VERIFIED` on `std.turbine`) plus a native v2 bundle written by the production run and replayed from an
installed wheel, with F0 unchanged? Which existing WOs split into a slice-part now and a widening-part later, and
does any split need an ADR amendment (name the clause)? Where does the decanter (second) and Seider VCM (third) attach?

## Deliverable

`docs/derivations/LINE07-slice.md`, committed on branch `design/line07-slice` in worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/slice` (message `LINE07-SLICE: vertical-slice design (architect)`,
trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`):
1. The slice's WO list in order, each: package, ADR WO id (or "split of WO-n: part"), lane and model, depends-on,
   exit ids it closes, acceptance check (test or command), estimated context.
2. The slice's own exit S-1..S-n with numbers (the end-to-end check: change set, `VERIFIED`, v2 bundle digest equal on
   replay from a wheel built at the head, F0 PASS, legacy identity corpus unchanged).
3. ADR amendments needed (clause and wording), or "none".
4. Steps 2 and 3 (decanter, Seider VCM) as a short ordered list with dependencies, and what is deferred after them.
5. Changes to LINE07's gate table (rows to replace), and whether F4-WO1 / F6-WO1 as briefed stay valid.
6. Risks: at most five, each with the cheapest early falsifier.
