"""The v0.1 release's package set, shared by the tests that read v0.1's evidence.

One definition (K0c): the support-envelope quote's denominator
(`tests/test_t08_w2_support_envelope.py`) and the v0.1.0 changelog's review table
(`tests/test_t08_w4_changelog.py`) both read it, so a later package id never joins either by a
pattern match.
"""

from __future__ import annotations

#: The v0.1 packages, the quote's denominator: P00-P03, K01-K06, T01-T07 and T05b. An explicit
#: frozen set, not a pattern: a later id (K0, K07, P99, PERF) never joins it (codex K0-RES).
V0_1_PACKAGES = frozenset(
    {
        "P00", "P01", "P02", "P03",
        "K01", "K02", "K03", "K04", "K05", "K06",
        "T01", "T02", "T03", "T04", "T05", "T05b", "T06", "T07",
    }
)  # fmt: skip

#: The v0.1.0 changelog's review table: the v0.1 packages and T08, the release's own package
#: (its v0.1 evidence and release candidate; DECISION K0-21).
V0_1_REVIEWED = V0_1_PACKAGES | {"T08"}
