# LINE07 standing rules (every worker gets these; they decide nothing here)

- **Scope** (roadmap `docs/roadmap/roadmap.md` "### 0.7"; card `ofs-line06-rest`, choice A, signed
  2026-11-26T20:39:40Z; R-1070, ADR 0057 Amendment 3): V17 `v17-c3` first; F4 (ADR 0063), F5 (ADR 0064), F6 (ADR
  0065); F8 WO4 and WO6 (ADR 0067); X01 selectability, X10 gaps, X09, X08, X17, X11 rest, PrISMa; then the 0.7.0
  release (REL070). Nothing else enters 0.7 without the user. F7, TX, X13, X07b are 0.8.
- **The user's words** (2026-11-29, chat): "Carrying v17-c2 for 0.6.0, with v17-c3 the first item for 0.7. Make sure
  it is done then." 0.7.0 never carries `v17-c2` again. "Make it a (very) long term goal to be able to handle the full
  450 cases" (OpenIDAES-450; no line, no date; roadmap "Long-term goals").
- **The user on cost** (2026-11-24): "there is too much testing and CI going on and this slows down development,
  wasting tokens". Push a branch only when CI must judge a commit (a merge into `main`, a release candidate); docs, log
  and state commits stay local and ride along. No backup pushes. **At a release the merge commit goes straight to
  `main`** (the user, 2026-11-29: "Yes, for next releases push the merge commit straight to main."); main's push run is
  its one CI check, and the release dispatch waits for it green.
- **The user on solver speed** (2026-12-13, chat): "For a solver, maximizing speed (while maintaining accuracy and
  robustness) is essential." And: "It might be the case that parts of the solver code needs to be compiled to reduce
  overhead. It seems a good idea to me to try to get the solver as efficiently executing as possible." Speed is a
  first-class requirement of every solver-touching work order, never bought with a looser check, a narrower case set
  or a weaker certificate; compiled kernels are in scope (ADR before any build change).
- **The user on bit equality of compiled kernels** (2026-12-14, chat): "I am getting a bit impatient with the bit
  equality. I see the value once we have a table code, results should be reproducible etc. However, at this stage no
  one is using the code. So this bit-equality is not of so much value. I would prefer to have a lean and efficient C++
  implementation, make sure that it is such that results are bit reproducible, but are not be too strict it exactly
  equals the current Python code. There is not much value, I feel, and it makes development very sluggish." Reading
  (DECISION LINE07-KERNEL-repro): a C++ kernel need not reproduce the Python oracle's bits or operation order; it must
  be deterministic (same inputs, same build and platform: the same bits, run to run and process to process; ADR 0079
  D5 flags stay); against the Python path it is judged by tolerance (D4.3-style) with every discrete result equal
  (root count, character, phase sets, outcome, VERIFIED certificate). Moving a pinned digest by switching a kernel on
  is a registered move, not a STOP.
- **Codex contact: hub's `~/session_communicator/shared/procedures/codex-contact.md` is the only source** (current
  version and live values there; hub sends PROCEDURE-CHANGE when it changes). Do not copy its rules or numbers here.
  Before stating another session's limits or availability, read that file or ask hub.
- **Evidence manifest and the harvest (X08 and VR slipped on it, 2026-12-13).** A new or rewritten
  `evidence/**/manifest.json` changes the support-envelope harvest: in the same commit add or update its rows in
  `benchmarks/t08/support_envelope.yaml` (sha256 of each item's UTF-8 text), move `HARVEST_SIZE` in
  `tests/test_m07a_harvest.py` with its comment line, re-emit `docs/support-matrix.md`, and run
  `tests/test_t08_w2_support_envelope.py tests/test_m07a_harvest.py` after the manifest exists. Setting `tested`
  rewrites the limitations, so it needs the same step.
- **Authority:** the package's ADR as it stands, read by section; `CLAUDE.md` (Scientific conduct; Branch and merge
  discipline; the two lanes; never set `reviewed` on your own package); for V17 the T07 tasks spec
  `docs/derivations/T07-v17-tasks-spec.md` and R-111 to R-116; for the release RP
  `docs/derivations/release-procedure.md` and the `rel050` skill's order.
