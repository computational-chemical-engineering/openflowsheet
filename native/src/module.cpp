// ADR 0079 Step 0 (WO K0): the call boundary. Inputs arrive as C-contiguous float64 arrays
// (the Python wrapper converts first), outputs are written in place into arrays the caller
// allocated, and each output call returns the data pointer it wrote to so that a test can
// assert that no copy was made (design PERF-P2 §6.3). Every argument is `noconvert`: an
// implicit conversion would write into a temporary and lose the result.
#include <nanobind/nanobind.h>
#include <nanobind/ndarray.h>
#include <nanobind/stl/string.h>
#include <nanobind/stl/tuple.h>

#include <cstdint>
#include <stdexcept>
#include <string>
#include <tuple>

#include "build_info.hpp"
#include "seed.hpp"

namespace nb = nanobind;

using In1 = nb::ndarray<const double, nb::ndim<1>, nb::c_contig, nb::device::cpu>;
using In2 = nb::ndarray<const double, nb::ndim<2>, nb::c_contig, nb::device::cpu>;
using Out1 = nb::ndarray<double, nb::ndim<1>, nb::c_contig, nb::device::cpu>;
using Out2 = nb::ndarray<double, nb::ndim<2>, nb::c_contig, nb::device::cpu>;

namespace {

std::uintptr_t cubic_roots(In1 big_a, In1 big_b, Out2 out) {
    const std::size_t n = big_a.shape(0);
    if (big_b.shape(0) != n || out.shape(0) != n || out.shape(1) != 3)
        throw std::invalid_argument("cubic_roots: shapes (n,), (n,), (n, 3) expected");
    ofs::kernels::cubic_roots(big_a.data(), big_b.data(), n, out.data());
    return reinterpret_cast<std::uintptr_t>(out.data());
}

std::uintptr_t dot(In2 a, In2 b, Out1 out) {
    const std::size_t m = a.shape(0), c = a.shape(1);
    if (b.shape(0) != m || b.shape(1) != c || out.shape(0) != m || c == 0)
        throw std::invalid_argument("dot: shapes (m, c), (m, c), (m,) with c >= 1 expected");
    ofs::kernels::dot(a.data(), b.data(), m, c, out.data());
    return reinterpret_cast<std::uintptr_t>(out.data());
}

// The structured-return probe (K0 acceptance): the shape of a fixed-set solve's result as
// design §6.2 describes it, at 3 slots of C components and 4 removal records. Slots are
// (model index, root, n as a tuple), then T, the residual, the iteration count and the removal
// records (kind, slot index, value). The values are derived from the input so the call does
// real work and the result cannot be cached.
using Slot = std::tuple<int, int, nb::tuple>;
using Record = std::tuple<int, int, double>;
using Structured = std::tuple<std::tuple<Slot, Slot, Slot>, double, double, int,
                              std::tuple<Record, Record, Record, Record>>;

Structured structured_probe(In2 n_in, double temperature) {
    if (n_in.shape(0) != 3 || n_in.shape(1) < 1)
        throw std::invalid_argument("structured_probe: n of shape (3, c), c >= 1, expected");
    const std::size_t c = n_in.shape(1);
    const double *n = n_in.data();
    auto row = [&](std::size_t s) {
        nb::list values;
        for (std::size_t k = 0; k < c; ++k) values.append(n[s * c + k]);
        return nb::tuple(values);
    };
    auto slot = [&](std::size_t s) { return Slot(static_cast<int>(s), static_cast<int>(s % 2), row(s)); };
    double residual = 0.0;
    for (std::size_t k = 0; k < 3 * c; ++k) residual = residual + n[k] * n[k];
    auto record = [&](int r) { return Record(r % 2, r % 3, n[static_cast<std::size_t>(r) % (3 * c)]); };
    return Structured({slot(0), slot(1), slot(2)}, temperature, residual, 7,
                      {record(0), record(1), record(2), record(3)});
}

}  // namespace

NB_MODULE(_core, m) {
    m.doc() = "openflowsheet-native: compiled kernels of OpenFlowsheet (ADR 0079), Step 0";
    m.attr("KERNEL_SOURCE_SHA256") = OFS_KERNEL_SOURCE_SHA256;
    nb::dict build;
    build["compiler_id"] = OFS_COMPILER_ID;
    build["compiler_version"] = OFS_COMPILER_VERSION;
    build["cxx_flags"] = OFS_CXX_FLAGS;
    build["system_processor"] = OFS_SYSTEM_PROCESSOR;
    m.attr("BUILD_INFO") = build;

    m.def("fp_selftest", &ofs::kernels::fp_multiply_add, nb::arg("a"), nb::arg("b"), nb::arg("c"),
          "a * b + c from runtime arguments: 0.0 unfused, -2**-54 fused at a = 1 + 2**-27, "
          "b = 1 - 2**-27, c = -1 (design PERF-P2 §6.4).");
    m.def("fp_divide", &ofs::kernels::fp_divide, nb::arg("a"), nb::arg("b"),
          "a / b from runtime arguments: the subnormal probe 2**-1022 / 2 == 2**-1023.");
    m.def("noop", []() {}, "The empty call: the crossing cost alone.");
    m.def("cubic_roots", &cubic_roots, nb::arg("big_a").noconvert(), nb::arg("big_b").noconvert(),
          nb::arg("out").noconvert(), "The PR cubic's roots into out (n, 3); returns out's data pointer.");
    m.def("dot", &dot, nb::arg("a").noconvert(), nb::arg("b").noconvert(), nb::arg("out").noconvert(),
          "Row-wise left-to-right dot product into out (m,); returns out's data pointer.");
    m.def("structured_probe", &structured_probe, nb::arg("n").noconvert(), nb::arg("temperature"),
          "A structured return: 3 slots of C components and 4 removal records.");
}
