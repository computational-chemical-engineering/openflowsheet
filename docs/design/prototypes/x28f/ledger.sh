#!/usr/bin/env bash
# ledger.sh <tag> <workers> <test dirs...>: ledger.py over every test file of the dirs, each file in its own pytest
# process, <workers> at a time, in the tree it is started from. Lines: ~/.cache/line07/<tag>.d/ledger.jsonl.
#   LINE07_CORES=<workers> .claude/skills/line07/run.sh <tag> bash docs/design/prototypes/x28f/ledger.sh <tag> <workers> <dirs...>
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
export PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
export PYTHONPATH=src:.:scripts:${X28F_PROTOTYPES:-docs/design/prototypes/x28f} X28F_STARTS=today
tag=$1; n=$2; shift 2
export L=$HOME/.cache/line07/$tag.d B=$HOME/.cache/line07/pt/$tag; rm -rf "$L" "$B"; mkdir -p "$L" "$B"
one() { k=$(echo "$1" | tr '/.' '__')
  X28F_LEDGER="$L/$k.jsonl" nice -n 5 python -m pytest -q -p no:cacheprovider -p ledger --basetemp "$B/$k" "$1" > "$L/$k.log" 2>&1
  echo "$? $1 $(tail -1 "$L/$k.log")" >> "$L/results.txt"; rm -rf "$B/$k"; }
export -f one
find "$@" -name 'test_*.py' -printf '%s %p\n' | sort -rn | cut -d' ' -f2 | xargs -P "$n" -I{} bash -c 'one {}'
find "$L" -name '*.jsonl' | sort | xargs cat > "$L/all.txt"; mv "$L/all.txt" "$L/ledger.jsonl"
awk '$1!=0 && $1!=5' "$L/results.txt"
echo "SUMMARY $tag: files $(wc -l < "$L/results.txt"), failed files $(awk '$1!=0 && $1!=5' "$L/results.txt" | wc -l), runs $(wc -l < "$L/ledger.jsonl")"
