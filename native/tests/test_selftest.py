"""ADR 0079 D5 / design PERF-P2 §6.4: the runtime floating-point self-test. Runs on every leg
before any numerical test (cibuildwheel's test command, then OpenFlowsheet's differential)."""

import math

import openflowsheet_native as native


def test_no_contraction() -> None:
    a, b, c = 1.0 + 2.0**-27, 1.0 - 2.0**-27, -1.0
    fused = math.fma(a, b, c)
    assert fused == -(2.0**-54)  # the probe distinguishes the two
    assert native.fp_selftest(a, b, c) == 0.0


def test_subnormals_kept() -> None:
    assert native.fp_divide(2.0**-1022, 2.0) == 2.0**-1023
    assert native.fp_divide(2.0**-1022, 2.0) != 0.0


def test_build_identity() -> None:
    assert len(native.KERNEL_SOURCE_SHA256) == 64
    flags = native.BUILD_INFO["cxx_flags"]
    assert "fast-math" not in flags.replace("-fno-fast-math", "")
    assert "/fp:fast" not in flags
    assert ("-ffp-contract=off" in flags) or ("/fp:precise" in flags)
    assert isinstance(native.QUALIFIED, tuple)
