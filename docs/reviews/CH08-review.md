# CH08: the independent review (2026-12-30)

Object: `wp/CH08` at 772c8af80 against `wp/TX-FIX-C` at 3ea6d5d76. Reviewer: design lane, one pass.
Runs, scripts and exports: `~/.cache/line07/ch08rev/` (`exp/`, `head/`, `base/`, `v070/`). Nothing was changed in `ch08`.

## Verdict: merge after repairs

The six restructured modules are sound: I found no changed result, refusal, order or message in them. The new refusal
R-1462 is at the right place and closes a real public route, but the text a user reads is wrong for every method of
more than one component (R1), and its advice does not fit the documents that can reach it (R2). R1's repair is in
`units_v2/compile.py`, which is in the compiler's digest: do it before the merge, or the identity commit is taken twice.

## Findings

**R1. Repair. The refusal's message is garbled on the public route.** `units_v2/compile.py:418` and `:420` join the ids
with `", "`. The public result carries the text `carried_components_mismatch(f2#feed, VC, HCl, cubic.pr-v1, C2H4, Cl2)`,
and `messages/legacy.py:60` splits the arguments at every comma. The user then reads: "f2#feed carries VC, but its
property method HCl is for cubic.pr-v1, in that order", and the advice to "change the material definition so that it
carries cubic.pr-v1". Seen through `api solve` for two documents (`exp/pub.py`). The three tests read `coded.params`
and the catalogue's example renders from params, so no test sees it.
Smallest correction: another separator in both places (a space: `parse_chain` then gives the four arguments,
`exp/render.py`), the same in the catalogue's example, and one test that goes through the text. The digest, the message
page and the two `message_entry` fixtures follow.
The same defect exists before this package in `application/v2_scenario.py:248` (`variants`), by reading; not CH08's.

**R2. Repair. The advice does not fit the documents that can cause the refusal** (`messages/catalogue/refusals.yaml:2264-2266`).
With the shipped methods I found two ways to it, and in neither is the method "for" the components named: a composition
takes its list from the document.
- *Two material definitions that share a substream id.* `application/v2_compiled_run.py:478` (`members.setdefault`) keeps
  the first definition's list. Smallest input: feed, heater, sink on `mixed` = C2H4, Cl2, and a second such line on another
  definition with `mixed` = VC, HCl. Each line alone is VERIFIED. No other method would help, and another substream id
  ends in `internal_error` (`ValueError`, `v2_compiled_run.py:442`; the same at the base). The advice should be: one
  component list per substream id in the revision.
- *A group basis* on a method of components. The advice should be: use the true basis, or a method for those groups.
"In this order" cannot be followed in the definition alone either: `validate` asks for the revision's component order.

