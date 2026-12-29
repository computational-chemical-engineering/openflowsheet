# X07b ruling 1, section 11: independent check (order LINE08-X07B-R3C)
Checked: `X07b-ruling-1.md` at 000e5a402, 11.2 to 11.5, 11.7 and 11.9. Claim 1 was derived before 11.2 was read. Scripts and logs: `~/.cache/line07/x07b-r3c/` (named in brackets). Names as in 11: N, e, r, L, b, eps. "Estimate" below is the number that `onenormest` returns; "norm" is the true 1-norm of the inverse. Tags: (d) derived, (m) measured, (r) read in the repository.

| Claim | Verdict |
| --- | --- |
| 1. h moves r by at most h (1 + r)/(1 - h), and e relatively by up to h/r | **HOLDS WITH A CORRECTION**: for the norm; it **fails for the estimate**, which is what the documents hold |
| 2. compare by r, floor 1e-14; by e only from r = 1e-5 | **HOLDS WITH A CORRECTION**: rule and limit stand; three sentences of the reason do not |
| 3. E1: e = 1/(N r) in each document, 1e-9 relative | **HOLDS** |
| 4. only a consistent move of e and r is lost | **HOLDS WITH A CORRECTION**: of its size |
| 5. MISMATCH to MATCH, never the reverse, for records the program wrote | **HOLDS**; two sentences next to it in 11.7 and 11.8 are false or incomplete |

