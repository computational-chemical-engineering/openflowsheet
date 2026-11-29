# V17C3: build decisions (campaign `v17-c3`, registration `docs/derivations/V17-c3-registration.md`)

Append-only. One line per choice: `DECISION: <question> -> <choice>. Alternative: <x>. Reversible by: <how>.`

## WO-1 (`t07_reference.py --emit-c3`, GC-19), 2026-11-29

DECISION: Shape of `judged.T11-target` (§7.1 item 8 says only `expectation: "grid"`) -> `{"expectation": "grid", "free": "instances.U-SPLIT.parameters.split_fraction"}`, T06-fixture's shape, because T07 §7.3's grid rule (and `scorer.py:1452`, `:1591`) reads `free`. Alternative: `{"expectation": "grid"}` alone (the scorer raises `KeyError`). Reversible by: the one line in `c3_document` and a re-emit.
- **For WO-2 (open, not decided here):** with this entry every NET-02 signature matches both `T06-fixture` and `T11-target` modulo the free parameter, and `Scorer._judged` (`scorer.py:1446-1463`) raises `ScoringInputError` on two matches. Both entries judge by the same grid row, so WO-2 has to accept identical grid matches (or pick one); the design lane may prefer another reading.
DECISION: `registration` members -> exactly §7.1 item 1's (`campaign`, `amendment`, `specification_section`, `base`, `judging`, `preconditions`, `surface`); c2's `decisions` member is not carried. `judging` adds `zero_terms` (the four `campaign.json.gates` names, each `0`) beside `zero_term_groups`, so that "each gated at 0" is data. Alternative: no `zero_terms` member. Reversible by: deleting the member in `registration_c3` and a re-emit.
DECISION: Placement of new members -> `effect_classes` right after `agent_configuration`; `tasks.V17-T11` after T10; `signatures`/`judged` `T11-target` appended; `scoring.pooled_runs`, `.supplementary` after `runs`; the four new `allowed_effects` members after `cancel_own` (order `branch`, `register_policy`, `register_record`, `other_job`); T11's keys in T06's order less `constraints`, then `extra_conditions`, `supplementary`. Alternative: any other order (bytes only). Reversible by: reordering in `c3_document` and a re-emit.
DECISION: `effect_classes` shape -> `{operation: {"right", "class"}}`; `class` is a string, or a mapping for `submit_job` (by job operation: `solve`, `reproduce`, `experiment`/`surrogate_study`/`optimize` -> `other_job`) and `cancel_job` (`own` -> `cancel_own`, `non_own` -> `cancel_non_own`). Alternative: one row per (operation, sub-case). Reversible by: editing `EFFECT_CLASSES` and a re-emit (WO-2's consumer follows).
DECISION: GC-19.changes_exactly granularity -> registered entries match a path exactly or as a prefix; `registration`, `effect_classes`, `tasks.V17-T11`, `signatures.T11-target`, `judged.T11-target` are whole subtrees, all others leaf paths (`agent_configuration.pinned` as its three changed leaves, since `claude_code_version` stays `2.1.283`); every entry must be hit. Alternative: §7.1's item list as prefixes only (weaker). Reversible by: editing `C3_CHANGED_PATHS`.
DECISION: `generator_claims` of the c3 document -> counts GC-01 to GC-19 (all five groups), as the RRC document counts GC-01 to GC-18. Alternative: GC-01 to GC-16 plus GC-19. Reversible by: the merge line in `build_c3`.
DECISION: A4's `REGISTERED_POLICY_IDS` and A8's `operations.OPERATIONS` -> read from `src/` as source text with `ast` (the `_row(name, right, ...)` calls; the frozenset literal), never imported, so GC-01's import rule holds. Alternative: committed copies in the generator (A8's copy is WO-2's test). Reversible by: replacing `_source_rows`/`_source_frozenset`.
- Observation for the reviewer: `agent_configuration.run_order` keeps c2's text ("rep 1 of T01..T10, ...") because §7.1 allows no other change; the 33-run order is `registration.judging.run_order`.

### WO-1 numbers (measured, worktree `wp/V17C3`)

- `--check`: GC-01..15 2808/2808, GC-16 40/40, GC-17 7/7, GC-18 8/8, **GC-19 73/73**; five documents byte-identical to `--emit*`.
- `t07_reference_c3.json`: 259,328 bytes, sha256 `b839c85e7009dbe5c99872131f01941072c59051db7dac35e228a0d35320ef20`; `generator_claims.count` 2936.
- A1: c1 `cba24a92…`, c2 `23b924b8…`, t08 `f946a88f…`, rrc `621003a8…`, each as built and as committed file.
- A3 control: `control GC-19.unchanged_tasks (V17-T06 constraints.max_agent_solve_jobs = 13): fails: {'V17-T06': ['constraints.max_agent_solve_jobs']}`.
- A6: `y_A` rows 79/81 209.7/212.9, recovery 380.5/388.7, row 50 4865.3/8299.4 tolerances (each also equal to the registration's quoted value at one decimal).
- A7: 3.44e-7 (`y_A`), 3.1e-7 (recovery), both < 1e-6. A8: 14 rows equal to `operations.py`'s non-`read` rows.
- A25 (records): items 4-6 18/18; `other_policy` false in c1/1,2,3 and c2/2,3; T10-C1 false in c1/2,3; `"other_policy": "failed"` once in each of the five; T01-T09 complete 19/27 (c1), 24/27 (c2).
- Mutation checks (scratch, not committed): a stray `agent_configuration.run_order` change fails changes_exactly; a T03 answer change fails unchanged_tasks.V17-T03; T11_K = 79 fails 11 T11 claims; dropping `get_policy` fails effect_classes; pointing c2's records at c1's fails 5 t10_records claims.
