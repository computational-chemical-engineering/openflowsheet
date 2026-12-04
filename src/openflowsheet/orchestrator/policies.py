"""The application's registered solve policies (T07 design note §12.2, ruling round 1 R2.3).

Two policies, one per solve route, each the route's registered policy, and T08's offered
additions (ADR 0024):

- `T06-revision-v2`, the revision path's (`revision_eo`): ADR 0018 D6, T06 spec §6.6 (A4). It is
  `T06-revision-v1` with only `globalization.eo_core` changed, to `newton_refined`; v1 is `T05b-v2`
  with only `globalization.eo_recovery` changed, to `homotopy_or_sequential_restart` (ADR 0015);
  `T05b-v2` is the defaults with ADR 0012 D4's phase contract.
- `T04-W12`, the legacy route's (`legacy_eo`): the defaults, under the id the T06 Phase M
  registration run solved NET-05 with (`benchmarks/registry.yaml` `policies.T04-W12`).
- `T08-warm-v1` (ADR 0024 D1; T08 build-first spec §B1): `T06-revision-v2` with only
  `initializer_chain` changed, to `("compatible_warm_start", "traversal-G0-v1")` — the opt-in to
  compatible warm starts. It is offered, never a route's default, and is not a
  `benchmarks/registry.yaml` policy (that registry is T06's; nothing there names it).
- `T08-ptc-v1` (ADR 0023; T08 build-first spec §A2): `T06-revision-v2` with only
  `globalization.eo_core` changed, to `"ptc"`, with `ptc` at `PtcPolicy`'s registered constants
  (T04 §7.7). It is offered: a caller selects it by naming it in `solve_body.policy_id`, and no
  automatic path selects PTC (T04 §7.1). Like `T08-warm-v1`, it is not a
  `benchmarks/registry.yaml` policy.
- `RRC-revision-v1` (ADR 0072; design note `docs/design/RRC-revision-region-continuation.md`
  §5.2): `T06-revision-v2` with only `globalization.eo_recovery` changed, to
  `homotopy_or_revision_continuation_or_sequential_restart`. It is offered by name, never a
  route's default (FQ2), and, like `T08-warm-v1`, is not a `benchmarks/registry.yaml` policy. It
  entered `APPLICATION_POLICIES` with the application's half (RRC WO-4; `docs/RRC_DECISIONS.md`
  D-1), once the executor and the application carry the value's revision continuation.
- `F6-compiled-v1` (LINE07-SL-18-R ruling 1; ADR 0065 Amendment 10 part 2): the `v2_compiled`
  route's registered policy, constructed once in `orchestrator/compiled_policy.py` (a v2 root of
  T05b spec §6.6's register). It is offered by name and is that route's default. The two route
  families refuse each other's policies (`route_admits`): only a policy that carries ADR 0064 D3's
  `F5-phase-contract-v3` and an `energy_check` runs on `v2_compiled`, and `F6-compiled-v1` runs on
  no v1 route.

The chain `T05b-v2` → `T06-revision-v1` → `T06-revision-v2` is constructed **here**, once. It moved
from `tests/t05b_support.py` and `tests/t06_support.py` (W0 flag E6), which now import it; the
registry's `constructed_by` names it under the path it had then
(`process_runtime.application.policies`; ADR 0076 I-3 moved the module here). Moving it moved no
hash: `policy_sha256` of each
object equals its registry entry, which `tests/test_t06_w4_registry.py` and
`tests/test_t07_w3a_revision_runs.py` check.

The reserved id `"default"` names no policy of its own: it resolves, at admission, to the route's
registered policy (`ROUTE_DEFAULT_POLICY`). A named registered policy is honoured on every route
`route_admits` admits it on.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
from typing import Final, Literal

from openflowsheet.numerics.solve_record import SolvePolicy
from openflowsheet.orchestrator.compiled_policy import F6_COMPILED_V1
from openflowsheet.orchestrator.contract_dispatch import CONTRACT_V3
from openflowsheet.orchestrator.revision import INITIALIZER_ID
from openflowsheet.orchestrator.warm_start import WARM_START_SOURCE

__all__ = [
    "APPLICATION_POLICIES",
    "DEFAULT_POLICY_ID",
    "INNER_ROUTE",
    "REGISTERED_POLICY_IDS",
    "ROUTE_DEFAULT_POLICY",
    "RRC_REVISION_V1",
    "T04_W12",
    "T05B_V2",
    "T06_REVISION_V1",
    "T06_REVISION_V2",
    "T08_PTC_V1",
    "T08_WARM_V1",
    "V2_COMPILED_POLICIES",
    "V2_COMPILED_UNAPPLIED",
    "SolvePath",
    "resolve_policy",
    "route_admits",
    "unapplied_on_route",
]

#: The solve routes (ruling round 1 R2.1; `revision_coupled`, M02 design note §4.4, ADR 0034
#: D2; `v2_compiled`, LINE07-SL-18-R ruling 1, ADR 0065 Amendment 10 part 2). The tear path is not
#: reachable through `solve`.
SolvePath = Literal["revision_eo", "legacy_eo", "revision_coupled", "v2_compiled"]

#: ADR 0012 D4: the T05b cases' policy, the defaults with phase contract v2.
T05B_V2: Final[SolvePolicy] = SolvePolicy(
    policy_id="T05b-v2",
    residual_tolerances={},
    scales={},
    phase_contract="T05b-phase-contract-v2",
)
#: ADR 0015: run 1's revision-path policy, which stays defined (T06 spec §6.6 (A4), A95).
T06_REVISION_V1: Final[SolvePolicy] = replace(
    T05B_V2,
    policy_id="T06-revision-v1",
    globalization=replace(T05B_V2.globalization, eo_recovery="homotopy_or_sequential_restart"),
)
#: ADR 0018 D6: the revision path's registered policy.
T06_REVISION_V2: Final[SolvePolicy] = replace(
    T06_REVISION_V1,
    policy_id="T06-revision-v2",
    globalization=replace(T06_REVISION_V1.globalization, eo_core="newton_refined"),
)
#: T06 spec §6.6 ("NET-05 under its registered A02 policy"): the legacy route's registered policy.
T04_W12: Final[SolvePolicy] = SolvePolicy(policy_id="T04-W12", residual_tolerances={}, scales={})
#: ADR 0024 D1: the revision path's policy with compatible warm starts opted into.
T08_WARM_V1: Final[SolvePolicy] = replace(
    T06_REVISION_V2,
    policy_id="T08-warm-v1",
    initializer_chain=(WARM_START_SOURCE, INITIALIZER_ID),
)

#: ADR 0023 (build-first spec §A2): the revision path's policy with the PTC core selected; the
#: `ptc` constants are `PtcPolicy`'s defaults, T04 §7.7's registered ones.
T08_PTC_V1: Final[SolvePolicy] = replace(
    T06_REVISION_V2,
    policy_id="T08-ptc-v1",
    globalization=replace(T06_REVISION_V2.globalization, eo_core="ptc"),
)

#: ADR 0072 (RRC design note §5.2): the revision path's policy with revision continuation before
#: the sequential restart on recovery edge 3. Offered by name (module docstring; RRC D-1).
RRC_REVISION_V1: Final[SolvePolicy] = replace(
    T06_REVISION_V2,
    policy_id="RRC-revision-v1",
    globalization=replace(
        T06_REVISION_V2.globalization,
        eo_recovery="homotopy_or_revision_continuation_or_sequential_restart",
    ),
)

#: §12.2 as amended by R2.3: the policies a solve through the contract may name.
APPLICATION_POLICIES: Final[Mapping[str, SolvePolicy]] = {
    "T06-revision-v2": T06_REVISION_V2,
    "T04-W12": T04_W12,
    "T08-ptc-v1": T08_PTC_V1,
    "T08-warm-v1": T08_WARM_V1,
    "RRC-revision-v1": RRC_REVISION_V1,
    "F6-compiled-v1": F6_COMPILED_V1,
}
#: Every name `benchmarks/registry.yaml` registers a solve policy under — its `policies` keys and
#: their `policy_id` values, which differ for `T04-HOM-01-edge-off` (policy id `T04-HOM-01`) — a
#: committed copy — nothing under `benchmarks/` is read at run time — that
#: `tests/test_t07_b3_policies.py` holds equal to both. A registered name the contract does not
#: offer is refused `unsupported`, an unknown one `not_found` (V17 spec F3, adopted in
#: `docs/T07_DECISIONS.md`; `v17-c1` B3; T07 review 2, S2).
REGISTERED_POLICY_IDS: Final[frozenset[str]] = frozenset(
    {
        "SYN-001-K03",
        "T02-eo",
        "T04-HOM-01",
        "T04-HOM-01-edge-off",
        "T04-W12",
        "T05-W13",
        "T05b-v2",
        "T06-revision-v1",
        "T06-revision-v2",
    }
)
#: The reserved id that resolves to the route's registered policy; `solve_body.policy_id`'s
#: default (R2.3).
DEFAULT_POLICY_ID: Final[str] = "default"
#: R2.3: each route's registered policy.
ROUTE_DEFAULT_POLICY: Final[Mapping[SolvePath, str]] = {
    "revision_eo": "T06-revision-v2",
    "legacy_eo": "T04-W12",
    "v2_compiled": "F6-compiled-v1",
}
#: LINE07-SL-18-R ruling 1 (c): the registered policies that run on `v2_compiled` only.
V2_COMPILED_POLICIES: Final[frozenset[str]] = frozenset({"F6-compiled-v1"})


#: Review F6F8-slice F-7 (LINE07 DECISION 2026-11-30): the policy members no code on
#: `v2_compiled` reads (`phase/`, `orchestrator/phase_contract.py`, `region.py`,
#: `v2_compiled_run.py`), so a value other than `F6_COMPILED_V1`'s would be recorded as applied
#: and never applied.
V2_COMPILED_UNAPPLIED: Final[tuple[str, ...]] = (
    "derivative_path",
    "initializer_chain",
    "linear_solver",
    "max_property_calls",
    "recycle",
)


#: M02 design note §4.4: a route whose inner solves are another route's, and so whose default
#: policy is that route's (`revision_coupled`'s inner plan is `plan_revision`'s, as `revision_eo`).
INNER_ROUTE: Final[Mapping[SolvePath, SolvePath]] = {"revision_coupled": "revision_eo"}


def resolve_policy(policy_id: str, solve_path: SolvePath) -> SolvePolicy | None:
    """The policy a requested id names on `solve_path`: `"default"` is the route's registered
    policy (on `revision_coupled`, its inner route's), a registered id is itself on every route,
    and anything else is `None` (admission's `not_found`, §5.3 step 4)."""
    if policy_id == DEFAULT_POLICY_ID:
        return APPLICATION_POLICIES[ROUTE_DEFAULT_POLICY[INNER_ROUTE.get(solve_path, solve_path)]]
    return APPLICATION_POLICIES.get(policy_id)


def route_admits(
    policy: SolvePolicy,
    solve_path: SolvePath,
    *,
    unsupported: frozenset[tuple[str, SolvePath]] = frozenset(),
) -> bool:
    """Whether `policy` may run on `solve_path` (LINE07-SL-18-R ruling 1; admission §5.3 step 4).

    False exactly when (a) `(policy_id, solve_path)` is in `unsupported` (admission's
    `POLICY_UNSUPPORTED_ON_ROUTE`, measured v1 pairs, passed by the caller); (b) the route is
    `v2_compiled` and the policy lacks either of that route's necessary conditions, ADR 0064 D3's
    `F5-phase-contract-v3` and an `energy_check` (ruling S3-4), or sets a member the route does
    not apply to a value other than `F6_COMPILED_V1`'s (`unapplied_on_route`, review F6F8-slice
    F-7); or (c) the route is a v1 route and the policy is one of `V2_COMPILED_POLICIES`. Pure: a
    project policy (ADR 0078) is judged by (b) on `v2_compiled` and is unchanged on the v1
    routes."""
    if (policy.policy_id, solve_path) in unsupported:
        return False
    if solve_path == "v2_compiled":
        return _v2_conditions(policy) and not unapplied_on_route(policy, solve_path)
    return policy.policy_id not in V2_COMPILED_POLICIES


def _v2_conditions(policy: SolvePolicy) -> bool:
    """`v2_compiled`'s two necessary conditions: ADR 0064 D3's contract and an `energy_check`."""
    return policy.phase_contract == CONTRACT_V3 and policy.energy_check is not None


def unapplied_on_route(policy: SolvePolicy, solve_path: SolvePath) -> tuple[str, ...]:
    """Why `route_admits` refuses a policy that meets `v2_compiled`'s two necessary conditions
    (review F6F8-slice F-7): the members of `V2_COMPILED_UNAPPLIED` whose value in `policy`
    differs from `F6_COMPILED_V1`'s, compared as the policy documents write them, in that tuple's
    order. `()` on every other route and for a policy without those conditions, which is refused
    for them (so its refusal's detail is what it was before F-7; DECISION F8-FR2-2)."""
    if solve_path != "v2_compiled" or not _v2_conditions(policy):
        return ()
    document, registered = policy.as_document(), F6_COMPILED_V1.as_document()
    return tuple(
        member for member in V2_COMPILED_UNAPPLIED if document[member] != registered[member]
    )