## Claim 1
**Own derivation (d).** Let s(A) = 1/norm = min |Ax|/|x|. Then |s(A+E) - s(A)| <= |E| <= hN and |N' - N| <= hN. With r = s/N: r' - r = (s' - s)/N' + r (N - N')/N', so |r' - r| <= h (1 + r)/(1 - h). And |e' - e|/e' = |s - s'|/s <= h/r. The same as 11.2. Both bounds are reached: 253 cases in 60 digits, no violation, greatest ratio to each bound 1.000000 (m) [a_norm].
**For the estimate it fails.**
- Along one fixed vector v the bound is h times gamma, gamma = norm over estimate (d); the greatest ratio to claim 1's bound was 2.5e9 where v is a bad column, and 1.0000 to gamma times it (m).
- The estimator's path turns on signs and on an order of columns, so it jumps. **Counterexample:** 9 x 9, entries from {-1, -0.7, -0.5, 0.1, 0.3, 0.5, 1, 2}: the *same* matrix gives r = 0.0733138 with `OPENBLAS_CORETYPE` unset and `Haswell`, 0.0428204 (the exact value) on `Nehalem`, `Prescott`, `Sandybridge`: e is 42 % apart. Of 236 matrices selected because one rounding per entry makes them jump, 3 differ between kernels, by 15 % to 42 % (m) [f_jump, j_exact].
- So ADR 0025 Q1 has an answer: **yes, the path can differ, already between two kernels of one processor, and at a well conditioned matrix.** Such a pair is refused today and under the rule.
- Not seen on real matrices: SYN-001's five cases, 200 draws each: r moves by at most 2.4e-17, exact over estimate 1.000000 (m) [i_syn]; OPT-A3: exact over estimate - 1 = -1.1e-6, which is roundoff (m) [g_state].
- "h = n eps at n = 47" (11.2): committed objects go to n = 79, where n eps = 1.8e-14 is over the floor. There the floor rests on measurement, not on the bound (n = 300: 2.5e-17).

## Claim 2
**The rule and the limit stand.** E2 is nearly redundant with E1 and E3: from r = 1e-5 on, r's own tolerance is the relative 1e-9, so E2 refuses nothing that r and N accept by more than a few 1e-9 (d). 420 pairs of kernels on 42 own matrices: today's row refuses 44, the rule 0 (m) [c_kern].
**The table of 11.2 with own matrices** (cancelling flowsheet-like and dense, n = 18 to 300, each stored entry moved by -1, 0 or +1 unit in the last place) (m) [b_table]:

| | r = 1e-8 | r = 1e-5 |
| --- | --- | --- |
| ruling: greatest relative move of e; share over 1e-9 | 9.5e-10; 0 | 9.5e-13; 0 |
| own: the same, least to greatest over 6 kinds | 5.0e-10 to 3.2e-9; 0 to 0.54 | 1.2e-13 to 3.6e-12; 0 |

`noise.py` moves a quarter of the entries, all downward (m), so its numbers are low, by a factor of about 2 (estimate). The conclusion is the stronger for it: 1e-8 does not only lack a margin, it fails on 4 of the 6 kinds.

**Not right in the reason:**
1. *"No sound record was seen to fail between 1e-8 and 1e-5"* (11.2) **is false.** `docs/X07a_DECISIONS.md:232`, row X07a-L3: `b1_forward_phase_boundary.json`, r = 2.87e-7, macOS arm64 against Linux: e = 563097.6782451527 against 563097.6769593855, 2.28e-9 relative, refused (r). It supports the limit: 1e-8 would still refuse this pair, 1e-5 accepts its e (m) [h_rule].
2. *"At 1e-5 the margin is a factor 1000"* is for one rounding of one matrix. In that pair r moved by 6.5e-16, 60 times the "measured floor"; the margin on that evidence is about 15 (estimate).
3. **States.** The two records of OPT-A3 hold one revision and bit for bit one state, and its matrix is the same on the five kernels (m) [k_state, g_state]. So the ruling's evidence has no difference of states at all (11.6 says "about 1e-16"). Where the near-null direction is curved, one rounding in a balance moves the state by about eps/r and r by about as much (d). A fold, x^2 + 1 = 1 + d^2, the right side one rounding apart, each solution within 2.2e-16 of the other's equation (m) [g_state]:

| r | 1.15e-2 | 1.15e-3 | 1.15e-4 | 1.15e-5 | 1.15e-6 |
| --- | --- | --- | --- | --- | --- |
| r apart | 1.3e-14 | 1.3e-13 | 1.3e-12 | 1.3e-11 | 1.3e-10 |
| `rcond_1`'s row, today and under the rule | accepts | accepts | **refuses** | **refuses** | **refuses** |

So "one floor fits r" is right for one matrix factorized twice, and not for two sound states. ADR 0025 promises nothing here (section 12: not beyond a condition number of 1.6e4), and 11.9 says it is open; the amendment's text does not.

**11.9 on a changed path** ("passes only below r = 1e-14 or so and is refused above"): corrected, *a path that changes e by a part p passes where p r <= 1e-14*. Measured: p = 1.1e-3 passes at r = 4.5e-13 (m) [f_jump].

## Claim 3
The three members have one writer, `_measure` (`verify/regularity.py`), which forms r = 1/(N e) from the recorded N and e; `replace` in `screen`, the sensitivity and the boundary form do not touch them (r). 332 committed objects: E1 fails on none, 1/(N e) = r bit for bit in all. 4000 matrices at scales from 1e-300 to 1e300, and 398 with r down to 6e-309: worst E1 error 2.2e-16 (m) [e_scan, k_state]. No path found that breaks E1.
**For the builder:** written as 1/(N r), E1 raises `ZeroDivisionError` on an altered document (r = 5e-324, N = 0.1) (m). Refuse when N r is 0.

## Claim 4
Own code of E1 to E4 against `run/compare.py`: 72,000 pairs on six records, both orders. 7,684 are refused today and accepted by the rule, and every one has r < 1e-5, r apart by at most 1e-14, N within 1e-9 and E1 true (m) [h_rule]. No kind of alteration is missing from 11.4. Its sizes:
- "between 1e-9 and 1e-14/r" is to first order and leaves out the slack of N and of E1: up to about **1e-14/(r - 1e-14) + 3e-9**. Measured 2.4e-9 at r = 0.99e-5, where the text gives 1.0e-9.
- "below r = 1e-14 any": any *raise* (1e30 accepted, with b left as it was); a lowering only to r' = r + 1e-14.

## Claim 5
By claim 3, E1 passes on every record the program wrote, E2 is today's row, and nothing else is added: so never MATCH to MISMATCH (d). In 11.7 and 11.8:
- *"No committed JSON, YAML or text file holds a reported difference on the estimate"* **is false**: `docs/X07a_DECISIONS.md:232`, and as a path in `tests/conftest.py:75`.
- 11.8 misses a file. `test_m03_schemas.py` asks on macOS arm64 that the paths beyond the policy *equal* that row. Under the rule the estimate's path is no longer one of them, so the test turns red there until `tests/conftest.py` and row X07a-L3 drop it (r; not run on macOS).

## Corrections the amendment needs before it goes to the user
1. **Reason, first sentence** ("on every matrix"). Replace by: "Roundoff in a matrix moves the reciprocal condition number by at most about n eps, and the norm of the inverse relatively by that over the reciprocal, without bound. The recorded numbers come from an estimate and follow this only while the estimator takes the same path." Add the second measured case: r = 2.87e-7, 2.28e-9 apart between macOS arm64 and Linux.
2. **Limitation**, add: "The rule does not cover (a) an estimator that takes another path: 42 % apart on two kernels for a constructed matrix; (b) two states whose difference moves `rcond_1` by more than its tolerance; (c) a matrix singular to roundoff, where `rcond_1` may be null on one processor and a number on the other." On (c): 869 of 2998 matrices with dependent rows, one rounding per entry, `RANK_DEFICIENT` on both sides, sigma_min/tolerance down to 0.036, so outside 11.6's band of 0.1 to 10 (m) [h_rule].
3. **Limitation, on b** ("where the estimate exceeds `inverse_one_norm_threshold`"), and 11.2 and X07B-R3-1 ("enough where e <= L", "was not seen"): **wrong.** In row X07a-L3 e/L = 0.59 and b is 5.51e-8 against 1.80e-8, 3.7 times its floor: the scaled residual moved by 6.6e-14, 6 n eps. That pair stays a `MISMATCH` under the rule. Write: "near or above the threshold".
4. The sentence on committed files (claim 5), and the missing file in 11.8.

## Not decided, not checked
Whether a real flowsheet's matrix ever jumps (only SYN-001 and OPT-A3 were tried); any run on macOS, Windows, aarch64 or AVX-512; the ten replays of 11.5, the band and the slack in 11.6, the counts of files that name the id, and whether the id may stay v2 (the user's).
