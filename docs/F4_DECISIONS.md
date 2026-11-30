# F4 build decisions (ADR 0063; append-only)

## F4-WO1 (vocabulary `vocab-v1`, legacy adapters, the `vocab` validator)

- **DECISION F4-WO1-1** (D1 is silent on the following fields; no byte depends on them): `Psat` and
  `Tsat` have `index: none` (legacy names carry no component); `phase_specific` is false for `Psat`,
  `Tsat`, `h_ig`, `s_ig` and true for the rest; `derivatives` (max order) are T1 P1 n1 for `h s g v Z cp
  lnphi`, T1 for `Psat`, P1 for `Tsat`, T1 n1 for `h_ig`, T1 P1 n1 for `s_ig`; kinds of the items outside
  D1's table: `Z`, `lnphi` dimensionless, `Psat` pressure, `Tsat` temperature (same on every basis); `g`
  takes `h`'s kinds (the table's row). Alternative: other orders or indices. Reversible by: editing
  `methods/vocabulary.py` (nothing reads these fields yet).
- **DECISION F4-WO1-2:** the `vocab` token name of `lnphi[c]` is `lnphi` (the token grammar has no
  brackets); `vocab:lnphi_NH3` is `capability_unknown`.
- The three kinds D1 adds to ADR 0062 D1's table (`segment_molar_heat_capacity`, `segment_molar_volume`,
  `specific_heat_capacity`) were already in `units/__init__.py` and ADR 0062's table (F2); nothing to add.
- Two F1 tests that used `vocab:h` as the unknown example now use `vocab:lnK` (not a `vocab-v1` item).

## F4-WO2 (compose, delegating methods, identity; SL-05)

Commits a2bd71e3 (compose, description, lock view, `DELEGATE` in the adapters), 1de2c5cf (the four
descriptors, `registry/builtin/methods.json`), 7fed783d (tests), 4c13eac1 (wheel probe).

- **DECISION F4-WO2-1** (D2 and M2 (i) disagree on four `describe()` fields): D2 fixes
  `state_definition = evaluation-state-v1`, `phases = ()`, `flashes = ("TP",)` and makes
  `provider_id` the method id; M2 (i) asks every field but shifts and identity hashes to equal the
  legacy provider's. Read: D2's fixed fields hold D2's values, every other field equals the legacy
  provider's (asserted per field, `tests/f4/test_compose.py`). Alternative: legacy values for
  them. Reversible by: editing `compose()`'s `replace(...)`. Question for the reviewer.
- **DECISION F4-WO2-2** (implementation sets narrow): `methods/compose.py` and `lock_view.py`
  import nothing from `records` or `registry` beyond `registry.tokens` and `registry.selfhash`
  (and `registry.descriptor` under `TYPE_CHECKING`, which the AST scan counts). D2's file rule
  (`legacy_path_for`'s) is applied to the lock's SHAs and the committed `records/legacy_index.json`
  without recomputing a SHA; a test holds it equal to `legacy_path_for`. A method's factory is its
  adapter module's `DELEGATE`, so ADR 0060 D3's closure of the factory module holds the adapter,
  `compose.py`'s closure and the delegated legacy module; the generator joins the legacy D6 set.
  Sets: 16 (pr-c1, iapws95), 18 (wilson), 25 (coolprop) modules. Alternative: import
  `legacy_views` (the closure grows by about 25 modules: registry, records, messages). Reversible
  by: importing it and regenerating.
- **DECISION F4-WO2-3** (convention is F4-WO3): `reference_convention` and
  `describe_method().convention` are the delegate's native convention; `shifts`, `bridges`,
  `boundary_records` empty.
- **DECISION F4-WO2-4:** each substream component's lock id must equal the delegate's component
  id (else `records_not_delegable`): the frozen results key `lnphi_<c>`, `n_<c>` and `k_values` by
  id, and renaming them is not "the legacy provider unchanged". A composed result is the
  delegate's with `provider_id` the method id.
- **DECISION F4-WO2-5** (D3, D5 at WO2): routing is per item (`vocab` tokens carry no phase);
  `compose` takes the method set's `assign` as an optional keyword (D2's signature is silent); an
  item routed to an add-on source is `construct_unavailable(property_source:<id>, X17)`; non-empty
  `method_options` of a delegating method is `construct_unavailable(method_options:<id>, F4)`; an
  `assign` naming an item or source that does not provide it is a `ValueError`. The revision
  schema's `MethodSet` (`sources?`, `assign?`) is not added here (no WO2 file is a schema; the
  work order that compiles method sets adds it).
