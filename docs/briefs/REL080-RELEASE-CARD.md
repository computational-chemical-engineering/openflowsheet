# Decision request for 0.8.0: the release (to hub; acting session OpenFlowsheet-TR09)

Verdicts: `docs/reviews/REL080-verdicts.md` on wp/REL080 (19205e3a2), judged 2026-12-31.
Verify with `python3 ~/.claude/tools/decision_desk_verify.py D <id> --action "<text>"`, the text exactly as under "Actions on signature".
The signature must not be earlier than the verdict's `Judged` date (RP 8.4).

## Card `ofs-08-080-release`: publish 0.8.0?

**What it is.** 0.8.0 is the first version that can simulate a flowsheet in time: a flash drum whose phases change during the run, with a level controller. It also brings
reactors, among them a Gibbs reactor, and the optional parts on Linux, Linux on Arm, macOS and Windows.

**State.** The release candidate is built. All checks on this workstation and in CI passed on all four platforms. An independent agent judged the 17 quality gates: 15 pass. The other two are the same two as at 0.7.0 and 0.7.1.
- **V14 (b)**, asked again because any change of the program lapses the answer: the pseudo-transient method ends at the unstable middle solution from 149 of 441 starts, on both CI platforms. The count is that of 0.7.1.
- X31 (c), three of four reference cases where four were asked: the earlier acceptance still stands.

**Four answers of 30 December need your confirmation.** You gave them on the cards `ofs-08-rel080-v17-carry` and `ofs-08-rel080-standing`: the agent tests of 0.6.0 still count, external models run
in a process labelled "not a sandbox", the licences of the optimisation part, and the licences of CoolProp and the LCA part. Their conditions are met. But the release script accepts only answers dated on or after its last report on lapsed answers, of 31 December. Nothing in
them changes; a signature here gives them the new date.

**Good to know.**
- **A known weakness in one new reactor.** A cooled tubular reactor (`std.pfr`) that runs very close to ignition can be reported as verified with the wrong profile, and no message warns the user at that moment. The list of limits says so, and the notes will too.
- **The reactor that runs as an external program on Windows, macOS and Linux on Arm** passed its tests on `main` a day before the candidate, not on the candidate itself. Its code has not changed since. The notes will say so, and the test is run on the candidate after the publication.
- Two time limits in tests of that external program were made wider than the design note says, for slow test machines. The measured times at the candidate are inside the old limits. The note or the tests are put right after the release.
- One test of the time budget took 200 s instead of at most 120 s in one run before the candidate. It passed in every run on the candidate; the cause is not known.

**Still to do before the tag, all of it checked by the release script:** the notes, the manifest and a dry run.

**Question: publish 0.8.0 when these last checks pass?**
- **A (recommended). Yes, publish it.** The orchestrator finishes the notes and the manifest, tags and starts the publishing run. The user then approves the upload to PyPI on GitHub, as always. Any failed check stops the release and comes back as a card.
- **B. Confirm the answers, but show me the notes first.** Everything is prepared up to the tag; the tag and the publishing run get their own card.
- **C. Do not publish 0.8.0 now.** The user writes on the card what must change.

**Default without an answer:** nothing is published; the preparation goes on up to the tag.

health: codehealth diff PASS at 98d311126 (base origin/main af57e4089); debt of the touched files 8.90 -> 8.90

**Actions on signature:**
- A: "Accept V14 (b) for 0.8.0 at the release candidate 98d311126 (PTC ends at the middle solution from 149 of 441 starts on both CI platforms, as at 0.7.1), and confirm for 0.8.0 the answers signed on the cards ofs-08-rel080-v17-carry A (V17 carry) and ofs-08-rel080-standing A (M02 N1, M03 N1, the coolprop and lca licences); the five rows in release/acceptances.md get the date of this signature. When the release gate says that the v0.8.0 tag may be proposed and the dry run of the release workflow from the pushed branch wp/REL080 has succeeded: set and push the tag v0.8.0, dispatch the release workflow from that tag with the release notes, and after the publication merge wp/REL080 into main and push main. The upload to PyPI waits for the user's approval on GitHub."
- B: "Accept V14 (b) for 0.8.0 at the release candidate 98d311126 (PTC ends at the middle solution from 149 of 441 starts on both CI platforms, as at 0.7.1), and confirm for 0.8.0 the answers signed on the cards ofs-08-rel080-v17-carry A (V17 carry) and ofs-08-rel080-standing A (M02 N1, M03 N1, the coolprop and lca licences); the five rows in release/acceptances.md get the date of this signature. Prepare 0.8.0 up to the tag, the dry run of the release workflow from the pushed branch wp/REL080 included; the tag and the publishing run wait for another card."
- C: "Do not publish 0.8.0 now; do what the user writes on this card."