- **Proposed ADRs:** F4, F5, F6 are built on ADR 0063, 0064, 0065 as written (as F2 on 0062), after a premise check
  (P-row of the state file). Their status lines say "built in 0.6"; that is stale (R-1070), not an instruction. A branch
  merges into `main` only after its ADR is Accepted on a signed Decision Desk card. Where an ADR is silent, the engineer
  takes the reading that changes no existing byte, logs it as `DECISION` in the package's decisions file, isolated in
  one commit, and carries on.
- **Pre-1.0 policy (card `ofs-line07-pre10-policy` A, signed 2026-12-14T19:29:44Z; policy text
  `docs/briefs/LINE07-POL-card.md` "## The policy"; codex `docs/derivations/POL-1-codex.md`).** New work follows it
  now; an ADR amends the conflicting ADRs and these rules once. Kept exact: same-fingerprint determinism and replay;
  the independent verifier and valid refusals; honest provenance; exact hash validation (never a tolerance on a hash);
  F0 M5, M6, M7, M8; X08 phase/root identity, rank, ties, NaN masks, refusal paths; exact cache on/off bitwise.
  Relaxed: F0 M2/M4/M9 and working pins report a diff; a moved digit with equal discrete results and numeric fields
  within predeclared tolerances of fixed independent anchors is re-pinned in the same commit with a reason (a breach
  or a discrete change is investigated first). This replaces the "Identity" and "a change that would move F0" stop
  below wherever they conflict. Deferred to a 0.9 rehearsal: cross-build bit gates, freezes, move paperwork.
- **The user on threads** (2026-12-14, chat): "There is one thing I feel a bit doubtful about: no threads. I
  understand bit-equality might be hard without threads. However, for my codes performance is very important. I do
  not want be restrictive in this." Reading (DECISION LINE07-threads): threads are allowed (ADR 0079 D5's "no OpenMP,
  no threads" and "kernels hold the GIL" withdrawn); determinism is kept by construction: results must not depend on
  the thread count or the schedule (independent work items, static partition, fixed-order combination after the
  join, no floating-point atomics); a parallel reduction whose result depends on the thread count is allowed only
  with the thread count recorded in the fingerprint. Kernels may release the GIL.
- **Fast lane for literature numerics (card `ofs-line07-fastlane` A, signed 2026-12-16T08:41:45Z; the user in chat:
  "developments take a long time ... with every addition you drag along lots of weight").** Card text verbatim:
  "Adopt a fast lane for numerics with a literature method: (1) the engineer implements from the cited method
  (Michelsen and Mollerup or the paper), with tolerance tests against an independent open-source oracle (results only,
  no code copied) in place of a specifier derivation and two derivation checks; one reviewer pass after the code. (2)
  Build STAB1, FL1 and VS1 together on one branch from main once wp/RR lands: one review, one CI run, one merge; the
  pin and F0 moves as one registered re-take in that branch. (3) Report wall-clock time per package in the state file.
  Specifier derivations stay for new science and semantics; ADRs, CI green before a merge, and F0 on main stay."
  How: the oracle's results are committed as a JSON fixture with the script that made them (the oracle is never a
  runtime or CI dependency); default oracle `thermo` (MIT, pip), alternative Clapeyron.jl. Weigh wall-clock time: no
  design round, re-check or CI run that the card does not require.
- **Standing merge approval (same card, A).** A work-package branch merges into `main` (merge commit, then push main)
  without a merge card when CI is green on all four legs at its head and F0 passes on `main` after the merge. Cite
  this rule in the merge commit and the decisions log; never reuse the card. ADR acceptances, releases, tags, PyPI
  and billed runs keep their own cards.
- **Identity:** no work order changes a released number, hash or replay. F0 (`scripts/corpus_identity.py --check`)
  passes on every branch before its merge and on `main` after it. A changed digit is a bug in the change until shown
  otherwise. ADR 0065 D17's legacy freeze: `std.*` is proved equivalent to the legacy units; legacy bytes never move.
- **Stops (report, do not choose):** a scientific ambiguity (escalate to the design lane through the state file); an
  ADR premise that the current code contradicts; a change that would move F0; a test that can only pass by relaxing a
  check; any billed V17 run without a signed card naming it. A failed gate stays failed.
