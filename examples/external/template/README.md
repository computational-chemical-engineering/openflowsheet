# A model of your own as a unit of a flowsheet

OpenFlowsheet is a program that solves the steady state of a process flowsheet: streams between
units such as mixers, flashes and reactors. This directory is a template. It turns a detailed model
that you already have, in any tool, into such a unit. The flowsheet program starts your model as a
separate process and asks it questions: "these streams enter; what leaves?" Your model answers. It
never needs to know the flowsheet, and the flowsheet never looks into your model.

## The files

| File | What you do with it |
| --- | --- |
| `external-unit.json` | describe your model: components, streams, parameters, ranges |
| `model.py` | replace the example by your model |
| `ofs_unit.py` | keep it as it is: it exchanges the messages. Python 3.10 or later, no other package |

The example is an isothermal plug flow reactor for n-butane to isobutane, in about 20 lines. The
directory `shift_reactor` beside this one has two outlets and its own derivatives.

## Steps

1. Copy this directory and give the model its own `id`, `version` and `title`.
2. Write down the streams and components in `external-unit.json` (next section).
3. Write `calculate` in `model.py` (the section "The model").
4. Try it by hand (last section).

## The rules for a model

1. **SI units:** mol/s, K, Pa, m3, W. Heat is positive into the unit.
2. **The same question gives the same answer.** Start each calculation from the same initial guess,
   not from the previous solution. The flowsheet program takes small differences between answers, and
   a memory in the model spoils them.
3. **Nothing is lost.** The outlets carry the elements of the inlets, within `element_defect`.
   Outlet flows are 0 or positive. The program repairs a small defect, and refuses a large one.
4. **No answer is also an answer.** Raise `OutOfRange("feed.T")`, or `NotConverged("a sentence")`.
   The program then tries a state closer to the last good one. Never return an estimate instead.
5. **No enthalpy.** You return the outlet temperature; the flowsheet program computes the heat duty
   with its own property data.
6. **Print what you like,** up to 64 MB in a run. It goes to a log file. Files that you write land
   in a temporary directory, which is also the working directory. Find your own data with
   `Path(__file__).with_name("data.csv")`, and list each such file under `files`.

A calculation that takes longer than `time.limit_s`, or a process that stops, ends the whole run.

## The description, `external-unit.json`

Names are joined with dots: `feed.n.hydrogen` is the flow of hydrogen in the stream `feed`, in mol/s;
`feed.T` its temperature and `feed.P` its pressure. A stream has no phase: its flows are the totals
of gas and liquid. Ports, parameters and reports have names of lower case letters, digits and `_`,
with a letter first. A component may have any name without `.`, `/`, `@` or a space.

| Member | Meaning |
| --- | --- |
| `format` | always `external-unit-v1` |
| `id`, `version`, `title` | `id` has a dot in it: a name for your group, then one for the model |
| `level` | `connects` for a first version. Higher claims, `efficient` and `optimisation`, have more rules |
| `command` | how to start the model, from this directory. `{python}` is the Python that you register with the model |
| `files` | every code and data file of the model. A changed file counts as another model |
| `components` | a name of your choice and the formula, such as `C4H10`; `null` when there is none |
| `ports` | the streams. `direction`: `inlet` or `outlet`. `presence`: `required`, or `optional` when the model also works without it. `zero_flow`: `accepted` when the flow may be 0. `pressure`: `given` when the model takes it, `returned` when the model computes it; as many are returned as there are outlets |
| `thermal` | `temperature`: the model's outlet temperature holds. `duty`: the heat duty holds, and the program shifts the outlet temperature to close the energy balance |
| `duty_input` | optional. `true`, with `thermal: duty`, when the model needs the heat duty: it is then the input `Q`, in W |
| `conserves` | `elements` as a rule; `components` when nothing reacts; `{"reactions": [{"n-butane": -1, "isobutane": 1}]}` when only these reactions occur; `mass` when no component has a formula |
| `parameters` | the numbers that a user sets. `movable: true`: may change during the run, and arrives in `u`; needs a `call_range`. `movable: false`: fixed during the run, and arrives in `opened.settings`. `integer: true`: whole numbers only, when it is not movable. `default: null`: the user must give it. `data_range` and `call_range` are as `data` and `call` in `ranges`; `null` is no limit |
| `quantity_kind` | of a parameter, one of: `volume` (m3), `amount` (mol), `time` (s), `temperature` (K), `temperature_difference` (K), `pressure` (Pa), `molar_flow` (mol/s), `mass_flow` (kg/s), `heat_rate` (W), `energy` (J), `molar_enthalpy` (J/mol), `volumetric_reaction_rate` (mol/(m3 s)), `mass_density` (kg/m3), `dimensionless` (1), `mole_fraction` (1), `mass_fraction` (1). The file `schemas/units.json` of OpenFlowsheet has the others, such as transport properties. There is none yet for a length, an area or a mass: take `dimensionless` and put the unit in the name, such as `tube_length_m` |
| `constant_sets` | optional, for a model with more than one fit: of each its `id`, a `note`, its `file` and its `misfit` (`measure`, `value`, `unit`, `data`). The user chooses one, and `opened.constants` is its `id` |
| `ranges` | `call`: outside it, the model is not asked. `data`: outside it, the user is told that the model extrapolates. Also possible: `feed.n_total`, `feed.x.hydrogen`, and a ratio `feed.n.a/feed.n.b` |
| `nominal` | `n_total`: an ordinary total flow of each stream, mol/s. Optional, `typical`: an ordinary size of an input, such as `{"Q": 5000.0}`; it sets the step of a numerical derivative |
| `repeatability` | the relative change of the outlets when the input moves by less than one part in 1e9. For an iterative model: about its tolerance. At most 1e-4 |
| `element_defect` | the relative error of the element balances, at most 1e-4 |
| `derivatives` | `none`, or `exact` or `approximate` with the list of `inputs`, or `"all"`, movable parameters included; then write `linearize` too |
| `grid_error` | the known error of the discretisation (`quantity`, `value`, `unit`, and `how` you know it), or `null` |
| `time` | `typical_s` of one calculation, and `limit_s`, the longest allowed |
| `reports` | extra numbers that the model returns for the user, such as a peak temperature |

