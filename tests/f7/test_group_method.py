"""The test method `group_method.GroupGas` alone (F7-WO10): its values and derivatives against the
mixture of the true species (`group_reference`, `mpmath`, the extent by bisection), and the two
identities that join ln phi with h and v. Run with `-s` for the numbers."""

from __future__ import annotations

import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any, Final

import mpmath
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import group_reference as reference  # type: ignore[import-not-found]  # noqa: E402
from group_method import GROUPS, MASSES, GroupGas  # type: ignore[import-not-found]  # noqa: E402

R: Final = reference.GAS.R
#: T, P and the amounts of CO2, H2O, MEA: little and much of the acid, the limits of the extent on
#: either side, a trace, and one group absent.
STATES: Final = [
    (400.0, 3e5, (0.4, 3.0, 1.0)),
    (330.0, 1e6, (1.7, 0.6, 1.1)),
    (380.0, 2e5, (2.0, 2.0, 2.0)),
    (520.0, 8e4, (0.9, 0.2, 5.0)),
    (360.0, 5e5, (1e-6, 1.0, 1.0)),
    (360.0, 5e5, (1.0, 1.0, 0.0)),
]
type Values = dict[str, Any]


class Frozen(GroupGas):  # type: ignore[misc]
    """The control: the extent does not move with T, P and n in the derivatives."""

    def _slopes(self, t: Any, p: Any, found: Any) -> Any:
        return tuple(0.0 * part for part in super()._slopes(t, p, found))


def face_at(face: GroupGas, state: Any) -> Any:
    t, p, n = state
    return face.evaluate("FLUID", np.array([t]), np.array([p]), np.array([n]))


def by_species(t: Any, p: Any, n: Any) -> Values:
    """h, s, v and rho per mole of groups and ln phi, from the true species."""
    xi = reference.extent(n, t, p=p)
    s = sum(n)
    amounts = reference.species(n, xi)
    total = sum(amounts)
    amine, carbon, water, _ = amounts
    free = (carbon, water, amine)
    h = reference.enthalpy(n, xi, t)
    volume = total * R * t / p
    mass = sum(k * mpmath.mpf(m) for k, m in zip(n, MASSES, strict=True))
    return {
        "h": h / s,
        "s": (h - reference.gibbs(n, t, p, xi)) / t / s,
        "v": volume / s,
        "rho": mass / volume,
        "ln_phi": [
            mpmath.log(f / total) - mpmath.log(k / s) if k > 0 else None
            for f, k in zip(free, n, strict=True)
        ],
    }


def exact(state: Any) -> tuple[Any, Any, tuple[Any, ...]]:
    t, p, n = state
    return mpmath.mpf(t), mpmath.mpf(p), tuple(mpmath.mpf(k) for k in n)


def richardson(f: Callable[[Any], Any], x: Any) -> Any:
    """f'(x) by central differences of two steps, their error in h^2 taken out."""
    h = x * mpmath.mpf("1e-6")

    def central(step: Any) -> Any:
        return (f(x + step) - f(x - step)) / (2 * step)

    return (4 * central(h / 2) - central(h)) / 3


def off(found: float, expected: Any, size: float) -> float:
    return abs(float(found - expected)) / size


@pytest.mark.parametrize("state", STATES)
def test_the_values_are_the_true_species(state: Any) -> None:
    """h over the size of its terms, since its zero is a datum; the others over themselves."""
    values, worst = face_at(GroupGas(), state), {}
    with mpmath.workdps(30):
        expected = by_species(*exact(state))
        for name in ("h", "s", "v", "rho"):
            size = max(abs(float(expected[name])), {"h": R * state[0], "s": R}.get(name, 0.0))
            worst[name] = off(getattr(values, name).value[0, 0], expected[name], size)
        found = values.ln_phi.value[0, 0]
        pairs = zip(found, expected["ln_phi"], strict=True)
        worst["ln_phi"] = max(off(a, b, max(1.0, abs(a))) for a, b in pairs if b is not None)
    print(f"\n{state}: " + ", ".join(f"{k} {v:.1e}" for k, v in worst.items()))
    assert max(worst.values()) < 1e-12


def _derivatives(face: GroupGas, state: Any) -> float:
    """The worst difference between the face's derivatives and the reference's differences, each
    times its input and over the size of its value (1 for ln phi, RT for h, R for s)."""
    values, worst = face_at(face, state), 0.0
    t, p, n = state
    with mpmath.workdps(40):
        at = exact(state)
        inputs = [("d_t", None, t), ("d_p", None, p)]
        inputs += [("d_n", j, k) for j, k in enumerate(n) if k > 0.0]
        for part, j, x in inputs:

            def moved(value: Any, part: str = part, j: int | None = j) -> Values:
                if part == "d_n":
                    return by_species(at[0], at[1], (*at[2][:j], value, *at[2][j + 1 :]))
                return by_species(*((value, at[1]) if part == "d_t" else (at[0], value)), at[2])

            for name in ("h", "s", "v", "rho", "ln_phi"):
                slopes = getattr(getattr(values, name), part)[0, 0]
                slopes = slopes if j is None else slopes[..., j]
                for c, slope in enumerate(np.atleast_1d(slopes)):
                    if name == "ln_phi" and n[c] == 0.0:
                        continue
                    own = float(getattr(values, name).value[0, 0]) if name != "ln_phi" else 1.0
                    size = max(abs(own), {"h": R * t, "s": R}.get(name, 0.0))

                    def read(value: Any, name: str = name, c: int = c) -> Any:
                        found = moved(value)[name]  # noqa: B023 - called in this pass
                        return found[c] if name == "ln_phi" else found

                    expected = richardson(read, mpmath.mpf(x))
                    worst = max(worst, off(slope, expected, size) * x)
    return worst


