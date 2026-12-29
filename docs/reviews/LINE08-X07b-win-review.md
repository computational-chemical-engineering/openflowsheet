# Review of wp/X07b-WIN at c93d34de0: the C1 reactor on four platforms

Design lane, `reviewer`, 2026-12-28; brief `docs/briefs/LINE08-X07B-WIN-REVIEW.md`. Runs on Linux x86-64 only, in a clone and in a copy of the reactor environment (`~/.cache/line07/x07bwinrev.YLqy`; the scripts are kept, the copy is not); the user's environment was read, not changed.
Grades: **run** (executed for this review), **read** (in the code or a record), **recalled** (from memory, not checked).

**Verdict: the launcher is sound, and the numbers are what the texts say they are. The package may merge after M1 and a green CI run.** Do S1 before M1: M1's gate E1 is the first run of S1's comparison on Windows and macOS, and a later change of `env.py` would ask for another dispatch.

## Must-fix

**M1. No gate has run at the merge head, and the design and the ADR ask for that.** Design section 5: "A platform is **measured** when, at the merge head, the CI job of section 7 passes on it"; ADR 0033 Amendment 1, D2 (c): "a platform is registered when gates K1 to K5 ... pass on it at the merge head".
The gates ran at a0843ec40. `REGISTERED_PLATFORM_IDS`, L15, L44, the two axes and the changelog say registered and measured already. The criterion was written before the run, so the words are not to be bent to the run. *Smallest fix:* after the repairs, `gh workflow run ci.yml -f reactor=all` at the final head;
commit its three records and replace "at commit a0843ec40" in L44. Later commits that touch no file the gates read need no other one. I expect the same numbers (question 1).

## Should-fix

**S1. `env verify` and the handshake accept an environment whose installed code was changed, and the result is recorded under the pinned identity** (`adapters/pymrm/env.py:338-389`). Run: in the copy, one line of `site-packages/pymrm/convect.py` changed (the `upwind` limiter returns 5% of `minmod`):

