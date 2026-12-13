# ADR 0079 Step 0 (WO K0): the compiled kernels of OpenFlowsheet, a separate distribution
# (ADR 0079 D2). The floating-point contract is design PERF-P2 §6.4 / ADR D5, set explicitly per
# compiler; nothing here may add fast-math, -march, FMA, FTZ/DAZ, OpenMP or a BLAS.
cmake_minimum_required(VERSION 3.18...3.31)
project(openflowsheet_native LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

if (NOT SKBUILD)
  message(WARNING "openflowsheet-native is built through scikit-build-core (pip install ./native)")
endif()

# KERNEL_SOURCE_SHA256 (design §6.6): sha256 over the lines "<sha256(file)>  <path>\n" of every
# file under src/ and this file, by path relative to native/, sorted. scripts/kernel_source_hash.py
# in OpenFlowsheet computes the same value and commits it; the module exports this one.
file(GLOB_RECURSE OFS_HASHED RELATIVE "${CMAKE_CURRENT_SOURCE_DIR}" CONFIGURE_DEPENDS
     "${CMAKE_CURRENT_SOURCE_DIR}/src/*")
list(APPEND OFS_HASHED "CMakeLists.txt")
list(SORT OFS_HASHED)
set(OFS_HASH_LINES "")
foreach(path IN LISTS OFS_HASHED)
  file(SHA256 "${CMAKE_CURRENT_SOURCE_DIR}/${path}" digest)
  string(APPEND OFS_HASH_LINES "${digest}  ${path}\n")
endforeach()
string(SHA256 OFS_KERNEL_SOURCE_SHA256 "${OFS_HASH_LINES}")
message(STATUS "KERNEL_SOURCE_SHA256 = ${OFS_KERNEL_SOURCE_SHA256}")

# The floating-point contract. Release flags are replaced, not appended to, so the optimisation
# level is the design's -O2 (/O2) whatever the generator's default.
if (CMAKE_CXX_COMPILER_ID MATCHES "GNU|Clang")
  set(CMAKE_CXX_FLAGS_RELEASE "-O2 -DNDEBUG")
  set(OFS_FP_FLAGS -ffp-contract=off -fno-fast-math -fno-unsafe-math-optimizations)
elseif (MSVC)
  set(CMAKE_CXX_FLAGS_RELEASE "/O2 /DNDEBUG")
  set(OFS_FP_FLAGS /fp:precise)
else()
  message(FATAL_ERROR "openflowsheet-native: no floating-point contract for ${CMAKE_CXX_COMPILER_ID}")
endif()
string(TOUPPER "${CMAKE_BUILD_TYPE}" OFS_BUILD_TYPE)
string(JOIN " " OFS_FP_TEXT ${OFS_FP_FLAGS})
set(OFS_CXX_FLAGS_TEXT "${CMAKE_CXX_FLAGS} ${CMAKE_CXX_FLAGS_${OFS_BUILD_TYPE}} ${OFS_FP_TEXT}")
string(STRIP "${OFS_CXX_FLAGS_TEXT}" OFS_CXX_FLAGS_TEXT)

find_package(Python 3.12 REQUIRED COMPONENTS Interpreter Development.Module
             OPTIONAL_COMPONENTS Development.SABIModule)
find_package(nanobind CONFIG REQUIRED)

# The kernels in their own library, so the contract applies to exactly the numerical code.
add_library(ofs_kernels STATIC src/seed.cpp)
target_compile_options(ofs_kernels PRIVATE ${OFS_FP_FLAGS})
set_target_properties(ofs_kernels PROPERTIES POSITION_INDEPENDENT_CODE ON)

nanobind_add_module(_core STABLE_ABI NB_STATIC NOMINSIZE src/module.cpp)
target_compile_options(_core PRIVATE ${OFS_FP_FLAGS})
target_link_libraries(_core PRIVATE ofs_kernels)
# The build's identity (fingerprint, design §7.6a), generated rather than passed as definitions
# so that flags with spaces and quotes survive every generator.
configure_file(src/build_info.hpp.in "${CMAKE_CURRENT_BINARY_DIR}/generated/build_info.hpp" @ONLY)
target_include_directories(_core PRIVATE "${CMAKE_CURRENT_BINARY_DIR}/generated")

install(TARGETS _core LIBRARY DESTINATION openflowsheet_native)
install(FILES qualified.toml DESTINATION openflowsheet_native)
