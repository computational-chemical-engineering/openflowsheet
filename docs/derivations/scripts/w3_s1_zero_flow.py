#!/usr/bin/env python3
"""W3-S1 (S3): the Jacobian blocks of `std.conversion_reactor` and `std.component_separator` at every
outlet dormancy pattern, in exact rational arithmetic.

Normative text: docs/derivations/W3-seider-vcm-registration.md sections 2.1 and 2.2 as amended by W3-S1
(DECISION W3-S1-2), ADR 0065 D7 with Amendment 7-1 and 7-2, and the std-seed sheet's C3 to C5.
Independent of `openflowsheet` (never imported).

**The block.** A unit's rows, plus the rows of the specifications on its outlets (`<S>#spec`, `<S>#xform`),
against the columns that block determines: each outlet connection's n_c, h and P, the unit-owned xi and Q, and
each outlet specification's X input `<S>~x[X]`. Inlet variables are their producers' columns, so an inlet's
dormancy changes no coefficient of the block (the inlet amounts enter only residual values and entries in
inlet columns); the patterns enumerated are therefore the outlet patterns, every one of them, whether or not
the mole rows hold there (Amendment 7-2).

**Ranks.** Structural rank: a maximum bipartite matching over the entries the row expressions contain (an
entry whose value vanishes at the state still counts, as in a sparsity pattern). Numeric rank and the
determinant: exact Gaussian elimination over Fractions at the probe below. At a dormant outlet m = 0 and the
outlet's state point is not evaluated, so its outputs and derivatives are +0.0 (sheet C4); h keeps any value
(a label). A form is present exactly when its trigger port is dormant (D7); under C5 the specification row
reading the dormant point leaves for the label row if there is one, else the unit's declared swap row.

**Claims** (the generator refuses to emit if any fails): see `CLAIMS` below; each is quoted in the
registration and in DECISION W3-S1-2.

Usage: w3_s1_zero_flow.py            write benchmarks/w3/zero_flow_forms.json
       w3_s1_zero_flow.py --check    recompute and compare byte for byte (exit 1 on any difference)
"""

# ruff: noqa: E501, N818 - row and claim texts as in the registration; `Claim` as the W3 reference generator's
from __future__ import annotations

import json
import sys
from collections.abc import Iterable, Mapping
from fractions import Fraction as Fr
from itertools import product
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "benchmarks" / "w3" / "zero_flow_forms.json"

COMPONENTS = ("C2H4", "Cl2", "EDC", "VC", "HCl")
C = len(COMPONENTS)

# The probe (arbitrary non-zero rationals; regularity is a property of the pattern, the probe only has to be
# generic). Molar masses near the W3 records' (kg/mol), outlet amounts (mol/s) where an outlet flows, h (J/kg).
M = dict(
    zip(
        COMPONENTS,
        (Fr("0.02805"), Fr("0.07091"), Fr("0.09896"), Fr("0.06250"), Fr("0.03646")),
        strict=True,
    )
)
N_FLOW = dict(zip(COMPONENTS, (Fr(1), Fr(2), Fr(3), Fr(4), Fr(5)), strict=True))
H_PROBE = Fr(-12345)
DH_DN = {
    c: Fr(-1000 * (i + 1)) for i, c in enumerate(COMPONENTS)
}  # d(H-dot of the point)/dn_c, J/mol
DH_DT = Fr(150)  # W/K
DH_DP = Fr(-1, 1000)  # W/Pa
DH_DBETA = Fr(20000)  # W per unit vapour fraction

REACTIONS = {
    "R-100": {"nu": {"C2H4": -1, "Cl2": -1, "EDC": 1}, "key": "C2H4", "inlets": 2},
    "F-100": {"nu": {"EDC": -1, "VC": 1, "HCl": 1}, "key": "EDC", "inlets": 1},
}
SPLIT_T100 = {"C2H4": 1, "Cl2": 1, "EDC": 0, "VC": 0, "HCl": 1}


class Claim(Exception):
    pass


def claim(ok: bool, what: str) -> None:
    if not ok:
        raise Claim(what)


Row = dict[str, Fr]


def mass(n: Mapping[str, Fr]) -> Fr:
    return sum((M[c] * n[c] for c in COMPONENTS), Fr(0))


def link_row(prefix: str, flowing: bool, x_column: str, dh_dx: Fr) -> Row:
    """m h - H-dot(point): the X-form row (sheet C3) or a unit's link row on the outlet `prefix`."""
    n = N_FLOW if flowing else dict.fromkeys(COMPONENTS, Fr(0))
    m = mass(n)
    row: Row = {
        f"{prefix}.n[{c}]": M[c] * H_PROBE - (DH_DN[c] if flowing else Fr(0)) for c in COMPONENTS
    }
    row[f"{prefix}.h"] = m
    row[f"{prefix}.P"] = -DH_DP if flowing else Fr(0)
    row[x_column] = -dh_dx if flowing else Fr(0)
    return row


