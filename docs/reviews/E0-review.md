# E0 review (LINE07-E0-review, design lane, reviewer)

Scope: `git diff dafaaa97..8d41ab21` on wp/E0; brief `docs/briefs/LINE07-E0-review.md`; design
`docs/derivations/PERF-P2-design.md` §10.3; decisions E0-1..E0-3 (`docs/PERF_DECISIONS.md` "E0"); evidence
`evidence/PERF/1feb7eb5c5e0/E0.md`. Read, not rerun: no test, timing or crash probe was run by the reviewer.

**Verdict: E0 review: 0 must-fix** (2 should-fix, 6 notes). The integrity guarantee holds; the lazy store is sound
single-threaded and correct (not optimal) multi-threaded.

## Q1 Integrity and thread safety

Holds. Content leaves `_PartStore` only after (a) the file's bytes equal the index's `file_sha256` (checked at open,
`legacy.py:705`, on bytes captured then and reused by the loader, so no re-read window; again at `legacy.py:737`),
(b) every (id, SHA) of the file equals the index (`legacy.py:741-743`), the whole list materialised before the first
`add` (`stack.py:91`), and (c) the object bytes hash to the SHA at every read (`store.py:_verified`). Index SHAs are
used only to pick a loader, never returned; `shas_for`, `objects`, `registrations`, `rights_rows`, `rebuild` load
every part first; a miss is answered "not held" only when no unverified part remains, and a part whose loader raised
stays in `_parts`, so a later miss retries and refuses again. The drift code reaches callers unchanged: the catch
sites (`records/lock.py:122`, `units_v2/binding.py:181`, `run/replay_v2.py:349`) filter `data_unavailable` only.
Lock order is `_filling` then `RecordStore._lock`, never reversed: no deadlock.

E0-1 accepted (ruling): the design's "a record whose bytes do not match fails at open, as today" assumed per-record
raw bytes; a legacy record's SHA is of its projection and needs the import, so the file is the right unit. What
narrows: under a stale index, a solve that reads only other files (or only project-store records) now runs where
it was refused. A stale index cannot leave CI (`tests/test_f3_legacy.py:293` runs `records_legacy_index.py --check`),
and record-level integrity is kept. Say in E0-1 that it amends §10.3's "at open" for the per-record check.

**S1 should-fix, `src/openflowsheet/records/stack.py:84-93`: no re-check after taking `_filling`.** Threads A and B
first-read records X and Y of the same file (two jobs in one process, both on x08). A imports x08 under the lock; B
found Y absent and `_parts` non-empty (`:97`) and waits. When A releases, Y is no longer in `_parts`, so B takes the
miss branch and imports all 7 other files (the eager cost E0 removed, about 0.4 s), and under a stale index B's read
of a valid Y is refused `legacy_record_drift(<another file>)`: which read is refused depends on the schedule
(LINE07 threads rule). Minimal fix: inside the lock, return when `not self._parts`, or when
`sha is not None and sha not in self._parts and RecordStore.object_bytes(self, sha) is not None`. Test: two threads
behind a barrier, `legacy.import_file` wrapped to sleep, assert only `benchmarks/x08/components.yaml` was imported.
No concurrency test exists today.

## Q2 libyaml vs the Python loader

No difference reaches the store. `CSafeLoader` is `CParser` + the same Python `SafeConstructor` and `Resolver` as
`SafeLoader`, so tag resolution and construction are shared code: timestamps, merge keys, duplicate keys (last wins
in both), `1e3` (a string under YAML 1.1 in both), `.inf`, `0755`, floats (Python `float()` in both) are identical.
The loaders differ only at reader/scanner level (error classes, messages and marks; U+FEFF mid-stream; some
non-printables; recursion depth). The population is right: the importer parses only bytes already hashed to one of
the 8 indexed files, and test A compares exactly those documents plus the profiles and the K04 policy. No user
record reaches the C loader (`normalize.loaded` stays Python).

- N1 note, `tests/test_e0_cold_start.py:71-81`: on a host whose PyYAML lacks libyaml, `yaml_load` falls back and the
  test compares the Python loader with itself, passing vacuously. Add `assert hasattr(yaml, "CSafeLoader")` (or a
  skip naming it) so such a CI leg is visible. The index writer (`scripts/records_legacy_index.py:54`) now pins
  libyaml's reading; test A iterates the index, so a new file is covered automatically on a libyaml host.
- N2 note (pre-existing, outside E0): `messages/catalogue.py:278` and `registry/discovery.py:304` already pass
  extension-supplied YAML (ADR 0076 I-14 `message_entries`) to the C loader; by E0-2's own measurement a deeply
  nested extension document kills the process (SIGSEGV) instead of being refused. Log as a follow-up.

## Q3 E0-2

Agree. PyYAML's Cython composer recurses on the C stack; the Python loader's `RecursionError` is the refusal the
F3 unbounded-input rule relies on, and a depth guard would change which documents are refused (design lane). Neither
cold solve calls `loaded`, so nothing is lost.

## Q4 E0-3

Sufficient under the pre-1.0 policy: a code-identity hash re-pinned with a reason (not a tolerance on a hash), the
source's output byte-equal (test A), replay still runs.

**S2 should-fix, `docs/PERF_DECISIONS.md` E0-3: the user-visible consequence and the alternative are misstated.**
A bundle recorded before E0 that used `legacy-yaml` now replays as `compatible_reproduction`, not `exact_replay`,
with an `extension_changed` reason (`run/replay_v2.py:266-270`, `:196-197`). Add that sentence. The stated
alternative ("keep `legacy.py` byte-identical and give up libyaml") also needs `available_parts` outside `legacy.py`;
`available_parts` alone moves the hash.

## Q5 Other behaviour changes

- N3 note, `studies/surrogate/conformal.py:179`: an ImportError from a broken `scipy.stats` moves from importing the
  module to the first `clopper_pearson_lower` with `hits > 0`, after a study's scoring work, and never surfaces on the
  `hits == 0` path. Thread-safe (import lock); scipy is a hard dependency imported at startup elsewhere, so only a
  partly broken install sees it. Accept.
- `run/compare.py:145-149`: same document (test A), Python fallback without libyaml. Accept.
- Timing of the drift refusal: from `StoreStack.layers()` to the read; same code, same catch sites (Q1).
- N4 note, performance: any D9 key lookup (`shas_for`) or a SHA neither layer holds loads every file once (about
  0.43 s with libyaml, 0.8 s before). F1/F5 do neither; flowsheets that name components by key pay it. As designed.
- N5 note, `records/stack.py:72-123`: `_PartStore` keeps the guarantee by overriding each read method; a read method
  added to `RecordStore` later would silently see a partial store. A guard test listing `RecordStore`'s public read
  methods against `_PartStore`'s overrides would pin it.
- N6 note, `records/importers/legacy.py:707`: a SHA indexed in two files maps silently to the later file, so a read
  of it skips the earlier file's check. None today (153 SHAs, 153 distinct, checked); an assert would keep it so.

## Not examined

`benchmarks/perf/e0_probe.py` internals, the raw timing samples and summaries, the E0-0 importtime table, and the
SIGSEGV claim (not reproduced). Suite and F0 results are taken from the evidence and the orchestrator's rerun.

E0 review: 0 must-fix
