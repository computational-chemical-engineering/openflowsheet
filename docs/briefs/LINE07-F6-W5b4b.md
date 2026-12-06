# LINE07-F6-W5b4b (W2): CERT-2, the v2 certificate at routed outlets, on `std.flash`; E-F6-10 (e)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
**Hard budget 150k context**: at the cap commit what is complete, write in `docs/F6_DECISIONS.md` where you stopped,
end. Items are ordered by priority; drop from the end, never from the acceptance runs. No push. Report 200 to 300
words. Read narrowly (`grep -n`, `sed -n`); read by function. Do not read whole test files; read the one you copy.

The certificate ruling LINE07-F6-cert (`docs/derivations/F6-certificate-forms-ruling.md`, adopted with defaults
O1-O5) has two work orders; CERT-1 (forms) is on wp/X08. **This order is CERT-2**: the verifier routes from `x`
(R3), builds the routed rows of check (8) (R6), checks the run's claimed routing against its own (R7), carries
`near_threshold` (R8), and grades a dormant routed point `not_applicable(ZERO_FLOW)` (R10), on `std.flash`, which
W5b-4a/4a2 built. **One addition the ruling did not foresee (DECISION F6-W5b4a-2):** `fls_h_<port>` is declared
ṁ_port ĥ_port and the run subtracts Σ n_p h_p of the opening's assigned phases per opening (`V2Problem`,
`routed_enthalpy_rows`). The verifier must evaluate and differentiate `fls_h_<port>` from **its own** R3 assignment
the same way (the point's `<slot>.n`, `<slot>.h` from check (2)'s stored fresh evaluation; sum from +0.0 in
assignment order), never from the run's. Log your construction as DECISION F6-W5b4b-n; it is reviewed with
F6-W5b4a-2.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (head b7635ae6). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. No other agent runs. At b7635ae6:
battery GATE all 0 (4798 passed, 28 skipped, 16 xfailed; slice 8/8; F0 9/9), `compiler_sha256` 51efffd4,
`registry_sha256` d5636f2a. Edits: `verify/v2_certificate.py`; `application/v2_compiled_run.py` only §5's evidence
fields if CERT-2 needs one (the run's claimed `phase_routing`); tests under `tests/f6/` (`test_std_flash*.py`: remove
each strict xfail that names CERT-2 once it passes; a new `tests/f6/test_v2_certificate_routing.py`). `units_v2/`,
`std/`, `phase/`, `material/`, `methods/`, `models/`, `verify/phase_check.py` read only (R9: no compiler change).

## What is binding (read these lines only)

- The ruling: §2 (18-29), §4 R3 (82-97), R6 (117-129), R7 (130-145), R8 (146-149), R9 (150-160), R10 (161-166), §5
  (167-185), §7 CR-1..CR-8 (from `grep -n 'CR-1'`), §8 O3. R1, R2, R4, R5 are CERT-1's: read only where R6 refers.
- CERT-1's construction: `docs/F6_DECISIONS.md` `## F6-CERT1`; the flash: `## F6-W5b4a`, `## F6-W5b4a2`.
- Run side to mirror (do not call it from the verifier): `application/v2_compiled_run.py` module docstring "Routed
  outlets" (53-62), `phase_routing`, `_routed`, the `routed_enthalpy_rows` path.

## Amendments to the ruling's gates (DECISION LINE07-W5b4b-gates, orchestrator)

- **CR-1** at FLS-B75 (pure B, one-component support): the routing check and every routed row and `fls_h_<port>`
  row **pass**; the grade is `VERIFIED` but for the `phase_admissibility.*` `unsupported` set of finding
  F6-W5b2b-F4 (parked for the design lane; keep that one assertion strict xfail naming F4, with the check ids).
  **CR-1b (added):** FLS-1 duty (FEED-1 at C = 3, two-phase, W5b-4a2's C2 case through the route): `VERIFIED`, with
  `vapor` {VAPOR}, `liquid` {LIQUID}, the routing check and every routed row passing. CR-3, CR-4 run at CR-1b's `x`
  as well as at CR-1's (F4's `unsupported` checks are not failing ids).
- **CR-5:** "routing by slot ordinal" cannot fail on this method (DECISION F6-W5b4a2-2: candidates are ordered
  (VAPOR, LIQUID), which is D9's map). Use the variant W5b-4a2 built (D9's vapour-family step dropped), in the
  verifier: CR-1/CR-1b fail on their routed rows, named.

## Task (one commit each, `F6-W5b4b: ...`)

1. R3, R10 and the routed rows of check (1) incl. `fls_h_<port>` (CR-1, CR-1b, CR-2, CR-6).
2. R6 (check (8) matrix; CR-7) and R7, R8 (CR-3, CR-4, CR-5).
3. Remove the CERT-2 strict xfails in `test_std_flash*.py` (W5b-4a2's C2 both halves, C3; C1's CERT-2 part).
4. E-F6-10 (e): `cubic.pr-v1` water/n-hexane at 300 K, 5 bar in `std.flash` (two liquid-like FLUID phases, no
   vapour): the hexane-rich liquid goes to `liquid`, not `vapor`; through the route if the method's parameters and
   the route allow, else hand-assembled (say which); the grade stated. Look first at `tests/f6/routed_support.py`
   (`pr_inv`) for an existing PR fixture.

## Acceptance (judged on these alone)

- CR-1 to CR-8 as the ruling's §7 states them, with the amendments above; CR-8 includes CF-8 (the canonical-JSON
  SHA-256 of FEED-1, FEED 350 K, VLV-2, FB-04 S-2, MIX-1, MIX-Z, HTR-Q, HTR-L6000/L3000/L0 unchanged) and CERT-1's
  certificates bitwise unchanged; `compiler_sha256` 51efffd4 unchanged; `git diff b7635ae6 --
  src/openflowsheet/{units_v2,std,phase,material,methods,models}/ src/openflowsheet/verify/phase_check.py` empty.
- The W5b-4a/4a2 flash tests pass with exactly the CERT-2 xfails fewer (state the count before and after).
- E-F6-10 (e) as task 4.
- Battery: `~/.cache/line07/x08-w5b4b.sh` (copy `~/.cache/line07/x08-w5b4a2.sh`, GATE tag `f6-w5b4b`, diff base
  b7635ae6) through `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh x08-w5b4b <cmd>`, in the
  background; wait for its notice; report the GATE line, pytest counts and slice SUMMARY. Start it with at least 40k
  context left (about 80 min).

## Report (200 to 300 words)

Commits; CR-1, CR-1b to CR-8 with the failing-id sets and numbers; E-F6-10 (e); the GATE line and counts;
DECISIONs and findings; tokens used. Next (not yours): F6-W5b5 (Q1.A9 (c), E-F6-7).
