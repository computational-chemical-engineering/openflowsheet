#!/usr/bin/env bash
# parfiles.sh <tag> <workers> <test files...>: each test file in its own pytest process, <workers> at a time.
# Own basetemp and log per file; one summary line; exit 1 if any file fails. Run from the worktree under test.
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
export PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src
tag=$1; n=$2; shift 2
export L=$HOME/.cache/line07/$tag.d B=$HOME/.cache/line07/pt/$tag; mkdir -p "$L" "$B"
one() { k=$(echo "$1" | tr '/.' '__'); t=$SECONDS
  nice -n 5 pytest -q -p no:cacheprovider --basetemp "$B/$k" "$1" > "$L/$k.log" 2>&1; rc=$?
  echo "$rc $1 $((SECONDS-t))s $(tail -1 "$L/$k.log")" >> "$L/results.txt"; }
export -f one
: > "$L/results.txt"
printf '%s\n' "$@" | xargs -P "$n" -I{} bash -c 'one {}'
bad=$(awk '$1!=0' "$L/results.txt" | wc -l); done_=$(wc -l < "$L/results.txt")
awk '$1!=0' "$L/results.txt"
echo "parfiles $tag: files $done_ of $#, failed files $bad, passed $(grep -oE '[0-9]+ passed' "$L/results.txt" | awk '{s+=$1} END{print s+0}'), skipped $(grep -oE '[0-9]+ skipped' "$L/results.txt" | awk '{s+=$1} END{print s+0}')"
[ "$bad" = 0 ] && [ "$done_" = $# ]
