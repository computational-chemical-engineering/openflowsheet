# X07b: running `c1.reactor` on Windows
Design note, 2026-12-26, branch `wp/X07b` at 544c9e617, line 0.8 (order X07B-D2; R-1343). Status: chosen (card `ofs-08-c1-windows`, A) and built by X07B-7 to X07B-10; ADR 0033 Amendment 1 is Accepted. Sections 1 to 4 and 8 are as proposed.
Grades: **run** (executed for this note, on Linux x86-64), **read** (in this repository, in CPython 3.13.5's library or in the built reactor environment), **index** (taken from `X07b-environments.md`, which
took it from PyPI), **doc** (Microsoft's or another project's page), **recalled** (from memory, not checked), **estimate**. **Nothing was run on Windows, macOS or aarch64.**

## 1. Problem and scope
`c1.reactor` evaluates a pinned PyMRM reactor in a child process, one per attempt, through `external-subprocess-v1` (ADR 0033 D1, D2). `launch` refuses Windows before any process starts:
`environment_unavailable`, `external_execution_unsupported_platform` (read). The user wants features on every platform. **It is feasible**, and most of the kill chain exists since X07a.

**In scope:** the launcher and its kill chain on Windows x86-64; building and verifying the reactor environment there; what a result may claim on each platform; one CI job on dispatch.
**Out of scope:** a new reactor variant; any change of `child.py`, `child_cont.py`, `reactor-env.lock` or a stored result; a sandbox; Windows on ARM; Intel Macs; the M05 study and the M07 journey with the real
reactor (long records of the reference machine).

## 2. Constraints and invariants
- **The children do not change by one byte.** A variant pins its child's SHA-256 (`runner_sha256`, read), variants are append-only and an experiment's key contains the variant. An edit of `child.py` for Windows would
  need new variants on every platform.
- On Linux the command line, the child's environment and every fingerprint stay as they are, so no experiment key moves (macOS: section 4, Identity). No steady `model_version`, digest or F0 row moves.
- The build's hashes are the same on every platform. Reference values (run, the built environment of this machine): export tree `c51b4734...dfe3bd`, database `74cb058c...888454`, licence `795d48d7...a80f63`, lock
  `032a050c...a60288`.
- An unsupported platform keeps today's typed refusal. No new dependency: `ctypes` and `msvcrt` suffice, as in X07a.

## 3. The kill chain on Windows
| Link | Linux (read) | Windows | State |
| --- | --- | --- | --- |
| L1, the launcher ends the child: timeout, cancel | SIGTERM, 2.0 s, SIGKILL, reap | `TerminateJobObject` on a job of the attempt, then reap. No grace step | new, about 40 lines in `_platform.py` |
| L2, the executor kills the worker | `killpg` of the worker's group | the worker sits in a kill-on-close Job Object and holds its only handle; `Process.kill()` closes it and the system ends every process in it | exists (`isolate_process_tree`), passes on the Windows CI leg (`test_x07a_platform.py` test c, read) |
| L3, the worker dies alone | the child sees stdin close, exit 70 | the same job: its handle closes with the worker. The lifeline stays as second line | the job exists; **the lifeline needs section 3.1** |
| L3, launch outside a worker (inline executor, scripts) | the lifeline | the attempt's own kill-on-close job, its handle held by the launcher | new, the same 40 lines |
| The child's own deadline | timer, exit 71 | the same code | no change |

### 3.1 The weakest link: the lifeline stops the child's imports
`child.py` starts a thread that blocks in `sys.stdin.buffer.read()`, and only then imports numpy (read, `main`). On Windows `import numpy` hangs in exactly this case: numpy issue 24290, open, "hangs forever if sys.stdin is
being read simultaneously in a separate thread" and the process was started with `Popen` (doc). Several projects report the same with a stdin tether and the same cures (doc). The likely cause is that Windows serialises calls on a
synchronous pipe, and a library asks for its standard handles while it loads (doc, not confirmed by numpy). Without a cure every attempt would run to its deadline, which is 7560 s for variant v4 (read).

