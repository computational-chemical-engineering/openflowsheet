// The K1 seed (see seed.hpp). Each line names the oracle expression it ports; numpy's
// elementwise semantics are spelled out where they are not plain IEEE arithmetic.
#include "seed.hpp"

#include <cmath>
#include <limits>

namespace ofs::kernels {

namespace {

constexpr double kNaN = std::numeric_limits<double>::quiet_NaN();
constexpr double kPi = 3.141592653589793;  // math.pi

// np.clip(x, lo, hi) for float64: _NPY_MIN(_NPY_MAX(x, lo), hi), NaN propagating.
inline double np_clip(double x, double lo, double hi) {
    if (std::isnan(x)) return x;
    const double t = (x > lo) ? x : lo;
    return (t < hi) ? t : hi;
}

// np.maximum(x, y): (x >= y || isnan(x)) ? x : y.
inline double np_maximum(double x, double y) { return (x >= y || std::isnan(x)) ? x : y; }

// np.sort's float order: a < b, NaN after every number (npy::float_tag::less).
inline bool np_less(double a, double b) { return a < b || (b != b && a == a); }

}  // namespace

void cubic_roots(const double *big_a, const double *big_b, std::size_t n, double *out) {
    // Python's `2.0 * math.pi * k / 3.0` for k = 0, 1, 2, evaluated left to right.
    const double angle[3] = {2.0 * kPi * 0.0 / 3.0, 2.0 * kPi * 1.0 / 3.0, 2.0 * kPi * 2.0 / 3.0};
    for (std::size_t i = 0; i < n; ++i) {
        const double a = big_a[i];
        const double b = big_b[i];
        const double c2 = -(1.0 - b);
        const double c1 = a - 3.0 * b * b - 2.0 * b;
        const double c0 = -(a * b - b * b - b * b * b);
        const double shift = c2 / 3.0;
        const double p = c1 - c2 * c2 / 3.0;
        const double q = 2.0 * std::pow(c2, 3.0) / 27.0 - c2 * c1 / 3.0 + c0;
        const double disc = 18.0 * c2 * c1 * c0 - 4.0 * std::pow(c2, 3.0) * c0 + c2 * c2 * c1 * c1 -
                            4.0 * std::pow(c1, 3.0) - 27.0 * c0 * c0;
        const bool three = (disc > 0.0) && (p < 0.0);
        double z[3];
        if (three) {
            // m = 2 sqrt(-p/3); cos_arg = clip(3q / (p m), -1, 1); theta = arccos(cos_arg) / 3
            const double m = 2.0 * std::sqrt(-p / 3.0);
            const double cos_arg = np_clip(3.0 * q / (p * m), -1.0, 1.0);
            const double theta = std::acos(cos_arg) / 3.0;
            for (int k = 0; k < 3; ++k) z[k] = m * std::cos(theta - angle[k]) - shift;
        } else {
            // half = sqrt(max(q q / 4 + p^3 / 27, 0)); u = cbrt(-q/2 - copysign(half, q))
            const double half = std::sqrt(np_maximum(q * q / 4.0 + std::pow(p, 3.0) / 27.0, 0.0));
            const double u = std::cbrt(-q / 2.0 - std::copysign(half, q));
            const double single = ((u != 0.0) ? u - p / (3.0 * u) : 0.0) - shift;
            z[0] = single;
            z[1] = kNaN;
            z[2] = kNaN;
        }
        for (int pass = 0; pass < 2; ++pass) {
            for (int k = 0; k < 3; ++k) {
                const double f = ((z[k] + c2) * z[k] + c1) * z[k] + c0;
                const double df = (3.0 * z[k] + 2.0 * c2) * z[k] + c1;
                const double step = (df != 0.0) ? f / df : 0.0;
                z[k] = z[k] - step;
            }
        }
        for (int k = 0; k < 3; ++k) {
            if (!(z[k] > b)) z[k] = kNaN;
        }
        // np.sort along the three roots: insertion sort (stable) under np_less.
        for (int k = 1; k < 3; ++k) {
            const double v = z[k];
            int j = k;
            while (j > 0 && np_less(v, z[j - 1])) {
                z[j] = z[j - 1];
                --j;
            }
            z[j] = v;
        }
        out[3 * i + 0] = z[0];
        out[3 * i + 1] = z[1];
        out[3 * i + 2] = z[2];
    }
}

void dot(const double *a, const double *b, std::size_t m, std::size_t c, double *out) {
    for (std::size_t i = 0; i < m; ++i) {
        const double *ai = a + i * c;
        const double *bi = b + i * c;
        double total = ai[0] * bi[0];
        for (std::size_t k = 1; k < c; ++k) total = total + ai[k] * bi[k];
        out[i] = total;
    }
}

double fp_multiply_add(double a, double b, double c) { return a * b + c; }

double fp_divide(double a, double b) { return a / b; }

}  // namespace ofs::kernels
