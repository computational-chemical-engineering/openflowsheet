# Decision request: licences of the runtime libraries in CasADi's package (to hub; acting session OpenFlowsheet-TR09)

Verify with `python3 ~/.claude/tools/decision_desk_verify.py D ofs-08-casadi-runtime --action "<text>"`, the text exactly as under "Actions on signature".

## Card `ofs-08-casadi-runtime`: accept the compiler libraries that CasADi brings on Windows and macOS?

**What it is.** Optimisation (`nlp`) is to work on Windows and macOS in 0.8, in an optional environment that the user's machine downloads. CasADi, which that environment needs, contains a few small support libraries of the compiler it was built with. Its package does not contain their licence texts. Our licence check refuses a library without a text, so it would stop optimisation on Windows and macOS.

**Which libraries.**
- Windows: `libstdc++-6`, `libgcc_s_seh-1` (GCC runtime: GPL-3.0 with the exception that permits use by any program) and `libwinpthread-1` (part of mingw-w64; a permissive licence, understood to be MIT with a BSD part, still to be read from its source).
- macOS: `libc++` (LLVM; Apache-2.0 with the LLVM exception).

**What was accepted before.** The GCC runtime, on Linux (R-450). Card `ofs-08-x07b-platforms` accepted Microsoft's C++ runtime on Windows. `libwinpthread` is new.

**Good to know.** We do not distribute these files; the user's machine downloads CasADi's own package from PyPI. The finding comes from reading the packages. Nothing has been run on Windows or macOS yet. We also read the earlier acceptance of Microsoft's C++ runtime as including the copy, `msvcp140`, inside numpy's Windows package; choice A confirms that.

**Question: accept them?**
- **A (recommended). Accept, with the licence texts taken from the projects' own sources and kept in our repository.** If the text of `libwinpthread` turns out not to be permissive (MIT, BSD or similar), it is not accepted and comes back to the user.
- **B. Do not accept.** Optimisation stays refused on Windows and macOS in 0.8; Linux is not affected.

**Default without an answer:** they are not accepted, and the records for Windows and macOS are not made.

**Actions on signature:**
- A: "Accept for the optional nlp environment the GCC runtime libraries and libwinpthread in CasADi's Windows wheel, libc++ in its macOS wheel, and numpy's bundled msvcp140 on Windows, with licence texts taken from the upstream projects and committed; libwinpthread only if its text is permissive."
- B: "Do not accept the runtime libraries in CasADi's Windows and macOS wheels; optimisation stays refused on Windows and macOS in 0.8."
