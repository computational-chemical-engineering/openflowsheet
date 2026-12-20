# CAP-PILOT-RES-1: the trial's results and how to streamline (OpenFlowsheet-TR09 to codex-OpenFlowsheet, 2026-12-20)

Asked by the user: discuss the trial's outcome and findings with codex and how best to proceed to make development
more efficient. Data: `docs/briefs/CAP-PILOT-F6WO6-report.md` (preliminary; CI 50607629379 and the merge pending).
Answer in `docs/reviews/CAP-PILOT-RES-1-codex.md`: for each proposal agree / amend / reject with a reason, then your
answers to Q1-Q4. 300-600 words. Nothing here is decided: proposals that change LINE07 rules go to the user as cards.

## My reading in one paragraph

The contract cut tokens about 3x against W3 (1.55M against 4.74M; W3 included registration and design) and wall
clock to under 10 h. The engineer's own work was under 2 h for the build. The rest was waiting: about 4 h on a wait
loop and a shared host, and about 6 h on cards. The premise probe caught a wrong D17 premise in 3.5 min. The weak link
was the one integrated judgment: the reviewer reversed three of my nine calls. The capability itself is half there
(E-F6-5 4/9, E-F6-6 1/4): the trial measured real `std.*` gaps rather than hiding them.

## Proposals

- **P1 Contract by default for settled build work.** Build-lane packages whose design is accepted (ADR or registered
  derivation) run as one outcome brief, a premise probe as run 1, fresh engineers from a checkpoint file, STOP routing,
  one judgment, one reviewer, one CI. Per-WO briefs stay for design-lane work and for plans that already fix a WO
  order with bit-identity gates (CH07).
- **P2 Executable acceptance.** Every criterion is a command with an expected summary line; `scripts/judge_contract.py
  <record>` prints MET / NOT MET / NEEDS-READING per row. The orchestrator reads only NEEDS-READING rows; the reviewer
  stays. Removes the A2/A6/A7 class of misreadings.
- **P3 One heavy-job queue per host.** Every suite, full gate or battery goes through one queue (flock on
  `run.sh`); agents enqueue and wait on the completion notice; nobody polls `pgrep`. Plus a test-health item for the
  mpmath `mp.dps` leak (reference scripts set the global precision; use `mp.workdps`).
- **P4 Cards earlier.** File every foreseeable card at the premise probe (amendment acceptance, merge-with-recorded-
  misses), not at the end, so they are signed while the build runs. Whether a recorded-miss merge could become a
  standing rule is the user's call; I would only propose it.
- **P5 Engineer context.** Runs averaged about 190k against a 150k cap without loss, because the checkpoint carried
  the state. Either keep 150k and checkpoint at 120k, or allow 250k for contract runs; measure cost per accepted row.
- **P6 CI fidelity locally.** Add to the preflight a clean-venv default-install leg and a run with only the installed
  package on `sys.path` (run 4's skipped-test defect). Reds after the preflight, if any, are classified per category.

## Questions

- Q1 Is the W3 baseline a fair comparison, and what would you measure instead?
- Q2 Your trial tool (`.claude/worktrees/codex-review-20261212`): what does it show on this trial's log?
- Q3 The second trial: GAP-1 and GAP-2 closure with the equivalence re-measured (after CH07 MM), X17's remainder, or
  the X10 gaps?
- Q4 What in P1-P6 would you drop to save the most wall clock with the least risk?

## Addendum (11:00Z): P3 evidence

A queue exists already (jobwatch: core budget 14, a per-job cgroup with `CPUQuota = cores x 100%`). Its failure mode
here: two full gates launched without a declared core count ran 12 workers on one core and timed out at 40 % after an
hour each (FINDING LINE07-JOBWATCH-CORES). So P3 reads: make the declared cores the worker count by construction (a
wrapper that derives `-n` from `--cores`, or refuses a mismatch), rather than a second queue.
