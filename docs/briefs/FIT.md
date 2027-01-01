# FIT: do solids, polymers and electrolytes fit the version 2 document? (`specifier`)

Worktree `.claude/worktrees/fit`, branch `wp/FIT`. Rules: `docs/LINE08_RULES.md`. Lane: design. No production code. Context 250k tokens, hard stop. Do not spawn sub-agents yourself. Do not push.

## Why now

1.0 freezes the public formats with a deprecation policy. X18 (electrolytes), X19 (solids with particle size distributions) and X20 (polymers) come when ready, perhaps after 1.0 (ADR 0057 Amendment 4). If one of them needs a change that breaks a version 2 document, a record or a result, it must be found now.

## Facts

- The note planned for them: `docs/roadmap/target-architecture.md` 2.1.3 (substreams, partition attributes), 2.1.5 (species, conserved basis, polymers), 2.2.9, and the rulings Q3, Q7, Q8 in `docs/roadmap/foundation-rulings.md`.
- What was built may be less, or different: ADR 0062 (F2), 0061 (F3), 0063 (F4), 0064 (F5), 0065 (F6), 0066 (F7), 0067 (F8). `schemas/process-revision-v2.schema.json`, `schemas/component-record.schema.json`, `schemas/model-manifest-v2.schema.json`, and the code in `src/openflowsheet/material/` and `units_v2/`.

## Task

1. Write three small documents by hand, as version 2 would hold them: (a) a crystalliser or a cyclone with a particle size distribution in classes; (b) a polymerisation with segment amounts and the moments λ0 and λ2; (c) an electrolyte flash, for example CO2 in an aqueous amine or NaCl in water, on a conserved basis. Validate each against the schemas as they are,
   and, where it passes, try to compile its material part. Keep them under `docs/design/prototypes/fit/` with the script and its output.
2. Per document: what fits, what is refused and by which rule, and for each gap one of three: **additive** (can come later without touching an existing document), **additive with a reservation** (a name or a refusal to fix now), **breaking** (must change before 1.0).
3. Look beyond the document at the same question for: variable identity (`uid` paths), stream tables and results, units of amounts (kg-basis and segment-basis components next to mol), the ledger of conserved quantities, the replay bundle, and the external-unit contract of `wp/X27` (`docs/design/X27-external-models.md` section 4, read only): would a later solids stream break it?
4. For each breaking or reserved item: the smallest change now, its migration, its cost in work orders, and what happens if it is not made.

## Deliverable

`docs/roadmap/1.0-format-fit.md`, at most 200 lines, with a table of all items and a verdict per field: fits, fits with reservations, or does not fit. No ADR yet: say which ADRs would be amended.

## Report

200 to 300 words: the verdict per field, the breaking items, the cost, what you tried by running and what by reading only, and what only the user can decide.
