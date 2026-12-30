"""Authorization: rights, the one decision function, credentials and the policy file (§10).

**The guarantee is the signature.** `authorize(capability, operation, target_principal)` is pure
and reads the capability's `rights` and `expires_at`, the operation name and — for `cancel_job`
and `list_audit` only (ADR 0019 Amendment 3, A3.3) — the target principal: the job's, or the
principal whose audit rows are asked for. No other input exists, so no name, citation, comment,
stdout line or request field can grant a permission: there is nowhere for it to enter (blueprint
§11.3, design note §10.1, ADR 0019 D4). Limits are the capability's too, and admission checks them.

**Credentials.** A bearer token is `prt_` plus 43 base64url characters (32 random bytes); only
its SHA-256 is stored. `authenticate` compares that hash with every grant's in constant time and
never matches a grant whose `token_sha256` is null, which is how `LOCAL_OWNER` — all rights, no
limits, null token — is unreachable from any transport (§10.2).

**Policy.** `project-policy.json` is changed by the operator's CLI (`project init`, `grant`,
`revoke`, `ambient`, `administration`) and, where the operator switched in-band administration
on, by the `Administration` operations (ADR 0078 D5), each an atomic replace plus an audit row
(`change_policy`); an in-band grant never exceeds its caller (`delegation_refusal`). `PolicyFile`
hot-reloads it on a changed `(st_mtime_ns, st_size, st_ino)`; a file that fails its schema is
refused and never defaulted — the last valid policy stays in force and the refusal is logged, and
with no valid policy at all nothing opens (§10.3).
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import logging
import math
import re
import secrets
import sqlite3
import threading
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Final, Literal

from openflowsheet.application.policy_types import (
    LOCAL_OWNER_PRINCIPAL,
    RIGHTS,
    CapabilityReference,
    Limits,
    ProjectPolicy,
    Right,
)
from openflowsheet.application.store import POLICY_NAME, ProjectStore, atomic_write_bytes
from openflowsheet.application.store_records import AuditEntry, StoreError, policy_file_bytes
from openflowsheet.application.validation_report import utc_timestamp

_LOG = logging.getLogger(__name__)

#: §10.1: the one right each operation needs — the 20 protocol methods and `artifact_bytes`.
#: `cancel_job` of *another* principal's job, and `list_audit` of another principal's rows or of
#: all principals' (ADR 0019 Amendment 3), need `policy` as well (`CANCEL_OTHERS_RIGHT`).
OPERATION_RIGHTS: Final[Mapping[str, Right]] = {
    # Application (frozen)
    "validate": "read",
    "commit_change": "draft",
    "solve": "execute",
    "reproduce": "execute",
    # JobControl
    "submit_job": "execute",
    # ADR 0066 D11 (ADR 0019 Amendment 11): the job it makes is `submit_job`'s or a `run`
    "submit_run": "execute",
    "get_job": "read",
    "list_jobs": "read",
    "list_job_events": "read",
    "wait_job": "read",
    "cancel_job": "execute",
    "get_job_result": "read",
    # Inspection
    "get_project": "read",
    "list_models": "read",
    "list_revisions": "read",
    "get_revision": "read",
    "diff_revisions": "read",
    "inspect_structure": "read",
    "preview_change": "read",
    "get_artifact": "read",
    # ADR 0068 (ST): an ended job's stream table, as `get_artifact` reads its bundle
    "get_stream_table": "read",
    # ADR 0066 Amendment 5: the stored rows of a run in time, as `get_artifact` reads its files
    "get_trajectory": "read",
    "list_audit": "read",
    # ADR 0058 D7 (MSG): a message-catalogue entry
    "explain": "read",
    # ADR 0060 D11 (F1, ADR 0019 Amendment 7): the extension registry's listing and admission
    "list_capabilities": "read",
    "check_admission": "read",
    # ADR 0061 D13 (F3, ADR 0019 Amendment 8): the record store; `assess_rights` vets data, so
    # it needs `policy`, which the default agent grant (draft, execute, read) does not hold
    "search_records": "read",
    "get_record": "read",
    "register_record": "draft",
    # X11 (ADR 0019 Amendment 19): a fit computes and stores a record, as `register_record`
    "fit_record": "draft",
    "validate_record": "read",
    "assess_rights": "policy",
    # ADR 0078 D2.5 (X06, ADR 0019 Amendment 18): branches; a write moves only a named ref
    "list_branches": "read",
    "create_branch": "draft",
    "delete_branch": "draft",
    # ADR 0078 D4.5 (X06): project solve policies; registering needs `draft` (Q5)
    "register_solve_policy": "draft",
    "get_solve_policy": "read",
    # ADR 0078 D5.2 (X06): in-band policy administration, behind the operator's switch
    "get_policy": "policy",
    "grant_capability": "policy",
    "revoke_capability": "policy",
    "set_ambient_pressure": "policy",
    # raw export (Python, CLI, HTTP)
    "artifact_bytes": "read",
}
CANCEL_OTHERS_RIGHT: Final[Right] = "policy"
#: The operations whose `target_principal` `authorize` reads: another's needs `policy` too.
TARGET_PRINCIPAL_OPERATIONS: Final[frozenset[str]] = frozenset({"cancel_job", "list_audit"})

#: §10.2: the in-process caller. It owns the files; restricting it would be theatre.
LOCAL_OWNER: Final[CapabilityReference] = CapabilityReference(
    capability_id=LOCAL_OWNER_PRINCIPAL,
    principal_id=LOCAL_OWNER_PRINCIPAL,
    rights=tuple(sorted(RIGHTS)),  # type: ignore[arg-type]
    token_sha256=None,
    limits=Limits(),
    expires_at=None,
    note="the built-in in-process owner; no transport can present it",
)

TOKEN_PREFIX: Final[str] = "prt_"
_TOKEN: Final[re.Pattern[str]] = re.compile(r"^prt_[A-Za-z0-9_-]{43}$")

#: §5.9 `project grant`'s agent defaults.
GRANT_DEFAULT_RIGHTS: Final[tuple[Right, ...]] = ("draft", "execute", "read")
GRANT_DEFAULT_LIMITS: Final[Limits] = Limits(
    default_wall_time_s=300, max_wall_time_s=1800, max_active_jobs=4
)


# ============================================================================ the decision


@dataclass(frozen=True)
class Decision:
    """`authorize`'s answer. `code` is the `ApiError` code of a refusal, `None` when allowed."""

    allowed: bool
    code: Literal["forbidden", "unauthenticated"] | None
    required: tuple[Right, ...]
    message: str