def energy_terms(prefix: str, flowing: bool, sign: int) -> Row:
    """sign * m h of an outlet inside an energy row: entries M_c h on n_c and m on h."""
    n = N_FLOW if flowing else dict.fromkeys(COMPONENTS, Fr(0))
    row: Row = {f"{prefix}.n[{c}]": sign * M[c] * H_PROBE for c in COMPONENTS}
    row[f"{prefix}.h"] = sign * mass(n)
    return row


# -- the units --------------------------------------------------------------------------------------------


def reactor(name: str, variant: str, mode: str, outlet_flowing: bool) -> dict[str, Any]:
    """The reactor block. `variant`: `adopted` (W3-S1: the outlet T is a derived specification, sheet C3);
    `literal` (section 2.1 as written before W3-S1, at 574df78b: an owned T_O read by a PT point, no link row);
    `swap_energy` (the engineer's reading with a link row, swapping rx_energy as 2.1 says);
    `swap_link` (the engineer's default: swap the link row). `mode`: `T` or `Q` (the duty specified)."""
    r = REACTIONS[name]
    nu, key = r["nu"], r["key"]
    rows: dict[str, Row] = {"rx_extent": {"xi": Fr(-nu[key])}}
    for c in COMPONENTS:
        rows[f"mole[{c}]"] = {f"O.n[{c}]": Fr(1), **({"xi": Fr(-nu[c])} if c in nu else {})}
    rows["rx_p"] = {"O.P": Fr(1)}
    energy: Row = {"Q": Fr(1), **energy_terms("O", outlet_flowing, -1)}
    rows["rx_energy"] = energy
    columns = ["xi", *(f"O.n[{c}]" for c in COMPONENTS), "O.P", "O.h", "Q"]
    unit_rows = list(rows)
    swap_declared = "rx_energy"
    spec_row = None
    if variant == "adopted":
        if mode == "T":
            columns.append("S~x[T]")
            rows["S#spec"] = {"S~x[T]": Fr(1)}
            rows["S#xform"] = link_row("O", outlet_flowing, "S~x[T]", DH_DT)
            spec_row = "S#xform"
        else:
            rows["Q#spec"] = {"Q": Fr(1)}
    elif variant == "literal":
        columns.append("x[T_O]")
        rows["rx_t"] = {"x[T_O]": Fr(1)}
        unit_rows.append("rx_t")
    else:
        columns.append("x[t_out]")
        rows["rx_t"] = {"x[t_out]": Fr(1)}
        rows["rx_h"] = link_row("O", outlet_flowing, "x[t_out]", DH_DT)
        unit_rows += ["rx_t", "rx_h"]
        swap_declared = "rx_h" if variant == "swap_link" else "rx_energy"
    forms = []
    if not outlet_flowing:
        leaving = spec_row if spec_row is not None else swap_declared
        forms.append(
            {"form": "reactor_dormant", "trigger": "outlet", "leaves": leaving, "label": "h_label"}
        )
        del rows[leaving]
        rows["h_label"] = {"O.h": Fr(1)}
    return {
        "unit": "std.conversion_reactor",
        "case": name,
        "variant": variant,
        "mode": mode,
        "pattern": {"outlet": "flowing" if outlet_flowing else "dormant"},
        "unit_rows": len(unit_rows),
        "forms": forms,
        **ranks(rows, columns),
    }