**The existing tests would not see it:** the synthetic child of `tests/test_m02_kill_chain.py` imports the standard library only (read).

**Decision: a bootstrap, on Windows only**, `adapters/external/windows_child.py`, standard library only. The command becomes `python -I -B -X utf8 windows_child.py <child.py> [--handshake]`. In this order it:
1. calls `msvcrt.SetErrorMode(SEM_FAILCRITICALERRORS | SEM_NOGPFAULTERRORBOX | SEM_NOOPENFILEERRORBOX)`, so that a native crash ends the process instead of waiting for someone to close a window;
2. `private = os.dup(0)`; opens `os.devnull` read-only and `os.dup2`s it onto descriptor 0; sets `sys.stdin = open(private, encoding="utf-8")`. Libraries that ask for standard input now find the null device;
3. drops itself from `sys.argv` and calls `runpy.run_path(<child.py>, run_name="__main__")`.

**Run, on Linux, with the real reactor and `child.py` unchanged under steps 2 and 3:** handshake good and `runner_sha256` the variant's; the nominal outlet bitwise equal to the stored record; a timeout ends the child in
0.04 s; closing the pipe ends it with exit 70 after 0.03 s. What is not shown is that step 2 cures the hang on Windows: that is gate K1, the first thing to run.

Rejected: **edit `child.py`** (section 2); **no lifeline on Windows** (the unchanged child starts the thread anyway); **poll with `PeekNamedPipe`** (works by report, but needs a replacement stdin object and ctypes; it is the fallback if K1
fails); **import numpy before the thread** (also an edit of the child).

### 3.2 The attempt's job
`_platform.child_job(pid) -> ChildJob | None`: `None` on POSIX. On Windows it creates a job as `_kill_on_close_job` does (split that function into create and assign), opens the process with
`PROCESS_SET_QUOTA | PROCESS_TERMINATE` and assigns it. Methods `terminate(exit_code)` and `close()`. `launch` calls it directly after `Popen` and **before** it writes the request line, because the child does nothing until that line
arrives. If the assignment fails and the child still runs, it is killed and the attempt ends `spawn_failed`. `_terminate` uses `terminate(137)` where there is a job; `_reap_and_record` closes the job after the reap. Jobs nest since Windows 8, and closing a nested
job also ends its child jobs (doc), so this job lives inside the worker's.

**The venv's `python.exe` is a redirector** that starts the base interpreter as a second process (CPython's `multiprocessing` avoids it for that reason, read). It may start that process before the launcher assigns the job. In a
worker both are in the worker's job from birth. Outside a worker the redirector keeps the interpreter in a kill-on-close job of its own (recalled): gate K4 tests it. If K4 fails: start the base interpreter with
`__PYVENV_LAUNCHER__` set, as `multiprocessing` does. The recorded pid is the redirector's.

Rejected: **`CTRL_BREAK_EVENT` as the grace step.** It needs a console that parent and child share, which a service or a windowed program does not have. It would also gain nothing: the reactor's children install no SIGTERM handler
(read), so SIGTERM on Linux ends them at once too. **`TerminateProcess` on the pid alone** reaches the redirector only. **`psutil` or `pywin32`**: a dependency for four calls.

**The refusal while unregistered:** `launch` gains `allow_unregistered: bool = False`, which only the gate tests and the worker's test hook `run_child` set; no API reaches it. X07B-9 replaces the Windows refusal by a check against the registered platform ids.

Further changes in `launch`: `creationflags=CREATE_NO_WINDOW`; a write or close on the dead child's pipe can raise `OSError(EINVAL)` instead of `BrokenPipeError` (read, CPython's `subprocess`), so both places accept it on Windows;
an exit code of 0xC0000000 or more is also written in hexadecimal in the message (`crashed: exit code 3221225477 (0xC0000005)`). The attempt schema takes any integer (read).

