"""ADR 0081 D6's RC preflight: the audit over every v2-compiled end-to-end case of the corpus.

Solves every registered run of the corpus (`corpus_identity.run_corpus()`: RC step 4's
enumeration and the basis cases) as RC step 4 writes it, captures each certificate the
v2-compiled route issues (the evidence and check policy `run_v2_compiled` hands `certify`), and
certifies that evidence again with `audit=True`. A run on another route issues no v2 certificate
and is counted, not audited. The corpus holds no v2-compiled run yet, so two registered cases are
audited beside it (VS1-WO4-Q2 ruling): F5 cold and FB-04, each solved as its CI test solves it
(`tests/f6/test_std_decanter.py`'s route, `tests/f6/test_fb04_verified.py`'s revision).

Judgement (D6): an audit row `fail` is a STOP to the design lane (derivation §6) and fails the
preflight; an `unsupported(saturation_ambiguous(<connection>))` row is recorded in the decisions
file and is not a STOP; any other `unsupported` row is listed. The audit status must equal the
default status unless an audit row decides it. A full run (no `--case`) must also audit every
`REGISTERED` case, or it is FAIL: a certificate that is `VERIFIED` by default, with at least one
`audit.rediscovery.*` row `pass`. One summary line; `--json PATH` writes every audit row, and
`--rc DIR` writes them to rc item VS1-AUDIT's directory of that RC record. Run with
`PYTHONPATH=src` from the repository root (the thread pins are set here).
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any, Final

ROOT: Final = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import corpus_identity  # noqa: E402

#: The registered preflight cases beside the corpus (VS1-WO4-Q2, ruled at the STAB1 close-out).
REGISTERED: Final = ("F5", "FB-04")


def _solve_registered(name: str, patch: Any) -> None:
    """F5 cold and FB-04 through the v2-compiled route, as their CI audit tests solve them."""
    for part in ("tests/f6", "tests/f4", "tests", "scripts"):
        if str(ROOT / part) not in sys.path:
            sys.path.insert(0, str(ROOT / part))
    from openflowsheet.application.v2_compiled_run import run_v2_compiled  # noqa: PLC0415

    if name == "F5":
        import test_std_decanter as td  # noqa: PLC0415

        td.decanter_route.__wrapped__(patch)
        td._run(td.decanter_revision())
    elif name == "FB-04":
        from test_fb04_verified import POLICY, REVISION, stack  # noqa: PLC0415

        run_v2_compiled(REVISION, stack(), POLICY)
    else:
        raise ValueError(f"no registered preflight case {name!r}; known: {REGISTERED}")


def audit_corpus(names: Sequence[str] | None = None) -> list[dict[str, Any]]:
    """Per v2 certificate issued by the corpus's runs and the registered cases: the case, the
    default and audit statuses and every audit row (id, result, value, reason)."""
    import pytest  # noqa: PLC0415

    from openflowsheet.application import v2_compiled_run  # noqa: PLC0415
    from openflowsheet.verify.v2_certificate import certify  # noqa: PLC0415

    def solvers() -> list[tuple[str, Callable[[Any, Path], None]]]:
        found = [
            (
                f"{run_set}/{name}",
                lambda _patch, out, r=run_set, n=name: corpus_identity.solve(r, n, out),
            )
            for run_set, name in corpus_identity.run_corpus()
            if not names or name in names
        ]
        return found + [
            (f"registered/{name}", lambda patch, _out, n=name: _solve_registered(n, patch))
            for name in REGISTERED
            if not names or name in names
        ]

    found: list[dict[str, Any]] = []
    for case, solve in solvers():
        issued: list[tuple[Any, Any, Any]] = []

        def captured(
            evidence: Any, policy: Any = None, *, _into: list[Any] = issued, **kwargs: Any
        ) -> Any:
            certified = certify(evidence, policy, **kwargs)
            _into.append((evidence, policy, certified))
            return certified

        with (
            pytest.MonkeyPatch.context() as patch,
            corpus_identity.pinned_threads(),
            tempfile.TemporaryDirectory() as directory,
        ):
            patch.setattr(v2_compiled_run, "certify", captured)
            solve(patch, Path(directory) / "bundle")
            for evidence, policy, default in issued:
                audited = certify(evidence, policy, audit=True)
                found.append(
                    {
                        "case": case,
                        "status": default.certificate.verification_status,
                        "audit_status": audited.certificate.verification_status,
                        "rows": [
                            {"id": c.id, "result": c.result, "value": c.value, "reason": c.reason}
                            for c in audited.certificate.checks
                            if c.id.startswith("audit.")
                        ],
                    }
                )
        print(f"{case}: {len(issued)} v2 certificates", file=sys.stderr)
    return found


def unaudited(found: Sequence[Mapping[str, Any]]) -> list[str]:
    """The `REGISTERED` cases without a certificate in `found` that is `VERIFIED` by default and
    whose audit repeated the phase discovery at least once (`audit.rediscovery.*`, `pass`)."""
    audited = {
        entry["case"]
        for entry in found
        if entry["status"] == "VERIFIED"
        and any(
            row["id"].startswith("audit.rediscovery.") and row["result"] == "pass"
            for row in entry["rows"]
        )
    }
    return [name for name in REGISTERED if f"registered/{name}" not in audited]


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--json", type=Path)
    output.add_argument("--rc", type=Path, help="the RC record directory (rc item VS1-AUDIT)")
    parser.add_argument("--case", action="append", help="only this run name (repeatable)")
    args = parser.parse_args(argv)
    target = args.json if args.rc is None else args.rc / "step17" / "VS1-AUDIT" / "vs1-audit.json"
    found = audit_corpus(args.case)
    if target is not None:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(found, indent=2) + "\n", encoding="utf-8")
    rows = [(entry["case"], row) for entry in found for row in entry["rows"]]
    failed = [(case, row["id"]) for case, row in rows if row["result"] == "fail"]
    ambiguous = [
        (case, row["id"]) for case, row in rows if row["reason"].startswith("saturation_ambiguous")
    ]
    other = [
        (case, row["id"], row["reason"])
        for case, row in rows
        if row["result"] == "unsupported" and not row["reason"].startswith("saturation_ambiguous")
    ]
    moved = [
        entry["case"]
        for entry in found
        if entry["audit_status"] != entry["status"]
        and not any(r["result"] in ("fail", "unsupported") for r in entry["rows"])
    ]
    missing = [] if args.case else unaudited(found)
    ok = not failed and not moved and not missing
    print(
        f"{'PASS' if ok else 'FAIL'}: {len(found)} v2 certificates audited, {len(rows)} audit "
        f"rows; fail {len(failed)} {failed}; saturation_ambiguous {len(ambiguous)} {ambiguous}; "
        f"other unsupported {len(other)} {other}; status moved without an audit row {moved}"
        + (f"; registered cases not audited {missing}" if missing else "")
    )
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
