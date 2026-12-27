# Two decision requests for 0.7.1 (to hub; acting session OpenFlowsheet-TR09)

Verify with `python3 ~/.claude/tools/decision_desk_verify.py D <id> --action "<text>"`, the text exactly as under "Actions on signature".

## Card 1, `ofs-08-071-release`: publish 0.7.1?

**What it is.** 0.7.1 repairs one error of 0.7.0. A document could give a unit parameter the wrong kind of quantity, for example a feed pressure of 2 634 450 K; 0.7.0 used the number as pascal and called the result verified. 0.7.1 refuses to solve such a document and names the parameter. Nothing else changes: the results of the registered cases are those of 0.7.0.

**State.** The release candidate is built and all its checks pass, on this workstation and in CI. An independent agent judged the 17 quality gates: 15 pass. The other two are the same two as at 0.7.0:
- **V14 (b)**, asked again here because any change of the program lapses the answer: the pseudo-transient method ends at the unstable middle solution from 149 of 441 starts. The orchestrator recounted it: all 882 outcomes are the same as at 0.7.0 on both CI platforms.
- X31 (c), three of four reference cases where four were asked: the earlier acceptance still stands.

**Good to know.**
- 0.7.1 is stricter than needed in one respect: a fraction given as "mole fraction" where the unit declares "dimensionless" worked in 0.7.0, correctly, and is refused now. The notes will say so.
- The separate `validate` command still calls a wrong document ready; the refusal comes at the solve.
- The evidence that AI agents can use the program (V17) is carried over from 0.7.0 without a new run, since the operations they use did not change. Its acceptance stands.

**Still to do before the tag, all of it checked by the release script:** the notes, the manifest and a dry run.

**Question: publish 0.7.1 when these last checks pass?**
- **A (recommended). Yes, publish it.** The orchestrator finishes the notes and the manifest, tags and starts the publishing run. The user then approves the upload to PyPI on GitHub, as always. Any failed check stops the release and comes back as a card.
- **B. Accept V14 (b), but show me the notes first.** Everything is prepared up to the tag; tag and publishing run get their own card.
- **C. Do not publish 0.7.1.** The repair comes with 0.8.0; the error stays in the published version until then.

**Default without an answer:** nothing is published; the preparation goes on up to the tag.

**Actions on signature:**
- A: "Accept V14 (b) for 0.7.1 at the release candidate 2944a87e0, as for 0.7.0 (PTC ends at the middle solution from 149 of 441 starts on both CI platforms, identical to 0.7.0). When the release gate says that the v0.7.1 tag may be proposed and the dry run of the release workflow from the pushed branch wp/REL071 has succeeded: set and push the tag v0.7.1, dispatch the release workflow from that tag with the release notes, and after the publication merge wp/REL071 into main and push main. The upload to PyPI waits for the user's approval on GitHub."
- B: "Accept V14 (b) for 0.7.1 at the release candidate 2944a87e0, as for 0.7.0 (PTC ends at the middle solution from 149 of 441 starts on both CI platforms, identical to 0.7.0). Prepare 0.7.1 up to the tag, the dry run of the release workflow from the pushed branch wp/REL071 included; the tag and the publishing run wait for another card."
- C: "Do not publish 0.7.1; ship the repair with 0.8.0."

## Card 2, `ofs-08-070-notice`: warn on the page of 0.7.0?

**Why.** After 0.7.1 is out, 0.7.0 can still be installed, and its GitHub release page says nothing about the error.

**Question: what should the page of 0.7.0 say, once 0.7.1 is published?**
- **A (recommended). Add a short warning to the GitHub release page of 0.7.0**, with a pointer to 0.7.1. The text: "Known error, repaired in 0.7.1: a parameter of a `std.*` unit given with the wrong kind of quantity (for example a pressure in K) is used by its number, and the result can be reported as verified. Please use 0.7.1 and solve `std.*` flowsheets of 0.7.0 again."
- **B. The warning, and 0.7.0 withdrawn on PyPI ("yanked").** Then `pip install openflowsheet` never picks 0.7.0 unless it is asked for by its exact number. Only the user can do this, on the PyPI website. Since `pip` picks the newest version anyway, this adds little; it is the stronger signal.
- **C. Leave the page as it is.** The changelog of 0.7.1 describes the error.

**Default without an answer:** C.

**Actions on signature:**
- A: "After 0.7.1 is published on PyPI, add the known-error warning with a pointer to 0.7.1 to the top of the GitHub release notes of v0.7.0."
- B: "After 0.7.1 is published on PyPI, add the known-error warning with a pointer to 0.7.1 to the top of the GitHub release notes of v0.7.0; the user yanks 0.7.0 on PyPI."
- C: "Leave the GitHub release notes of v0.7.0 as they are."
