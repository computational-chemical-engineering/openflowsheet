"""The message loop of an external model of OpenFlowsheet (protocol `ofs-unit-v1`).

Copy this file unchanged into the directory of your model, next to `external-unit.json`. It needs
Python 3.10 or later and nothing else. Your model is a class:

    from ofs_unit import serve

    class Model:
        def __init__(self, opened):
            ...                       # once: keep what does not change during the run

        def calculate(self, u):
            return y, reports         # the outlets at the inputs u

        def linearize(self, u):       # only when `derivatives` in the description is not "none"
            return y, reports, slopes

    serve(Model)

`opened` is an `Opened`: the connected ports, the settings, and the names of the inputs and outputs.
`u` is a dictionary from the name of an input to its number, for example `u["feed.n.CO"]` in mol/s,
`u["feed.T"]` in K and `u["feed.P"]` in Pa. The temperature of an inlet without flow is `None`.
`y` is a dictionary with a number for each output. `reports` is a dictionary of extra numbers that
the description names under `reports`; it may be empty. `slopes[input][output]` is the derivative of
that output to that input: give every output of each input that you offer, and leave out an input
that you do not offer.

When there is no answer, raise `OutOfRange(quantity)`, `NotConverged("why")`, or `BadSetting("why")`
in `__init__`. Any other exception is reported as a failure at this state. You may print: what you
print goes to the error output, since the standard output carries the messages.

A model that starts a program of its own does so with `run(["/full/path/program", "case.txt"])` in
place of `subprocess.run`, so that the program ends when the calculation is stopped.
"""

import hashlib
import json
import math
import os
import queue
import signal
import subprocess
import sys
import threading
import traceback
from pathlib import Path

PROTOCOL = "ofs-unit-v1"
DESCRIPTION = Path(__file__).resolve().with_name("external-unit.json")
#: How long a calculation may go on after the flowsheet program has gone, in seconds.
LEFT_ALONE_S = 1.0
#: The programs that `run` waits for.
RUNNING = []


class OutOfRange(Exception):
    """The model has no answer here, because `quantity` is out of its range."""

    def __init__(self, quantity):
        super().__init__(quantity)
        self.quantity = quantity


class NotConverged(Exception):
    """The model's own iteration did not end; the text says where it stopped."""


class BadSetting(Exception):
    """The model cannot run with these ports, settings or constants; the text says why."""


class Opened:
    """What stays the same during a run.

    `ports`: the names of the connected ports. `components`: their names. `molar_masses`: kg/mol by
    component. `settings`: the parameters that do not move, by name. `constants`: the id of the
    chosen set of constants, or `None`. `inputs`, `outputs`: the names in u and y, in order.
    `description`: the content of `external-unit.json`.
    """

    def __init__(self, description, message):
        self.description = description
        self.ports = message["ports"]
        self.components = message["components"]
        self.molar_masses = message["molar_masses"]
        self.settings = message["settings"]
        self.constants = message["constants"]
        self._check()
        self.inputs = self._input_names()
        self.outputs = self._output_names()

    def _material(self, direction):
        """The connected material ports of one direction, in the order of the description."""
        return [
            port
            for port in self.description["ports"]
            if port["kind"] == "material"
            and port["direction"] == direction
            and port["name"] in self.ports
        ]

    def _input_names(self):
        names = []
        for port in self._material("inlet"):
            names += [f"{port['name']}.n.{c}" for c in self.components]
            names.append(f"{port['name']}.T")
            if port["pressure"] == "given":
                names.append(f"{port['name']}.P")
        for port in self._material("outlet"):
            if port["pressure"] == "given":
                names.append(f"{port['name']}.P")
        if self.description.get("duty_input", False):
            names.append("Q")
        return names + [p["name"] for p in self.description["parameters"] if p["movable"]]

    def _output_names(self):
        names = []
        for port in self._material("outlet"):
            names += [f"{port['name']}.n.{c}" for c in self.components]
            names.append(f"{port['name']}.T")
        for port in self._material("inlet") + self._material("outlet"):
            if port["pressure"] == "returned":
                names.append(f"{port['name']}.P")
        return names

    def _check(self):
        """Compare the ports, components, settings and constants with the description."""
        ports = {port["name"]: port for port in self.description["ports"]}
        for name in self.ports:
            if name not in ports:
                raise BadSetting(f"there is no port {name}")
        for name, port in ports.items():
            if port["presence"] == "required" and name not in self.ports:
                raise BadSetting(f"port {name} must be connected")
        known = [component["name"] for component in self.description["components"]]
        for name in self.components:
            if name not in known:
                raise BadSetting(f"there is no component {name}")
        fixed = {p["name"]: p for p in self.description["parameters"] if not p["movable"]}
        if set(self.settings) != set(fixed):
            raise BadSetting(f"the settings are {sorted(fixed)}, not {sorted(self.settings)}")
        for name, parameter in fixed.items():
            self._check_setting(parameter, self.settings[name])
        sets = [entry["id"] for entry in self.description.get("constant_sets", [])]
        if self.constants not in (sets or [None]):
            raise BadSetting(f"there is no set of constants {self.constants}")

    @staticmethod
    def _check_setting(parameter, value):
        name, limits = parameter["name"], parameter["call_range"]
        if parameter["integer"] and value != int(value):
            raise BadSetting(f"{name} = {value} must be a whole number")
        if limits is not None and not limits["min"] <= value <= limits["max"]:
            raise BadSetting(f"{name} = {value} is not in {limits['min']} to {limits['max']}")


