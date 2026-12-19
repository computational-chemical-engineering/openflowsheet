# Adsorbed phase

OpenFlowsheet 0.7 can hold a gas in equilibrium with a solid sorbent. The sorbent carries an
**adsorbed phase**, a `SOLID(model=<isotherm set id>)` phase of the property method, and a flash
distributes the feed between the gas phase and that phase. This page says what the phase model is,
what records it needs, what it refuses and one example. It describes a model that is verified
against registered synthetic cases, not validated: see [What this does not establish](#what-this-does-not-establish).

## The phase model `langmuir-iast-v1`

The adsorbed phase is a multi-component single-site Langmuir isotherm solved by ideal adsorbed
solution theory (IAST). For each adsorbate `i` the pure isotherm is

`q_i(f, T) = q_sat,i b_i(T) f / (1 + b_i(T) f)`, with `b_i(T) = b_ref,i exp[(Q_i/R)(1/T - 1/T_ref)]`

(`q` in mol per kg of sorbent, `f` the gas fugacity, `Q_i` the adsorption heat, constant). The
model takes the phase's amounts and returns the fugacity each adsorbate would have in the gas, and
the sorbent's own fugacity term, so that the flash's equality conditions and the Gibbs descent use
one consistent set of chemical potentials. Enthalpy, entropy and volume of the phase are
provided, so a TP flash and a PH flash (given an enthalpy) are both available.

The phase is composed on a cubic method (`cubic.pr-v1`) that supplies the gas phase and the
adsorbates' ideal-gas reference state. Isotherm sets are read from the revision's records; a
revision has at most one isotherm set per substream.

## The records it needs

| Record | What it holds |
| --- | --- |
| Isotherm parameter set | one `parameter_set` whose components are the sorbent and the adsorbates. Entries on the phase `SOLID(model=<set id>)`: `isotherm_q_sat` (mol/kg, greater than 0), `isotherm_b_ref` (1/Pa, greater than 0) and `isotherm_q` (J/mol, any sign), each indexed `[sorbent, adsorbate]`; `isotherm_t_ref` (K, greater than 0) indexed `[sorbent]` |
| Sorbent | a component record with `amount_basis: mol`, the `molar_mass` of its formula unit, `charge: 0`, a constant molar heat capacity and the crystal's mass density on its `s:<form>` phase |
| Validity | the parameter set's `validity`, a range of `T` only, for example `[273.15, 473.15]` K |

A gas component with no entries in the set is not adsorbed. Entries with parameters at or below
zero where a positive value is required, an entry indexed on the sorbent alone as adsorbate, or a
`cubic.pr_kij` entry inside the isotherm set are refused at validation
(`isotherm_parameter_invalid`, `records_not_delegable`).

### Units: the sorbent's amount is per formula unit

The sorbent is a `mol`-basis component: its amount is a number of **formula units**, and its mass
is that amount times the record's `molar_mass`. The formula unit is the record author's choice (a
unit cell or a CIF formula unit). Loadings stay per kg of sorbent, so every physical result,
the gas and adsorbed amounts and the enthalpy, is the same for any choice of formula unit at a
fixed mass. Only the phase's internal mole fractions change. A sorbent with no formula unit (a
`kg` basis) is refused, see below.

## What is refused

Nothing here returns a number it cannot stand behind; each case below is a typed refusal.

| Request | What happens |
| --- | --- |
| Temperature outside the set's validity | `out_of_domain` with `what` temperature, the value and the range's ends; a flash, a solve and the compiled route all end in this refusal. |
| A PH flash whose temperature box is wider than the validity | the box is clipped to the validity. The flash is refused `out_of_domain` only when the box and the validity are disjoint, or when a Newton iterate leaves the validity (the point is refused, not extrapolated). |
| An adsorbed-only state (the sorbent holds the whole feed, no gas forms) | TP, and a PH flash with such a box end, are refused `construct_unavailable(flash_face:adsorbed_alone, design-lane)`. It is not computed in 0.7. |
| PS, TV, PBETA and TBETA flashes with the adsorbed phase | `construct_unavailable(flash_face:<spec>:adsorbed)`. Only TP and PH are offered. |
| A sorbent on a `kg` basis | `construct_unavailable(sorbent_basis:kg:<component>, design-lane)` at validation. |
| A reaction that names the sorbent | `construct_unavailable(reaction:confined_sorbent:<set>/<reaction>/<component>, design-lane)` at validation. |
| Two isotherm sets in one substream | `construct_unavailable(isotherm_set:several:<substream>, design-lane)`. |
| An isotherm kind other than `langmuir-iast-v1` | `construct_unavailable(isotherm:<kind>)`. |
| The spreading-pressure iteration does not settle | `construct_unavailable(isotherm:langmuir-iast-v1:psi_newton_cap, design-lane)`. |

A state whose loadings reach saturation (the sum of `q_i / q_sat,i` is 1 or more) has no root: the
phase is reported absent with every value `NaN`, never a number, and the flash rejects such a
trial as it rejects any absent root.

## Example: F2

The registered case F2 (`benchmarks/prisma/reference.json`, asserted by
`tests/prisma/test_prisma_flash.py`, assertion A10) feeds CO2 and N2 to a sorbent at one gas state
and flashes at fixed temperature and pressure. The parameter set `NE` is synthetic, not a fit to
any material.

| Input | Value |
| --- | --- |
| Feed | CO2 1.978 mol, N2 8.022 mol, sorbent S 16 mol (2 kg at `molar_mass` 0.125 kg/mol) |
| Specification | TP, T = 310.15 K, P = 101325 Pa |
| Isotherm set | `NE`, T_ref 298.15 K; CO2: q_sat 4, b_ref 2e-5, Q 35000; N2: q_sat 6, b_ref 3e-7, Q 16000 |

The test asserts these outputs to 1e-9 relative:

| Output | CO2 (mol) | N2 (mol) |
| --- | --- | --- |
| Gas phase | 1.0339792330287163 | 7.800612281691883 |
| Adsorbed phase | 0.9440207669712837 | 0.22138771830811632 |

and the converged phase set `VAPOR+SOLID(model=ne)`. The same feed with the sorbent stated as
1.6 mol at `molar_mass` 1.25 kg/mol (case F3, A11) gives the same amounts, which is the formula-unit
invariance above.

The registered tests run this flash on the adsorbed-phase face of the flash routine and do not
run it through a `std.flash` unit. The compiled route is exercised through a `std.heater`
(assertion A13): F5's feed at 310.15 K heated to 393.15 K with the outlet temperature specified
converges with a duty of 206966.9926986426 J, within 1e-9 relative, and the outlet's gas and
adsorbed amounts agree within 1e-9 relative. No other unit and no recycle is exercised with the
adsorbed phase.

## What this does not establish

- Nothing here validates the model against PrISMa or any measured isotherm. The gated numbers are
  synthetic and check that the implementation computes the registered model. A comparison with
  published isotherm and process data is later work.
- Single-site Langmuir is no claim about real CO2 and N2 adsorption on any material; the sets `NE`
  and `EQ` are not fits.
- IAST's accuracy for real mixtures, excess against absolute loading and the loading dependence of
  the heat of adsorption are outside the model and untested.
- Entropy and volume are asserted at the phase-model level only; no PS or TV flash with a sorbent
  is offered.
- The Zenodo data extract of the PrISMa deposit has not been made, so no case in the repository
  uses the published data.