| | sound | changed |
| --- | --- | --- |
| `env.verify` (the builder's variant) | verified | **verified** |
| fingerprint of v4's handshake | `1d6be1c0...` | `1d6be1c0...` |
| experiment key, inlet 673.15 K | `479eb5e9...` | `479eb5e9...` |
| status | completed | **completed** |
| T_out; NH3 flow | 757.3353 K; 7.45176e-4 mol/s | 757.3893 K; 7.44851e-4 mol/s (4.4e-4 relative, 440 times R3's bound) |

With the sound run's store, the changed environment got the sound run's cached result; so a wrong result stored first would also be served to a sound environment. L44 says that files are not compared. It does not say that such a result is recorded and cached as the pinned one, and the axis `external_execution` says "verified code identity".
Older than this package, and by the precedent of the Ipopt part (its S2, the same gap, repaired) not a must-fix. On Windows the read-only attribute of a directory does not stop new files (design 3.3), so the gap is wider on the platform this package adds.
*Smallest right fix:* `env.verify` compares each installed file with the SHA-256 in its distribution's `RECORD` (`importlib.metadata`, about ten lines, a missing file included); `build` ends with `verify` already. Run on the copy: 17,599 files with a hash, none differ in the sound environment, the one is named in the changed one, 1.5 s. It closes X07B-9-8.
It does not see a file that no `RECORD` lists (a `.pth`) or a change after `verify`: the handshake is in `child.py`, whose bytes are pinned. So L44 keeps a sentence: "`env verify` compares each installed file with the hash its package recorded; the handshake of a job compares names and versions only".

**S2. A committed record that misses its gates passes every test, and its name registers the platform.** `tests/test_m02_reactor_platform.py:42-60` checks that `record["gates"]` is what `gates.gates` computes, not that a gate is met; only the Linux x86-64 record is asked for `met`. The registration test compares file names with `REGISTERED_PLATFORM_IDS`.
Run: the Windows record with a build exit of 1, one refused point and one flow 1% off (E1, R1 and R3 `false`): this module with the envelope and harvest suites 91 passed; `test_evidence_manifests.py` 973 passed, though the manifest pins that file's SHA-256. The four records as committed do meet every gate (read).
*Fix:* `assert all(gate["met"] is True for gate in record["gates"].values())` in `test_a_record_is_a_measurement_of_the_registered_variant`.

**S3. "Every library of the environment imports" is not what was measured** (`install.md:82`). The record's `probe` imports eight modules (numpy, two of scipy, pandas, numba, pymrm, reactor, `reactor.paper.runner`); the lock pins 85 packages. *Fix:* "the libraries the reactor uses import (numpy, scipy, pandas, numba, pymrm)".

**S4. L15 says more than section 5 allows.** "agrees there, and on Linux aarch64, with the stored Linux x86-64 record within 1e-6" names neither the ten points nor the runners; the permitted sentence has both. *Fix:* "within 1e-6 at the ten points of L44, on GitHub runners".

**S5. The texts for users do not say what is weaker on Windows.** ADR 0033 Amendment 1 cites blueprint 11.3 ("profiles state their real guarantees"), and design 3.3 lists them. Searched `docs-site/` for "signal", "137" and "grace" beside child, external, attempt or kill, and read L44, L45 and the axis: nothing. *Fix:* one sentence in L45: on Windows a child is ended
at once, without a grace step, and its record has exit code 137 and no signal, so a kill by another program cannot be told from an exit; a read-only environment still takes new files.

**S6. Four tests can fail on a slow runner for time alone.** Question 6 has the bounds.

## Notes

- **N1.** `child_process.py`, `send`: the request is written before the first look at the clock. A child that hangs before it reads, with a request larger than the pipe's buffer, holds the launcher without deadline or cancel. Run on Linux, a child that sleeps 12 s, `timeout_s` 1.0: 60 kB `timed_out` after 1.01 s; 100 kB returned after 12.03 s, no cancel check called.
  Unreachable today: the longest request of v1 to v4 is 1,814, 1,814, 2,378 and 3,903 bytes. On Windows the default buffer is 4,096 bytes (recalled, not run), which leaves v4 193 bytes. *Fix:* a test that each registered variant's longest request is under 4,096 bytes; a longer one then needs a writing thread.
- **N2.** "Ten points" are ten runs at five inlets: six of them are the inlet at 673.15 K (three direct, one through the boundary, two repeats; stored outlets within 1.8e-8 of each other). The words are section 5's, so they are allowed; "ten runs at five inlets" would tell a user more.
- **N3.** R3's temperature term has no test: with `pairs.append((outlet["temperature"], ...))` removed from `reactor_platform_gates.relative`, 45 of 45 pass (run). One more row in `REFUSED`: T_out 2e-6 away.
- **N4.** The pointer line in ADR 0033 leaves out "at the merge head" and the best-effort macOS of the sentence it points to. Harmless once M1 is done.
- **N5.** X07B-7-10 ends "an orphaned worker runs on to the end of its job there", which is no longer so at this head (question 2). Add "closed by X07B-11".
- **N6.** `env verify` compares Python's version with the environment's own manifest, not with the variant's pin, so an environment built with `--allow-python-mismatch` verifies. The fingerprint holds the version, so its experiment key differs. Read; older than this package.

## The questions

**1. One more dispatch at the final head (M1). The numbers themselves carry over.** The gate script imports three files that changed since a0843ec40 (run, `sys.modules` after a point): `reactor_platform.py`, `launcher.py` and `compile/structure_v2.py`, whose change is one name in a list; K3 adds `worker.py`. Nothing of `phase/`, `methods/` or `verify/` is imported.
The child, the bootstrap (same SHA-256 as in the Windows record), the lock, the variants, `child_process.py`, `env.py` and `_platform.py` have no diff. The new condition of the refusal asks `platform_id()`, which gave `windows-x86_64` in the dispatch's own process (its record's `facts`).
At this head on Linux x86-64 the point at 673.15 K equals the committed record bit for bit (run). The push CI will run the kill-chain module once on each leg; E1, E2 and R1 to R4 run nowhere but in the job `reactor`.

**2. No way out was found that leaves a process alive or reports an exit that did not happen.** Read, for each exit of `launch`:

| Way out | Windows | POSIX |
| --- | --- | --- |
| timeout, cancel, an error in `on_spawn` or `check` | the attempt's job is terminated, then reaped; if that call fails, `close` closes the job, which kills | TERM, KILL, reaped in `finally` |
| launcher or worker killed | the only handles of both jobs close; measured 0.005 to 0.012 s | the lifeline, exit 70 |
| the system refuses the job | the redirector is killed and its own job ends the interpreter (probe: 0.005 s); then the lifeline; `spawn_failed`. Never run on Windows with a refusal; the test runs there first in the package's CI | not applicable |
| killed between spawn and assignment | the worker's job; outside a worker the pipe closes, and the child reads an end of file in place of its request | the same end of file |
| the child ends by itself at that moment | its own exit is read (`poll` after the refusal) | the same |

One hole, not reachable today: N1. The known findings: X07B-7-2 (a) is closed. X07B-7-2 (b) and X07B-7-10 are **repaired at this head**, by X07B-11, which came with `main`: `worker.py`, `_owner_watch`, asks the parent's handle on Windows, every 0.2 s while a child runs (read; I did not look up its Windows test in X07b's CI). So no text for users is needed; the decisions file needs N5.

