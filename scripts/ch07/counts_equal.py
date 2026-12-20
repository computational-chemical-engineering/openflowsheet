"""CH07: compare two `benchmarks.perf.run --mode count` output directories.

    counts_equal.py DIR_BASE DIR_HEAD [--moved key1,key2,...]
    counts_equal.py --self-test

(docs/design/CH07-split-plan.md, WO-0.) Every `counts/**/*.json` must be equal after dropping
keys ending in `wall_s`, dropping the keys `via` and `caller` (frame provenance, which a
restructure moves by design) and rewriting `model` values `M<n>:<name>` to `M<n>`. Every
`samples.jsonl` record must be equal field by field except the run-to-run noise and provenance
fields in `_NOISE` (timings, load, memory, `git_sha`; DECISION CH07-WO0-MASK; the `log` path,
which holds the sha, CH07-M1-RULE-3) and the fields named by `--moved` (a hashed WO names the
certificate digests and `structural_sha256`, which follows `model_version`; `flags` is never
masked). One output line, `PASS counts files=<n> samples=<n>` or `FAIL <first differing path>`;
exit 0 or 1. `--self-test` checks those masks on a planted pair of directories.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

_DROPPED = ("via", "caller")
_NOISE = frozenset(
    ("exclusive_s", "other_s", "total_s", "load_before", "load_after", "peak_rss_mb", "git_sha")
    + ("log",)
)
_MODEL = re.compile(r"^(M\d+):.*$")


def _mask(node):
    """Return `node` with the masks applied."""
    if isinstance(node, dict):
        return {
            k: (_MODEL.sub(r"\1", v) if k == "model" and isinstance(v, str) else _mask(v))
            for k, v in node.items()
            if k not in _DROPPED and not k.endswith("wall_s")
        }
    if isinstance(node, list):
        return [_mask(v) for v in node]
    return node


def _first_diff(a, b, path=""):
    """Return the JSON pointer of the first difference between `a` and `b`, or None."""
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                return f"{path}/{k}"
            d = _first_diff(a[k], b[k], f"{path}/{k}")
            if d is not None:
                return d
        return None
    if isinstance(a, list) and isinstance(b, list):
        for i, (x, y) in enumerate(zip(a, b, strict=False)):
            d = _first_diff(x, y, f"{path}/{i}")
            if d is not None:
                return d
        return None if len(a) == len(b) else f"{path}/{min(len(a), len(b))}"
    return None if a == b and type(a) is type(b) else path


def _load_samples(path: Path, moved: set[str]) -> list:
    rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    return [{k: v for k, v in row.items() if k not in moved and k not in _NOISE} for row in rows]


def _compare(base: Path, head: Path, moved: set[str]) -> tuple[str | None, int, int]:
    """Return (first differing path or None, files compared, samples compared)."""
    names = sorted(str(p.relative_to(base)) for p in (base / "counts").rglob("*.json"))
    heads = sorted(str(p.relative_to(head)) for p in (head / "counts").rglob("*.json"))
    if names != heads:
        return next(f"counts file set: {n}" for n in set(names) ^ set(heads)), 0, 0
    for n in names:
        d = _first_diff(
            _mask(json.loads((base / n).read_text())), _mask(json.loads((head / n).read_text())), n
        )
        if d is not None:
            return d, 0, 0
    sb, sh = (
        _load_samples(base / "samples.jsonl", moved),
        _load_samples(head / "samples.jsonl", moved),
    )
    d = _first_diff(sb, sh, "samples.jsonl")
    return d, len(names), len(sb)


def _self_test() -> int:
    """Plant a base and edited heads; each case must give its expected verdict."""
    row = {"fixture": "F1", "flags": [], "log": "/w/851cac315d18/F1.log", "structural_sha256": "a"}
    cases = [  # (name, edit of the head's sample, --moved, expected first differing path)
        ("itself", {}, set(), None),
        ("log masked", {"log": "/w/868c53c6aa3f/F1.log"}, set(), None),
        (
            "structural unmasked",
            {"structural_sha256": "b"},
            set(),
            "samples.jsonl/0/structural_sha256",
        ),
        ("structural moved", {"structural_sha256": "b"}, {"structural_sha256"}, None),
        ("flags unmasked", {"flags": ["load"]}, {"structural_sha256"}, "samples.jsonl/0/flags/0"),
    ]
    failed = 0
    with tempfile.TemporaryDirectory() as tmp:
        for i, (name, edit, moved, expected) in enumerate(cases):
            for side, sample in (("base", row), ("head", {**row, **edit})):
                d = Path(tmp, str(i), side)
                (d / "counts").mkdir(parents=True)
                (d / "counts" / "F1.json").write_text(json.dumps({"model": "M1:x", "n": 1}))
                (d / "samples.jsonl").write_text(json.dumps(sample) + "\n")
            got = _compare(Path(tmp, str(i), "base"), Path(tmp, str(i), "head"), moved)[0]
            if got != expected:
                failed += 1
                print(f"self-test {name}: expected {expected}, got {got}")
    print(f"{'FAIL' if failed else 'PASS'} self-test cases={len(cases)} failed={failed}")
    return 1 if failed else 0


def main(argv: list[str] | None = None) -> int:
    if argv is None:
        argv = sys.argv[1:]
    if argv == ["--self-test"]:
        return _self_test()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("base", type=Path)
    ap.add_argument("head", type=Path)
    ap.add_argument(
        "--moved", default="", help="comma-separated samples.jsonl fields allowed to differ"
    )
    args = ap.parse_args(argv)
    diff, files, samples = _compare(args.base, args.head, {k for k in args.moved.split(",") if k})
    if diff is not None:
        print(f"FAIL {diff}")
        return 1
    print(f"PASS counts files={files} samples={samples}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