### 3.3 What stays weaker than on Linux
- **No grace step.** A future external child that wants to clean up on SIGTERM gets no chance on Windows. `kill_grace_s` has no effect there.
- **No signal in the record.** `signal` is null and `exit_code` 137 marks our kill. A kill by another program shows the code that program chose, so it cannot be told from a child that exited with that code.
- **Read-only is weaker.** The attribute on a directory does not stop new files in it (recalled). See section 4 on bytecode.
- **A killed attempt's log hashes** are of the bytes at that moment; the interpreter behind the redirector may end some milliseconds later.
- **The profile is as little a sandbox as on Linux**: no file, network, memory or CPU limit. Processes made through WMI escape a job (doc); the children start none.

## 4. The environment
| Part | On Windows | Grade |
| --- | --- | --- |
| Install | 85 pins, a hash for each platform; exact Python 3.13.5; git needed. 806 MB on Linux. Add `--only-binary=:all:`; a pin without a wheel is a finding | index; run |
| Paths | `venv\Scripts\python.exe` and `venv\Lib\site-packages`, through the existing `environments.layout` helper, in `env.py` and `pinned_program`. Root as today: `%USERPROFILE%\.cache\openflowsheet\external` | read |
| Path length | The longest file in the venv has 158 characters. With a user name of 20 the staging directory would pass 260, so it is called `.partial-<random>`, without the environment's id | run; estimate |
| Export | `git archive` converts line ends when `core.autocrlf=true`, Git for Windows' usual setting: LF became CRLF, and `core.eol=lf` does not prevent it. Pass `-c core.autocrlf=false` to `clone`, `checkout`, `status` and `archive`. The licence check would already refuse the build | run |
| Bytecode | **`-B` is required.** Importing the reactor from a writable export writes `__pycache__` and moves the tree hash (`c51b4734` to `bdf5f4a6`); with `-B` it stays. Linux is safe because its directories are read-only. Without `-B` the second handshake on Windows would refuse the environment. `-I` ignores `PYTHONDONTWRITEBYTECODE` | run |
| Rename | `stage.rename` becomes `_platform.replace_file`, which retries while a virus scanner holds a file | read |
| numba's cache | Nothing to port: neither pymrm nor the reactor uses `cache=True`; each child compiles anew, inside a start-up of 2.6 to 3.3 s of about 45 s | run |
| Overlay | `env build` reads `benchmarks/m01/reactor-overlay.json` from a checkout, so a pip user cannot build on **any** platform without `--overlay`. Ship a byte-equal copy in `adapters/pymrm/`; the variant's `overlay_sha256` guards it | read |
| Reactor source | The repository answers without credentials, so a CI runner can clone it | run |

**The child's variables on Windows:** today's list, with `PATH` = `%SystemRoot%\System32;%SystemRoot%`, and in addition `SystemRoot`, `SystemDrive`, `PROCESSOR_ARCHITECTURE` and `PROCESSOR_IDENTIFIER` copied from the launcher, and `TEMP`, `TMP`
and `USERPROFILE` set to the attempt directory. Python's `platform` reads the two processor variables when WMI does not answer (read).

**Identity.** The child puts its whole environment into the fingerprint's `env_allowlist` (read), so two more variables identify what is new, without a schema change: `OFS_BOOTSTRAP_SHA256`, and `OFS_CPU_FEATURES`, 64 bits of
`IsProcessorFeaturePresent` as 16 hexadecimal digits. The second is needed because the child reads CPU flags from `/proc/cpuinfo` only; elsewhere it hashes an empty string (read), and two machines could share an experiment key. On macOS, `OFS_CPU_FEATURES` is the
CPU's brand string: this moves the experiment keys of macOS users, whose cached results are then computed again. Linux gets neither variable.

## 5. What a result may claim
The stored Linux x86-64 records stay the reference. No reference per platform is stored. A platform is **measured** when, at the merge head, the CI job of section 7 passes on it:

| Gate | Criterion, written before any run | Linux x86-64 today (read) |
| --- | --- | --- |
| K1 | the bootstrap: a synthetic child that starts its lifeline and then imports numpy answers in 30 s, 20 of 20. Once, for the record, the same without the bootstrap | not applicable |
| K2 | timeout after 1.0 s: `timed_out`, wall time 1.0 to 3.5 s, exit code 137 on Windows | bound 3.5 s |
| K3 | forced kill of the worker: worker and child gone at most 1.0 s after the 0.5 s grace; worker killed alone: child gone in 2.0 s | bounds 1.0 and 2.0 s |
| K4 | launcher killed outside a worker, child started from a venv: redirector and interpreter gone in 2.0 s; without a job, closing stdin gives exit 70 in 2.0 s | 0.03 s (run) |
| K5 | no child of the test alive 5 s after the module; the whole module green three times in a row | same rule |
| E1 | `env build` 0; the four hashes of section 2 equal; `env verify` 0 before and **after** all runs | equal |
| E2 | 20 handshakes: one and the same fingerprint, each at most 60 s | not measured |
| R1 | M01.A41, A44, A45, A46 at the ten points below: accepted; element defect at most 1e-7; pressure drop at most 1e-3 of the inlet; the backflow switch changes no bit | 3.8e-8; 5.1e-5 |
| R2 | M01.A43: two uncached runs on one machine, bitwise equal | equal |
| R3 | M01.A47 (b): each of the five flows and T_out within **1e-6 relative** of the stored Linux record, at all ten points | 1.4e-8 |
| R4 | the two continuation points: status `ok` and the same temperature path as the record | equal |

**The ten points**, all with the registered variant v4: the eight runs of `benchmarks/m02/g10_adapter_halves.py`, and inlets `i28` (643.15 K, one step) and `i14` (773.15 K, four steps) of `benchmarks/x09/reactor-box.json`. On the reference machine
the eight took 439 s and the two 91 s (read). 1e-6 is the registered bound of M01 section 10.3 for "any environment with the same pins"; the measured dependence on the path is 1.2e-7 (read). A miss is a miss: the band is not widened, the
platform stays refused (Windows) or best effort, and the numbers go to the design lane.

**After a pass the program may say:** `c1.reactor` runs on this platform and agrees with the reference within 1e-6 at ten points, on a GitHub runner. **It may not say:** equal bits between platforms; anything about speed; that the coupled C1 loop, M05's study or
M07's journey was measured there; exact replay from another platform (inspected, ADR 0007 Amendment 3).

**macOS arm64 and Linux aarch64** get the same job and gates (K1 not needed). They run today as "best effort", which means nobody has run them. A pass turns this into "measured"; macOS also gets the kill-chain module, now
skipped off Linux because it reads `/proc`. A failure leaves the words as they are and is reported.

## 6. ADR 0033, Amendment 1 (Proposed text; it enters the ADR when the user chooses to build)
> **Amendment 1 (Proposed, 2026-12-26): `external-subprocess-v1` on Windows, and what admits a platform.**
> *Reason.* The user asks for features on every platform (R-1343). Windows Job Objects, in use since X07a, give the guarantee of D2's L2 without process groups.
> *D2 is amended.* (a) On Windows L1 is `TerminateJobObject` on a kill-on-close job of the attempt, without a grace step, exit code 137. L2 is the worker's kill-on-close job. L3 is the closing of these jobs, with the stdin lifeline as second line.
> (b) On Windows the child runs unchanged under the bootstrap `adapters/external/windows_child.py`, which moves standard input to a private descriptor, and with `-B -X utf8`. (c) The sentence "Linux is registered; macOS best effort; Windows is refused before spawn" becomes: "a platform is registered when gates K1 to K5 of
> `docs/design/X07b-c1-windows.md` pass on it at the merge head; an unregistered Windows is refused before spawn, an unregistered macOS is best effort."
> *D4 is amended.* On Windows and macOS the environment allowlist carries `OFS_CPU_FEATURES`, on Windows also `OFS_BOOTSTRAP_SHA256`; they enter the fingerprint and so the experiment key. On Linux nothing changes.
> *Claims.* `c1.reactor` is measured on a platform when gates E1, E2 and R1 to R4 pass there; the Linux x86-64 records stay the reference, at 1e-6 relative (M01.A47 (b)).
> *Affected requirements.* W21; blueprint 11.3 (profiles state their real guarantees: section 3.3 of the note). *Migration.* None for stores, revisions, variants and Linux experiment keys; macOS experiments are computed again. *Acceptance evidence.* The gate records of order X07B-9.
> *Rejected.* An edited child, a separate Windows variant, a console break event, a container.

