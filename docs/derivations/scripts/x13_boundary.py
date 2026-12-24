"""Set S8 of X13-spec section 6.6: states at a phase boundary, `x13_boundary.json`.

`python x13_boundary.py --check` recomputes the file byte for byte (40 digits, `x13_kernel.py`) and
solves every row with the reference kernel. `--solver module:function` puts another implementation
under the same assertions (the interface of `x13_sweeps.py`, with two additions: a fifth argument
other than None at (h, P) is followed by the start in K, and the function may return `near_threshold`
as a fourth value). `--write` writes the file. `--holdout h|t SEED SOLVES` draws states near
boundaries, solves them (kernel or `--solver`) and prints one line and every case without a state;
it exits 0 only with 0 wrong states."""

# ruff: noqa: E501  (a registered state is one line)
from __future__ import annotations

import collections
import importlib
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import x13_kernel as k  # noqa: E402
import x13_sweeps as s  # noqa: E402

DATA = Path(__file__).with_suffix(".json")
DIGITS, STARTS = 40, (205.0, 480.0, 990.0)
#: (share of all matter, K) at (T, P), at (h, P), and for the rows N next to a critical point, where
#: the two phases differ little. Measured: 5.6e-16; 8.8e-13 and 1.8e-10 K; 3.1e-8 and 1.4e-8 K.
TOL = {"T": (1e-14, 0.0), "H": (5e-12, 1e-8), "N": (2e-7, 1e-7)}
SHIFT, REFORM = ("CO", "H2O", "CO2", "H2"), ("CH4", "H2O", "CO", "CO2", "H2")
CARBONIC, AMMONIA = ("CO2", "CH4", "H2O"), ("N2", "H2", "NH3", "H2O")
Q8 = 12141153.32889871

#: id, why it is here, species, feed, T, P, H. One of T and H is None.
STATES = [
    ("J1", "stop of 2.5", REFORM, (0.149, 0.104, 0.0, 0.0, 0.0), None, 1232259.8144378236, -35155.463620948234),
    ("J2", "stop of 2.5, three slots", REFORM, (0.0483, 0.0436, 0.0022, 0.0599, 0.0), None, 2041747.871430758, -40657.69623215278),
    ("J3", "stop of 2.5, a trace of 3e-10", CARBONIC, (7.546659818534644e-12, 0.0216, 0.0035), None, 102221.13360152286, -2431.254607486656),
    ("J4", "stop of 2.5, a trace of 2e-7", SHIFT, (0.0011, 0.0758, 0.3826, 1.0902764283822648e-07), None, 4770685.435822927, -167242.55194593046),
    ("J5", "the band of 2.4 step 5 at (h, P)", SHIFT, (0.0, 0.0042, 2.6106457468496793e-06, 0.0), None, 6762675.876462343, -1229.136651999427),
    ("J6", "the slack of the bracket", ("NH3", "Ar"), (1.0, 6.804e-08), None, 669865.006927574, -68172.62062437722),
    *((f"Q8{d:+.0e}", "the band of 2.4 step 5", AMMONIA, (0.0012, 0.0, 0.4023, 3.6919), 379.4, Q8 * (1 + d), None)
      for d in (0.0, 1e-9, -1e-9, 5e-9, -5e-9, 1e-8, -1e-8)),
    ("D1", "the band, tm* beyond -1e-8", ("N2", "H2O"), (1.0, 3e-7), 203.0, 1271945.9310988726 * (1 + 1e-6), None),
    ("D2", "just outside that band", ("N2", "H2O"), (1.0, 3e-6), 215.0, 560612.1693413309 * (1 + 5e-7), None),
    ("C1", "the slow descent of 2.4", CARBONIC, (1.0, 1.6773934713039192e-9, 0.31889), 275.30522528976996, 3641987.3390095523, None),
    ("C2", "the slow descent of 2.4", CARBONIC, (1.0, 1.0933045102969797e-9, 0.30578), 250.88814959826016, 1809798.6101185922, None),
    ("N1", "a rise that T does not resolve, 0.18 K below the critical point", ("CO2", "CH4"), (1.0, 1e-5), None, 7348903.144436436, -400312.5492843075),
    ("N2", "two phases with volumes within 20 %", ("CO2", "CH4"), (1.0, 1e-9), None, 7348903.144436485, -400312.5492843108),
    ("N3", "the slack, next to a liquid-liquid critical point", ("NH3", "H2O"), (0.0132, 0.0175), None, 3620437.346334474, -5809.432382661495),
    *((f"M{i}", "a slot that must vanish almost entirely", REFORM, (1.1962130271279504e-05, 2.4504, 0.0, 0.0, 0.0), 261.9799853739896 * (1 + d), 2419497.2801585766, None)
      for i, d in ((1, -3e-8), (2, 1e-8))),
    ("K1", "K_p of the slots that stay, at this iterate", AMMONIA, (0.0, 0.0, 3.7779129490073863e-06, 0.1247), 222.1689037233117, 3114034.098706161, None),
    ("L1", "no split at (T, P) in binary64: `newton`", ("NH3", "Ar"), (1.0, 2.27e-12), 265.3542938822193, 315199.75820215076, None),
]  # fmt: skip


