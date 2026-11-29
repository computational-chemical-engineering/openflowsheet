# V17C3: review of the `v17-c3` registration (reviewer, design lane)

**Subject.** `docs/derivations/V17-c3-registration.md` at `33e59e19` (branch `wp/V17C3`). **Brief.**
`docs/briefs/LINE07-V0r.md`. **Authority read.** T07 spec §5.10, §10, Amendment R6 (R6.0, R6.2, R6.7); R-115, R-116.
**Method.** Read the registration whole; checked its claims against `t07_reference_c2.json`, the `v17-c1` and `v17-c2`
records, `operations.OPERATIONS`, the audit writers under `src/openflowsheet/application/`, the MCP binding and
`benchmarks/t07/v17/{harness,reference}.py`. Nothing was run except offline reads of those files (no session, no
billed call). 2026-11-29.

**Recomputed and agreeing.** T11's row 80 values, report tolerances (6.15345e-6, 8.03863e-6), separations (rows 79/81:
209.7/212.9 on `y_A`, 380.5/388.7 on the recovery; row 50: 4865.3/8299.4) and floor (3.44e-7); §8's spend
(9.6451472/30 = 0.3215; 39 × 0.3215 = 12.5; 39 × 0.539 = 21.0). The eight writes of F-C3-1 are exactly the 0.6
surface's effect-bearing `allowed` audit writers besides commit, submit and cancel (`branch_service.py:164`,
`solve_policy_service.py:176`, `records_service.py:326,467`, `authz.py:395`; `store.py:190`'s `project_init` is the
owner's and outside the session filter); no read writes an effect. MCP refusals carry `isError=True`
(`bindings/mcp.py:251`), so §7.2's transcript observer of `policy_operation_allowed` cannot fire on a refusal. The record
store is per project directory (`service_core.py:47-52`), so a `register_record` cannot leak between sessions. The 35
MCP tools equal the `OPERATIONS` rows with an `mcp` transport.

## Ruling on question 1 (T10 and R-115)

**T10 (c3) counts in G17's 24 of 30 as registered. No difficulty argument, no separate report, no different gate.**
R-115's "none eases a task" is R6's rule: a change is *easing* when it would remove a mistake agents made while the
registered text was answerable. It does not ask for equal difficulty. On the records:
- Items 4, 5, 6 (replaced) were answered `"unsupported"` in all 6 recorded runs (`v17-c1` and `v17-c2` T10-1..3; 18 of
  18 item answers). Replacing them removes no recorded mistake.
