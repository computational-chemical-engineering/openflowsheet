# Review W3-CI1-F3 (reviewer, one pass), 2026-12-19

Scope: `git diff 467db003..ac983f64` on wp/W3 against W3 rulings §24.1 to §24.6. Brief
`docs/briefs/LINE07-W3-CI1-F3-review.md` (main).

**Verdict: sound. No must-fix. One should-fix (test strength), three notes.**

## Questions

1. **Holds.** `phase/contract.py:776-785` `_exact_blockers` keeps the ids of `blocked_by`, in order, whose
   `blocked_direction` entry is `< 0.0`. That is an exact comparison with no tolerance. Basis in `numerics/newton.py`:
   `blocked_by` is the α_max = 0 branch of `_bound_aware_alpha` (1037-1043; `crossing` needs a raw entry `< 0.0`).
   It is computed on the direction `_bound_aware_step` returns, which at α_max = 0 is the raw direction
   (`_release_step` 1263-1269, passed through at 1130-1131). `_blocked_direction` (1273-1290) differs from that
   direction only on Z*, where it writes `+0.0` from the same `_released` call. So B = `blocked_by` \ Z*, exactly.
   No input drops a blocker that is not on Z*, and no Z* entry is counted (`-0.0` and NaN cannot enter `blocked_by`).
   The observation loop reads B (765), as §24.4 says. `phase_amounts` values are per component
   (`v2_compiled_run.py:1111-1133`). So when a Z* id maps to L and comes before the real blocker, `amount:P:L` now
   records the blocker's value. That is what the ruling intends.
2. **Holds.** Only the hook changed. The residual/Jacobian path and `newton.py` are untouched. AC-3's basis
   (pass/fail ids) does not by itself show that attempt outcomes are unchanged, so I probed directly. I wrapped
   `_Run.blocked` on the default kernel with thread pins and ran tests/w3, f5, x08 and f6: 14 hook calls (w3 9, f5 5,
   x08 0, f6 0). B differs from `blocked_by` once, in F3-N1's injected call. No native run holds a Z* blocker. The
   pass counts equal AC-3's head numbers.
3. **Holds.** F3-N1 injects the two Cl2 ids unconditionally (`tests/w3/test_row5_pb.py:509-545, 565-578`). It checks first
   that each is at x = 0, on bound 0 and at direction 0. Every guard sits before `returned.append`, so a swallowed
   assertion still fails the test at `len(returned) == 1`. It fails at 3e103665 (verified by the orchestrator).
   F3-N2 is a real control: at both commits it passes because a blocker with no slot gives `None`, and it catches a
   mutant that filters by name or by `phase_amounts`.
4. **Holds.** E (`tests/f6/test_route_derived.py:159-182`) asserts E-1's three clauses. F2
   (`tests/w3/test_row5_hr.py:727-734`) asserts F2-4 and F2-5 as worded, and F2-1 to F2-3 are unchanged. Nothing is
   relaxed beyond §24.2 or §24.3.
5. **Holds.** No pin moved. `phase/contract.py` is not in `COMPILER_MODULES` (`compile/structure_v2.py:86`).

## Findings

- **Should-fix (test):** F3-N2's −1e-3 does not pin "no tolerance". A filter `entry < -tol` with any tol < 1e-3
  passes both tests. Add a second value at the rounding scale, for example `np.nextafter(0.0, -1.0)` or −1.6e-17,
  by parametrizing `entry` (about 8 s more).
- **Note:** codehealth ran with `--base 3e103665`, not `main`. That is acceptable because 3e103665..467db003 is
  docs-only. Four doc anchors into `contract.py` drift by 2 lines.
- **Note:** F3-N1 could assert `returned[0] is not None` directly (the cause check implies it).
- **Note:** the hook builds the position map twice (contract.py:784, 736). This is O(n) per lifted block, so the
  cost is negligible.

Not examined: R-064's `_released` itself, the AC-1 kernel sweep and the AC-4/AC-5 numbers (taken from the log),
and the CI legs.
