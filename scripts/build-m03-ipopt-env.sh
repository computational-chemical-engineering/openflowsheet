#!/usr/bin/env bash
# Build the environment of the optional general-NLP path (M03 WO-6, the [A10] audit of an Ipopt
# distribution; docs/m03-ipopt-audit.md), outside requirements.lock and outside the project .venv.
#
# Specification §9 and §14 N3: a user-space conda-forge environment, no root, no system packages.
# Nothing here is a dependency of the default install. The environment is:
#
#   <prefix>/                     conda-forge packages, exactly benchmarks/m03/nlp-conda-explicit.txt
#                                 (CPython 3.13.5, Ipopt 3.14.20, MUMPS 5.8.2, METIS 5.1.0, cyipopt
#                                 1.7.0, ampl-asl 1.0.0, OpenBLAS …), installed with no solve
#     lib/python3.13/site-packages  plus the PyPI wheels of benchmarks/m03/nlp-pip.lock, --no-deps
#                                 --require-hashes (the default runtime closure at the lock's
#                                 versions, pyomo 6.10.1, packaging)
#     share/m03-ipopt-notices/    notices read from upstream sources that a package's own recipe
#                                 names and hashes, where a package ships none or the wrong one
#                                 (libsqlite3, libuuid, PORD)
#   <cache>/                      micromamba (hash-pinned), its package cache and logs
#
# The CasADi wheel's bundled Ipopt is never used (ADR 0006 D2.4). Every downloaded artifact is pinned
# by hash. Using the environment needs PYTHONNOUSERSITE=1 (conda's CPython enables the user site);
# scripts/m03_ipopt_inventory.py sets it and records what was loaded.
#
# Usage: scripts/build-m03-ipopt-env.sh [prefix] [cache]
#        defaults: .venv-nlp and .reference-downloads/m03-ipopt (both git-ignored)
set -euo pipefail

cd "$(dirname "$0")/.."
ROOT="$PWD"
PREFIX="$(realpath -m "${1:-.venv-nlp}")"
CACHE="$(realpath -m "${2:-.reference-downloads/m03-ipopt}")"
mkdir -p "$CACHE"
LOG="$CACHE/build.log"
: >"$LOG"

MICROMAMBA_URL="https://conda.anaconda.org/conda-forge/linux-64/micromamba-2.9.0-0.tar.bz2"
MICROMAMBA_SHA256="8761c382127e6363bd9e0a2451aa3ef90d071a79133f736e2f759a3bf13040dd"
# Upstream sources whose URL and SHA-256 are the ones the conda package's own recipe
# (info/recipe/*.yaml) pins, read for one notice each that the package does not ship correctly:
#   libsqlite3  libsqlite-3.53.4-h0737f62_103 ships no notice at all
#   libuuid     libuuid-2.42.4-hcfc3c73_0 ships util-linux's top-level COPYING (GPL-2.0, the default
#               for util-linux code without its own licence); libuuid carries its own
#   libpord     mumps-seq-5.8.2-gfortran_hfb83c00_3's LICENSE excludes PORD and points at
#               PORD/README, which the package does not ship
SOURCES=(
    "libsqlite3|https://www.sqlite.org/2026/sqlite-autoconf-3530400.tar.gz|0e9483900e92cd5de8fd48d16bf9200145a61f7fd5be542a5ac81d8a9516eb9c|sqlite-autoconf-3530400/sqlite3.h|libsqlite"
    "libuuid|https://github.com/util-linux/util-linux/archive/refs/tags/v2.42.4.tar.gz|e1d38037dab761a2d39114d88a6744ffd5a4576efa29fe41e1dfbd8453891fe7|util-linux-2.42.4/libuuid/COPYING,util-linux-2.42.4/Documentation/licenses/COPYING.BSD-3-Clause|libuuid"
    "libpord|https://mumps-solver.org/MUMPS_5.8.2.tar.gz|eb515aa688e6dbab414bb6e889ff4c8b23f1691a843c68da5230a33ac4db7039|MUMPS_5.8.2/PORD/README|mumps-seq"
)

note() { echo "=== $* ===" | tee -a "$LOG"; }
fetch() { # fetch <url> <sha256> <target>
    [ -f "$3" ] || curl -sSfL -o "$3" "$1"
    echo "$2  $3" | sha256sum -c --quiet - || { echo "hash mismatch: $3" | tee -a "$LOG"; exit 1; }
}

note "micromamba"
fetch "$MICROMAMBA_URL" "$MICROMAMBA_SHA256" "$CACHE/micromamba.tar.bz2"
mkdir -p "$CACHE/micromamba"
tar -xjf "$CACHE/micromamba.tar.bz2" -C "$CACHE/micromamba" bin/micromamba
MM="$CACHE/micromamba/bin/micromamba"
export MAMBA_ROOT_PREFIX="$CACHE/root"

note "runtime environment $PREFIX"
rm -rf "$PREFIX"
"$MM" create -y -p "$PREFIX" -f benchmarks/m03/nlp-conda-explicit.txt >>"$LOG" 2>&1
PYTHONNOUSERSITE=1 "$PREFIX/bin/python" -I -m pip install --no-deps --no-cache-dir --require-hashes \
    --only-binary=:all: -r benchmarks/m03/nlp-pip.lock >>"$LOG" 2>&1

note "notices from recipe-named upstream sources"
for entry in "${SOURCES[@]}"; do
    IFS='|' read -r key url sha members package <<<"$entry"
    archive="$CACHE/$(basename "$url")"
    fetch "$url" "$sha" "$archive"
    target="$PREFIX/share/m03-ipopt-notices/$key"
    mkdir -p "$target"
    IFS=',' read -r -a member_list <<<"$members"
    for member in "${member_list[@]}"; do
        if [ "$key" = libsqlite3 ]; then # the header's opening comment is SQLite's notice
            tar -xzf "$archive" -O "$member" | sed -n '1,/^\*\{8,\}/p' \
                >"$target/$(basename "$member").notice"
        else
            tar -xzf "$archive" -O "$member" >"$target/$(basename "$member")"
        fi
    done
    printf '%s\n' "$url sha256:$sha members $members (pinned by $package's recipe)" >"$target/SOURCE"
done

note "fingerprint"
"$MM" list -p "$PREFIX" --explicit --md5 2>/dev/null | grep '^https' | sha256sum | sed 's/-$/conda packages/'
PYTHONNOUSERSITE=1 "$PREFIX/bin/python" -I -m pip freeze --all | sha256sum | sed 's/-$/pip freeze/'
echo "built $PREFIX (log: $LOG)"
