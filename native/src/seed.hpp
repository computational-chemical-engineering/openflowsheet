// ADR 0079 Step 0 (WO K0): the K1 seed, faithful ports of two interpreted functions of
// `openflowsheet/methods/cubic_pr.py`. Each is bitwise equal to its oracle on the reference
// fingerprint (design PERF-P2 §7.6a): the same IEEE operations in the same order, libm
// transcendentals at the oracle's call sites, numpy's fast paths mirrored (`x**3` as
// `std::pow(x, 3.0)`). Compiled under the §6.4 contract: no contraction, no fast-math.
#pragma once

#include <cstddef>

namespace ofs::kernels {

// `cubic_roots(big_a, big_b)`: the real roots Z > B of the PR cubic at n points, ascending,
// NaN where a root does not exist, written row-major into out (n x 3).
void cubic_roots(const double *big_a, const double *big_b, std::size_t n, double *out);

// `_dot(a, b)`: sum_k a[i, k] * b[i, k] left to right in component order, per row i of two
// row-major (m x c) arrays (c >= 1), written into out (m).
void dot(const double *a, const double *b, std::size_t m, std::size_t c, double *out);

// D5's runtime self-test: `a * b + c` from runtime arguments (0.0 unfused and -2^-54 fused at
// a = 1 + 2^-27, b = 1 - 2^-27, c = -1), and a division for the subnormal probe.
double fp_multiply_add(double a, double b, double c);
double fp_divide(double a, double b);

}  // namespace ofs::kernels
