# LINE07-FB04-reg (SL-01): the FB-04 turbine registration (F5 registered case; E-F5-6, E-F6-16)

Design lane, `specifier`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first). Write
the registration and its reference values only; no production code, no push, no LLM session or billed call. Budget
about 90k context. Report at most 25 lines.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f5`, branch `wp/F5` (base 64fa9c19). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`.

## Why and what is fixed

The 0.7 vertical slice (`docs/derivations/LINE07-slice.md`, the user's choice 2026-11-29) takes the FB-04 turbine end
to end first. Its exits read this registration's numbers: E-F5-6 (`docs/adr/0064-F5-phase-equilibrium.md:122-126`,
D4 at :66-70: the isentropic reference is a PS state point, candidates = the method's, no phase declared), E-F6-16
(`docs/adr/0065-F6-unit-model-framework.md:466`), F6S.A10 (`docs/derivations/F6-std-seed.md:222`), and the slice's
S-2 and S-3 (`LINE07-slice.md` §5; tolerance classes I5 at :50; the default tolerances in S-2 apply until you rule).
The slice's Q6 (§10) gives defaults: superheated inlet at least 50 K above saturation; wet isentropic and actual
outlet with quality in [0.85, 0.95]; P_out >= 10 kPa; record `s05` (as F6S.A8); a textbook example if one fits
(name the source, edition and page; if none fits, say so and register synthetic values).

## Deliverable

1. `docs/derivations/FB04-registration.md`: the case (water, `composed.iapws95-v1`, `mat-v1` `h_mass`,
   `ELEMENTAL-ref-v1`; inlet T, P, mass flow; P_out; eta), the change set's shape (feed, turbine, sink; no declared
   phase anywhere), numbered falsifiable assertions FB04.A1.. with tolerances for: the isentropic PS point (beta, h,
   T), the actual outlet (beta, h, T), the shaft work W, the energy residual (tau_E), the opening signature at the
   isentropic point ({VAPOR}) and the closed one ({VAPOR, LIQUID}), and S-3's reopen start (P_O = P_I).
2. `benchmarks/f5/fb04/reference.json`: the values at 50 digits from `docs/derivations/scripts/s05_reference.py` (the
   independent IAPWS-95 route; extend the script with a `--fb04` mode if needed and give it a `--check` that
   recomputes and compares).
3. One commit on `wp/F5`, message `F5: FB-04 registration (specifier, SL-01)`, trailers
   `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
   `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`.

## Report (at most 25 lines)

The case numbers; source; each assertion's tolerance; the `--check` result; the commit sha; anything in Q6's
defaults you changed and why.
