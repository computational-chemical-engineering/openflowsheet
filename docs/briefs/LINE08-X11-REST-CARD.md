# Decision request `ofs-08-x11-rest` (acting session OpenFlowsheet-TR09): three small items on property data, to 0.9 or in 0.8.0

The plan of X11 (property data and parameter fits) also put three items in 0.8 that the roadmap's list of 0.8 never named: fetching data from
web sources, record names for the quantities of X17, and fits of other forms than the ones there are. Nothing of them is built. The card
`ofs-08-tx-merge` moved the Joback estimator of the same package to 0.9, but did not name these three. One message that users see says
"Fits of other forms are planned for release 0.8"; it would be corrected.

**Question: may 0.8.0 come out without these three items?**
- **A (recommended). Move them to 0.9, with the Joback estimator.** No feature of 0.8 needs them.
- **B. Keep them in 0.8.0.** The release waits until they are built.

**Default without an answer:** the release of 0.8.0 is prepared, but not cut.

**Action on signature, A:** "Move X11's web fetchers, the record ids for X17's quantities and the further fits from 0.8 to 0.9 in the roadmap and X11's registration, and correct the message that promises other fits for release 0.8."
**Action, B:** "Keep X11's web fetchers, the record ids for X17's quantities and the further fits in 0.8.0 and build them before the release."
