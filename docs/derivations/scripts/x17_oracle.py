"""X17 oracle rows: the open-source library `chemicals` 1.5.2 (MIT) at the X17 registered inputs.

Registration: `docs/derivations/X17-registration.md` section 6.
Output: `benchmarks/x17/oracle-chemicals.json`.
Fast-lane rule (LINE07_RULES): results only, no code copied; the oracle is never a runtime or CI
dependency. Run it in an environment that has chemicals 1.5.2 (`pip install chemicals==1.5.2`):

    python docs/derivations/scripts/x17_oracle.py           # write
    python docs/derivations/scripts/x17_oracle.py --check   # regenerate in memory, compare bytes

The inputs (`inputs` in the output) are read from `benchmarks/x17/oracle-inputs.json`, which
`x17_reference.py` writes; this script computes nothing of its own: every number below is a
chemicals function evaluated at those inputs, printed with repr (17 significant digits).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import chemicals
from chemicals.lennard_jones import (
    collision_integral_Neufeld_Janzen_Aziz,
    epsilon_Tee_Gotoh_Steward_2,
    sigma_Tee_Gotoh_Steward_2,
)
from chemicals.thermal_conductivity import Chung
from chemicals.viscosity import Lucas_gas, Wilke

ROOT = Path(__file__).resolve().parents[3]
INPUTS = ROOT / "benchmarks/x17/oracle-inputs.json"
OUT = ROOT / "benchmarks/x17/oracle-chemicals.json"
QUANTUM_CAS = {"1333-74-0"}  # chemicals' Lucas_gas applies Q to H2 when given its CAS


def build() -> str:
    inp = json.loads(INPUTS.read_text())
    comps = inp["components"]
    pure = {}
    for key, s in inp["pure_states"].items():
        c = comps[s["component"]]
        T = s["T_K"]
        cas = c["cas"] if c["cas"] in QUANTUM_CAS else None
        mu = Lucas_gas(T, c["Tc_K"], c["Pc_Pa"], c["Zc"], c["M_g_mol"], c["dipole_D"], CASRN=cas)
        lam = Chung(T, c["M_g_mol"], c["Tc_K"], c["omega"], s["Cv_J_molK"], mu)
        pure[key] = {"mu_Pa_s": repr(mu), "lambda_W_mK": repr(lam)}
    lj = {}
    for name, c in comps.items():
        lj[name] = {
            "sigma_m": repr(sigma_Tee_Gotoh_Steward_2(c["Tc_K"], c["Pc_Pa"], c["omega"])),
            "epsilon_k_K": repr(epsilon_Tee_Gotoh_Steward_2(c["Tc_K"], c["omega"])),
        }
    omega11 = {
        repr(t): repr(collision_integral_Neufeld_Janzen_Aziz(t, 1, 1)) for t in inp["Tstar_grid"]
    }
    omega22 = {
        repr(t): repr(collision_integral_Neufeld_Janzen_Aziz(t, 2, 2)) for t in inp["Tstar_grid"]
    }
    wilke = {}
    for key, m in inp["wilke_cases"].items():
        wilke[key] = repr(Wilke(m["y"], m["mu_Pa_s"], m["M_g_mol"]))
    out = {
        "oracle": f"chemicals {chemicals.__version__}",
        "inputs_file": "benchmarks/x17/oracle-inputs.json",
        "lucas_chung_pure": pure,
        "lennard_jones_tgs2": lj,
        "neufeld_omega11": omega11,
        "neufeld_omega22": omega22,
        "wilke": wilke,
    }
    return json.dumps(out, indent=1, sort_keys=True, ensure_ascii=True) + "\n"


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    text = build()
    if a.check:
        ok = OUT.read_text() == text
        print(f"x17_oracle --check: {'PASS' if ok else 'FAIL'}")
        return 0 if ok else 1
    OUT.write_text(text)
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
