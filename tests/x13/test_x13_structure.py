"""X13 kernel, exact structure and the inner solve: assertions A3 and A35, condition C1
(`docs/derivations/X13-spec.md` sections 2.2 to 2.4)."""

from __future__ import annotations

import math
import random

import numpy as np
import pytest
from x13_support import REFERENCE, elements, gibbs_system, oracle

from openflowsheet.reaction.conserved import ConservedAmounts
from openflowsheet.reaction.controls import CONTROLS
from openflowsheet.reaction.structure import (
    ReactingSystem,
    conservative,
    exact_rows,
    null_space,
    reachable,
)

SHIFT = ("CO", "H2O", "CO2", "H2")


@pytest.mark.parametrize("name", sorted(REFERENCE["structure"]))
def test_a3_reachable_species(name: str) -> None:
    case = REFERENCE["structure"][name]
    species = tuple(case["species"])
    support = frozenset(species.index(c) for c in case["feed_support"])
    found = reachable(gibbs_system(species).conserved, support, len(species))
    assert [species[i] for i in found] == case["reachable"]


def test_reachable_equals_the_oracles_elimination_on_random_sets() -> None:
    """The simplex against the oracle's Fourier-Motzkin elimination, another exact method."""
    k, rng = oracle(), random.Random(20261224)
    names, proper = sorted(REFERENCE["records"]), 0
    for _ in range(150):
        species = tuple(rng.sample(names, rng.randint(3, 7)))
        support = [i for i in range(len(species)) if rng.random() < 0.4]
        rows = exact_rows(elements(species))
        want = k.reachable(k.null_space(rows, len(species)), support, len(species))
        assert list(reachable(rows, frozenset(support), len(species))) == want
        proper += len(support) < len(want) < len(species)
    assert proper > 10  # neither rule "the support" nor "everything" passes


def test_c1_conservative_reactions() -> None:
    assert not conservative(null_space(exact_rows([[1, 1, 1]]), 3), 3)
    assert conservative(gibbs_system(SHIFT).conserved, 4)
    assert conservative(null_space(exact_rows([[-1, -1, 1, 1]]), 4), 4)


def test_a35_a_full_step_where_every_correction_is_negative() -> None:
    amounts = ConservedAmounts(gibbs_system(SHIFT), [[1.0, 3.0, 0.0, 0.0]], CONTROLS)
    ln = np.log([1.0, 3.0, 0.5, 0.5])
    step, size, unit = amounts._balance_step(ln)
    assert (step < 0).all()
    assert unit == 1.0
    assert np.abs(step).max() == size  # ω = 1 exactly
    n = np.exp(amounts.project(ln[None]))[0]
    assert (n > 0).all()
    want = np.array(elements(SHIFT)) @ [1.0, 3.0, 0.0, 0.0]
    assert np.array(elements(SHIFT)) @ n == pytest.approx(want, rel=1e-13, abs=0.0)


def test_a35_argon_at_1e_200() -> None:
    species = (*SHIFT, "Ar")
    amounts = ConservedAmounts(
        gibbs_system(species), [[1.0, 3.0, 0.0, 0.0, 1e-200]], CONTROLS
    )  # fmt: skip
    ln = amounts.project(np.log([[1.0, 3.0, 0.5, 0.5, 1.0]]))
    assert np.isfinite(ln).all()
    assert math.exp(ln[0, 4]) == pytest.approx(1e-200, rel=1e-12, abs=0.0)


def test_two_inlets_are_summed_exactly() -> None:
    """ST9's oxygen excess of 1e-20 between two inlets is lost by a sum of doubles."""
    species = ("H2", "O2", "H2O")
    system = ReactingSystem.of_elements(elements(species))
    amounts = ConservedAmounts(system, [[2.0, 1.0, 0.0], [0.0, 1e-20, 0.0]], CONTROLS)
    amounts.at(np.log([1e-15, 1e-15, 2.0]))
    assert sorted(amounts.basis.amounts.tolist())[0] == pytest.approx(-1e-20, rel=1e-15) or (
        1e-20 in np.abs(amounts.basis.amounts)
    )
