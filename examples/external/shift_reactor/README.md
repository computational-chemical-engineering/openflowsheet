# Example: a water-gas shift reactor with a membrane

This directory is an external model for OpenFlowsheet, a program that solves steady process
flowsheets. Read `../template/README.md` first: it explains the files, the rules and the messages.
This example shows what the template does not:

- **two outlets**, `retentate` and `permeate`, with a pressure each. Each stream lists all six
  components; a component that does not pass the membrane has the flow 0;
- **derivatives of the model itself**, `linearize`, so that the flowsheet program needs one question
  for them in place of one for each input. This model gets them with the complex step, which works
  for any formula that accepts complex numbers. A model that solves equations R(y, u) = 0 gets them
  from its own converged matrix: dy/du = -(dR/dy)^-1 dR/du;
- **a range of a ratio**, `feed.n.CO/feed.n.H2O`: more CO than steam would form carbon;
- **an outlet pressure that the model computes**, with `OutOfRange` when none would be left;
- **a trace**, H2S, which is carried through exactly;
- **components that may be absent**: N2 and H2S only pass through, so a flowsheet need not have them.

The reactor converts CO + H2O to CO2 + H2. CO2, H2 and a little N2 pass the membrane. The gas heats
up, and both outlets have the same temperature. The equations are at the top of `model.py`. They are
an illustration with invented constants, not a design method.

Start `python model.py` here and type these lines:

```json
{"message": "hello", "protocol": "ofs-unit-v1"}
{"message": "open", "ports": ["feed", "retentate", "permeate"], "components": ["CO", "H2O", "CO2", "H2", "N2", "H2S"], "molar_masses": {"CO": 0.0280101, "H2O": 0.0180153, "CO2": 0.0440095, "H2": 0.00201588, "N2": 0.0280134, "H2S": 0.0340809}, "settings": {}, "constants": null}
{"message": "calculate", "id": 1, "u": [1.0, 3.0, 0.05, 0.05, 0.02, 1e-06, 620.0, 2000000.0, 1.0]}
{"message": "close"}
```

The model answers:

```json
{"protocol": "ofs-unit-v1", "description_sha256": "3b8589264a4e63aed2d0d3377dffae43952eff367a39367d2d7f4ffc752f496b", "fingerprint": {"python": "3.13.5"}}
{"problems": [], "inputs": ["feed.n.CO", "feed.n.H2O", "feed.n.CO2", "feed.n.H2", "feed.n.N2", "feed.n.H2S", "feed.T", "feed.P", "volume"], "outputs": ["retentate.n.CO", "retentate.n.H2O", "retentate.n.CO2", "retentate.n.H2", "retentate.n.N2", "retentate.n.H2S", "retentate.T", "permeate.n.CO", "permeate.n.H2O", "permeate.n.CO2", "permeate.n.H2", "permeate.n.N2", "permeate.n.H2S", "permeate.T", "retentate.P", "permeate.P"], "status": "ok"}
{"id": 1, "status": "ok", "y": [0.28872889996941736, 2.288728899969417, 0.754356293765639, 0.4930781323563531, 0.019927316875460146, 1e-06, 835.5366446642449, 0.0, 0.0, 0.006914806264943785, 0.2681929676742296, 7.26831245398546e-05, 0.0, 835.5366446642449, 1949076.775279997, 100000.0], "reports": {"converted": 0.7112711000305827}}
```