class Ranges:
    """The `call` ranges of the description, as far as they can be read from the inputs."""

    def __init__(self, opened):
        description = opened.description
        self._components = opened.components
        self._limits = [(r["quantity"], r["min"], r["max"]) for r in description["ranges"]["call"]]
        for parameter in description["parameters"]:
            if parameter["movable"]:
                limits = parameter["call_range"]
                self._limits.append((parameter["name"], limits["min"], limits["max"]))

    def check(self, u):
        for quantity, low, high in self._limits:
            value, size = self._value(quantity, u)
            if value is not None and not low * size <= value <= high * size:
                raise OutOfRange(quantity)

    def _value(self, quantity, u):
        """(a, b), where the quantity is a / b; (None, 1) when the inputs do not have it."""
        if quantity in u:
            return u[quantity], 1.0
        if "/" in quantity:
            above, below = quantity.split("/")
            return u.get(above), u.get(below, 0.0)
        port, _, rest = quantity.partition(".")
        flows = [u.get(f"{port}.n.{c}") for c in self._components]
        if None in flows or not any(flows):
            return None, 1.0
        if rest == "n_total":
            return sum(flows), 1.0
        if rest.startswith("x."):
            return u.get(f"{port}.n.{rest[2:]}"), sum(flows)
        return None, 1.0


class Session:
    """Answers one message at a time with a dictionary."""

    def __init__(self, model_class):
        content = DESCRIPTION.read_bytes().replace(b"\r\n", b"\n")
        self._model_class = model_class
        self._digest = hashlib.sha256(content).hexdigest()
        self._description = json.loads(content)
        self._opened = self._ranges = self._model = None

    def answer(self, message):
        kind = message["message"]
        if kind == "hello":
            return {
                "protocol": PROTOCOL,
                "description_sha256": self._digest,
                "fingerprint": fingerprint(self._model_class),
            }
        if kind == "open":
            return self._open(message)
        return {"id": message["id"], **self._calculated(kind, message["u"])}

    def _open(self, message):
        nothing = {"problems": [], "inputs": [], "outputs": []}
        try:
            opened = Opened(self._description, message)
            self._model = self._model_class(opened)
        except BadSetting as error:
            return {**nothing, "status": "failed", "problems": [str(error)]}
        except Exception as error:
            traceback.print_exc()
            return {**nothing, "status": "failed", "problems": [told(error)]}
        self._opened, self._ranges = opened, Ranges(opened)
        return {**nothing, "status": "ok", "inputs": opened.inputs, "outputs": opened.outputs}

    def _calculated(self, kind, numbers):
        u = dict(zip(self._opened.inputs, numbers, strict=True))
        try:
            self._ranges.check(u)
            if kind == "calculate":
                y, reports = self._model.calculate(u)
                return {"status": "ok", "y": self._listed(y), "reports": checked(reports)}
            y, reports, slopes = self._model.linearize(u)
            listed = {"status": "ok", "y": self._listed(y), "reports": checked(reports)}
            return {**listed, "J": self._matrix(slopes)}
        except OutOfRange as error:
            return {"status": "out_of_range", "quantity": error.quantity}
        except NotConverged as error:
            return {"status": "not_converged", "message": str(error) or "no reason given"}
        except Exception as error:
            traceback.print_exc()
            return {"status": "failed", "message": told(error)}

    def _listed(self, y):
        """The outputs in order. The temperature of an outlet without flow may be `None`."""
        if set(y) != set(self._opened.outputs):
            wrong = sorted(set(y) ^ set(self._opened.outputs))
            raise ValueError(f"these outputs are missing or unknown: {wrong}")
        found = checked(y)
        return [found[name] for name in self._opened.outputs]

    def _matrix(self, slopes):
        """Rows as the outputs, columns as the inputs, `None` in a column that is not offered."""
        unknown = sorted(set(slopes) - set(self._opened.inputs))
        if unknown:
            raise ValueError(f"derivatives to unknown inputs: {unknown}")
        columns = []
        for name in self._opened.inputs:
            if name in slopes:
                columns.append(self._listed(slopes[name]))
            else:
                columns.append([None] * len(self._opened.outputs))
        return [list(row) for row in zip(*columns, strict=True)]