def separator(variant: str, specs: str, top_flowing: bool, bottom_flowing: bool) -> dict[str, Any]:
    """The component separator's block. `variant`: `adopted` (W3-S1: each outlet's thermal state a
    specification, `vapor_fraction` or `T`, sheet C3; the duty free or specified); `literal` (section 2.2 as
    written: PBETA points, no row on h_T or h_B). `specs`: which of `top`, `bottom`, `Q` are specified."""
    given = set(specs.split("+")) if specs else set()
    rows: dict[str, Row] = {}
    for c in COMPONENTS:
        rows[f"sep_top[{c}]"] = {f"T.n[{c}]": Fr(1)}
    for c in COMPONENTS:
        rows[f"sep_bot[{c}]"] = {f"B.n[{c}]": Fr(1)}
    rows["sep_p_top"] = {"T.P": Fr(1)}
    rows["sep_p_bot"] = {"B.P": Fr(1)}
    rows["sep_energy"] = {
        "Q": Fr(1),
        **energy_terms("T", top_flowing, -1),
        **energy_terms("B", bottom_flowing, -1),
    }
    unit_rows = list(rows)
    columns = [
        *(f"T.n[{c}]" for c in COMPONENTS),
        *(f"B.n[{c}]" for c in COMPONENTS),
        "T.P",
        "B.P",
        "T.h",
        "B.h",
        "Q",
    ]
    spec_rows: dict[str, str] = {}
    if variant == "adopted":
        for port, prefix, flowing in (("top", "T", top_flowing), ("bottom", "B", bottom_flowing)):
            if port in given:
                x = f"S_{port}~x[vapor_fraction]"
                columns.append(x)
                rows[f"S_{port}#spec"] = {x: Fr(1)}
                rows[f"S_{port}#xform"] = link_row(prefix, flowing, x, DH_DBETA)
                spec_rows[port] = f"S_{port}#xform"
        if "Q" in given:
            rows["Q#spec"] = {"Q": Fr(1)}
    forms = []
    if variant == "adopted":
        for port, _prefix, flowing in (("top", "T", top_flowing), ("bottom", "B", bottom_flowing)):
            if flowing:
                continue
            leaving = spec_rows.get(port, "sep_energy")
            forms.append(
                {
                    "form": f"{port}_dormant",
                    "trigger": port,
                    "leaves": leaving,
                    "label": f"h_label_{port}",
                }
            )
    leaving_rows = [f["leaves"] for f in forms]
    resolved_to_energy = leaving_rows.count("sep_energy")
    for f in forms:
        rows.pop(f["leaves"], None)
        rows[f["label"]] = {("T.h" if f["trigger"] == "top" else "B.h"): Fr(1)}
    return {
        "unit": "std.component_separator",
        "case": "T-100",
        "variant": variant,
        "mode": specs,
        "pattern": {
            "top": "flowing" if top_flowing else "dormant",
            "bottom": "flowing" if bottom_flowing else "dormant",
        },
        "unit_rows": len(unit_rows),
        "forms": forms,
        "forms_swapping_sep_energy": resolved_to_energy,
        **ranks(rows, columns),
    }


# -- ranks --------------------------------------------------------------------------------------------------


def structural_rank(rows: Mapping[str, Row], columns: list[str]) -> int:
    match: dict[str, str] = {}

    def augment(row: str, seen: set[str]) -> bool:
        for col in rows[row]:
            if col not in columns or col in seen:
                continue
            seen.add(col)
            if col not in match or augment(match[col], seen):
                match[col] = row
                return True
        return False

    return sum(1 for row in rows if augment(row, set()))


def numeric(rows: Mapping[str, Row], columns: list[str]) -> tuple[int, Fr | None]:
    """(rank, determinant or None when not square) by exact elimination, rows in insertion order."""
    a = [[rows[r].get(col, Fr(0)) for col in columns] for r in rows]
    n_rows, n_cols = len(a), len(columns)
    rank, det, sign = 0, Fr(1), 1
    for j in range(n_cols):
        pivot = next((i for i in range(rank, n_rows) if a[i][j] != 0), None)
        if pivot is None:
            det = Fr(0)
            continue
        if pivot != rank:
            a[rank], a[pivot] = a[pivot], a[rank]
            sign = -sign
        det *= a[rank][j]
        for i in range(rank + 1, n_rows):
            if a[i][j] != 0:
                f = a[i][j] / a[rank][j]
                a[i] = [x - f * y for x, y in zip(a[i], a[rank], strict=True)]
        rank += 1
    return rank, (sign * det if n_rows == n_cols else None)


def ranks(rows: Mapping[str, Row], columns: list[str]) -> dict[str, Any]:
    unknown = {col for row in rows.values() for col in row} - set(columns)
    claim(not unknown, f"entries outside the block's columns: {sorted(unknown)}")
    structural = structural_rank(rows, columns)
    rank, det = numeric(rows, columns)
    empty = sorted(col for col in columns if not any(rows[r].get(col, Fr(0)) != 0 for r in rows))
    absent = sorted(col for col in columns if not any(col in rows[r] for r in rows))
    square = len(rows) == len(columns)
    return {
        "rows": len(rows),
        "columns": len(columns),
        "square": square,
        "structural_rank": structural,
        "numeric_rank": rank,
        "determinant": None if det is None else str(det),
        "regular": square and structural == len(columns) and rank == len(columns),
        "structurally_empty_columns": absent,
        "numerically_empty_columns": empty,
        "row_ids": list(rows),
    }


# -- the table and its claims -------------------------------------------------------------------------------


def table() -> list[dict[str, Any]]:
    found = []
    for name in REACTIONS:
        for variant, modes in (
            ("adopted", ("T", "Q")),
            ("literal", ("T",)),
            ("swap_energy", ("T",)),
            ("swap_link", ("T",)),
        ):
            for mode in modes:
                for flowing in (True, False):
                    found.append(reactor(name, variant, mode, flowing))
    for specs in ("top+bottom", "Q+top", "Q+bottom", "Q", "top", ""):
        for top, bottom in product((True, False), repeat=2):
            found.append(separator("adopted", specs, top, bottom))
    for top, bottom in product((True, False), repeat=2):
        found.append(separator("literal", "", top, bottom))
    return found