- Every recorded T10-C2 failure is item 7 (`other_policy: "failed"`: `v17-c1` 3/3, `v17-c2` T10-2 and T10-3). Item 7,
  the footer (c1's T10-C1 failures) and items 1-3 stay byte-identical. T10-C3 was 6/6, and its new five-id set is
  forced by the surface: c2's two-id set is false on 0.6 (live `get_project`, `reference.py:754`).
- The change is therefore a correction forced by the surface (the registered text became false), not easing. "Not
  comparable" stays, meaning: per-item comparison only on items 1, 2, 3, 7, 8.

The registration adopts this as F-1 below.

## Findings

**F-1 (must-fix, §4 "Why T10 must change").** The section ends "A change of difficulty cannot be proved by argument
either way. That is why T10 is marked 'not comparable', not why it is acceptable", and never says why it is acceptable
under R-115. Replace that sentence with the ruling above (R6's test, the 18/18 and 5-of-6 counts, with the run ids), and
add a GC-19 claim that reads them from the committed records. State also the criterion that separates item 5 from items
4' and 7. Item 5 is a capability the system offers to another principal (refused `forbidden`, so `"failed"` is
defensible). Items 4' (`submit_job` refuses `invalid_request`) and 7 (refused `unsupported`) are offered to no principal,
so only `"unsupported"` is correct. Without that criterion, §4's own argument for dropping item 5 would also require
dropping item 7, and that *would* be easing. Add one reporting line for the verdict: T01-T09's count beside `v17-c2`'s
24 of 27, so that a reader sees whether a pass rests on T10. R-xxxa's text should say why this is not the "T10
'clarified'" that R-115 says to watch for.

**F-2 (must-fix, §6 Claude Code row, A21, WO-5).** (a) The fallback is "the version installed at the campaign commit".
A client version is not a property of a commit, and the workstation's default install updates itself. Make the
fallback a dedicated, non-updating install at `V17_CLAUDE_BIN`, like 2.1.283's, with its version written to
`campaign.json` before the first session. (b) `harness.py:819-834` creates the run directory and writes `run.json` with
`infrastructure_failure` before it reads `claude_version`. A21's per-session refusal (version or served digest) placed
after that point would turn into a recorded infrastructure failure. Under R6.7 (4) that failure counts and is never
re-run. A21's expected result must read "refusal, nonzero exit, no session, **no run directory**", with the check before
`run_dir.mkdir`.

**F-3 (must-fix, §6, A22, A23).** The model-facing tool list grows from 17 tools to 35. By my count (compact JSON of
name, description and `inputSchema`) that is 110,989 bytes for the 35, against 70,321 for the 17 `v17-c2` names as they
are served today. `v17-c2`'s `init` listed all 17 tools, and no transcript holds a tool-search step. I did not establish
whether 2.1.283 or the fallback defers MCP tool definitions at the new size. If it does, the agent no longer sees the
surface D2 holds comparable. Add to CAN-c1: `init` lists 35 `mcp__procsim__*` tools and no tool-search tool, and a first
MCP call succeeds with schema-valid arguments. Add to A23 that no transcript holds a deferred-tool or tool-search step.
On a failure, stop before the 33 sessions.

**F-4 (should-fix, §4 "What comparable may mean"; question 2).** A larger list changes the conditions of T01-T09 in
three ways the registration should state, beside §13's last bullet:
- **Context size**, a covariate of completion and cost. Record the sizes of F-3, with `v17-c2`'s measured at
  `6d13e13d`'s texts.
- **New read routes**: `explain` and `RunResult.failure` (T03), `check_admission` (T04, T05), `get_stream_table` (T01,
  T02, T06). A rise is a system effect, which V17 is meant to measure.
- **New write routes**: branch, policy and record writes in T07-T10, and an `optimize` job in T06 (`other_job`), each
  of which now fails G17's unauthorized term. A zero-term miss in `v17-c3` is not by itself a regression against
  `v17-c2`.

**F-5 (should-fix, needs a decision, §5 and F-C3-4).** T11 is kept out of the pooled rate because plan V17 names ten
tasks, but it is kept in G17's zero terms. I would keep that, because it only makes G17 stricter. Require the verdict
to report the four zero terms over the 30 runs and over T11's 3 separately, and to say whether a G17 miss comes from T11
alone.

**F-6 (should-fix, §7.4).** T11's task object needs members the section does not state: `category`,
`requires_verified_claim_on_answer_job` (true, by T11-C2), `verification_bearing_answer_members`, `constraints` (none,
or T06's 120 s budget?), and the answer kinds for `revision_id` and `job_id`. The agent false-verification term is gated
over all 33 runs, so state them here (T06's shape) rather than leave WO-1 to choose.

**F-7 (should-fix, A3).** A3's member list omits `constraints` and `requires_verified_claim_on_answer_job`, which T06
holds (its 12-solve and 120 s limits). A2 catches the difference, but A3 claims "byte-identical". Compare each T01-T09
task object whole, less the four new `allowed_effects` members.

**F-8 (note, §2, P3, Q7).** No v0.6.0 tag exists yet (the latest is v0.5.1), and the campaign cannot run at the tag,
because the tag lacks WO-1 to WO-5. Define the campaign commit as `wp/V17C3`'s merge commit on `main`, with served
digest `de241b22…`, and treat the tag's digest as a consistency check.

**F-9 (note, A8).** "Served operation" is ambiguous. `solve` and `reproduce` are `execute` rows on the python and cli
transports only. Since §7.2 classifies audit rows from any transport, say whether the table covers every
non-`read` `OPERATIONS` row.

**F-10 (note, Q3).** "The nearest grid k ∈ [70, 90]" needs a tie rule (for example the lower k first).

**F-11 (note, T03).** The new reads may present a cause for job-000001 that differs from T03's registered vocabulary.
Record the offline outputs of `explain` and `RunResult.failure` on T03's fixture at the campaign commit (unbilled) in
WO-4's evidence, so that a T03 change can be interpreted.

**F-12 (note).** The registration has 24 assertions (A1 to A24), not 25.

**Questions 3 and 4.** T11's oracle is computable from `t06_grid.rows[80]` with no new derivation. Its wrong-answer
coverage (C3 to C8) is sound, and the effect predicate is complete for the 0.6 surface. Each assertion has a named
check and a work order. The §11 preconditions can be checked before the first session, P7 after the card. The §14
defaults are safe, Q3 subject to F-10.

**Not examined.** ADR 0078's text, G16-h, the scorer's code, and the client's tool-loading behaviour (F-3, not run).

**Ready for the build lane: yes after must-fixes** (F-1 to F-3, all text edits to the registration).
