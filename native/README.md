# openflowsheet-native

Compiled solver kernels of [OpenFlowsheet](https://github.com/computational-chemical-engineering/openflowsheet)
(ADR 0079): C++17 through nanobind, each kernel a faithful port of an interpreted function that stays the oracle.
OpenFlowsheet selects the backend with `OFS_KERNEL` (`auto`, `native`, `reference`); without this package it runs
its interpreted path. Step 0 (WO K0) carries only the floating-point self-test and a seed (`cubic_roots`, `_dot`).

## Install

For performance, install OpenFlowsheet with its kernels, as a binary wheel only:

```
pip install "openflowsheet[native]" --only-binary openflowsheet-native
```

The `native` extra pins this package to exactly OpenFlowsheet's version. `--only-binary` keeps pip from building
the sdist when no wheel serves the platform: the install then fails at once instead of needing a C++ compiler, and
`pip install openflowsheet` (no extra) gives the reference path, which is always available. Nothing is downloaded at
run time. With the kernels installed, `OFS_KERNEL=auto` still runs the interpreted path until a kernel is qualified
for the platform (Step 0 qualifies none); `OFS_KERNEL=native` uses them or fails with the reason (a missing package,
another version, other kernel sources).

## Windows

The Windows wheel does not carry the Microsoft C++ runtime (`msvcp140.dll`): it uses the one the Microsoft Visual
C++ Redistributable for Visual Studio 2015-2022 (x64) installs, <https://aka.ms/vs/17/release/vc_redist.x64.exe>.
Without it the module cannot load: `OFS_KERNEL=auto` runs the interpreted path and says why, and
`OFS_KERNEL=native` fails with an error naming the Redistributable.

## Licences

This package is Apache-2.0 (`LICENSE`). The module compiles in nanobind 3.1.0 (BSD-3-Clause,
`third_party/nanobind/LICENSE`) and the tsl-robin-map it carries (MIT, `third_party/tsl-robin-map/LICENSE`); both
notices ship in every wheel under `.dist-info/licenses/` and in the sdist.
