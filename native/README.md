# openflowsheet-native

Compiled solver kernels of [OpenFlowsheet](https://github.com/computational-chemical-engineering/openflowsheet)
(ADR 0079): C++17 through nanobind, each kernel a faithful port of an interpreted function that stays the oracle.
OpenFlowsheet selects the backend with `OFS_KERNEL` (`auto`, `native`, `reference`); without this package it runs
its interpreted path. Step 0 (WO K0) carries only the floating-point self-test and a seed (`cubic_roots`, `_dot`).