def authorize(
    capability: CapabilityReference,
    operation: str,
    target_principal: str | None = None,
    *,
    at: str | None = None,
) -> Decision:
    """§10.1: may `capability` perform `operation`? Pure; `at` defaults to the clock.

    `target_principal` is read for `cancel_job` and `list_audit` alone
    (`TARGET_PRINCIPAL_OPERATIONS`): a job, or audit rows, not the caller's own need `policy` as
    well as the operation's right, and an unstated principal counts as another's (for
    `list_audit`, all principals). An operation outside the table is refused — a defect, and the
    safe side of one.
    """
    right = OPERATION_RIGHTS.get(operation)
    if right is None:
        return Decision(False, "forbidden", (), f"no operation {operation!r} is authorized")
    required: tuple[Right, ...] = (right,)
    if operation in TARGET_PRINCIPAL_OPERATIONS and target_principal != capability.principal_id:
        required = (right, CANCEL_OTHERS_RIGHT)
    if capability.expires_at is not None and capability.expires_at <= (at or utc_timestamp()):
        return Decision(False, "unauthenticated", required, "the credential has expired")
    missing = [needed for needed in required if needed not in capability.rights]
    if missing:
        return Decision(
            False,
            "forbidden",
            required,
            f"{operation} needs the right(s) {', '.join(missing)}, which this capability "
            "does not hold",
        )
    return Decision(True, None, required, "allowed")


# ============================================================================= credentials


