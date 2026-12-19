# ruff: noqa: E402  (probe script: imports follow its sys.path set-up)
import json
import sys

sys.path[:0] = ["tests/w3"]
from test_w3_records import SUBSTREAM, _lock_of_the_file

from openflowsheet.methods.native import compose_method
from openflowsheet.phase.multiphase import flash_face

d, lock = _lock_of_the_file()
prov = compose_method(d, lock, SUBSTREAM, convention="ELEMENTAL-ref-v1")
face = prov.face
print(face.phase_models, prov.describe().components, prov.describe().domain)
r = json.load(open("benchmarks/w3/reference.json"))
s = {x["stream"]: x for x in r["streams"]}
order = prov.describe().components
for k, beta, P in ((12, 0.0, 1215900.0), (7, 1.0, 2634450.0)):
    z = tuple(float(s[k]["n_mol_s"][c]) for c in order)
    for ph in ("FLUID", "vapour_like", "VAPOR"):
        try:
            f = flash_face(
                face,
                z,
                "PBETA",
                P,
                beta,
                face.molar_masses,
                phase=ph,
                t_box=prov.describe().domain["T"],
            )
            print(k, ph, repr(f.temperature), [x.model for x in f.slots], f.characters, f.incipient)
        except Exception as e:
            print(k, ph, type(e).__name__, e)