## The model

`model.py` holds a class and the line that serves it. All that you need comes from `ofs_unit`:

```python
from ofs_unit import BadSetting, NotConverged, OutOfRange, run, serve
```

- `__init__(self, opened)` runs once. Beside `opened.settings` there are `opened.ports` (the
  connected ones), `opened.components`, `opened.molar_masses` (kg/mol, by component),
  `opened.inputs`, `opened.outputs`, `opened.constants` and `opened.description`, the content of
  `external-unit.json`. Raise `BadSetting("a sentence")` when the model cannot run with these.
- `calculate(self, u)` returns two dictionaries, `y, reports`: a number for every output, and the
  extra numbers of `reports`, which is `{}` when there are none. Numbers of NumPy are fine.
- `linearize(self, u)` returns three, `y, reports, slopes`. `slopes["feed.T"]["product.P"]` is the
  derivative of the output `product.P` to the input `feed.T`. Give every output for an input that
  you offer, and leave out an input that you do not: the program takes differences for it. Write it
  only when `derivatives` is not `none`; `../shift_reactor/model.py` has an example.
- `u["feed.T"]` is `None` when the stream `feed` has no flow, which only happens with
  `zero_flow: accepted`. The temperature of an outlet without flow may be `None` too.

**How it is run.** The flowsheet program does not start the model as you do by hand:

- `{python}` has the packages of its own environment only, not those of `PYTHONPATH` or of
  `pip install --user`.
- None of your environment variables arrives, so set the address of a licence server in `model.py`.
  The home directory is new and empty, `PATH` has the system's programs only, and numerical libraries
  get one thread.
- Start a program of your own by its full path, with `run(["/opt/tool/bin/tool", "case.txt"])` in
  place of `subprocess.run`. It is then killed when the calculation is stopped, for example at the
  time limit. What that program starts itself is not, except on Windows.

## Try it by hand

Start `python model.py` in this directory, and type or paste these lines. Each is one message.

```json
{"message": "hello", "protocol": "ofs-unit-v1"}
{"message": "open", "ports": ["feed", "product"], "components": ["n-butane", "isobutane", "hydrogen"], "molar_masses": {"n-butane": 0.0581222, "isobutane": 0.0581222, "hydrogen": 0.00201588}, "settings": {"activity": 1.0}, "constants": null}
{"message": "calculate", "id": 1, "u": [1.0, 0.1, 0.2, 450.0, 1000000.0, 0.5]}
{"message": "calculate", "id": 2, "u": [1.0, 0.1, 0.2, 10.0, 1000000.0, 0.5]}
{"message": "close"}
```

The model answers each line but the last:

```json
{"protocol": "ofs-unit-v1", "description_sha256": "40a236dfc62ba3de2a76a3aa100c55e9b126d05ba3489ec6967d7c5758024b95", "fingerprint": {"python": "3.13.5"}}
{"problems": [], "inputs": ["feed.n.n-butane", "feed.n.isobutane", "feed.n.hydrogen", "feed.T", "feed.P", "volume"], "outputs": ["product.n.n-butane", "product.n.isobutane", "product.n.hydrogen", "product.T", "product.P"], "status": "ok"}
{"id": 1, "status": "ok", "y": [0.45945996033912406, 0.6405400396608759, 0.2, 450.0, 1000000.0], "reports": {"conversion": 0.5405400396608759}}
{"id": 2, "status": "out_of_range", "quantity": "feed.T"}
```

`u` and `y` are lists here, in the order of `inputs` and `outputs`; `ofs_unit.py` makes the
dictionaries of them. The last question asks for 10 K, outside the range. The `description_sha256`
changes with each change of the description. When you send the lines from a file, a calculation that
still runs at the end of the file is stopped after a second.

**Another language.** Write this exchange yourself: read a line of JSON from the standard input,
write one line to the standard output, and flush it. Write nothing else there. `linearize` has the
form of `calculate`, and its answer has one member more, `J`, a list of rows: one row for each
output, one column for each input, `null` in every row of a column that you do not offer. End at
`close` and at the end of the input. `description_sha256` is the SHA-256 of `external-unit.json`
after each CR LF is replaced by LF.
