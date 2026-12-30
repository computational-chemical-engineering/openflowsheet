# Events in a run in time

An event of a scenario happens when a quantity passes a value: a pressure rises to the set pressure
of a relief valve, a level falls below its limit. Its condition is an expression that passes through
zero at that moment. The expression is an output of the role `event` of a functional program; an event that names an output of
another role is refused. This page says how the condition is best written, and how close to zero it can
be judged.

## Write the condition linear in the quantity

Write `P - 24.5 bar`, not `(P/bar)^3` less a number. A condition is linear when each pressure,
temperature, level or flow in it has a constant number in front of it: differences and sums of
pressures are, and so is a pressure less a set-point that moves in time. A parameter or a held
amount in front of the quantity makes the condition not linear, and so do the absolute value and the
larger of two quantities.

For a linear condition the program knows the accuracy: 1e-10 of the sizes of all quantities it
reads, added up (6e-10 at a relative tolerance, `rtol`, of 1e-4 and 6e-8 at 1e-3), or the smallest
step of its kind if that is larger. The size of a quantity is its value plus its nominal value. So
the difference of two pressures of 100 bar is known to 2e-8 bar, however small the difference is. A
condition that is closer to zero than its accuracy is taken to be at zero, and does not count as
passed.

For any other condition the program takes that part of the nominal value of the condition's kind,
whatever the size of the quantity. At `rtol` 1e-5 or more and a pressure above about 5 to 10 bar, such a
condition that comes to rest near zero can be counted on rounding, **once or more often and without
a message**. Five times in a row end the run
([`event_chattering`](../messages/refusals.md)).

## Small numbers

- A condition that is a pure number is resolved to 1e-8. A level that rests at 0 and passes 1e-8 is
  not seen a second time.
- A molar flow is resolved to 1e-8 mol/s.
- A multiple of the level, such as `1e6 level - 1`, is resolved to 1e-10 of the level's size.
- A condition with a very small factor, such as `1e-12 (P - 24.5 bar)/bar`, is always close to zero.

## At the start, and two events close together

Start a run clear of its conditions. A condition that is at zero at the start, within its accuracy,
can be counted once although nothing passes, and an action of the event is then carried out. If the
action is meant to happen at the start, give it as a change at a set time.

Two events are certain to be in the right order only when they are further apart than the time in
which their conditions pass through their accuracy. For two pressures of 100 bar whose difference
moves by 1 bar/s that is 2e-8 s; at 1e-4 bar/s it is 2e-4 s.

## When it cannot be decided

If a condition ends the run closer to zero than its accuracy, and the event has not happened since
the condition was last clear of zero, the run gives the notice
[`event_in_band`](../messages/notices.md) with the name of the event: whether it happened cannot be
said. A condition that touches zero earlier in the run and turns back within its accuracy is not
reported.

In two cases even a linear condition that comes to rest near zero can be counted on rounding,
without a message:

- in a vessel that is full of cold liquid at about 1 bar, where the smallest change of the contents
  moves the pressure by more than its accuracy;
- at an `rtol` other than those that were tested. At 3e-5 the calculation was found to be less
  accurate than the rule assumes. The default, 1e-6, is tested.

## What an event changes in the run

When an event reads a pressure, a temperature, a level or a flow, every step is solved one round
further. The run then agrees with the same run without the event to the accuracy asked for, not
digit for digit. In the test cases it took up to about a quarter more time.