def new_token() -> str:
    """A fresh bearer token: `prt_` + base64url of 32 random bytes, unpadded (43 characters)."""
    return TOKEN_PREFIX + base64.urlsafe_b64encode(secrets.token_bytes(32)).rstrip(b"=").decode()


def token_sha256(token: str) -> str:
    """What the policy stores: the SHA-256 of the whole token text, `prt_` included."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def authenticate(
    policy: ProjectPolicy, token: str, *, at: str | None = None
) -> CapabilityReference | None:
    """The grant `token` presents, or `None` (unknown, malformed or expired: 401).

    Every grant with a token hash is compared, in constant time, whatever matched earlier; a
    grant whose `token_sha256` is null is never compared, so it is never presented.
    """
    if not _TOKEN.fullmatch(token):
        return None
    digest = token_sha256(token)
    found: CapabilityReference | None = None
    for capability in policy.capabilities:
        if capability.token_sha256 is None:
            continue
        if hmac.compare_digest(capability.token_sha256, digest):
            found = capability
    if found is None:
        return None
    if found.expires_at is not None and found.expires_at <= (at or utc_timestamp()):
        return None
    return found


# ================================================================ delegation (ADR 0078 D5.3)

#: ADR 0078 D5.3: the limits a delegated grant may not exceed (`default_wall_time_s` is bounded
#: by its own `max_wall_time_s`, `Limits`' rule).
DELEGATED_LIMITS: Final[tuple[str, ...]] = ("max_wall_time_s", "max_active_jobs")


def delegation_refusal(caller: CapabilityReference, requested: CapabilityReference) -> str | None:
    """ADR 0078 D5.3: why `caller` may not grant `requested`, or `None`. Pure and deny-only: it
    can refuse a grant `authorize` allowed, never allow one.

    The requested rights are a subset of the caller's; for each of `DELEGATED_LIMITS`, a caller
    limit `L` needs a non-null requested limit `<= L`; a caller expiry `E` needs a non-null
    requested expiry `<= E`; neither the principal nor the capability id is the local owner's.
    """
    if LOCAL_OWNER_PRINCIPAL in (requested.principal_id, requested.capability_id):
        return f"{LOCAL_OWNER_PRINCIPAL!r} is the in-process owner and cannot be granted"
    extra = sorted(set(requested.rights) - set(caller.rights))
    if extra:
        return f"the grant asks for the right(s) {', '.join(extra)}, which the caller does not hold"
    for name in DELEGATED_LIMITS:
        ceiling = getattr(caller.limits, name)
        asked = getattr(requested.limits, name)
        if ceiling is not None and (asked is None or asked > ceiling):
            return (
                f"the grant's {name} {asked!r} exceeds the caller's {ceiling!r} (a limited caller "
                "grants only a limit at most its own)"
            )
    expiry = caller.expires_at
    if expiry is not None and (requested.expires_at is None or requested.expires_at > expiry):
        return (
            f"the grant's expires_at {requested.expires_at!r} is later than the caller's "
            f"{expiry!r} (an expiring caller grants only an expiry at most its own)"
        )
    return None


def revoke_refusal(caller: CapabilityReference, target: CapabilityReference) -> str | None:
    """ADR 0078 D5.3: why `caller` may not revoke `target`, or `None`: a revoke needs the
    target's rights to be a subset of the caller's. Revoking oneself is allowed."""
    extra = sorted(set(target.rights) - set(caller.rights))
    if extra:
        return (
            f"capability {target.capability_id!r} holds the right(s) {', '.join(extra)}, which "
            "the caller does not hold"
        )
    return None


# ========================================================================= the policy file


class PolicyRefusedError(RuntimeError):
    """No valid project policy is in force: nothing may open on an invalid one (§10.3)."""


def read_policy(path: Path) -> ProjectPolicy:
    """Parse and schema-validate `path`; any defect raises (`ValueError` or `OSError`)."""

    def refuse_constant(name: str) -> float:
        raise ValueError(f"{name} is not a JSON number")

    document = json.loads(path.read_text(encoding="utf-8"), parse_constant=refuse_constant)
    policy = ProjectPolicy.from_document(document)
    policy.policy_sha256  # noqa: B018 — a policy whose hash has no canonical form is refused
    return policy


class PolicyFile:
    """`project-policy.json`, hot-reloaded on a changed `(st_mtime_ns, st_size, st_ino)`."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self._lock = threading.Lock()
        self._key: tuple[int, int, int] | None = None
        self._policy: ProjectPolicy | None = None
        self.refusals = 0
        self.current()

    def current(self) -> ProjectPolicy:
        """The policy in force: the file's if it changed and is valid, else the last valid one."""
        with self._lock:
            try:
                stat = self.path.stat()
                key: tuple[int, int, int] | None = (stat.st_mtime_ns, stat.st_size, stat.st_ino)
            except OSError:
                key = None
            if key is None or key != self._key:
                try:
                    self._policy = read_policy(self.path)
                except (OSError, ValueError) as error:
                    self.refusals += 1
                    _LOG.warning(
                        "refused project policy %s (%s); %s",
                        self.path,
                        error,
                        "keeping the last valid policy"
                        if self._policy is not None
                        else "no valid policy is in force",
                    )
                    if self._policy is None:
                        raise PolicyRefusedError(
                            f"{self.path} is not a valid project policy: {error}"
                        ) from error
                self._key = key
            assert self._policy is not None
            return self._policy


