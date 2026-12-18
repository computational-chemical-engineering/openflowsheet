# LINE07-PRISMA-R1: rulings for PrISMa's records, refusals and composition (six open points)

Lane: design (`specifier`), one pass. Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md`. **Do not
spawn sub-agents yourself.** Write no production code. Output: a section "§14 Rulings R1 (build-lane questions of WO1
and WO3)" appended to `docs/derivations/PrISMa-registration.md` in the worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/prisma` (branch `wp/PRISMA`, head **f394974c**), committed
alone (trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`, `Claude-Session:
https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`). No push. Never use `git stash`.

Context: ADR amendments for PrISMa are Accepted (§9.1-9.4 on this branch; ADR 0064, 0062, 0063, 0061). If a ruling
needs text beyond them, say exactly which sentence and in which ADR; the orchestrator files a card. Prefer rulings
inside the accepted text. Each ruling: the choice, the rejected alternative, the exact names (tokens, kinds, ids,
params), and the test that decides it.

## The six points

From PRISMA-WO1 (`docs/PRISMA_DECISIONS.md` WO1-2):
0. `compose_native` does not read an isotherm parameter set from the lock. Wiring needs the sorbent's `s:<form>`
   anchor routed into `convention.shifts` (a convention question), and `_temperature_box` and `_kij` refuse a sorbent
   record today. Rule how the sorbent's reference state enters the conventions, and what `_temperature_box`/`_kij` do
   for a sorbent.

From PRISMA-WO3 (stopped; only the catalogue code `isotherm_parameter_invalid` is in, f394974c):
1. **Entry phase.** §1.4 says isotherm entries carry phase `SOLID(model=<id>)`; a record phase token is only
   `ig|aq|l|s:<form>` (`schemas/record-v2.schema.json` `$defs/phase`). Which phase value do `isotherm_*` entries carry?
2. **Quantity kinds.** `units/__init__.py` has no kind for mol/kg (`q_sat`), 1/Pa (`b_ref`) or kg/m3 (density);
   `records/validate.py:284` (`_si`) refuses an unregistered kind. Does §9.2 (ADR 0062 amendment) already cover them;
   if not, which kinds (names, dimensions, units, bounds)?
3. **Sorbent properties.** `records/model.py:83` (core table) has no solid heat-capacity or density id, and
   `isotherm_*` is not in `CORE_PROPERTIES` (such entries are `record_schema_invalid` today). New core ids (ADR 0061
   amendment) or `isotherm.*`-namespaced ids (the X17 `x17.*` precedent: a `parameter_set` with namespaced ids)?
4. **A16 and A17 parameters.** `construct_unavailable` takes only `(construct, foundation)`; "naming the component"
   has no slot. The exact `construct` and `foundation` strings for A16 (kg-basis sorbent) and A17 (a reaction naming a
   confined sorbent).
5. **Where `confined` comes from.** `ValidationContext.confined` is always empty (`application/validation.py:660`);
   only the legacy records route reaches it. Which source feeds A16 and A17 at validation?

Reply in 200-300 words: each ruling in one line, and any ADR sentence that needs a card.