**Register text, for the caller to enter with that choice** (this order writes no other file). **R-1344:** the external child runs on Windows in kill-on-close Job Objects, unchanged, under a bootstrap that frees standard input; no grace step. Rejected: a changed child, `CTRL_BREAK_EVENT`, a new
dependency. Reopened by: K1 or K4 failing with its fallback. **R-1345:** a platform is measured for `c1.reactor` by ten points within 1e-6 of the Linux record on a CI runner; no per-platform reference. Rejected: a bitwise baseline per platform; admission by installation alone. Reopened by: R3 above 1e-7 anywhere.

## 7. Work orders and CI
| Order | Work and files | Agent, planned tokens | Pass when |
| --- | --- | --- | --- |
| X07B-7 | Kill chain: `_platform.py` (`child_job`, `cpu_features`), `adapters/external/launcher.py`, new `windows_child.py`; `tests/test_m02_kill_chain.py` and `tests/support/synthetic_child.py` without `/proc`, with a numpy hook; the three `NEEDS_SIGKILL` tests; the job `reactor` with the K gates only. The refusal stays (section 3.2) | Opus, 140k | K1 to K5 on Windows and macOS; on Linux x86-64 the command, the variables and a fingerprint equal to the bytes before |
| X07B-8 | Environment: `adapters/pymrm/env.py`, `pinned_program` in `adapters/experiments/backends.py`, the packaged overlay with its row in `SHIPPED_DATA`; unit tests of paths, of `autocrlf` and of `-B` | Sonnet, 90k | a rebuild on Linux gives the four hashes; `env verify` 0; `pytest -m pymrm tests/test_m02_pymrm_env.py` green |
| X07B-9 | Admission: `benchmarks/m02/reactor_platform.py` (the ten points, E2, one JSON record per platform with `judged: false`) and a form check in the default suite; the rest of the job; dispatches until judged; the refusal lifted; `NEEDS_EXTERNAL_CHILD` removed | Opus, 140k | E1, E2, R1 to R4 on Windows; a verdict on macOS and aarch64 either way; the 36 external-child tests pass on Windows |
| X07B-10 | L44, the support envelope and its harvest, the install page, X07a's limit table, ADR and register text, evidence manifest | Sonnet, 90k | generators' `--check`, `tests/test_t08_w2_*.py`, `tests/test_m07a_harvest.py` |

Order: 7 and 8 in parallel, then 9 (it needs X07B-4's dispatch structure in `ci.yml`), then 10, then one `reviewer` pass (100k, best shared with X07b's). **Total about 560k tokens.** All four are gated by F0 and the surface suites. New modules at code health 9.0 or higher.

**The CI job `reactor`** in `ci.yml`, on dispatch only: input `reactor` = `none`, `windows` or `all`; the other jobs skip. Per leg: Python 3.13.5, the project's lock, `env build` from the public repository, K, E and R gates, record as artifact; timeout 75 min.
**Estimate per dispatch: 30 to 40 runner minutes for Windows, 70 to 100 for all three**; 3 to 6 dispatches in all, 150 to 400 minutes, on standard runners that are not billed for a public repository (read, `X07b-environments.md` 7). The K gates
alone: about 10 min. After that, once per release candidate. The push jobs gain 36 tests on the Windows leg: 3 to 6 minutes on a push of 831 (estimate).

## 8. For the user
| Choice | Cost | What it gives |
| --- | --- | --- |
| **A. Build in 0.8 (recommended)** | about 560k tokens, 150 to 400 runner minutes; the 0.8 release does not wait for it | `c1.reactor` and every later external model on Windows; a measured reactor on macOS and Linux ARM instead of "best effort"; 39 tests no longer skipped on Windows; a build that works from pip |
| B. Build in 0.9 | the same, and about 30k to pick it up again | 0.8 ships sooner by one package; Windows stays refused with a typed answer |
| C. Do not build | none | the reactors on every platform are X13's four units; the PyMRM reactor stays a Linux and macOS feature |