- **Lanes:** build lane: the work orders marked Opus or Sonnet, manifests, CI, docs. Design lane: `specifier` for
  v17-c3's registration and for X09, X08, X17, X11 rest, PrISMa; one `reviewer` pass per package before its merge;
  for the release one `specifier` (line file) and one `verdict`.
- **Cores on TR09 (hub, 2026-12-22; about 7 for this line, everything included):** every script, probe, test or `mypy` run of an agent goes through
  `~/.cache/line07/light.sh <command...>` (one core, two slots shared by all agents of this line; it waits for a slot). Never two at once per agent, no background loops around it. Anything longer than
  about 5 minutes goes through `jobrun --owner OpenFlowsheet-TR09 --cores N NAME CMD`; a wide run only through `wide.sh`. Editing, reading, `git` and `ruff` need no slot.
- **A merge into main is pushed only with its ledger rows** (2026-12-22: main's CI went red on `test_live_ledger_passes`): merge, F0, rows and decisions committed on top, `tests/test_wo_ledger.py` on main, then one push.
- **Agents:** at most 2 at a time (lifted by the user 2026-12-22, chat: "You can use more agents if needed.": more for
  independent work on separate worktrees; every wide test run then goes through `~/.cache/line07/wide.sh`);
  work orders of 300k context planned and 350k hard stop for an Opus engineer, 250k for design and review agents, 200k for Sonnet agents
  (the user, card `ofs-08-workflow-limit` A, 2026-12-25; at the stop commit, write where it stopped, end); never resume a large-context agent; a fresh agent per follow-up; no agent spawns agents. Reports of
  200 to 300 words; numbers go into the decisions file.
- **The user:** decisions go to the Decision Desk through hub (DECISION-REQUEST: "the user", never a first name;
  action text for every option). Act on a card only after `python3 ~/.claude/tools/decision_desk_verify.py` prints
  VERIFIED for the exact action; afterwards write `executed` on it. Every merge into `main`, every ADR acceptance,
  every billed run, the tag, the dispatch and the PyPI approval are the user's.
- **Git:** one branch per package (`wp/F4`, `wp/F5`, `wp/F6`, `wp/V17C3`, ...) in `.claude/worktrees/<id>`; merge
  commits, never squash; stage named paths, never `git add -A`; pushes need
  `git -c credential.helper= -c credential.helper='!gh auth git-credential' push`. Delete a worktree when its branch
  lands. Never copy the V17 login token (R-116); never read or touch `~/.config/procsim/`.
- **Every work order's acceptance includes the surface suites:** `tests/test_t07_*.py`, `tests/test_t08_w2_*.py` and
  `tests/test_m07a_surface_chain.py` besides F0. A change that moves a served digest registers the move in the same
  work order (the `without_<pkg>` pattern in `tests/test_t08_w2_surface_digest.py`).
- **Runs:** tests a commit touches run locally; the full gate (`scripts/gate.sh`) only before a release-candidate cut,
  in its own clean detached worktree (`PATH=<main>/.venv/bin:$PATH PYTHONPATH=src`), no commits during the run. Long
  runs go through `.claude/skills/line07/run.sh` (one summary line, log in a file, PID recorded), **never** `nohup`,
  `setsid` or a scratchpad script of your own: run.sh registers the job with hub's jobwatch (procedure
  `~/session_communicator/shared/procedures/jobwatch.md`). Set `LINE07_EXPECT=<seconds>` for any run over an hour
  (jobwatch kills at 3x; default 7200), `LINE07_CORES=<n>` if it uses more than one. `LINE07_QUIET=1` (jobwatch v2,
  2026-12-17) only for PERF timings, at night, at most 30 min, one at a time, and only after telling hub; otherwise a
  quiet host is arranged by hand (no agent or test job running). A withdrawn job is stopped with `jobrun --cancel NAME
  REASON` (no alert). GitHub: poll CI every
  300 s at most (shared API quota).