def solve(species, feed, t, p, h, start=None):
    """The reference kernel: (T, phases, steps, near_threshold or None at (h, P))."""
    f = k.Face(species, False, k.FL)
    if h is None:
        e = k.equilibrium(f, list(feed), t, p)
        return t, e.phases, len(e.log), e.near_threshold
    t, phases, evals, _ = k.at_enthalpy(f, list(feed), h, p, 600.0 if start is None else start)
    return t, phases, evals, None


def exact(species, feed, t, p, h):
    """(T, the share of every slot) at 40 digits, no slot dropped for being small. The slots are
    those of the binary64 state and of its witness, if it has one."""
    t, phases, _, _ = solve(species, feed, t, p, h)
    f = k.Face(species, False, k.FL)
    found = [b for b in (k.tm_min(f, q, t, p) for q in phases) if b and b[0] < k.WITNESS]
    with k.mp.workdps(DIGITS):
        face = k.Face(species, False, k.MP)
        num, bal = face.n.num, k.Balance(face, list(feed))
        lns = [[k.mp.log(num(q[i])) for i in bal.act] for q in phases]
        z = k.look(face, bal, num(t), num(p), lns, k._g(face, bal, num(t), num(p)), False)
        if found:
            lns = k.open_slot(face, bal, num(t), num(p), z, [num(a) for a in min(found)[1]])
            z = k.look(face, bal, num(t), num(p), lns, k._g(face, bal, num(t), num(p)), False)
        if h is None:
            y = k.descend(face, bal, num(t), num(p), lns, face.n.eps(), least=0)
        else:
            slots = [(ph.ln, ph.root) for ph in z.phases]
            t, y = k.joint(
                face, bal, num(t), num(p), num(h), slots, num(t) - 1, num(t) + 1, least=0
            )
        whole = sum(ph.tot for ph in y.phases)
        return float(t), sorted((float(ph.tot / whole) for ph in y.phases), reverse=True)


def document():
    rows = []
    for name, why, species, feed, t, p, h in STATES:
        row = {"id": name, "why": why, "species": species, "feed": feed, "T": t, "P": p, "H": h}
        if name.startswith("L"):
            row["exit"] = "newton"
        else:
            found, shares = exact(species, feed, t, p, h)
            assert min(abs(a / k.REMOVE - 1) for a in shares) > 0.05  # the count is not a tie
            row |= {
                "T_exact": float(f"{found:.15g}"),
                "shares": [float(f"{a:.15g}") for a in shares],
            }
            row["phases"] = sum(a >= k.REMOVE for a in shares)
        rows.append(row)
    return {"set": "S8", "digits": DIGITS, "states": rows}