def checked(numbers):
    """`numbers` as floats of Python, when each is finite or `None`. A number of NumPy, or an array
    with one number in it, has the method `item`."""
    found = {}
    for name, value in numbers.items():
        number = value.item() if hasattr(value, "item") else value
        if number is not None and not math.isfinite(number):
            raise ValueError(f"{name} is not a finite number")
        found[name] = None if number is None else float(number)
    return found


def run(command, **options):
    """Start a program of your own and wait for it. `options` are those of `subprocess.Popen`, for
    example `stdout=subprocess.PIPE, text=True`; the result is that of `subprocess.run`. The
    program's input is empty, unless you give `stdin`. When the flowsheet program stops the
    calculation or goes away, your program is killed; what that one started itself is not."""
    in_main = threading.current_thread() is threading.main_thread()  # no other may have a handler
    before = signal.signal(signal.SIGTERM, stop) if in_main else None
    try:
        process = subprocess.Popen(command, **{"stdin": subprocess.DEVNULL, **options})
        RUNNING.append(process)
        try:
            output, errors = process.communicate()
        finally:
            process.kill()  # does nothing when it has ended
            process.wait()
            RUNNING.remove(process)
    finally:
        if in_main:
            signal.signal(signal.SIGTERM, before or signal.SIG_DFL)
    return subprocess.CompletedProcess(command, process.returncode, output, errors)


def stop(*signal_and_frame):
    """End this process at once, and the programs that `run` waits for before it."""
    for process in list(RUNNING):
        process.kill()
    os._exit(1 if signal_and_frame else 0)


def told(error):
    return f"{type(error).__name__}: {error}"


def fingerprint(model_class):
    """The versions that decide the numbers. Add those of your libraries in the class attribute
    `versions`, a dictionary of texts."""
    python = ".".join(str(part) for part in sys.version_info[:3])
    return {"python": python, **getattr(model_class, "versions", {})}


def private_output():
    """The standard output for the messages alone: whatever else writes to it, a compiled library
    too, writes to the error output from here on."""
    sys.stdout.flush()
    channel = os.fdopen(os.dup(1), "w", encoding="utf-8", newline="\n")
    os.dup2(2, 1)
    return channel


def private_input():
    """The standard input for the messages alone: a program that the model starts, and the model
    itself, find an empty input in its place. Otherwise such a program could wait for ever."""
    channel = os.fdopen(os.dup(sys.stdin.fileno()), encoding="utf-8")
    null = os.open(os.devnull, os.O_RDONLY)
    os.dup2(null, 0)
    os.close(null)
    sys.stdin = open(os.devnull, encoding="utf-8")
    return channel


def read_messages(channel, messages):
    """Put each message of the channel in `messages`, and `None` after `close` or at the end.
    The end means that nobody waits for an answer, so a calculation that still runs is stopped."""
    try:
        for line in channel:
            message = json.loads(line)
            if message["message"] == "close":
                break
            messages.put(message)
    finally:
        messages.put(None)
    threading.Event().wait(LEFT_ALONE_S)
    stop()


def serve(model_class):
    """Answer messages until `close` or the end of the standard input."""
    questions, answers = private_input(), private_output()
    session = Session(model_class)
    messages = queue.Queue()
    threading.Thread(target=read_messages, args=(questions, messages), daemon=True).start()
    while (message := messages.get()) is not None:
        answers.write(json.dumps(session.answer(message), allow_nan=False) + "\n")
        answers.flush()
