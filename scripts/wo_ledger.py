#!/usr/bin/env python3
"""A release line's work-order ledger: one checked list of every WO, exit and line item.

The ledger is ``docs/LINE<nn>_WORKORDERS.yaml`` (format ``wo-ledger-v1``); its ``line`` selects the
entry of ``LINES`` (ADRs, briefs, tags) it is checked against. ``--line`` picks the file; the
default is the current line. Modes:

``--check``  print one summary line; exit 0 when the ledger has no problem, else exit 1 and
             print one line per problem after the summary.
``--next``   the open, briefed and running WOs in ``order``, one line each.
``--ready``  exit 0 only when every exit and line item is ``met`` or ``moved`` (or ``partly`` with
             its rest moved by ``moved_by`` and no ``by``), no WO is open,
             briefed or running, every judged-miss is closed, no judged-pass ``wp/`` branch is
             unmerged, and the ledger has no problem.

A ``judged-miss`` stays a miss and stays in the count. Its row may name in ``closed_by`` the later
WOs whose own acceptance met what it missed; the miss is closed once each of them is judged-pass,
merged, or itself a closed miss.

``--state PATH`` adds a problem when the file at PATH does not quote the current summary line.

Brief ``docs/briefs/LINE07-LEDGER.md`` and its addendum fix the problem classes. Standard library
plus PyYAML; no ``openflowsheet`` import. Git is read with three subprocess calls, so a check
stays well under two seconds.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import NamedTuple

try:
    import yaml
except ImportError:  # pragma: no cover - the system python may lack PyYAML
    _VENV = Path(__file__).resolve().parents[1] / ".venv"
    if (_VENV / "bin" / "python").exists() and Path(sys.prefix).resolve() != _VENV.resolve():
        os.execv(str(_VENV / "bin" / "python"), [str(_VENV / "bin" / "python"), *sys.argv])
    raise

FORMAT = "wo-ledger-v1"
BRIEF_DIR = "docs/briefs"
MAIN = "main"

WO_STATUS = (
    "merged",
    "judged-pass",
    "running",
    "briefed",
    "open",
    "moved",
    "dropped",
    "judged-miss",
)
EXIT_STATUS = ("met", "partly", "open", "moved")
ITEM_STATUS = ("met", "open")
NEEDS_ORDER = ("open", "briefed", "running")


class Line(NamedTuple):
    """What a line's ledger is checked against.

    ``adrs`` holds (path, package, exit source). The exit source is "exit-tests" (every bold E-id
    in the "## Exit tests" section) or the WO ids whose table rows name the in-scope exits. The
    ``wp/`` merges looked at run from ``base_tag`` to ``end_tag``, or to main while that tag does
    not exist.
    """

    ledger: str
    brief_glob: str
    base_tag: str
    end_tag: str
    adrs: tuple[tuple[str, str, str | tuple[str, ...]], ...]


LINES = {
    "0.7": Line(
        ledger="docs/LINE07_WORKORDERS.yaml",
        brief_glob="LINE07-*.md",
        base_tag="v0.6.0",
        end_tag="v0.7.0",
        adrs=(
            ("docs/adr/0063-F4-property-methods.md", "F4", "exit-tests"),
            ("docs/adr/0064-F5-phase-equilibrium.md", "F5", "exit-tests"),
            ("docs/adr/0065-F6-unit-model-framework.md", "F6", "exit-tests"),
            ("docs/adr/0067-F8-identity-replay-evidence.md", "F8", ("F8-WO4", "F8-WO6")),
        ),
    ),
    "0.8": Line(
        ledger="docs/LINE08_WORKORDERS.yaml",
        brief_glob="LINE08-*.md",
        base_tag="v0.7.0",
        end_tag="v0.8.0",
        adrs=(("docs/adr/0066-F7-problem-ir-run-kinds.md", "F7", "exit-tests"),),
    ),
}
CURRENT = "0.8"

BOLD = re.compile(r"\*\*([^*]+)\*\*")
WO_TOKEN = re.compile(r"^(F\d-)?(WO\d+[a-z]?|S\d+[a-z]?|W\d+[a-z]?)$")
EXIT_BOLD = re.compile(r"\*\*(E-F\d-\d+)")
EXIT_ANY = re.compile(r"E-F\d-\d+")
WP_BRANCH = re.compile(r"wp/[A-Za-z0-9_-]+")
ANCHOR = re.compile(r"^(?P<path>[^:]+):(?P<line>\d+)$")


def _as_list(value: object) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(v) for v in value]
    return [str(value)]


def _section(lines: list[str], heading: str) -> list[str]:
    """The lines of the ``## <heading>...`` section, up to the next ``## `` heading."""
    out: list[str] = []
    inside = False
    for line in lines:
        if line.startswith("## "):
            inside = line.startswith("## " + heading)
            continue
        if inside:
            out.append(line)
    return out