@pytest.mark.parametrize("state", STATES)
def test_the_derivatives_go_through_the_extent(state: Any) -> None:
    worst, frozen = _derivatives(GroupGas(), state), _derivatives(Frozen(), state)
    print(f"\n{state}: {worst:.1e}; with the extent frozen {frozen:.1e}")
    assert worst < 1e-7
    if min(state[2]) > 1e-3:  # with next to no CO2 or no MEA there is no extent to freeze
        assert frozen > 1e-3


def _identities(face: GroupGas, state: Any) -> tuple[float, float]:
    """Gibbs-Duhem, and Gibbs-Helmholtz with its companion in P: d ln phi_g/dT = -(h_g - h_g,free)
    / (R T^2) and d ln phi_g/dP = v_g/(R T) - 1/P with the partial molar h_g, v_g of the groups."""
    values = face_at(face, state)
    t, p, amounts = state
    n = np.array(amounts)
    s = n.sum()

    def partial(name: str) -> Any:
        field = getattr(values, name)
        return field.value[0, 0] + s * field.d_n[0, 0]

    phi = values.ln_phi
    duhem = np.abs(n @ phi.d_n[0, 0]).max()
    free = np.array(reference.GAS.cp) * (t - reference.GAS.T0)
    by_t = phi.d_t[0, 0] * t + (partial("h") - free) / (R * t)
    by_p = phi.d_p[0, 0] * p - (partial("v") * p / (R * t) - 1.0)
    return float(duhem), float(max(np.abs(by_t).max(), np.abs(by_p).max()))


@pytest.mark.parametrize("state", STATES)
def test_gibbs_duhem_and_gibbs_helmholtz(state: Any) -> None:
    duhem, helmholtz = _identities(GroupGas(), state)
    print(f"\n{state}: Gibbs-Duhem {duhem:.1e}, Gibbs-Helmholtz {helmholtz:.1e}")
    assert max(duhem, helmholtz) < 1e-10


def test_a_frozen_extent_breaks_the_identities() -> None:
    assert min(_identities(Frozen(), STATES[0])) > 1e-3


@pytest.mark.parametrize("state", STATES[:4])
def test_the_potentials_are_the_slopes_of_the_least_g(state: Any) -> None:
    """mu_g = dG/dn_g, h = -T^2 d(G/T)/dT and v = dG/dP of the G that the reference finds, which is
    least at its extent."""
    t, p, n = state
    values = face_at(GroupGas(), state)
    x = np.array(n) / sum(n)
    ln_f = np.log(x) + values.ln_phi.value[0, 0] + np.log(p / reference.GAS.P0)
    warm = t - reference.GAS.T0 - t * np.log(t / reference.GAS.T0)
    mu = np.array(reference.GAS.cp) * warm + R * t * ln_f
    with mpmath.workdps(40):
        tt, pp, nn = exact(state)
        xi = reference.extent(nn, tt, p=pp)
        least = reference.gibbs(nn, tt, pp, xi)
        for near in ("0.999", "1.001"):
            assert reference.gibbs(nn, tt, pp, xi * mpmath.mpf(near)) > least
        slopes = [
            richardson(
                lambda k, j=j: reference.gibbs((*nn[:j], k, *nn[j + 1 :]), tt, pp),
                nn[j],
            )
            for j in range(len(GROUPS))
        ]
        h = -(tt**2) * richardson(lambda k: reference.gibbs(nn, k, pp) / k, tt) / sum(nn)
        v = richardson(lambda k: reference.gibbs(nn, tt, k), pp) / sum(nn)
        worst = max(off(a, b, R * t) for a, b in zip(mu, slopes, strict=True))
        worst = max(worst, off(values.h.value[0, 0], h, R * t))
        worst = max(worst, off(values.v.value[0, 0], v, float(v)))
    print(f"\n{state}: {worst:.1e}; xi/n_MEA {float(xi) / n[2]:.3f}")
    assert worst < 1e-12


def test_without_the_reaction_it_is_the_ideal_gas() -> None:
    t, p, n = STATES[0]
    values = face_at(GroupGas(reacts=False), STATES[0])
    assert np.all(values.ln_phi.value == 0.0)
    assert values.v.value[0, 0] == pytest.approx(R * t / p, rel=1e-15)
    h = sum(k * c for k, c in zip(n, reference.GAS.cp, strict=True)) / sum(n)
    assert values.h.value[0, 0] == pytest.approx(h * (t - reference.GAS.T0), rel=1e-14)