- **Before any push** (Codex 12-12, triage 3.2a): `tests/test_f1_builtin_identity.py` and
  `scripts/registry_builtin.py --check` at the head to be pushed (a stale pin turned CI 48998122709 red on every leg).
  Also `ruff check .` and `ruff format --check .` over the whole tree (CI's first step; three E501 comment lines
  turned X10G's CI 50075398222 red on every leg after 3 h, DECISION LINE07-PUSH-LINT-1).
  A merge card names the manifest at the candidate head and the delta from the tested SHA (triage 3.2c).
- **Admission is public:** an edit to a method's `coverage.feed` (or any input of `registry/capability.py`'s
  selection) changes which triples are admitted; list the affected triples in the work order's report for the
  reviewer (triage 2.1e).
- **Code health (the user, 2026-12-17, chat: "codehealth is decreasing. Do you keep codehealth into account for new
  parts of the code?"; DECISION LINE07-CH-1).** Every work order that touches `src/` runs
  `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base main --head HEAD` in its worktree
  before its last commit and reports the summary line (debt before -> after over touched files) plus each file whose
  debt rose. Debt does not rise without cause: split a function that grew past the tool's limits, reuse a helper instead
  of copying, keep new modules small. Where the numerics or a frozen interface force a rise, log a DECISION in the
  package file with the file, the rise, the reason, and the paydown item it goes to. The `reviewer` checks the diff's
  rises as a should-fix finding. A work order that raises debt with no logged reason is a miss on its acceptance.
  Moving or restructuring code never changes numerics (F0 and the touched tests bitwise).
- **Capability-contract trial, one time (the user, card `ofs-line07-cap-pilot-1` A, signed 2026-12-19 21:14Z,
  VERIFIED; text in `docs/briefs/CAP-PILOT-card.md`).** For the next eligible already-authorized capability that would
  otherwise span several work orders (never CH07, never a release procedure): one outcome brief and one integrated
  build judgment replace the serial work-order briefs and judgments. Before it starts, the orchestrator commits a record
  `docs/briefs/CAP-PILOT-<capability>.md`: the named capability, scope, acceptance, exceptions (every scientific and
  identity STOP of these rules) and a comparison baseline. Fresh engineers continue from a checkpoint file written before
  each context cap; agent and context limits hold. A local preflight (every generator `--check`, the tests consuming
  each moved pin or digest, the exact merge with main, whole-tree ruff) passes before the single CI submission. Reviews,
  CI, F0, approvals and signed package constraints unchanged. Afterwards: a report of elapsed time, cost, rework and
  defects; then this rule lapses and the standing process returns pending the user's evaluation.
- **Second capability-contract trial (the user, card `ofs-line07-cap-pilot-2` A, signed 2026-12-20 10:21:48Z, VERIFIED;
  text in `docs/briefs/CAP-PILOT-2-card.md`).** On closing F6WO6 GAP-1 and GAP-2, after CH07's MM merges and after the
  design lane's rulings on both gaps. Same as the first trial, plus: corpus case ids frozen before start; GAP-3 and GAP-4
  reported apart; E-F6-5 and E-F6-6 re-run at the end; an acceptance record per criterion (candidate SHA, case ids
  expected and observed, exclusions, counts, verdict); waits by job id only; engineers checkpoint by 120k context;
  metrics from the start (critical path, unique blocked minutes, handovers, total tokens including orchestration and
  review). Per-work-order rules stay the default meanwhile. `executed` on the card at the start.
- **Host runs (FINDINGS LINE07-JOBWATCH-CORES, LINE07-TMP-INODES, 2026-12-20).** Every `run.sh` launch sets
  `LINE07_CORES` to its worker count (run.sh refuses without it); it is a hard CPU quota: M05's REAL study and the M07 journey run 7 children and need 8 (REL070-J stopped at 2); run.sh points `TMPDIR` at `~/.cache/line07/tmp/<name>`.
  A pytest run outside run.sh passes `--basetemp` under `~/.cache/line07/pt/`. Timestamps come from `date -u`.
- **Slow runs are split (2026-12-23).** A test list runs one process per file, several at a time: `run.sh <tag> bash
  .claude/skills/line07/parfiles.sh <tag> <workers> <files...>`, in the background, `LINE07_CORES` = workers, within the core agreement.
  Same tests, same checks. No commit in a worktree while its tests run.