**N1. Note, and a correction of the record: a right answer of 0.7.0 is now refused.** "No released case is refused"
(`docs/F7_DECISIONS.md`, F7-WO11; the orchestrator's judgment of 12:49Z) holds for the cases of the tests, not in general.
C2H4 and Cl2 on a group basis with the groups `aa` = {C2H4: 1}, `zz` = {Cl2: 1} (`exp/groups.py`) is CONVERGED and VERIFIED
on v0.7.0 and at the base, with the true basis' duty to the last digit (-5077.406434308858 W); the head refuses it.
I would accept that: the basis is the true one under other names, and the compiler cannot know it from the ids. It needs
a line in the release notes and in R-1462.

**N2. Note. What R-1462 closes is also larger than its record says.** The record knows the fault from a test method only
(F7-WO10-1). On the public route the base solved the two-definition document CONVERGED with the first line's duty for both
(-4585.49 W for the second, -4887.30 W alone); on v0.7.0 the groups `zz` = C2H4, `aa` = Cl2 gave -4093.86 W for -5077.41 W.
The certificate said FAILED in these cases, so "without a warning" in the message is not what happened there. I did not
look for a case that it passes (it judges by molar masses, so equal ones are the place to look). For the release notes.

**N3. Note. Equal names are not equal amounts.** Group ids that are the component ids pass the comparison whatever their
content: `C2H4` = {C2H4: 1}, `Cl2` = {C2H4: 1, Cl2: 1} still solves at the head (-7778.74 W for -5077.41 W, certificate
FAILED). Contrived, and as before. If it is to be closed: refuse a group basis whose method lists the definition's
species, unless each group is its own species.

**N4. Note. `holdups.carried` takes the last index of a column** (`units_v2/holdups.py:145`), `_carried_names` the first
(`compile.py:403`). They differ for an amount by class, `~N[c][k]`, which `material/vid.py` allows: the refusal, right in
itself, would then list class numbers. By reading; no shipped unit found that builds one.

**N5. Note. Small things that read worse than before**: `any([self._reseed(t) for t in mine]) or bool(ride)`
(`reactivation.py:583`) does its work inside a list inside a truth value; `for layout in [problem.layouts[connection]]`
in `_labelled_targets`; `_JobRun.last` is still a list of at most one (`tpd_search.py:628`). No repair asked.

**N6. Note.** `CH08_DECISIONS.md` calls the former lowering "an untyped 6-tuple"; the base annotates all six members
(`_lowered_probes`). It was unnamed, not untyped.

## The five questions

1. **Does anything change?** No, as far as I can see. `validate.py` read in full against the base, statement by statement.
   Run besides: base and head in one process on 23,000 inputs (two seeds: 15,392 validations, 7,608 states), with NaN,
   infinities, missing members, empty lists, duplicated ids, wrong types, signals with every sink, group bases, classed
   attributes: findings as collected and sorted, notices, exception type and text all equal (`exp/vfuzz.py`). Of the
   head's statements inside functions two places were not reached: `mixed_solid_candidates` (unchanged) and the return
   for "no charge row" (`:856`; equal by reading). Three planted faults were seen (484, 51 and 262 of 5,875 cases).
   One path differs only for a document the schema refuses: a signal with a parameter sink of an unknown instance and a
   specification sink at once.
   The other five diffs were read whole. `scan`: 600 synthetic faces with absent roots, NaN, barred points and equal
   models: 0 differences, and all five plants seen (37 to 281), which supplies the missing control. `tpd_search` on the
   same faces, with its sequence of face calls: 0 differences. NaN keeps its former effect in `min` and in the charge test.
   State after a refusal: only R-1462 leaves earlier, with the first mismatch and not all refusals; the route discards
   the material model then.
2. **Honest structure?** Yes. The parts are stages, rules or kinds that the docstrings and ADRs already name; three typed
   objects replace bundles of parameters. No suppression was added, `.codehealth/` and `pyproject.toml` are identical.
3. **R-1462.** Right place. A public material connection always has an instance at both ends (schema), so one without
   a producer occurs only in tests. A revision with two substream ids gives no answer (`v2_compiled_run.py:442`). It can
   refuse a right document (N1); a wrong meaning under equal names passes (N3). The message is neither true nor of use
   yet (R1, R2). `validate` still says ready; the refusal comes at the solve.
4. **W3-VCKEY.** Right, and the release notes are enough, if they hold the five old and new digests: the user gets
   `component_unknown` for the component, with no word about the record. They should also say that a user's parameter
   set that names one of the five old record digests, or VC by the old key, no longer matches the new records
   (`methods/lock_view.py:89-103`) and that I found no message for that (by reading; not run). Keeping the
   old records alive beside the new ones would keep a wrong key alive; I would not.
5. **The identity commit.** Shown. Of the 86 modules only `compile.py`, `holdups.py` and `stability.py` differ (recomputed;
   both digests recomputed too), and the code that was compared is the joined code: after each comparison only
   `reactivation.py` (run again) and R-1462 changed. The forced-digest run is the log's; I did not repeat it.
   It must be taken again after R1.

## Statements checked

About 70 of about 160 in the four logs: the descriptions of what moved, the recorded totals against the logs in `ch08a/`
and `ch08b/` (they agree; 9457 and 11,631 are 9455 + 2 and 11,613 + 18 by the second run that the log names), the digests,
the rights row, the vetting. Wrong or too wide: the three in N1, N2 and N6. Not decided, taken from the record: the health
scores, the timings, the 9633 and 11,848 comparisons, F0, the test-file counts, the 7590 numbers of W3, the RDKit run (its
output file was read).

## Not examined

The test code of F7-WO10 beyond the refusal's tests; the derivations; the suites, mypy and ruff (not run); other platforms;
installed plugins with a component list of their own; the solve in time on a public dynamic document.