@dataclass(frozen=True)
class StaticPolicy:
    """The policy of an in-memory project: nobody but the local owner, never changing."""

    policy: ProjectPolicy

    def current(self) -> ProjectPolicy:
        return self.policy


# =================================================== policy administration (operator CLI, §10.3)


class PolicyAdministrationError(ValueError):
    """An operator request the policy cannot take: an unknown right, a reserved principal…"""


#: A policy transformation: `(policy) -> (updated policy, the capability it concerns)`.
type PolicyChange = Callable[[ProjectPolicy], tuple[ProjectPolicy, CapabilityReference]]


def change_policy(
    store: ProjectStore,
    directory: Path,
    operation: str,
    apply: Callable[[ProjectPolicy], tuple[ProjectPolicy, str]],
    *,
    actor: CapabilityReference,
    request_sha256: str | None,
    connection: sqlite3.Connection | None = None,
) -> ProjectPolicy:
    """ADR 0078 D5.5: read-modify-write the policy under the store's write transaction, audited
    in the same step, and return the updated policy. `apply` returns the updated policy and the
    audit row's `effect`; the row is `allowed` and names `actor`'s principal and capability, its
    `request_sha256` the given one, or the updated policy's hash when `None` (the CLI's form).

    The transaction is `connection`'s when given (an in-band operation, whose ledger row shares
    it), else one `store.writing()` opened here; concurrent writers serialize on its `BEGIN
    IMMEDIATE`, so no update is lost."""
    if connection is None:
        with store.writing() as opened:
            return change_policy(
                store,
                directory,
                operation,
                apply,
                actor=actor,
                request_sha256=request_sha256,
                connection=opened,
            )
    path = directory / POLICY_NAME
    try:
        policy = read_policy(path)
    except (OSError, ValueError) as error:
        raise PolicyAdministrationError(
            f"{path} is not a valid project policy; repair it before changing it ({error})"
        ) from error
    updated, effect = apply(policy)
    atomic_write_bytes(path, policy_file_bytes(updated))
    store.audit(
        connection,
        AuditEntry(
            principal_id=actor.principal_id,
            capability_id=actor.capability_id,
            operation=operation,
            outcome="allowed",
            request_sha256=updated.policy_sha256 if request_sha256 is None else request_sha256,
            effect=effect,
        ),
    )
    return updated


def _operator_change(
    directory: Path, operation: str, apply: Callable[[ProjectPolicy], tuple[ProjectPolicy, str]]
) -> ProjectPolicy:
    """The operator CLI's change: `change_policy` as `LOCAL_OWNER` on a store of its own."""
    store = ProjectStore.open(directory)
    try:
        return change_policy(
            store, directory, operation, apply, actor=LOCAL_OWNER, request_sha256=None
        )
    finally:
        store.close()