**3. Stating it is not enough; the comparison with `RECORD` is the smallest right fix (S1).** Yes, a result can be recorded from an environment that is not the pinned one. A missing library alone does no harm: the handshake or the solve crashes (X07B-9-7). A changed file is silent. X07B-9-10 (one variant verifies) refuses too much, never too little; L44 and the install page state it, enough.
Another export or database gives another fingerprint (`child.py`, `fingerprint`), so another key.

**4. Texts.** About 85 statements in L15, L44, the two axes, the new section and the two bullets of the install page, the changelog entry, the ADR's pointer line and the manifest; I checked 78 against the records, the junit files, the code, the design or the decisions file. Not as the original says: S3, S4, N4, and "verified code identity" (S1). Missing: S5. Imprecise: N2.
Right, among others: 2.6e-8 and every R3, E2 and K number of the manifest but those of run 51950670749; the two Windows processors and their other keys; 234 characters (the record's `of_a_long_user_name`); the hashes of the four records, of the first Windows run, of the design note and of the lock.
Not decided (7): the command and the K row of run 51950670749 (I found its artifact in no folder named here, only the decisions file has the numbers), class R3 of ADR 0034 D6, and the four command rows of local runs, whose logs I did not open.

**5. X07B-9b-3 is right, and the sentence can stay in L44.** `child.py:229-233` hashes the text, `:709` writes it to `sys.stderr`, and CPython's text streams write CRLF on Windows (recalled). Nothing in `src/`, `scripts/` or `web/` compares the two (searched `traceback_sha256` in py, js, ts, json, yaml and md); one test compares it with the stored file,
`test_r251_an_exception_inside_the_model_*` (`test_m02_experiments.py:264`), and it turns CRLF into LF first; another compares it with a captured stream. It would pass with LF too, so it will not measure the finding: assert on Windows that the raw file holds CRLF, and "(read in the code, not measured)" can go. Better words for a user: "hash the file with LF line ends to compare".

**6. The tests test, with two gaps (S2, N3).** Faults planted in the clone, base 99 passed in the three modules:

| Fault | Fails |
| --- | --- |
| the child in a process group of its own | `test_g3d`, `test_g3e` |
| a child whose job is refused is left alive | `test_a_child_without_its_job_*`, and K5's fixture finds the survivor |
| the attempt's job never closed | `test_the_bootstrap_runs_the_child_unchanged`, `test_a_timeout_ends_the_job_without_a_grace`, both skipped on Windows; there no test would see it (read) |
| the cancel check never called | `test_g3a` twice |
| the refusal removed | `test_only_an_unregistered_windows_is_refused[ARM64]` |
| the bootstrap leaves descriptor 0 on the pipe | none on Linux; K1 on Windows is the only judge, as the design says |
| R3 without the temperature | none (N3) |
| a committed record with three gates missed | none (S2) |

**Slow runners.** The synthetic child started 0.7 s late: all pass. 1.1 s late: `test_g3c`, `test_g3f` and `test_k2` fail (run, Linux). By likelihood on Windows:
- `test_g3d_*`, lower bound 0.45 s, seen 0.470 s on Windows: the clock starts after `cancel_job` returns, the grace inside it. Take a time before the call too: at least `GRACE_S` from there, at most `GRACE_S + 1.0` from the return.
- `test_a_cancel_during_the_evaluation_*` (`test_m02_experiments.py:373`): the timer of 1.5 s holds a whole handshake. Cancel when `request.json` exists and the attempt's `child.stderr` has been opened, with 30 s of patience; no bound on time.
- `test_k2_*`: the child must write its pid within its timeout of 1.0 s. A timeout of 5.0 s and a wall time of 5.0 to 7.5 s keep K2's margin of 2.5 s; `test_g3b` keeps the 1.0 s.
- `test_g3f_*`: 3.0 s from the spawn leaves 1.0 s for the start. 2.0 to 7.0 s; the child's limit is 30 s.
- `test_g3c_*` on macOS: 2.24 s seen, bound 2.5 s, of which 2.2 s are the grace and one poll. 3.5 s still tells one grace from two.

**Not examined:** `reactor_platform_env.py`, `reactor_probe.py` and `polling_child.py` beyond their output; the 36 external-child tests one by one; the merge's conflict resolutions; the documentation site's build; anything on a real Windows, macOS or aarch64.
