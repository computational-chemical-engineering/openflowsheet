"""ADR 0081 D6's RC preflight: the audit over every v2-compiled end-to-end case of the corpus.

Solves every registered run of the corpus (`corpus_identity.run_corpus()`: RC step 4's
enumeration and the basis cases) as RC step 4 writes it, captures each certificate the
v2-compiled route issues (the evidence and check policy `run_v2_compiled` hands `certify`), and
certifies that evidence again with `audit=True`. A run on another route issues no v2 certificate
and is counted, not audited.

Judgement (D6): an audit row `fail` is a STOP to the design lane (derivation §6) and fails the
preflight; an `unsupported(saturation_ambiguous(<connection>))` row is recorded in the decisions
file and is not a STOP; any other `unsupported` row is listed. The audit status must equal the
default status unless an audit row decides it. One summary line; `--json PATH` writes every
audit row. Run with `PYTHONPATH=src` from the repository root (the thread pins are set here).
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Final

ROOT: Final = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import corpus_identity  # noqa: E402


def audit_corpus(names: Sequence[str] | None = None) -> list[dict[str, Any]]:
    """Per v2 certificate issued by the corpus's runs: the case, the default and audit
    statuses and every audit row (id, result, value, reason)."""
    import pytest  # noqa: PLC0415

    from openflowsheet.application import v2_compiled_run  # noqa: PLC0415
    from openflowsheet.verify.v2_certificate import certify  # noqa: PLC0415

    found: list[dict[str, Any]] = []
    for run_set, name in corpus_identity.run_corpus():
        if names and name not in names:
            continue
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
            corpus_identity.solve(run_set, name, Path(directory) / "bundle")
            for evidence, policy, default in issued:
                audited = certify(evidence, policy, audit=True)
                found.append(
                    {
                        "case": f"{run_set}/{name}",
                        "status": default.certificate.verification_status,
                        "audit_status": audited.certificate.verification_status,
                        "rows": [
                            {"id": c.id, "result": c.result, "value": c.value, "reason": c.reason}
                            for c in audited.certificate.checks
                            if c.id.startswith("audit.")
                        ],
                    }
                )
        print(f"{run_set}/{name}: {len(issued)} v2 certificates", file=sys.stderr)
    return found


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--json", type=Path)
    parser.add_argument("--case", action="append", help="only this run name (repeatable)")
    args = parser.parse_args(argv)
    found = audit_corpus(args.case)
    if args.json is not None:
        args.json.write_text(json.dumps(found, indent=2) + "\n", encoding="utf-8")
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
    ok = not failed and not moved
    print(
        f"{'PASS' if ok else 'FAIL'}: {len(found)} v2 certificates audited, {len(rows)} audit "
        f"rows; fail {len(failed)} {failed}; saturation_ambiguous {len(ambiguous)} {ambiguous}; "
        f"other unsupported {len(other)} {other}; status moved without an audit row {moved}"
    )
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
