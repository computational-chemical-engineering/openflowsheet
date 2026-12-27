# LINE08-X13-WO3b: the reactive point in the phase service and the compiler (ADR 0082 D1, D2)

Build lane, `opus-engineer`; the package's `reviewer` pass comes later. Rules: `docs/LINE08_RULES.md` sections on stops, git and runs only. Worktree `.claude/worktrees/x13`, branch `wp/X13` (wp/F7 is merged in). Do not spawn sub-agents, do not push.

**Budget.** 300k tokens of context planned, hard stop at 350k; at most 70k for reading before the first code. Read ranges, print one summary line per run. At the stop commit what is complete, write in `docs/X13_DECISIONS.md` where you stopped, and end.

**Task.** A state point of a unit can be a point at chemical equilibrium. Two groups, each with its own commits:
1. **D2, the phase service:** `FlashBasis.reacting: ReactingSystem | None = None`; with it set, `flash` and the opened-point route answer at TP and PH by `reaction.equilibrium` and `reaction.enthalpy`, with the derivatives of `reaction.response`. Slot limits, signature, refusals as D2 says.
2. **D1, the point's basis:** `state_points[].basis`, the registration rules with one invalid fixture each, `StatePointRequest.basis`, `StateInputs.inlets` in the place of `n`, the exact sum of the inlets, the refusals at binding, `reaction_equilibrium_not_converged(<instance>, <stage>)`, the evidence member `reaction_equilibrium`.
No registered unit, no descriptor in `std.json`, no kinetics, no index `node`: those are WO4 to WO6. Test with an unregistered probe unit, as `tests/f7/probes.py` does.

**Read.** `docs/adr/0082-X13-reactors.md` lines 27 to 51 and 100 to 117 (D1, D2, codes, evidence, what moves) and the rows E-X13-1 to E-X13-4. Spec `docs/derivations/X13-spec.md` 2.2 (the exact sum) and section 5 (the codes' parameters). `docs/X13_DECISIONS.md`: the paragraphs "For WO3b" (line 132) and line 89.
Code: `phase/{types,flash,contract}.py`, `material/{model,point_eval,point_solve}.py`, `units_v2/{types,manifest,compile}.py`, by function; `reaction/{structure,equilibrium,enthalpy,response}.py`, the public functions.

**Facts.**
- The kernel passes set S8, all sweeps and the hold-outs (X13-WO3c, PASS). It returns `accuracy` (sigma) and `near_threshold`; a state from the (h, P) system never carries the mark, one where the search in T ends can.
- An enthalpy flow outside the method's domain is the typed `enthalpy` today, as is a bracket without a state. Where the refusal must name the domain, tell the two apart.
- `reaction/*.py` joins `COMPILER_MODULES` (the import closure of `units_v2/compile.py`): `compiler_sha256` moves, and with it PERF-2 F1 and the F5D certificates. Re-take them last, in one commit of their own with the cause.
- F7-WO1 and WO2a changed the same compiler files for dynamic problems; `StateInputs.n` may have readers in `src/openflowsheet/dynamic/` and `units_v2/holdups.py`.
- `tests/test_package_imports.py` lists `dynamic` and `reaction`. `.codehealth/config.toml`'s layer order has `dynamic` and not `reaction`: add it where its imports put it, own commit, for the reviewer.

**Rules of the task.** No X13 order edits `compiled.py`, `material/{phase_id,state}.py` or a registry module: they move `BASE_MODEL_VERSION`; if one must change, stop and say so. A point without `basis` and a flash with `reacting=None` give the same bits as before. No existing manifest changes a byte.
No failure returns a state. The spec, the reference scripts and the registered values do not change. If a rule of D1 or D2 cannot be built as written, isolate your choice in one commit and log it; if it changes an interface of the ADR, stop.

**Acceptance.**
1. E-X13-1: one invalid fixture per registration rule, each refused with its own message; ST9 and ST10 with their inlets as two connections of one port, through a compiled point: A26's amounts. Control: one connection with the binary64 sum fails.
2. E-X13-2: manifest documents and descriptor SHAs of all shipped `std.*` units byte-identical.
3. E-X13-3: A10, A11, A13 (kernel part), A28, A32, H1 and H2 through `flash`, not the kernel directly; PS, TV and PBETA refused `capability_missing(..., conserved_basis)`; `reacting=None` bit-identical on F5's registered flashes.
4. E-X13-4: A8's three phases and TP3 of A31 within the limit E; a fixed set of E + 1 slots at TP is refused.
5. S8 through `flash`: 24 states OK by `x13_boundary.py --check --solver` with an adapter to the service.
6. A compiled probe unit with a `basis` point at (T, P) and at (h, P): the Jacobian against central differences with the measured floor quoted first; control: the derivative of the slot dropped fails. The solve closes the element balances to 1e-10 and the energy to 1e-9 RT n_tot.
7. Metadata of all v2 cases equal to the base's in every member under the base's source hashes (the method of F7-WO2a, `docs/F7_DECISIONS.md`).
8. `tests/x13`, `tests/f7`, `tests/f5`, `tests/f6`, the document, registry and layer tests (`tests/test_package_imports.py`, `tests/test_x01_example_plugin.py`, the message pages), F0, whole-tree ruff and mypy, `codehealth diff` without an unexplained rise.

Environment: `/home/eajfpeters/Code/OpenFlowsheet/.venv/bin` first on PATH, `PYTHONPATH=src`, `OPENBLAS_NUM_THREADS`, `OMP_NUM_THREADS`, `MKL_NUM_THREADS` = 1; runs through `~/.cache/line07/light.sh`, a wide test run through `~/.cache/line07/wide.sh`. Temporary files in a folder of your own (`mktemp -d -p ~/.cache/line07`), delete only there.
Scripts that clone or change directory: `set -euo pipefail`; faults only in scratch copies whose path you checked.
Decisions go into `docs/X13_DECISIONS.md`; register numbers from R-1150. **Report (200 to 300 words):** each acceptance number, DECISIONs, pins moved and why, what was not run, what the brief for WO4 to WO6 (one outcome brief) needs to know.