def text(doc):
    return json.dumps(doc, indent=1) + "\n"


def problems(row, solver):
    """The assertions B1 to B5 of section 6.6 on one row, from every start; the failed ones."""
    args = (row["species"], row["feed"], row["T"], row["P"], row["H"])
    room, warm = TOL["N" if row["id"][0] == "N" else "H" if row["T"] is None else "T"]
    room += sum(a for a in row.get("shares", ()) if a < k.REMOVE)  # matter of a slot left unopened
    for start in STARTS if row["T"] is None else (None,):
        try:
            got = solver(*args) if start is None else solver(*args, start)
        except ArithmeticError as error:
            if row.get("exit") not in str(error) if "exit" in row else True:
                yield f"B1 {start} typed {error}"
            continue
        why, _ = s.judge(*args, got[:3])
        if why:
            yield f"B2 {start} {why}"
        if "exit" in row:
            continue  # a state that passes the judge is better than the registered limit
        total = sum(map(sum, got[1]))
        shares = sorted((sum(q) / total for q in got[1]), reverse=True)
        if len(shares) != row["phases"]:
            yield f"B3 {start} {len(shares)} phases"
        elif max(abs(a - b) for a, b in zip(shares, row["shares"], strict=False)) > room:
            yield f"B4 {start} shares {shares}"
        if abs(got[0] - row.get("T_exact", got[0])) > warm + 1e-12 * got[0]:
            yield f"B4 {start} T off by {got[0] - row['T_exact']:.1e} K"
        if row["phases"] < len(row["shares"]) and got[3:] and got[3] is False:
            yield f"B5 {start} not marked near_threshold"


def controls(rows):
    """Each rule taken out: the row it is there for must fail, or the rule is not tested here."""
    by = {row["id"]: row for row in rows}
    for row, constant, value, want in (
        ("J2", "OWN", 0.0, "typed enthalpy"),  # 2.5: only the stop at 1e-12
        ("J6", "SLACK", 0.0, "typed enthalpy"),  # 2.5: T may not leave the bracket
        ("N3", "SLACK", 1e-9, "typed enthalpy"),  # 2.5: or by 1e-9 of itself only
        ("N1", "CLOSED", 1.0, "B4"),  # 2.5: the search stops on T alone
        ("Q8-1e-09", "SPARED", 0, "B3"),  # 2.4: the slot is judged by step 6's first guess
        ("M1", "REOPENED", 0, "typed newton"),  # 2.4: a miss is final
        ("C1", "RESTORED", k.REACH, "typed steps"),  # 2.4: a restored slot, Newton refused
    ):
        kept = getattr(k, constant)
        setattr(k, constant, value)
        try:
            if not any(want in why for why in problems(by[row], solve)):
                yield f"control {constant} = {value}: {row} does not fail"
        finally:
            setattr(k, constant, kept)
    f = k.Face(by["D1"]["species"], False, k.FL)
    tm = k.tm_min(f, by["D1"]["feed"], by["D1"]["T"], by["D1"]["P"])[0]
    if not -7.3e-7 < tm < -7.1e-7:  # a bound of -1e-8 on tm* would refuse this state
        yield f"control D1: tm* {tm}"


FAMILIES = [AMMONIA, SHIFT, ("N2", "H2", "NH3", "Ar"), REFORM, ("NH3", "H2O"), CARBONIC, ("N2", "H2O"), ("NH3", "Ar")]  # fmt: skip


DRAWN = collections.Counter()  # the solves that search the boundaries, to 1e-12 of T for kind t