def _administer(
    directory: Path, operation: str, change: str, apply: PolicyChange
) -> CapabilityReference:
    """A grant change through `_change_policy`, its effect `<change>:<capability_id>`."""
    subjects: list[CapabilityReference] = []

    def applied(policy: ProjectPolicy) -> tuple[ProjectPolicy, str]:
        updated, subject = apply(policy)
        subjects.append(subject)
        return updated, f"{change}:{subject.capability_id}"

    _operator_change(directory, operation, applied)
    return subjects[0]


def grant(
    directory: Path,
    *,
    principal_id: str,
    rights: Iterable[str] = GRANT_DEFAULT_RIGHTS,
    limits: Limits = GRANT_DEFAULT_LIMITS,
    expires_at: str | None = None,
    note: str = "",
    capability_id: str | None = None,
) -> tuple[CapabilityReference, str]:
    """Add a grant; return it and its token, which is never stored and never shown again."""
    capability, token = new_capability(
        principal_id=principal_id,
        rights=rights,
        limits=limits,
        expires_at=expires_at,
        note=note,
        capability_id=capability_id,
    )
    return _administer(Path(directory), "project_grant", "grant", adding(capability)), token


def new_capability(
    *,
    principal_id: str,
    rights: Iterable[str] = GRANT_DEFAULT_RIGHTS,
    limits: Limits = GRANT_DEFAULT_LIMITS,
    expires_at: str | None = None,
    note: str = "",
    capability_id: str | None = None,
) -> tuple[CapabilityReference, str]:
    """A grant not yet in any policy, and its fresh token: checked against the schema, the
    rights and the reserved owner before anything is written (`PolicyAdministrationError`)."""
    wanted = sorted(set(rights))
    unknown = [right for right in wanted if right not in RIGHTS]
    if unknown:
        raise PolicyAdministrationError(f"unknown rights {unknown}; the rights are {list(RIGHTS)}")
    if LOCAL_OWNER_PRINCIPAL in (principal_id, capability_id):
        raise PolicyAdministrationError(
            f"{LOCAL_OWNER_PRINCIPAL!r} is the in-process owner and cannot be granted"
        )
    token = new_token()
    capability = CapabilityReference(
        capability_id=capability_id if capability_id is not None else f"cap-{secrets.token_hex(6)}",
        principal_id=principal_id,
        rights=tuple(wanted),  # type: ignore[arg-type]
        token_sha256=token_sha256(token),
        limits=limits,
        expires_at=expires_at,
        note=note,
    )
    # Validates the ids, the timestamp and the note against the schema before anything is written.
    CapabilityReference.from_document(capability.as_document())
    return capability, token


def adding(capability: CapabilityReference) -> PolicyChange:
    """The change that adds `capability`; an existing `capability_id` is refused."""

    def add(policy: ProjectPolicy) -> tuple[ProjectPolicy, CapabilityReference]:
        if any(c.capability_id == capability.capability_id for c in policy.capabilities):
            raise PolicyAdministrationError(
                f"capability {capability.capability_id!r} already exists"
            )
        return replace(policy, capabilities=(*policy.capabilities, capability)), capability

    return add


def revoke(directory: Path, capability_id: str) -> CapabilityReference:
    """Remove a grant. A server re-reads the policy on its next call, so it takes effect then."""
    return _administer(Path(directory), "project_revoke", "revoke", removing(capability_id))


def removing(capability_id: str) -> PolicyChange:
    """The change that removes the grant `capability_id`; an unknown id is refused."""

    def remove(policy: ProjectPolicy) -> tuple[ProjectPolicy, CapabilityReference]:
        kept = tuple(c for c in policy.capabilities if c.capability_id != capability_id)
        if len(kept) == len(policy.capabilities):
            raise PolicyAdministrationError(f"no capability {capability_id!r} to revoke")
        (removed,) = (c for c in policy.capabilities if c.capability_id == capability_id)
        return replace(policy, capabilities=kept), removed

    return remove


