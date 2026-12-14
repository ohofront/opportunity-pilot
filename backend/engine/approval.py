import hashlib
import json

from datetime import datetime, timedelta, timezone
from enum import Enum
from uuid import uuid4

from pydantic import BaseModel, Field


class ApprovalStatus(str, Enum):

    PENDING_APPROVAL = "PENDING_APPROVAL"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"
    EXECUTING = "EXECUTING"
    EXECUTED = "EXECUTED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class ActionType(str, Enum):

    CREATE_CALENDAR_EVENTS = "CREATE_CALENDAR_EVENTS"


class ApprovalError(Exception):

    pass


def utc_now() -> datetime:

    return datetime.now(timezone.utc)


def canonical_json(data: dict) -> str:

    return json.dumps(
        data,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )


def payload_fingerprint(data: dict) -> str:

    return hashlib.sha256(
        canonical_json(data).encode("utf-8")
    ).hexdigest()


class ActionProposal(BaseModel):

    approval_id: str = Field(
        default_factory=lambda: str(uuid4())
    )

    user_id: str

    opportunity_id: str

    event_id: str

    action_type: ActionType

    title: str

    description: str

    payload: dict

    payload_hash: str

    context_fingerprint: str

    idempotency_key: str

    status: ApprovalStatus = (
        ApprovalStatus.PENDING_APPROVAL
    )

    created_at: datetime

    expires_at: datetime

    decided_at: datetime | None = None

    decision_reason: str | None = None

    executed_at: datetime | None = None

    execution_result: dict | None = None

    simulation: bool = True


def create_action_proposal(
    user_id: str,
    opportunity_id: str,
    event_id: str,
    action_type: ActionType,
    title: str,
    description: str,
    payload: dict,
    context_fingerprint: str,
    expires_in_minutes: int = 60,
) -> ActionProposal:

    if not all(
        isinstance(value, str) and value.strip()
        for value in [
            user_id,
            opportunity_id,
            event_id,
            title,
            description,
            context_fingerprint,
        ]
    ):
        raise ApprovalError(
            "Required proposal fields are missing."
        )

    if not isinstance(payload, dict) or not payload:

        raise ApprovalError(
            "Action payload is required."
        )

    if (
        type(expires_in_minutes) is not int
        or not 1 <= expires_in_minutes <= 1440
    ):
        raise ApprovalError(
            "Invalid approval expiration period."
        )

    action_type = ActionType(action_type)

    snapshot = json.loads(
        canonical_json(payload)
    )

    payload_hash = payload_fingerprint(
        snapshot
    )

    idempotency_key = payload_fingerprint({
        "user_id": user_id,
        "opportunity_id": opportunity_id,
        "action_type": action_type.value,
        "payload_hash": payload_hash,
        "context_fingerprint": context_fingerprint,
    })

    created_at = utc_now()

    return ActionProposal(
        user_id=user_id,
        opportunity_id=opportunity_id,
        event_id=event_id,
        action_type=action_type,
        title=title,
        description=description,
        payload=snapshot,
        payload_hash=payload_hash,
        context_fingerprint=context_fingerprint,
        idempotency_key=idempotency_key,
        created_at=created_at,
        expires_at=(
            created_at
            + timedelta(minutes=expires_in_minutes)
        ),
    )


def verify_payload(
    proposal: ActionProposal,
) -> bool:

    return (
        payload_fingerprint(proposal.payload)
        == proposal.payload_hash
    )
