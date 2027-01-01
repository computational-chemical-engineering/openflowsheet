"""A unit's own evaluation blocks (ADR 0084; `docs/design/X27-external-models.md` section 5.5).

A unit may bring opaque blocks (`compile.spec.PropertyBlock`) in `ContributionV2.blocks`, each fed
the variables that `ContributionV2.block_inputs` lists under its id. The id is
`<instance>#<name>`, `ext` for the external unit: an instance id holds no `#`, so it meets neither
another unit's block nor one of the material model's (`statepoints<k>`). The name is no state
point's of the unit. A row of the unit reads an output as `o["<name>.<output>"]` (`names`).

The inputs are variable ids of the problem. A connected energy port's variable is replaced by its
connection's (`connected_blocks`), its sign taken inside the block's own wrapper.

Refused typed (`refusals`), each `construct_unavailable(unit_block:<block>:<reason>, X27)`:
`id_foreign` (not `<instance>#<name>`), `id_repeated` (given twice, or a state point's),
`input_repeated:<id>`, `input_of_block:<id>` (an output of a block: no block feeds a block) and
`input_unknown:<id>`. `brought` names what a run in time does not serve.
"""

from __future__ import annotations

from collections.abc import Collection, Iterator, Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Final

from openflowsheet.registry.tokens import Coded

if TYPE_CHECKING:
    from openflowsheet.compile.spec import PropertyBlock
    from openflowsheet.units_v2.types import ContributionV2, RowSpecV2

__all__ = ["brought", "connected_blocks", "inputs_of", "joined", "names", "outputs_of", "refusals"]

FOUNDATION: Final = "X27"


def outputs_of(*blocks: PropertyBlock) -> tuple[str, ...]:
    """The ids of the outputs of `blocks` in the problem, in order."""
    return tuple(f"{block.block_id}.{name}" for block in blocks for name in block.output_ids)


def names(contribution: ContributionV2) -> dict[str, str]:
    """`<name>.<output>` -> the output's id in the problem, for the unit's own rows."""
    return {found.partition("#")[2]: found for found in outputs_of(*contribution.blocks)}


def inputs_of(instance: str, contribution: ContributionV2) -> Mapping[str, tuple[str, ...]]:
    """The unit's `block_inputs`. Raises `ValueError` unless they name its blocks, each of them."""
    given = {block.block_id for block in contribution.blocks}
    if given != contribution.block_inputs.keys():
        raise ValueError(
            f"{instance}: block_inputs names {sorted(contribution.block_inputs)}, "
            f"the blocks are {sorted(given)}"
        )
    return contribution.block_inputs


def joined(
    blocks: tuple[PropertyBlock, ...],
    block_inputs: Mapping[str, tuple[str, ...]],
    units: Sequence[tuple[str, ContributionV2]],
) -> tuple[tuple[PropertyBlock, ...], dict[str, tuple[str, ...]]]:
    """The material model's `blocks` and their inputs, then those of `units` (instance,
    contribution) in their order: equal to the model's when no unit brings a block."""
    found, inputs = list(blocks), dict(block_inputs)
    for instance, contribution in units:
        found.extend(contribution.blocks)
        inputs.update(inputs_of(instance, contribution))
    return tuple(found), inputs


def _refused(block: str, reason: str) -> Coded:
    construct = f"unit_block:{block}:{reason}"
    return Coded("construct_unavailable", {"construct": construct, "foundation": FOUNDATION})


def _id_problems(instance: str, contribution: ContributionV2) -> Iterator[Coded]:
    taken = {f"{instance}#{request.id}" for request in contribution.state_points}
    for block in contribution.blocks:
        owner, _, name = block.block_id.partition("#")
        if owner != instance or not name or {"#", "."} & set(name):
            yield _refused(block.block_id, "id_foreign")
        if block.block_id in taken:
            yield _refused(block.block_id, "id_repeated")
        taken.add(block.block_id)


def _input_problems(
    block: str, feeding: Sequence[str], variables: Collection[str], outputs: Collection[str]
) -> Iterator[Coded]:
    seen: set[str] = set()
    for vid in feeding:
        if vid in seen:
            yield _refused(block, f"input_repeated:{vid}")
        elif vid in outputs:
            yield _refused(block, f"input_of_block:{vid}")
        elif vid not in variables:
            yield _refused(block, f"input_unknown:{vid}")
        seen.add(vid)


def refusals(
    units: Sequence[tuple[str, ContributionV2]],
    variables: Collection[str],
    outputs: Collection[str],
) -> list[Coded]:
    """The refusals of the blocks of `units` (instance, contribution) in a problem of `variables`
    whose blocks, the units' too, have `outputs` (module docstring)."""
    found: list[Coded] = []
    for instance, contribution in units:
        found.extend(_id_problems(instance, contribution))
        seen = {*outputs, *names(contribution)}
        for block, feeding in inputs_of(instance, contribution).items():
            found.extend(_input_problems(block, feeding, variables, seen))
    return found


def brought(blocks: Sequence[PropertyBlock], rows: Mapping[str, RowSpecV2]) -> list[str]:
    """What the units of a compiled problem brought: `unit_block:<block>` of each block of a unit,
    `row_tolerance:<row>` of each row with a tolerance of its own."""
    found = [f"unit_block:{b.block_id}" for b in blocks if "#" in b.block_id]
    return found + [f"row_tolerance:{r}" for r, row in rows.items() if row.tolerance is not None]


@dataclass(frozen=True)
class _Signed:
    """`block` with input j read as `signs[j]` times the variable that feeds it."""

    block: PropertyBlock
    signs: tuple[float, ...]

    @property
    def block_id(self) -> str:
        return self.block.block_id

    @property
    def input_ids(self) -> tuple[str, ...]:
        return self.block.input_ids

    @property
    def output_ids(self) -> tuple[str, ...]:
        return self.block.output_ids

    def jacobian_pattern(self) -> tuple[tuple[int, int], ...]:
        return self.block.jacobian_pattern()

    def _own(self, inputs: Sequence[float]) -> list[float]:
        # a zero as +0.0, as `energy.port_values` gives it
        return [s * value + 0.0 for s, value in zip(self.signs, inputs, strict=True)]

    def values(self, inputs: Sequence[float]) -> Sequence[float]:
        return self.block.values(self._own(inputs))

    def jacobian(self, inputs: Sequence[float]) -> Sequence[tuple[int, int, float]]:
        found = self.block.jacobian(self._own(inputs))
        return [(row, column, self.signs[column] * value) for row, column, value in found]


def connected_blocks(
    contribution: ContributionV2, reads: Mapping[str, tuple[str, float]]
) -> tuple[tuple[PropertyBlock, ...], dict[str, tuple[str, ...]]]:
    """The unit's blocks and their inputs with each connected port variable of `reads`
    (`energy.PortReads`) read as sigma times its connection's; a block that reads none is kept."""
    blocks: list[PropertyBlock] = []
    inputs = dict(contribution.block_inputs)
    for block in contribution.blocks:
        feeding = inputs.get(block.block_id, ())
        found = [reads.get(vid, (vid, 1.0)) for vid in feeding]
        signs = tuple(sign for _, sign in found)
        blocks.append(block if all(sign > 0.0 for sign in signs) else _Signed(block, signs))
        if block.block_id in inputs:
            inputs[block.block_id] = tuple(vid for vid, _ in found)
    return tuple(blocks), inputs