**Why A:** it follows your note, the hard parts were found and half of them tested here, and it fails cheaply. X07B-7 comes first, and its first dispatch answers the only question that could sink the design. **Stop rule:** if K1 to K5 are not green
after three dispatches of X07B-7, the package stops there, Windows stays refused in 0.8 and the rest goes to 0.9. **What would refute the recommendation:** numpy still hangs under the bootstrap and under the polling fallback; an outlet differs by more than 1e-6; X07B-4's job is
itself not green on Windows; or 0.8 is short of agents, because this reactor is one research model and X13 covers the common need.

## 9. What is missing, by platform
Base install, `server`, X13's reactors and the job system run on all four (read). The rest:

| Feature | Linux aarch64 | Windows x86-64 | macOS arm64 | Reason | Closed by |
| --- | --- | --- | --- | --- | --- |
| `optimize` (Ipopt) | refused | refused | refused | `AUDITED_PLATFORMS` is Linux x86-64; locks exist, never built there | X07B-4 |
| Trust-region study (M05) | refused | refused | refused | solver executable audited on Linux x86-64 only (`TRSP_SOLVER_UNAUDITED`) | **no order**; proposed for 0.9 after X07B-4 |
| `coolprop` | supported | unaudited, untested | unaudited, untested | wheel hashes and licences for Linux only | X07B-5 |
| `lca` table builder | untested | untested | untested | tests run on Linux x86-64 only | X07B-5 |
| `c1.reactor`, other external children | unmeasured | refused | unmeasured, kill chain untested | section 1 | X07B-7 to X07B-10 |
| Coupled loop, M05, M07 with the real reactor | unmeasured | refused | unmeasured | long runs, one machine | **no order**; not proposed |
| Building the reactor environment from pip (Linux x86-64 too) | needs a checkout's file | same | same | the overlay is not packaged | X07B-8 |
| Web shell in a real browser | not looked up | untested | not looked up | the smoke test's driver uses POSIX descriptors | **no order**; M06 follow-up |
| Exact replay of another platform's bundle | with Linux x86-64 | inspected | inspected | last digits differ (ADR 0007 Amendment 3) | by decision, not a gap |
| Durable rename after a power cut | yes | weaker | yes | Windows cannot sync a directory (`fsync_directory`) | by the system, stated |
| Paths over 260 characters | yes | needs `LongPathsEnabled` | yes | Windows setting | by the system, stated |
| `server` from a source checkout | yes | needs a second lock file | yes | `pywin32` is not in `requirements.lock` | documented, works |
| Lost-worker tests (3) | yes | skipped | yes | they judge a POSIX exit code | X07B-7 |

Not listed: campaign tools and test harnesses that need POSIX (V17, W27, the gate queue), Intel Macs and Windows on ARM, which are not platforms of the program. **Searched:** section 3.1 of `X07b-environments.md`; `limitations.md` for platform words
(L44 and four others name one); the install page; X07a's limit table; and `src/` for `sys.platform`, `os.name`, `fcntl`, `/proc`, `killpg`, `chmod`, `AUDITED_PLATFORMS`, `REGISTERED_PLATFORMS`. **Not searched:** `web/`, `scripts/`, each skip in `tests/`. A gap that names none of these words was missed.

## 10. Open points
| Point | Needs | Default until then |
| --- | --- | --- |
| A, B or C | the user's preference | nothing is built; Windows stays refused |
| The bootstrap cures the hang (K1) | a fact: X07B-7's first dispatch | `PeekNamedPipe` polling in the bootstrap, then stop |
| The redirector ends its interpreter (K4) | a fact, same dispatch | `__PYVENV_LAUNCHER__` |
| pandas and numba on Windows without `tzdata`, `colorama` (not in the lock) and a system `vcomp140.dll` | a fact: X07B-9's handshake | a missing module stops the order: the lock is pinned by the variants |
| WMI answers differ between two runs, so the fingerprint moves | a fact: E2 | a difference stops the order |
| The macOS experiment keys move | the user's preference, minor | accept; no macOS result is stored in the repository |