def adr_bold_ids(root: Path, line: Line) -> list[tuple[str, str]]:
    """(token, qualified token) for every bold WO id in the ADRs' work-order sections."""
    found: list[tuple[str, str]] = []
    for path, package, _ in line.adrs:
        text = (root / path).read_text(encoding="utf-8").splitlines()
        for row in _section(text, "Work orders"):
            for token in BOLD.findall(row):
                token = token.strip()
                if WO_TOKEN.match(token):
                    qual = token if token.startswith("F") else f"{package}-{token}"
                    found.append((token, qual))
    return found


def adr_exit_ids(root: Path, line: Line) -> list[str]:
    """Every in-scope exit id of the line's ADRs, in file order, without repeats."""
    ids: list[str] = []
    for path, _, source in line.adrs:
        text = (root / path).read_text(encoding="utf-8").splitlines()
        if source == "exit-tests":
            for row in _section(text, "Exit tests"):
                ids.extend(EXIT_BOLD.findall(row))
        else:
            for row in _section(text, "Work orders"):
                if any(f"**{wo}**" in row for wo in source):
                    ids.extend(EXIT_ANY.findall(row))
    return list(dict.fromkeys(ids))


def _git(root: Path, *args: str, stdin: str | None = None) -> str:
    proc = subprocess.run(
        ["git", "-C", str(root), *args],
        input=stdin,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {proc.stderr.strip()}")
    return proc.stdout


class Git:
    """The three git reads the check needs: ancestry of main, its first parents, its merges."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.ancestors = set(_git(root, "rev-list", MAIN).split())
        self.first_parent = set(_git(root, "rev-list", "--first-parent", MAIN).split())

    def resolve(self, refs: list[str]) -> dict[str, str | None]:
        if not refs:
            return {}
        out = _git(
            self.root,
            "cat-file",
            "--batch-check=%(objectname) %(objecttype)",
            stdin="".join(f"{r}\n" for r in refs),
        ).splitlines()
        resolved: dict[str, str | None] = {}
        for ref, line in zip(refs, out, strict=True):
            parts = line.split()
            ok = len(parts) == 2 and parts[1] == "commit"
            resolved[ref] = parts[0] if ok else None
        return resolved

    def wp_merges(self, line: Line) -> list[tuple[str, str]]:
        """(sha, subject) of the line's merges naming a wp/ branch, but not main into it."""
        end = line.end_tag if self.resolve([f"{line.end_tag}^{{commit}}"]).popitem()[1] else MAIN
        log = _git(
            self.root, "log", "--merges", "--format=%H %P%x09%s", f"{line.base_tag}..{end}"
        ).splitlines()
        out: list[tuple[str, str]] = []
        for entry in log:
            head, _, subject = entry.partition("\t")
            shas = head.split()
            if not WP_BRANCH.search(subject):
                continue
            if any(p in self.first_parent for p in shas[2:]):
                continue  # main (a commit on its first-parent line) merged into a branch
            out.append((shas[0], subject))
        return out


def _summary(ledger: dict, n_problems: int) -> str:
    wos = ledger.get("workorders") or []
    exits = ledger.get("exits") or []
    items = ledger.get("line_items") or []
    w = Counter(str(r.get("status")) for r in wos)
    e = Counter(str(r.get("status")) for r in exits)
    i = Counter(str(r.get("status")) for r in items)
    return (
        f"WO-LEDGER {ledger.get('line')}: wo {len(wos)} "
        f"(merged {w['merged']}, judged-pass {w['judged-pass']}, "
        f"running {w['running']}, briefed {w['briefed']}, open {w['open']}, moved {w['moved']}, "
        f"dropped {w['dropped']}, judged-miss {w['judged-miss']}); exits {len(exits)} "
        f"(met {e['met']}, partly {e['partly']}, open {e['open']}, moved {e['moved']}); "
        f"line items {len(items)} (met {i['met']}, open {i['open']}); problems {n_problems}"
    )


def _check_owner(kind: str, row: dict, status_of: dict[str, str]) -> list[str]:
    """An exit or line item that is not met or moved needs a live owner in ``by``."""
    rid = row.get("id")
    if row.get("status") in ("met", "moved"):
        return []
    by = _as_list(row.get("by"))
    if not by:
        if row.get("moved_by"):
            return []  # what is missing was moved by the recorded decision in moved_by
        return [f"{kind} {rid}: status {row.get('status')} with empty by"]
    problems = [f"{kind} {rid}: by names unknown WO {b}" for b in by if b not in status_of]
    known = [b for b in by if b in status_of]
    if known and all(status_of[b] in ("merged", "moved", "dropped") for b in known):
        if len(known) == len(by):
            problems.append(f"{kind} {rid}: by names only merged/moved/dropped WOs")
    return problems


def check(root: Path, ledger: dict, state: Path | None = None) -> list[str]:
    problems: list[str] = []
    if ledger.get("format") != FORMAT:
        problems.append(f"ledger: format {ledger.get('format')!r} is not {FORMAT}")
    line = LINES.get(str(ledger.get("line")))
    if line is None:
        return [*problems, f"ledger: line {ledger.get('line')!r} is not one of {', '.join(LINES)}"]
    wos = ledger.get("workorders") or []
    exits = ledger.get("exits") or []
    items = ledger.get("line_items") or []

    # Status words, ids and aliases.
    names: Counter[str] = Counter()
    status_of: dict[str, str] = {}
    for row in wos:
        rid = str(row.get("id"))
        if row.get("status") not in WO_STATUS:
            problems.append(f"wo {rid}: unknown status {row.get('status')!r}")
        for name in [rid, *_as_list(row.get("aliases"))]:
            names[name] += 1
            status_of[name] = str(row.get("status"))
    problems += [f"wo: duplicate id or alias {n}" for n, c in sorted(names.items()) if c > 1]
    for kind, rows, allowed in (("exit", exits, EXIT_STATUS), ("line item", items, ITEM_STATUS)):
        for row in rows:
            if row.get("status") not in allowed:
                problems.append(f"{kind} {row.get('id')}: unknown status {row.get('status')!r}")

    # The ADR work-order tables and exit sections.
    for token, qual in adr_bold_ids(root, line):
        if token not in names and qual not in names:
            problems.append(f"adr: bold WO id {token} ({qual}) is neither an id nor an alias")
    listed = Counter(str(r.get("id")) for r in exits)
    adr_text = "\n".join((root / path).read_text(encoding="utf-8") for path, _, _ in line.adrs)
    for eid in sorted(listed):
        if not re.search(rf"{re.escape(eid)}(?![0-9])", adr_text):
            problems.append(f"exit {eid}: named in none of the line's ADRs")
    for eid in adr_exit_ids(root, line):
        if listed[eid] == 0:
            problems.append(f"exit {eid}: in an ADR exit section, missing from exits")
    problems += [f"exit {e}: listed {c} times" for e, c in sorted(listed.items()) if c > 1]

    # Owners of what is not met.
    for row in exits:
        problems += _check_owner("exit", row, status_of)
    for row in items:
        problems += _check_owner("line item", row, status_of)

    # Order, briefs, judgments.
    orders = Counter(r.get("order") for r in wos if r.get("status") in NEEDS_ORDER)
    for row in wos:
        rid = row.get("id")
        status = row.get("status")
        if status in NEEDS_ORDER and row.get("order") is None:
            problems.append(f"wo {rid}: status {status} without an order")
        elif status in NEEDS_ORDER and orders[row.get("order")] > 1:
            problems.append(f"wo {rid}: order {row.get('order')} duplicated among open WOs")
        briefs = _as_list(row.get("brief"))
        if status in ("briefed", "running") and not briefs:
            problems.append(f"wo {rid}: status {status} without a brief")
        for b in briefs:
            if not (root / b).is_file():
                problems.append(f"wo {rid}: brief {b} does not exist")
        problems += _check_judgment(root, row)
    problems += _check_closed_by(wos)

    # Every brief of the line has a ledger row (addendum a).
    referenced = {b for r in wos for b in _as_list(r.get("brief"))}
    referenced |= set(_as_list(ledger.get("non_wo_briefs")))
    for path in sorted((root / BRIEF_DIR).glob(line.brief_glob)):
        rel = path.relative_to(root).as_posix()
        if rel not in referenced:
            problems.append(f"brief without ledger row: {rel}")
    for b in _as_list(ledger.get("non_wo_briefs")):
        if not (root / b).is_file():
            problems.append(f"non_wo_briefs: {b} does not exist")

    problems += _check_git(root, line, wos, ledger)

    # The state file quotes the line --check prints when the state file is current (addendum d).
    if state is not None:
        text = state.read_text(encoding="utf-8") if state.is_file() else ""
        if _summary(ledger, len(problems)) not in text:
            problems.append(f"state {state}: does not quote the current summary line")
    return problems


def _closed(rid: str, by_id: dict[str, dict], seen: frozenset[str] = frozenset()) -> bool:
    """A miss whose ``closed_by`` WOs all passed, directly or as closed misses (no cycles)."""
    closers = _as_list(by_id[rid].get("closed_by"))
    seen = seen | {rid}
    for c in closers:
        status = by_id[c].get("status") if c in by_id else None
        if status in ("judged-pass", "merged"):
            continue
        if status != "judged-miss" or c in seen or not _closed(c, by_id, seen):
            return False
    return bool(closers)


def _check_closed_by(wos: list[dict]) -> list[str]:
    """``closed_by`` belongs to a judged-miss only, and names WO ids of the ledger."""
    ids = {str(r.get("id")) for r in wos}
    problems: list[str] = []
    for row in wos:
        closers = _as_list(row.get("closed_by"))
        if closers and row.get("status") != "judged-miss":
            problems.append(f"wo {row.get('id')}: closed_by on status {row.get('status')}")
        problems += [
            f"wo {row.get('id')}: closed_by names unknown WO {c}" for c in closers if c not in ids
        ]
    return problems


def _check_judgment(root: Path, row: dict) -> list[str]:
    anchor = row.get("judgment")
    if not anchor:
        return []
    rid = row.get("id")
    m = ANCHOR.match(str(anchor))
    if not m or not (root / m["path"]).is_file():
        return [f"wo {rid}: judgment anchor {anchor} names no existing file"]
    lines = (root / m["path"]).read_text(encoding="utf-8").splitlines()
    n = int(m["line"])
    if not 1 <= n <= len(lines):
        return [f"wo {rid}: judgment anchor {anchor} is past the end of the file"]
    text = lines[n - 1]
    for name in [str(rid), *_as_list(row.get("aliases"))]:
        if re.search(rf"(?<![A-Za-z0-9]){re.escape(name)}(?![A-Za-z0-9])", text):
            return []
    return [f"wo {rid}: judgment anchor {anchor} does not mention the WO or an alias"]


def _check_git(root: Path, line: Line, wos: list[dict], ledger: dict) -> list[str]:
    problems: list[str] = []
    git = Git(root)
    merges = {r["id"]: _as_list(r.get("merge")) for r in wos}
    non_wo = {str(e.get("merge")): e for e in ledger.get("non_wo_merges") or []}
    refs = sorted({m for ms in merges.values() for m in ms} | set(non_wo))
    full = git.resolve(refs)
    for row in wos:
        if row.get("status") == "merged" and not merges[row["id"]]:
            problems.append(f"wo {row['id']}: merged without a merge commit")
        for m in merges[row["id"]]:
            if full.get(m) is None or full[m] not in git.ancestors:
                problems.append(f"wo {row['id']}: merge {m} is not an ancestor of {MAIN}")
    for m, entry in non_wo.items():
        if not entry.get("reason"):
            problems.append(f"non_wo_merges: {m} without a reason")
        if full.get(m) is None or full[m] not in git.ancestors:
            problems.append(f"non_wo_merges: {m} is not an ancestor of {MAIN}")
    covered = {full[m] for m in refs if full.get(m)}
    for sha, subject in git.wp_merges(line):
        if sha not in covered:
            problems.append(f"merge without ledger row: {sha[:8]} {subject[:60]}")
    return problems


def _done(row: dict) -> bool:
    """Met or moved; or partly with no owner in the line because the rest moved (``moved_by``)."""
    if row.get("status") in ("met", "moved"):
        return True
    return (
        row.get("status") == "partly" and not _as_list(row.get("by")) and bool(row.get("moved_by"))
    )


def blocking(ledger: dict) -> list[str]:
    """Ids that keep the line from done: live WOs, a miss not closed, a judged-pass wp/ branch
    not yet merged, and every exit or line item that is not met or moved."""
    out: list[str] = []
    wos = ledger.get("workorders") or []
    by_id = {str(r.get("id")): r for r in wos}
    for r in wos:
        if r.get("status") in ("open", "briefed", "running"):
            out.append(str(r.get("id")))
        elif r.get("status") == "judged-miss" and not _closed(str(r.get("id")), by_id):
            out.append(str(r.get("id")))
        elif r.get("status") == "judged-pass" and str(r.get("branch") or "").startswith("wp/"):
            out.append(f"{r.get('id')} (judged-pass, {r.get('branch')} not merged)")
    for key in ("exits", "line_items"):
        out += [str(r.get("id")) for r in ledger.get(key) or [] if not _done(r)]
    return out


def next_lines(ledger: dict) -> list[str]:
    rows = [r for r in ledger.get("workorders") or [] if r.get("status") in NEEDS_ORDER]
    rows.sort(key=lambda r: (r.get("order") is None, r.get("order") or 0, str(r.get("id"))))
    return [
        f"{r.get('order')} {r.get('id')} {r.get('lane')} {r.get('status')} "
        f"{'; '.join(_as_list(r.get('closes'))) or '-'}"
        for r in rows
    ]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--next", action="store_true")
    mode.add_argument("--ready", action="store_true")
    ap.add_argument("--state", type=Path, help="a file that must quote the summary line")
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    ap.add_argument("--ledger", type=Path, help="default: the ledger of --line")
    ap.add_argument("--line", choices=sorted(LINES), default=CURRENT)
    args = ap.parse_args(argv)
    root = args.root.resolve()
    ledger_path = args.ledger or root / LINES[args.line].ledger
    ledger = yaml.safe_load(ledger_path.read_text(encoding="utf-8")) or {}

    if args.next:
        for line in next_lines(ledger):
            print(line)
        return 0
    problems = check(root, ledger, args.state)
    if args.check:
        print(_summary(ledger, len(problems)))
        for p in problems:
            print(p)
        return 1 if problems else 0
    block = blocking(ledger)
    if problems:
        block.append(f"ledger-problems({len(problems)})")
    print(
        f"WO-LEDGER {ledger.get('line')} ready: {'NO' if block else 'YES'} ({len(block)} blocking)"
    )
    for b in block:
        print(b)
    return 1 if block else 0


if __name__ == "__main__":
    sys.exit(main())