def boundary(draw, close):
    """(species, feed, P, two temperatures with different numbers of phases, `close` apart)."""
    while True:
        species = draw.choice(FAMILIES)
        feed = [round(draw.choice([0, 1, 1]) * 10 ** draw.uniform(-3, 0.7), 4) for _ in species]
        some = [i for i, a in enumerate(feed) if a > 0]
        if len(some) < 2:
            continue
        if draw.random() < 0.5:
            feed[draw.choice(some)] = 10 ** draw.uniform(-13, -4)
        p = 10 ** draw.uniform(5, 7.3)
        grid, at = sorted(draw.uniform(205.0, 600.0) for _ in range(6)), []

        def slots(t, case=(species, feed), p=p, at=at):
            at.append(t)
            DRAWN["solves"] += 1
            return len(solve(*case, t, p, None)[1])

        try:
            seen = [slots(t) for t in grid]
            changes = [i for i in range(5) if seen[i] != seen[i + 1]]
            if not changes:
                continue
            i = draw.choice(changes)
            a, b = grid[i], grid[i + 1]
            while b / a - 1 > close:
                mid = (a + b) / 2
                a, b = (mid, b) if slots(mid) == seen[i] else (a, mid)
        except ArithmeticError as error:
            DRAWN[str(error)] += 1
            print("DRAW", error, species, feed, at[-1], p)  # not one of the counted solves
            continue
        return species, feed, p, a, b


def holdout(kind, seed, solves, solver):
    draw, count, wrong, spread = random.Random(seed), 0, 0, 0.0
    typed, phases = collections.Counter(), collections.Counter()
    while count < solves:
        d = 10 ** draw.uniform(-10, -4)
        species, feed, p, a, b = boundary(draw, d if kind == "h" else 1e-12)
        if kind == "h":
            try:
                f = k.Face(species, False, k.FL)
                ends = [sum(f.enthalpy(t, p, q) for q in solve(species, feed, t, p, None)[1]) for t in (a, b)]  # fmt: skip
            except ArithmeticError:
                continue
            h = ends[0] + (ends[1] - ends[0]) * draw.uniform(-0.5, 1.5)
            cases = [(species, feed, None, p, h, start) for start in STARTS]
        else:
            cases = [(species, feed, a * (1 + part * d), p, None) for part in (-1, 1)]
            cases += [(species, feed, a, p * (1 + part * d), None) for part in (-1, 1)]
        found = []
        for case in cases:
            count += 1
            try:
                got = solver(*case)
            except ArithmeticError as error:
                typed[str(error)] += 1
                print("TYPED", error, *case)
                continue
            why, _ = s.judge(*case[:5], got[:3])
            if why:
                wrong += 1
                print("WRONG", why, *case)
            found.append(got[0])
            phases[len(got[1])] += 1
        if kind == "h" and found:
            spread = max(spread, max(found) - min(found))
    print(
        f"holdout {kind} seed {seed}: {count} solves, {wrong} wrong, typed {dict(typed)}, phases "
        f"{dict(sorted(phases.items()))}, largest spread of T over the starts {spread:.1e} K; "
        f"while boundaries were searched {dict(DRAWN)}"
    )
    return wrong == 0


def main(argv):
    solver = solve
    if "--solver" in argv:
        module, name = argv[argv.index("--solver") + 1].split(":")
        solver = getattr(importlib.import_module(module), name)
    if "--holdout" in argv:
        kind, seed, solves = argv[argv.index("--holdout") + 1 :][:3]
        return 0 if holdout(kind, int(seed), int(solves), solver) else 1
    if "--write" in argv:
        DATA.write_text(text(document()))
    elif DATA.read_text() != text(document()):
        print("x13_boundary: the file is not what this script writes")
        return 1
    rows = json.loads(DATA.read_text())["states"]
    failed = [f"{row['id']}: {why}" for row in rows for why in problems(row, solver)]
    if solver is solve:
        failed += controls(rows)
    print(*failed, sep="\n", end="\n" if failed else "")
    print(f"x13_boundary: {'FAILED' if failed else 'OK'} ({len(rows)} states)")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
