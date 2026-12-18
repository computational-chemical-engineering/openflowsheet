#!/usr/bin/env bash
# LINE07 blind runner: run.sh <name> <command...>
# Runs the command detached in the current directory, full log to ~/.cache/line07/<name>.log, PID to <name>.pid.
# Blocks until it ends and prints ONE summary line (start it with run_in_background; stop it by `kill $(cat <pid>)`).
# The summary is the log's last line that starts with PASS, FAIL, GATE or SUMMARY, or else the exit code alone.
# Registered with jobwatch (hub procedure shared/procedures/jobwatch.md) when `jobrun` exists: set LINE07_EXPECT
# (seconds, default 7200; jobwatch kills at 3x) and LINE07_CORES (default 1); LINE07_QUIET=1 makes it a quiet
# timing job once jobwatch quiet windows are enabled on the host (not on TR09 yet: jobrun refuses --quiet).
set -u
name=$1; shift
dir=$HOME/.cache/line07; mkdir -p "$dir"
log=$dir/$name.log; pidf=$dir/$name.pid
if command -v jobrun >/dev/null 2>&1 && command -v jobwait >/dev/null 2>&1; then
  job="line07-$name-$$"
  extra=()
  [ "${LINE07_QUIET:-0}" = 1 ] && extra+=(--quiet)
  started=$(jobrun --expect "${LINE07_EXPECT:-7200}" --cores "${LINE07_CORES:-1}" --owner OpenFlowsheet-TR09 \
    "${extra[@]}" "$job" bash -c 'echo $$ >"$0"; l=$1; shift; exec "$@" >"$l" 2>&1 </dev/null' "$pidf" "$log" "$@" 2>&1)
  case "$started" in STARTED*) ;; *) echo "$name rc=125 | jobrun refused: $(echo "$started" | tail -1 | cut -c1-200)"; exit 125;; esac
  rc=
  while [ -z "$rc" ]; do
    out=$(jobwait "$job" 2>&1)
    rc=$(echo "$out" | grep -o ' ENDED .* rc=[0-9-]*' | grep -o 'rc=[0-9-]*' | tail -1 | cut -d= -f2)
    case "$out" in *KILLED*) rc=${rc:-137};; *cancelled*|*rc=unknown*) rc=${rc:-130};; esac
    [ -z "$rc" ] && sleep 5
  done
else
  setsid bash -c '"$@"' _ "$@" >"$log" 2>&1 < /dev/null &
  pid=$!; echo "$pid" >"$pidf"
  wait "$pid"; rc=$?
fi
line=$(grep -E '^(PASS|FAIL|GATE|SUMMARY)' "$log" | tail -1)
[ -z "$line" ] && line=$(tail -1 "$log" | cut -c1-200)
echo "$name rc=$rc | $line | log $log"
exit "$rc"
