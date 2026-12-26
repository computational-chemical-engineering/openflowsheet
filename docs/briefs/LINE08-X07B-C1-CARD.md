# Decision request: build `c1.reactor` on Windows? (to hub; acting session OpenFlowsheet-TR09)

Verify with `python3 ~/.claude/tools/decision_desk_verify.py D ofs-08-c1-windows --action "<text>"`, the text exactly as under "Actions on signature".

## Card `ofs-08-c1-windows`: build the PyMRM reactor on Windows in 0.8?

**What it is.** `c1.reactor` is the unit that runs a PyMRM reactor model in a separate process. On Windows the program refuses it today. The user asked for a design for Windows (card `ofs-08-x07b-platforms`, choice C). The design is there; this card asks whether to build it.

**What the design found.**
- It is feasible, without a new dependency and without a change of the reactor model or of any stored result.
- One known problem could sink it: on Windows, importing numpy can hang in the way this reactor process starts. A cure is designed. It was tried on Linux, where it does no harm; that it cures the hang on Windows is not shown. The first of the four work orders tests exactly this.
- Nothing has been run on Windows. No Windows machine is here, only GitHub's test machines.

**What it gives.** The reactor, and later external models, on Windows; the reactor tested on macOS and Linux ARM, where nobody has run it yet; and building the reactor's environment from a pip installation, which works on no platform today.

**What it costs.** About 560,000 tokens over five work orders, the review included (an estimate; recent orders went well over theirs), and 150 to 400 minutes on GitHub's test machines, which are not billed for a public repository.

**Good to know.** The four new reactor units of 0.8 run on every platform already. This card concerns one external research model.

**Question: build it, and when?**
- **A (recommended). Build it in 0.8, and the 0.8 release does not wait for it.** If the start and stop of the reactor process does not work on Windows after three test runs of the first work order, the work stops there, Windows stays refused in 0.8, and the rest goes to 0.9.
- **B. Build it in 0.9.** 0.8 is ready sooner; Windows stays refused until then, with a clear message.
- **C. Do not build it.** The reactor stays a Linux and macOS feature.

**Default without an answer:** nothing is built; Windows stays refused.

**Actions on signature:**
- A: "Build c1.reactor on Windows in 0.8 after docs/design/X07b-c1-windows.md (orders X07B-7 to X07B-10 and a review), accept ADR 0033 Amendment 1 as proposed there, and do not let the 0.8.0 release wait for it; stop after three test runs of X07B-7 if gates K1 to K5 are not green on Windows, and move the rest to 0.9."
- B: "Build c1.reactor on Windows in 0.9 after docs/design/X07b-c1-windows.md; in 0.8 it stays refused."
- C: "Do not build c1.reactor on Windows; it stays refused there."
