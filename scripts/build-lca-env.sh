#!/usr/bin/env bash
# Kept because the line files of releases 0.4 to 0.7 (release/lines/, item E01-G5-lca) name this
# path, and the release gate checks at every commit that it is there. The builder is
# `python -m openflowsheet.environments build lca`, which this calls for the checkout.
#
# Usage: scripts/build-lca-env.sh [prefix] [python]; defaults .venv-lca and .venv/bin/python
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PYTHONPATH="$ROOT/src" exec "${2:-$ROOT/.venv/bin/python}" -m openflowsheet.environments \
    build lca --prefix "${1:-$ROOT/.venv-lca}" --project none
