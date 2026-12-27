# LINE08-D08-F7-CHECK3: independent check of `docs/derivations/F7-absent.md`

`derivation-checker`. Worktree `.claude/worktrees/f7` (branch `wp/F7`, a7c682f77). Read only: change no file there, commit nothing. Temporary files in a folder of your own (`mktemp -d -p ~/.cache/line07`).

**Budget.** 150k tokens of context. A production change in the phase service is built on this document next, so a wrong sentence costs more than a slow check. Re-derive before you read the document's own derivation; do not reuse `f7_absent.py`.

**Claims to check, in order of weight.** A volume holds N_j > 0 of the present components, in one or two stable phases; component c has N_c = 0 and enters.
1. The shares s_p = W_p / sum W_q with W_p = n_p / phi_cp, and the right-hand sides g_c of section 1's table, for (T, P), (P, H), (U, V) and (T, V). Check with your own numbers: a full flash re-solved at small N_c, on a model you write yourself (two present components, two phases, any non-ideal equation of state or activity model),
   and against at least two rows of the document's table (state A2: Peng-Robinson, EDC 2 and VC 3 mol, 390 K, 12 bar, HCl entering; the parameters are those of `cubic.pr-v1` in `src/`).
2. At fixed (P, S) the derivative does not exist: dT/dN_c goes as ln N_c.
3. The phase set stays the same for a small enough N_c. Look for a counterexample: a component that opens a new phase at any trace.
4. Section 4: the block of absent components decides the rank; the drum's J_cc = -sum F_p s_p/n_p; the recycle's determinant 1 - s_L. Is the present components' block really untouched?
5. Section 3: order 1 cannot make N_c negative under the stated premise; an accepted +0.0 with a nonzero row loses matter. Look for a counterexample within the premise.

**Output (at most 300 words, in your report, no file):** per claim: confirmed, wrong, or not decided, with the number that shows it; the largest difference of your values from the document's; which statements you did not check. "Not found" is not "absent": say what you searched.

Environment: `/home/eajfpeters/Code/OpenFlowsheet/.venv/bin` first on PATH, `PYTHONPATH=src`, `OPENBLAS_NUM_THREADS`, `OMP_NUM_THREADS`, `MKL_NUM_THREADS` = 1; runs through `~/.cache/line07/light.sh`, each in about a minute.
