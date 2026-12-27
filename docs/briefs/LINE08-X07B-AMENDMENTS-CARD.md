# Decision request: two amendments for optimisation on four platforms (to hub; acting session OpenFlowsheet-TR09)

Verify with `python3 ~/.claude/tools/decision_desk_verify.py D ofs-08-x07b-amendments --action "<text>"`, the text exactly as under "Actions on signature".

## Card `ofs-08-x07b-amendments`: accept the two rule changes behind optimisation on Windows, macOS and ARM Linux?

**What it is.** In 0.7 optimisation works on Linux x86-64 only. For 0.8 it is built, tested and independently reviewed on Linux x86-64, Linux aarch64, macOS arm64 and Windows x86-64. Two signed decision records (ADRs) must change for that. Nothing goes into main before the answer.

**Change 1: how we reach the solver (ADR 0032, Amendment 2).** The program now calls Ipopt through one small package (cyipopt) and no longer through PyNumero, which would need a compiler on every platform. On 16 test problems both routes gave the same answers (decisions within 7.4e-10). The solver runs only in an environment that our own `build` command made; one made by hand is refused. A platform stays supported only while its tests pass at the release.

**Change 2: how a replay compares two nearly singular solves (ADR 0025, Amendment 1).** We record how sensitive a solve is to small errors (an estimated condition number). For a nearly singular system that number is itself dominated by rounding: a sound optimum at a phase boundary gave 1.1e-7 difference between two processor types where 1e-9 is allowed, so its replay was called a mismatch. The new rule checks each record's number against itself, and compares two records directly only where the number is reliable.

**What you give up with change 2.** For nearly singular systems some real differences in that sensitivity number are no longer reported: up to 1.6 % in the case above, and any size where the system is singular to rounding. The results themselves, the error bound, the rank and the status are still compared.

**Known limit.** CoolProp on Windows is a separate card (`ofs-08-coolprop-windows`) and does not depend on this one.

**Question: accept them?**
- **A (recommended). Accept both.** The package goes into 0.8 after its last CI run.
- **B. Accept change 1 only.** Change 2 is taken out again. Optimisation still comes to four platforms, but the replay of an optimum at a phase boundary can report a mismatch on another processor type, and 0.8 says so.
- **C. Accept neither.** Optimisation stays on Linux x86-64 in 0.8, and the package waits.

**Default without an answer:** none is applied; the package waits outside main.

**Actions on signature:**
- A: "Accept ADR 0032 Amendment 2 and ADR 0025 Amendment 1 as written at wp/X07b 33c642c06, and merge wp/X07b into main when its CI is green."
- B: "Accept ADR 0032 Amendment 2 as written at wp/X07b 33c642c06; withdraw ADR 0025 Amendment 1 and its code; merge wp/X07b into main when its CI is green."
- C: "Accept neither ADR 0032 Amendment 2 nor ADR 0025 Amendment 1; wp/X07b does not merge into main."