- **DECISION F4-WO2-6** (payload values D2 does not fix): `family` cubic / gamma-phi / helmholtz;
  `required_fields` `["identity"]` (`["formation", "identity"]` for iapws95, D2's words);
  `phase_models` LIQUID, VAPOR (support: the substream; `fluid_model` derived: `single` iff a FLUID
  model); `vocabulary {version: vocab-v1, items}`; `derivative_orders {T: 1, P: 1, n: 1}`;
  `attributes_read []`; `convention_capability {native: <legacy convention>}`; `domain_rules
  {domain: delegate}`; `provides vocab:<item>:1`; status `implemented`; `pip_extra` the legacy's.
  No `property_method` v2 payload schema is installed (the kind stays `preview`).
- **DECISION F4-WO2-7:** `records_not_delegable` and `source_conflict` are raised as `Coded`
  but not yet catalogued (ADR 0063's work order 6, close-out, owns the catalogue).
- **Observation (for the reviewer):** `s05`'s water record carries no InChIKey (only `l01`'s H2O
  does), so D2's iapws95 rule as written refuses the record the legacy IAPWS-95 basis names; the
  tests compose it on `l01`'s H2O.
- **I8 registration (F4-WO2):** the built-in tables gain `methods.json` (4 `property_method`
  descriptors; 57 descriptors in 4 tables -> 61 in 5). `registry_sha256` (E-F1-5,
  `tests/fixtures/registry/builtin-sha256.txt`) `1b7db34e39229654a2155069f505267d4d42f687b67de18aaec8f6c2422362e5`
  -> `faa8bdca3c68ad60ec9db9fe2729509a2d40ef2e1019d7706389ab24ae8badea`; `tables.sha256` gains the
  `methods` line, the other four unchanged. The served tool-list digests do not move
  (`tests/test_t08_w2_surface_digest.py` 15 passed unchanged). F1 tests that enumerate the tables
  register the new one: `test_f1_builtin_identity.py` (the table set, `prevalidated`),
  `test_f1_legacy_builtins.py` (61 in 5; the composed ids beside the legacy part),
  `test_f1_discovery.py` (a composed method's factory is its adapter's `DELEGATE`).
- **F4-WO2-7 reversed (same work order):** E-F1-10 and E-F3-11 require every code a source file
  raises to have a complete catalogue entry, so `records_not_delegable` and `source_conflict` are
  catalogued now (`messages/catalogue/refusals.yaml`, beside `construct_unavailable`). Catalogue
  digest `430780d5bb11d8801710034af6df5b689b00c2cf717a9d13ea07a1ce202607ce` ->
  `8708044781f727f312194e4b3d454a8a179b92e23490987422671583cb0e0d60`.
- G20 (`tests/test_t07_global_state.py`): `compose.py` holds no module cache (the legacy index is
  read per composition), so no allowlist entry. That edit moves the four composed methods'
  `self_sha256`: `registry_sha256` `faa8bdca…` -> `bd1784655943608b017f7c37e03b68052da809ed7f95397092a90a41ed763283`
  (the WO2 end state; from `1b7db34e…` at WO1).
- **I8, application-result fixtures:** `scripts/t07_schema_fixtures.py --write` regenerates six
  (R-015, real responses): two `message_entry` (the catalogue digest) and four
  `capability_page`/`capability_descriptor` fixtures, whose "first property method" is now
  `composed.coolprop-heos-v1` (registry order sorts `composed.*` first) instead of
  `coolprop-heos-v1`. Served tool-list digests: unchanged.
- `docs-site/messages/refusals.md` regenerated (`scripts/doc_pages.py`) for the two entries.
- **WO2 acceptance, measured at 1890324f (docs page after):** (1) `tests/f4/test_compose.py` 26
  passed. (2) `tests/f4/test_m2_bitwise.py`: M6's 8 requests, widened, 32 results, 606 floats
  bitwise (coolprop 103, iapws95 104, pr-c1 207, wilson 192). (3) `tests/f4/test_point_check.py`:
  fresh compositions at the solved states of C1-FLASH-F1-M02-v1, GP-C1, TH-C1, TH-C2: 4125
  solver-side results, all `ok`, 13959 floats bitwise. (4) `grep -rln _implementation_sha256 src/`:
  the seven legacy provider files (`thermo/{coolprop_heos,iapws95,pr_c1,pr_lib,syn001,wilson_ig,
  wilson_ig_v2}.py`); F0 PASS 9/9 at 1de2c5cf (first descriptor commit) and at 1890324f. (5)
  `wheel_data_check.py --f1-f3` at 1890324f: 5/5 PASS, `composed.iapws95-v1` descriptor
  `d6ed17d7…ade1ec8`, self `2a17f28e…09ebb0a1` equal in wheel and checkout. (6) surface suites,
  F1/F2/F3, f4, msg, rel_wheel: 3833 passed, 3 failed (the message docs page, regenerated after).
