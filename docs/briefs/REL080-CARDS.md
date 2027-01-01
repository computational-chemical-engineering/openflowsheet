# Two decision requests for 0.8.0 (to hub, 2026-12-30; acting session OpenFlowsheet-TR09)

Facts: `docs/briefs/REL080-line-0.8.md` D-2 and sections 4, 5; `docs/reviews/V17C3-G17-verdict.md`; `docs/m03-ipopt-audit.md`; `docs/s07-coolprop-licences.json`.
Neither card releases anything: the cut waits for `ofs-08-x11-rest`, and the tag, the dispatch and the PyPI upload are asked later.
A signature is accepted for 7 days by the verifier. If the release candidate comes later than that, the card is asked again.

## Card `ofs-08-rel080-v17-carry`: do the agent tests of 0.6.0 still count for 0.8.0?

Before 0.7.0, AI agents were given 30 test runs with the program's tools on 0.6.0; 27 succeeded, and 24 were needed. For 0.7.0 the user accepted that result without
new runs, although the tools had changed eight times. In 0.8 the tools changed twelve times more. Some changes are in tools the agents used then: longer input forms, one changed
description and two new tools in the list. No agent has yet started a simulation in time, read its results, resumed an optimisation or used a reactor through the tools.
One old test asks for a simulation in time and expects the answer "not supported". That answer is still right for the old document it uses, and a test will hold it at the release.

- **A (recommended). The old test counts; the release notes and the list of limits say what no agent has tried.** No cost.
- **B. New agent runs on 0.8.** With tasks for simulation in time and reactors. The last campaign cost about USD 14 for 33 sessions; the release waits for the new one.

**Default without an answer:** the release is prepared, but not cut.
**Action, A:** "For 0.8.0, carry v17-c3's agent evidence (27 of 30, on 0.6.0's product) across the twenty tool-interface changes since, c_14 to c_33, with no new agent run, and say in the release notes and in limit L12 that no agent has used the operations 0.7 and 0.8 add. Accept parts 1 and 2 of amendment A-18 of the release procedure. Write the V17 carry row at the release candidate if step 8 passes there with these 33 links and the old test on simulation in time still gets its registered answer; its date may lie before the verdict."
**Action, B:** "Prepare a new agent campaign v17-c4 for 0.8.0 with tasks for runs in time and reactors, and ask for its session count and cost on a card before any session runs."

## Card `ofs-08-rel080-standing`: three standing acceptances for the optional parts, on four platforms

Three acceptances the user gave for earlier releases must be given again, because the files they rest on changed: 0.8 brings the optional parts to Linux on Arm, macOS and Windows.
1. **External models** (the C1 reactor) run as a separate process that is labelled "not a sandbox": it does not protect the computer against a harmful model. This now holds on Windows and macOS too.
2. **Licences of the optimisation part** (`nlp`): the same licences as accepted before, and those the user accepted for Windows and macOS on the cards `ofs-08-x07b-platforms` and
   `ofs-08-casadi-runtime`. Pyomo is now needed only for the trust-region study on Linux. The checks of all four platforms list no licence outside these.
3. **Licences of CoolProp and the LCA part**: unchanged, but for Microsoft's runtime library in CoolProp's Windows package, accepted on card `ofs-08-coolprop-windows`.

- **A (recommended). Accept all three for 0.8.0.**
- **B. Not all.** The user writes which one not; that part is then left out of 0.8.0 or changed.

**Default without an answer:** the release is prepared, but not cut.
**Action, A:** "For 0.8.0, accept again: M02 N1 (external models run in a child process labelled 'not a sandbox', on Linux, macOS and Windows); M03 N1 (the licences of the optional nlp environment on the four platforms); and the coolprop and lca licences. Write the rows at the release candidate with the scopes of part 3 of amendment A-18, which is accepted, if the files in those scopes are the same as at commit a572b1d0e or differ only in records taken again whose licence lists are equal; their date may lie before the verdict."
**Action, B:** "Do what the user writes on this card."
