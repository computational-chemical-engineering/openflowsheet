# Decision request: release the quantity check as 0.7.1, or wait for 0.8?

**What is wrong in 0.7.0.** A flowsheet document can give a unit parameter the wrong kind of quantity, and nothing stops it. Example: a feed pressure given as 2 634 450 K, a temperature. The program reads the number as pascal, solves, and reports the result as converged and verified.
Someone has to make that mistake in a document first. A normal wrong unit within the right kind (bar for pascal) is converted correctly. No result that the project has published is affected: in 316 test files not one parameter has the wrong kind.

**State of the repair.** Done and tested on the 0.8 branch (15 557 tests pass, no reference result moves). It also applies to 0.7.0 alone, as two small commits; its 12 tests pass there. With it, solving such a document is refused with a message that names the parameter. The separate `validate` command still calls the document ready.

**Question: what should be done with it?**
- **A (recommended). Release it as 0.7.1.** The program's main promise is that "verified" can be trusted, and here it can be wrong without a warning. Precedent: 0.5.1, also a small repair, went through the release checks in one day with one agent. Cost: that work and the computer time beside 0.8, and the PyPI approval by the user.
- **B. Wait for 0.8.0.** No extra work. The error stays in the published version until then, and nobody is told.
- **C. No release, but add a warning to the 0.7.0 release notes on GitHub.** Cheap and honest, but the program itself still accepts the mistake.

**Default without an answer:** B; the repair is in 0.8 in any case.

**Not covered by this card:** the tag, the publication on PyPI and any billed run of 0.7.1. They get their own cards.

**Actions on signature:**
- A: "Prepare the patch release 0.7.1 from v0.7.0 with the two LINE08-KIND commits, up to the release candidate and its checks."
- B: "Ship the LINE08-KIND repair with 0.8.0 only."
- C: "Add a known-issue note on the quantity check (LINE08-KIND) to the GitHub release notes of v0.7.0, and ship the repair with 0.8.0."
