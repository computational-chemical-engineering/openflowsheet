# Events in a run in time

An event of a scenario happens when a quantity passes a value: a pressure rises to the set pressure
of a relief valve, a level falls below its limit. Its condition is an expression that passes through
zero at that moment. This page says how the condition is best written, and how close to zero it can
be judged.

## Write the condition linear in the quantity

Write `P - 24.5 bar`, not `(P/bar)^3` less a number. A condition is linear when each pressure,
temperature, level or flow in it has a constant number in front of it: differences and sums of
pressures are, and so is a pressure less a set-point that moves in time. A parameter or a held
amount in front of the quantity makes the condition not linear, and so do the absolute value and the
larger of two quantities.

For a linear condition the program knows the accuracy: 1e-10 of the quantity's size, 6e-10 at a
relative tolerance (`rtol`) of 1e-4 and 6e-8 at 1e-3. A condition that is closer to zero than that
is taken to be at zero, and does not count as passed.

For any other condition the program takes that part of the nominal value of the condition's kind,
whatever the size of the quantity. At `rtol` 1e-5 or more and a pressure above about 10 bar, such a
condition that comes to rest near zero can be counted on rounding, **once or more often and without
a message**. Five times in a row end the run
([`event_chattering`](../messages/refusals.md)).

## Small numbers

- A condition that is a pure number is resolved to 1e-8. A level that rests at 0 and passes 1e-8 is
  not seen a second time.
- A multiple of the level, such as `1e6 level - 1`, is resolved to 1e-10 of the level's size.
- A condition with a very small factor, such as `1e-12 (P - 24.5 bar)/bar`, is always close to zero.

## When it cannot be decided

If a condition ends the run closer to zero than its accuracy, the run gives the notice
[`event_in_band`](../messages/notices.md) with the name of the event: whether it happened cannot be
said.
