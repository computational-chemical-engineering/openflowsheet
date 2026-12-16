# LINE07-VS1: the verifier checks a claimed state instead of re-solving it (ADR 0065 D11 / ADR 0063 D8 amendment) (specifier)

Design lane, `specifier`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md`. Writes no production
code. Commit on `main` (docs only, named paths; another specifier commits on main at the same time). Budget about
200k context; read by `grep -n`/`sed -n`. Report 200-300 words.

## The question

The independent verifier costs about 2.8 times the solve on F5, because it re-runs discovery: it re-flashes the drum
twice (`point_checks`, `compiled_checks`) and re-flashes each outlet from (P, h) (`stream_point`), and every outlet of
an equilibrium stage is saturated, so each re-flash lands on a phase boundary (33 cold TP flashes each). Derive, from
first principles, what a certificate must establish and the cheapest independent checks that establish it, and write
it as a proposed amendment with numbered, falsifiable exit tests.

## Read first

- `docs/derivations/F5-perf-hypotheses.md` (cost model; tests 1-2; H1 and H7; remedy 2) and
  `docs/derivations/F5-REV-1-codex.md` (codex finding 2: verifier-local reuse only when full semantics match, poison
  the solver caches to confirm independence, never share the solver cache; long term an independent direct check of
  equilibrium, stability and balances, "at cost of losing separate rediscovery unless retained as audit").
- ADR 0065 (`docs/adr/0065-F6-unit-model-framework.md`): D11 (:321) and its Amendments 6 and 7; ADR 0063 D8 (:156, the
  verifier and its fresh composition); ADR 0064 D1 (:15) for what the flash claims. ADR 0080 D2.3 (the verifier's
  checks kept exact), D7.8 (fresh verifier).
- Code at `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/rr`: `src/openflowsheet/verify/stream_point.py`,
  `verify/v2_certificate.py` (`point_checks` :784, `compiled_checks` :304, the bitwise comparison :326),
  `verify/tangent_plane.py`, `verify/phase_check.py`.

## Facts established

- F5 profile at f7952f53: `certify` 33.0 s of 44.7 s; drum PH re-flashed in the verifier twice (44 TP each);
  `stream_point:V` and `:L` 33 TP each (saturated outlets at T₃ = 335.167776 K); `:H` (pure) 2, `:I` (feed) 5.
- The textbook basis: a phase split at (T, P) is the global Gibbs minimum iff the tangent-plane distance is ≥ 0 for all
  trial compositions at the tangent plane of the equilibrium phases (Baker, Pierce and Luks 1982), so one global TPD
  search at the overall composition decides stability for all phases at once.

## Deliver

1. `docs/derivations/VS1-certificate-checks.md`: the derivation. At least: what the certificate claims (equations
   satisfied, global Gibbs minimum at each equilibrium point, each stream's state consistent with its (P, h) and
   composition); for each claim the cheapest check that proves it independently of the solver (fresh providers, no
   solver cache); the uniqueness argument that makes "evaluate at the claimed (T, P, x) plus one tangent-plane test"
   equivalent to "re-flash from (P, h)" for a saturated stream, or the case where it is not; what independence is lost
   relative to rediscovery and whether an audit mode should keep rediscovery (and when it runs).
2. Proposed amendments (to ADR 0065 D11 and ADR 0063 D8, or one new ADR if cleaner; say which and why): decisions,
   exit tests with numbered assertions (including a negative control: a wrong claimed state, a metastable claimed
   phase set, a stream with the wrong h must each be refused), the interaction with ADR 0080 (D2.3 kept exact: which
   check ids and results change), and build-lane work orders (Opus) with acceptance checks.
3. Reference values with a generator script and `--check` for the negative controls.

## Rejected (do not reopen)

Sharing any cache between solver and verifier; dropping the stability check; trusting the solver's phase set.