# ================================================ the project's ambient pressure (ADR 0075 D6)

#: ADR 0075 D6.2: the absolute pressure rows a declaration may be written in. A gauge unit is
#: refused: the ambient is what a gauge reading is relative to.
AMBIENT_PRESSURE_UNITS: Final[tuple[str, ...]] = ("Pa", "kPa", "MPa", "bar", "atm", "psi")
AMBIENT_PRESSURE_CODES: Final = ("ambient_pressure_invalid",)


def ambient_pressure_invalid(part: Literal["value", "unit"], value: str, unit: str) -> StoreError:
    """ADR 0075 D9: the coded refusal `ambient_pressure_invalid(<value|unit>)` (exit 2)."""
    return StoreError(
        f"ambient_pressure_invalid({part})",
        code="ambient_pressure_invalid",
        params={"part": part, "value": value, "unit": unit},
    )


def ambient_pressure_pa(value: float, unit: str) -> float:
    """ADR 0075 D6.2: `value unit` as an ambient pressure in Pa — ADR 0016's arithmetic on an
    absolute `pressure` row, `RN(a·D(v))`, the SI unit the identity. Refused, coded
    `ambient_pressure_invalid(unit)`, for any other unit (a gauge unit, an alias, a non-row);
    `ambient_pressure_invalid(value)` for a nonfinite value, a result that is not finite, or one
    that is not > 0. Never defaulted, clipped or read as gauge."""
    from openflowsheet.units import UnitConversionError, convert_input_value

    if unit not in AMBIENT_PRESSURE_UNITS:
        raise ambient_pressure_invalid("unit", repr(value), unit)
    try:
        pascal, _record = convert_input_value(
            "ambient_pressure", value, unit, "pressure", "pressure", "ambient_pressure", None, {}
        )
    except UnitConversionError as error:
        raise ambient_pressure_invalid(
            "unit" if error.reason == "unit" else "value", repr(value), unit
        ) from None
    return _checked_ambient(pascal, repr(value), unit)


def _checked_ambient(pascal: float, value: str, unit: str) -> float:
    if not (math.isfinite(pascal) and pascal > 0.0):
        raise ambient_pressure_invalid("value", value, unit)
    return pascal


def set_ambient_pressure(directory: Path, pressure: float | None) -> float | None:
    """ADR 0075 D6.1-D6.2: declare the project's ambient pressure, `pressure` Pa (finite, > 0),
    or clear it (`None`); an atomic replace of `project-policy.json` audited as
    `project_ambient`, as `grant`. A refused value raises the coded `StoreError`
    `ambient_pressure_invalid(value)` and leaves the file unchanged. Returns what is declared."""
    if pressure is not None:
        pressure = _checked_ambient(float(pressure), repr(pressure), "Pa")
    _operator_change(Path(directory), "project_ambient", ambient_change(pressure))
    return pressure


def ambient_change(pressure: float | None) -> Callable[[ProjectPolicy], tuple[ProjectPolicy, str]]:
    """The change that declares `pressure` Pa (already checked) or clears it (`None`), its
    effect `ambient:<value>` or `ambient:cleared`."""

    def apply(policy: ProjectPolicy) -> tuple[ProjectPolicy, str]:
        effect = "ambient:cleared" if pressure is None else f"ambient:{pressure!r}"
        return replace(policy, ambient_pressure=pressure), effect

    return apply


# ============================================== the in-band administration switch (ADR 0078 D5.1)


def set_administration(directory: Path, in_band: bool) -> bool:
    """ADR 0078 D5.1: switch in-band policy administration on or off for the project in
    `directory`; an atomic replace of `project-policy.json` audited as `project_administration`
    (effect `administration:on` or `administration:off`), as `grant`. Off removes the member, so
    the file is again what it was before the switch was first turned on. Returns the state."""

    def apply(policy: ProjectPolicy) -> tuple[ProjectPolicy, str]:
        return (
            replace(policy, administration_in_band=in_band),
            f"administration:{'on' if in_band else 'off'}",
        )

    _operator_change(Path(directory), "project_administration", apply)
    return in_band
