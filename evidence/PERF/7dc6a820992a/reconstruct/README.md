# PERF-2b reconstruction pack: archive and how to rerun the proof

`pack.tar.xz` (80 436 bytes, sha256 `e564b4be190c12064132d2d53db459e802d1df7f0d1e57eb1bd44016398b4248`) holds
the preimage pack of the PERF-2b reconstruction proof (`benchmarks/perf/reconstruct.py`): 542 files under
`pack/`, whose listing is `pack-listing.json` beside it (`listing_sha256` `ad2d52d8bf66...`, codex PERF-2b-RES).
It was written with `tar --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner --format=gnu` and
`xz -9e -T1` (DECISION PERF-2d-2); PERF-2e committed it (codex PERF-2d-RES).

## Checkout

The proof reads the sources at two pinned commits by `git archive` (`COMPILER_MODULES` from each one's
`src/openflowsheet/compile/structure_v2.py`, the `cubic.pr-v1` modules from its `methods.json`), so the clone
needs the full history, not a shallow one:

    git clone <the repository> && cd <it>          # no --depth
    git cat-file -e 8e405f27aebd7578f06943946667dde21b50897f^{commit}   # P0_SHA
    git cat-file -e 3e5620f198fcae1df18317366b8577fdefd1cc15^{commit}   # HEAD_SHA

Both must succeed (they are on `wp/PERF`, and on `main` once that branch is merged; a merge commit keeps them).
Run from the repository root with the project's environment (`PYTHONPATH=src:.`).

## Extract (never a bare `tar -x`)

    python benchmarks/perf/reconstruct.py --extract <a new, empty directory D>

It checks the archive's sha256 against the pin first, refuses any member that is absolute, has a `..` part,
lies outside `pack/` or is not a regular file or a directory (no symbolic or hard links, no devices), refuses a
non-empty `D`, writes `D/pack`, and prints `PASS extract ... files=542 listing_sha256=ad2d52d8...` only when the
extracted pack's listing is `pack-listing.json`'s.

## Check

    python benchmarks/perf/reconstruct.py --check --pack D/pack --causality --controls

Expected (PERF-2d, 938e29e0): `archive_sha256=e564b4be... pinned=OK`, `listing_sha256=ad2d52d8... committed=OK`,
`PASS reconstruction affected=22 F1=7 F5=6 F5D=1 S1=5 X2=3 required=22/21 reversed_leaves=362 failures=0`,
`without_PERF2 registry_sha256 498ce4256851 -> 1b705c146ca7 snapshot_sha256 384910f39ad2` and
`PASS controls caught=6/6`. The strict judge's raw FAIL on count-run3 (`run.py --identity`) stays a FAIL; this
proof is separate from it, never a mask.
