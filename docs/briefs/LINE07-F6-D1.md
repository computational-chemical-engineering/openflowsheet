# LINE07-F6-D1: design ruling on F6-S1's four open points (before SL-15, the turbine units)

Design lane, `architect`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first). Design
only: one committed ruling note (and the ADR 0065 amendment text it needs); no production code; no push; no LLM
session or billed call. **Never use `git stash`.** Budget about 120k context. Report at most 30 lines.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6`, branch `wp/F6`, HEAD 4420c4f6 (F6-WO1, WO2,
F6-S1 compiler; F4 through FR1 and F5-S2a merged). Read `docs/F6_DECISIONS.md` entries F6-S1-1 to F6-S1-9 (lines
~196-230) and the code they name (`units_v2/{compile,points,forms,binding}.py`, `compile/structure_v2.py`). ADR
`docs/adr/0065-F6-unit-model-framework.md` (Proposed; accepted at the slice milestone): D2 (:75, ModelManifest v2),
D4 (:144, unit-owned variable and parameter ids), D6 (state points), the std seed `docs/derivations/F6-std-seed.md`
(F6S.A10, the turbine rows). The slice note `docs/derivations/LINE07-slice.md` §4 rows SL-15 (`std.feed`,
`std.sink`, `std.turbine`) and SL-17 (the internal run route and certificate). FB-04:
`git show wp/F5:docs/derivations/FB04-registration.md` (the turbine: inlet, P_out spec, eta, isentropic PS point at
(n, S_in, P_out)).

## The four points (each: rule it, with the amendment clause text if D2 or D4 must change)

1. F6-S1-2: the `configuration` source drops identity and prose fields, parameter values, and the specification's
   value, bounds, unit and tolerance. Should unit and tolerance stay in the hashed configuration?
2. F6-S1-5: the compiler returns the v2 `model_version` beside the `ProblemSpec`, but the CasADi backend still
   reports the v1 digest. The default: SL-17 adds an optional, inert override. Rule it.
3. F6-S1-6 (blocks SL-15): `std.turbine`'s isentropic point takes inputs that are not one connection's slots (s
   from the inlet, P at the outlet); D2 has no way to name them, so the compiler refuses them. Default: unit-owned
   `x[<point>_<quantity>]` variables. Give the manifest form and the D4 id rule.
4. (blocks SL-15) specification rows are not compiled because D4 has no parameter id for a specification value
   (FB-04 needs P_out as a specification). Give the id rule and how the compiler lowers a specification row.

## Deliverable

`docs/derivations/F6-S1-rulings.md` committed on `wp/F6` (message `F6: S1 rulings (architect, before SL-15)`, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`): each ruling with its reason and
rejected alternative; the ADR 0065 amendment text (if any) as a section ready to paste; what SL-15's brief must say.
