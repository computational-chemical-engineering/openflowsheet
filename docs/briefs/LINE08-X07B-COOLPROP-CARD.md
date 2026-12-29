# Decision request: Microsoft's runtime library in CoolProp's Windows package (to hub; acting session OpenFlowsheet-TR09)

Verify with `python3 ~/.claude/tools/decision_desk_verify.py D ofs-08-coolprop-windows --action "<text>"`, the text exactly as under "Actions on signature".

## Card `ofs-08-coolprop-windows`: accept the Microsoft library that CoolProp brings on Windows?

**What it is.** CoolProp is the optional package for pure-fluid properties. In 0.8 it is to be locked and tested on all four platforms. Linux and macOS are settled. CoolProp 8.0.0's Windows package contains one extra file, `msvcp140`, Microsoft's C++ runtime library (its own text says "Microsoft C Runtime Library", 14.40.33810.0). The package does not state the licence of that file. Our rule stops at a library without stated terms.

**What was accepted before.** The same library, inside numpy's Windows package, for the optional optimisation environment (card `ofs-08-casadi-runtime`), and Microsoft's C++ runtime in that environment (card `ofs-08-x07b-platforms`). Neither names CoolProp.

**Good to know.** We do not distribute this file: the user's machine downloads CoolProp's own package from PyPI. A Windows user can already do that today; what is missing is our lock and our tests on Windows. Nothing of CoolProp has been run by us on Windows yet.

**Question: accept it?**
- **A (recommended). Accept.** CoolProp's Windows package goes into the lock and the licence record, with the file named as Microsoft's, and its tests run on Windows.
- **B. Do not accept.** The Windows package stays out of the lock. 0.8 says that CoolProp is not tested on Windows, as 0.7 does. The other three platforms are not affected.

**Default without an answer:** as B.

**Actions on signature:**
- A: "Accept Microsoft's C++ runtime library msvcp140 as bundled in CoolProp 8.0.0's Windows x86-64 wheel, for the optional coolprop extra; add that wheel to the lock and the licence record, and test it on Windows."
- B: "Do not accept the msvcp140 bundled in CoolProp 8.0.0's Windows x86-64 wheel; the wheel stays out of the lock, and 0.8 says that CoolProp is not tested on Windows."
