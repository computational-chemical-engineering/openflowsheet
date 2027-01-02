# External models

An external model is a program of its own, in any language, that calculates one unit of a
flowsheet. OpenFlowsheet starts it, asks it for the outlets at given inlets, and solves the
flowsheet around it.

- `template/` is the start for your own model. Its `README.md` explains the files and the messages.
- `shift_reactor/` is a second model: a water-gas shift reactor with a membrane, with invented
  constants.

## A flowsheet with the shift reactor

`shift-recycle.changeset.json` is a flowsheet: fresh gas and a recycle enter a mixer, then the
reactor. A separator takes half of the water and most of the carbon dioxide out of the retentate. A
splitter sends 95 % of the rest back. From a source checkout, in the Python environment that has
OpenFlowsheet:

```sh
pip install -e examples/external
python examples/external/solve_recycle.py plant
```

The first command makes the model known: `pyproject.toml` has the entry point, and
`openflowsheet_external_example.py` names the description. The option `-e` is needed, as the model
stays in this directory. The second command makes the project `plant`, registers the components of
`../reactor-records.json`, and solves. It prints:

```text
CONVERGED VERIFIED
```

and some results. `VERIFIED` says that the equations of the flowsheet hold with the answers of the
model, calculated again by a second copy of it. It does not say that the model itself is right.

Three rules for your own flowsheet:

- A component of the flowsheet and of the model are the same when they have the same name.
- The model gives the outlet temperatures, and the flowsheet calculates the heat `R~Q[duty]` that
  closes the energy balance with its own property method. With `"thermal": "duty"` in the
  description it is the other way round: you specify the heat, and all outlet temperatures of the
  model move by one amount, `R~x[shift]`.
- A recycle needs a start: the stream `REC` has an `initialization_hint`. When the solver does not
  converge, give a hint closer to the solution.

A run with an external model cannot be opened again from its bundle yet.
