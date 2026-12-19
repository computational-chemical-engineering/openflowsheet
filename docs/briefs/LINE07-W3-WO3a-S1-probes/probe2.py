# ruff: noqa: E402  (probe script: imports follow its sys.path set-up)
import sys

sys.path[:0] = ["tests/f6"]
from sheet_method import M, fresh

from openflowsheet.phase.multiphase import flash_face

model, prov = fresh()
face = prov.face
print(face.phase_models, prov.describe().domain)
for ph, beta in (("VAPOR", 0.25), ("VAPOR", 0.0), ("VAPOR", 1.0), ("vapour_like", 0.25)):
    try:
        f = flash_face(
            face,
            (0.0, 1.0, 0.0),
            "PBETA",
            1e5,
            beta,
            (M,) * 3,
            phase=ph,
            t_box=prov.describe().domain["T"],
        )
        print(
            ph,
            beta,
            repr(f.temperature),
            [(x.model, x.n) for x in f.slots],
            f.incipient,
            f.records[-2:],
        )
    except Exception as e:
        print(ph, beta, type(e).__name__, e, getattr(e, "coded", None))
import numpy as np

from openflowsheet.material.phase_id import PhaseId
from openflowsheet.phase.multiphase import Slot, solve_set

z = np.array([0.0, 1.0, 0.0])
two = [
    Slot(PhaseId("VAPOR", None, 1), "VAPOR", 0, (0.0, 0.3, 0.0)),
    Slot(PhaseId("LIQUID", None, 1), "LIQUID", 0, (0.0, 0.7, 0.0)),
]
solved, t, res, it, rec = solve_set(face, two, z, 1e5, 359.0, "PBETA", 0.25, model="VAPOR")
print("two-slot", repr(t), [(s.model, s.n) for s in solved], it)