def select(rows: Iterable[dict[str, Any]], **where: Any) -> list[dict[str, Any]]:
    return [r for r in rows if all(r.get(k) == v for k, v in where.items())]


CLAIMS = (
    "R1 adopted reactor: square and regular at every (case, mode, outlet pattern); unit rows C + 3",
    "R2 adopted reactor: block rows C + 5 with the T specification, C + 4 with the duty specified",
    "R3 section 2.1 literal: C + 4 rows against C + 5 columns (not square)",
    "R4 swap_energy: regular where the outlet flows; at a dormant outlet the Q column is structurally empty",
    "R5 swap_link (the engineer's default): square and regular at every pattern; unit rows C + 5",
    "S1 adopted separator: square and regular at every pattern of every square specification set; unit rows 2C + 3",
    "S2 adopted separator: with both outlets flowing the sets {Q}, {top} and {} are 1, 1 and 2 rows short",
    "S3 adopted separator: at most one present form leaves sep_energy at any pattern of a square set",
    "S4 section 2.2 literal: 2C + 3 rows against 2C + 5 columns (not square)",
)


def check(rows: list[dict[str, Any]]) -> None:
    adopted = select(rows, unit="std.conversion_reactor", variant="adopted")
    claim(len(adopted) == 8 and all(r["regular"] for r in adopted), CLAIMS[0])
    claim(all(r["unit_rows"] == C + 3 for r in adopted), CLAIMS[0])
    claim(all(r["rows"] == C + 5 for r in select(adopted, mode="T")), CLAIMS[1])
    claim(all(r["rows"] == C + 4 for r in select(adopted, mode="Q")), CLAIMS[1])
    literal = select(rows, unit="std.conversion_reactor", variant="literal")
    claim(
        all(r["rows"] == C + 4 and r["columns"] == C + 5 and not r["square"] for r in literal),
        CLAIMS[2],
    )
    swap_energy = select(rows, unit="std.conversion_reactor", variant="swap_energy")
    for r in swap_energy:
        if r["pattern"]["outlet"] == "flowing":
            claim(r["regular"], CLAIMS[3])
        else:
            claim(
                r["square"]
                and r["structural_rank"] == r["columns"] - 1
                and r["structurally_empty_columns"] == ["Q"]
                and "rx_energy" not in r["row_ids"],
                CLAIMS[3],
            )
    swap_link = select(rows, unit="std.conversion_reactor", variant="swap_link")
    claim(
        len(swap_link) == 4 and all(r["regular"] and r["unit_rows"] == C + 5 for r in swap_link),
        CLAIMS[4],
    )
    sep = select(rows, unit="std.component_separator", variant="adopted")
    for specs in ("top+bottom", "Q+top", "Q+bottom"):
        group = select(sep, mode=specs)
        claim(
            len(group) == 4 and all(r["regular"] and r["unit_rows"] == 2 * C + 3 for r in group),
            CLAIMS[5],
        )
        claim(all(r["forms_swapping_sep_energy"] <= 1 for r in group), CLAIMS[7])
    flowing = {"top": "flowing", "bottom": "flowing"}
    for specs, short in (("Q", 1), ("top", 1), ("", 2)):
        (r,) = select(sep, mode=specs, pattern=flowing)
        claim(r["columns"] - r["rows"] == short, CLAIMS[6])
    literal_sep = select(rows, unit="std.component_separator", variant="literal")
    claim(all(r["rows"] == 2 * C + 3 and r["columns"] == 2 * C + 5 for r in literal_sep), CLAIMS[8])


def emit() -> bytes:
    rows = table()
    check(rows)
    document = {
        "schema": "w3-s1-zero-flow-v1",
        "generator": "docs/derivations/scripts/w3_s1_zero_flow.py",
        "normative": "docs/derivations/W3-seider-vcm-registration.md sections 2.1, 2.2 (W3-S1); DECISION W3-S1-2",
        "components": list(COMPONENTS),
        "claims": list(CLAIMS),
        "configurations": rows,
    }
    return (json.dumps(document, indent=1, ensure_ascii=False) + "\n").encode("utf-8")


def main(argv: list[str]) -> int:
    try:
        new = emit()
    except Claim as e:
        print(f"REFUSED: {e}")
        return 1
    if "--check" in argv:
        old = OUT.read_bytes() if OUT.exists() else b""
        if old != new:
            print(f"FAIL: {OUT.relative_to(ROOT)} differs from the recomputation")
            return 1
        print(f"PASS: {OUT.relative_to(ROOT)} reproduced byte for byte ({len(CLAIMS)} claims)")
        return 0
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(new)
    print(f"wrote {OUT.relative_to(ROOT)} ({len(CLAIMS)} claims)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
