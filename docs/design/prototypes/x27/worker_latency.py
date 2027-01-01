"""X27 prototype: what one call costs in a child process that stays alive (JSON lines over stdin and
stdout), against a child per call. The child does no work: this is the overhead of the contract."""

from __future__ import annotations

import json
import statistics
import subprocess
import sys
import time

CHILD = """
import json, sys
import numpy, scipy.sparse
for line in sys.stdin:
    r = json.loads(line)
    y = [v * 1.0000001 for v in r["u"]]
    a = {"id": r["id"], "y": y}
    if r["jacobian"]:
        a["J"] = [[v / 3.0 for v in y] for _ in y]
    sys.stdout.write(json.dumps(a) + "\\n")
    sys.stdout.flush()
"""
U = [0.1234567890123456 * (k + 1) for k in range(24)]


def main() -> None:
    begun = time.perf_counter()
    child = subprocess.Popen(
        [sys.executable, "-c", CHILD], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True
    )

    def ask(k: int, jacobian: bool) -> float:
        at = time.perf_counter()
        child.stdin.write(json.dumps({"id": k, "u": U, "jacobian": jacobian}) + "\n")
        child.stdin.flush()
        answer = json.loads(child.stdout.readline())
        assert answer["id"] == k and answer["y"] == [v * 1.0000001 for v in U]  # bits survive
        return time.perf_counter() - at

    ask(0, False)
    took = 1e3 * (time.perf_counter() - begun)
    print(f"start of a Python child with numpy and scipy.sparse, first answer: {took:.0f} ms")
    for jacobian in (False, True):
        times = [ask(k, jacobian) for k in range(1, 2001)]
        middle, late = 1e6 * statistics.median(times), 1e6 * sorted(times)[1900]
        print(
            f"call, 24 inputs, 24 outputs, jacobian {jacobian}: median {middle:.0f} us, "
            f"95 % {late:.0f} us"
        )
    child.stdin.close()
    child.wait()


if __name__ == "__main__":
    main()
