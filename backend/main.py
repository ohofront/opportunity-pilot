import json
import re

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field

from backend.engine.approval import (
    ApprovalError,
    ApprovalStatus,
)

from backend.engine.ledger import EventLedger
from backend.engine.event_processor import EventProcessor
from backend.engine.executor import ActionExecutor

from backend.services.approval_store import ApprovalStore
from backend.services.approval_service import ApprovalService
from backend.services.approval_coordinator import (
    ApprovalCoordinator,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]

OPPORTUNITIES_DIR = (
    PROJECT_ROOT / "fixtures" / "opportunities"
)

DEMO_USER_ID = "developer-001"


class ApproveRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    expected_payload_hash: str = Field(
        min_length=64,
        max_length=64,
        pattern=r"^[a-f0-9]{64}$",
    )


class RejectRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    reason: str = Field(
        default="User rejected the action.",
        min_length=1,
        max_length=500,
    )


class CancelRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    reason: str = Field(
        default="User cancelled the action.",
        min_length=1,
        max_length=500,
    )


def load_opportunity(opportunity_id: str) -> dict:

    if not re.fullmatch(
        r"[a-zA-Z0-9_-]+",
        opportunity_id,
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid opportunity ID.",
        )

    path = (
        OPPORTUNITIES_DIR
        / f"{opportunity_id}.json"
    )

    if not path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Opportunity not found.",
        )

    try:

        data = json.loads(
            path.read_text(encoding="utf-8")
        )

        if (
            not isinstance(data, dict)
            or data.get("opportunity_id")
            != opportunity_id
        ):
            raise ValueError("Invalid opportunity.")

        return data

    except (OSError, ValueError, TypeError):

        raise HTTPException(
            status_code=500,
            detail="Opportunity data unavailable.",
        )


def create_app(
    ledger: EventLedger | None = None,
) -> FastAPI:

    ledger = (
        ledger if ledger is not None
        else EventLedger()
    )

    processor = EventProcessor(
        ledger=ledger
    )

    store = ApprovalStore(
        ledger=ledger
    )

    service = ApprovalService(
        store=store
    )

    coordinator = ApprovalCoordinator(
        store=store
    )

    executor = ActionExecutor(
        store=store
    )

    app = FastAPI(
        title="OpportunityPilot API",
        description=(
            "Personal opportunity agent with "
            "human-in-the-loop approval."
        ),
        version="0.1.0",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:3000",
            "http://127.0.0.1:3000",
        ],
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )

    def owned_approval(approval_id: str):

        proposal = store.get(
            approval_id
        )

        if (
            proposal is None
            or proposal.user_id != DEMO_USER_ID
        ):
            raise HTTPException(
                status_code=404,
                detail="Approval request not found.",
            )

        return proposal

    def action_error(exc: ApprovalError):

        return HTTPException(
            status_code=409,
            detail=str(exc),
        )

    @app.get("/health")
    def health():

        return {
            "status": "ok",
            "service": "OpportunityPilot",
            "version": "0.1.0",
            "execution_mode": "SIMULATION",
            "external_actions_enabled": False,
        }

    @app.get("/api/v1/opportunities")
    def list_opportunities():

        opportunities = []

        for path in sorted(
            OPPORTUNITIES_DIR.glob("*.json")
        ):

            opportunities.append(
                load_opportunity(path.stem)
            )

        return {
            "count": len(opportunities),
            "items": opportunities,
        }

    @app.get(
        "/api/v1/opportunities/{opportunity_id}"
    )
    def get_opportunity(
        opportunity_id: str,
    ):

        return load_opportunity(
            opportunity_id
        )

    @app.post(
        "/api/v1/opportunities/"
        "{opportunity_id}/evaluate"
    )
    def evaluate_opportunity(
        opportunity_id: str,
    ):

        load_opportunity(
            opportunity_id
        )

        return coordinator.process(
            processor,
            opportunity_id,
        )

    @app.get("/api/v1/approvals")
    def list_approvals(
        status: ApprovalStatus | None = None,
    ):

        proposals = store.list_requests(
            user_id=DEMO_USER_ID
        )

        refreshed = []

        for proposal in proposals:

            try:

                current = service.refresh_status(
                    approval_id=proposal.approval_id,
                    user_id=DEMO_USER_ID,
                )

            except ApprovalError as exc:

                raise action_error(exc) from exc

            if (
                status is None
                or current.status == status
            ):
                refreshed.append(
                    current.model_dump(mode="json")
                )

        return {
            "count": len(refreshed),
            "items": refreshed,
        }

    @app.get(
        "/api/v1/approvals/{approval_id}"
    )
    def get_approval(
        approval_id: str,
    ):

        owned_approval(approval_id)

        try:

            proposal = service.refresh_status(
                approval_id=approval_id,
                user_id=DEMO_USER_ID,
            )

        except ApprovalError as exc:

            raise action_error(exc) from exc

        return proposal.model_dump(mode="json")

    @app.post(
        "/api/v1/approvals/{approval_id}/approve"
    )
    def approve(
        approval_id: str,
        request: ApproveRequest,
    ):

        owned_approval(approval_id)

        try:

            proposal = service.approve(
                approval_id=approval_id,
                user_id=DEMO_USER_ID,
                expected_payload_hash=(
                    request.expected_payload_hash
                ),
            )

        except ApprovalError as exc:

            raise action_error(exc) from exc

        if proposal.status == ApprovalStatus.EXPIRED:
            raise HTTPException(
                status_code=409,
                detail="Approval expired.",
            )

        return proposal.model_dump(mode="json")

    @app.post(
        "/api/v1/approvals/{approval_id}/reject"
    )
    def reject(
        approval_id: str,
        request: RejectRequest,
    ):

        owned_approval(approval_id)

        try:

            proposal = service.reject(
                approval_id=approval_id,
                user_id=DEMO_USER_ID,
                reason=request.reason,
            )

        except ApprovalError as exc:

            raise action_error(exc) from exc

        if proposal.status == ApprovalStatus.EXPIRED:
            raise HTTPException(
                status_code=409,
                detail="Approval expired.",
            )

        return proposal.model_dump(mode="json")

    @app.post(
        "/api/v1/approvals/{approval_id}/cancel"
    )
    def cancel(
        approval_id: str,
        request: CancelRequest,
    ):

        owned_approval(approval_id)

        try:

            proposal = service.cancel(
                approval_id=approval_id,
                user_id=DEMO_USER_ID,
                reason=request.reason,
            )

        except ApprovalError as exc:

            raise action_error(exc) from exc

        if proposal.status == ApprovalStatus.EXPIRED:
            raise HTTPException(
                status_code=409,
                detail="Approval expired.",
            )

        return proposal.model_dump(mode="json")

    @app.post(
        "/api/v1/approvals/{approval_id}/execute"
    )
    def execute(
        approval_id: str,
    ):

        owned_approval(approval_id)

        try:

            proposal = executor.execute(
                approval_id=approval_id,
                user_id=DEMO_USER_ID,
            )

        except ApprovalError as exc:

            raise action_error(exc) from exc

        return proposal.model_dump(mode="json")

    @app.get(
        "/api/v1/approvals/{approval_id}/audit"
    )
    def get_audit(
        approval_id: str,
    ):

        owned_approval(approval_id)

        items = store.get_audit(
            approval_id
        )

        return {
            "count": len(items),
            "items": items,
        }

    @app.get("/api/v1/calendar/events")
    def list_calendar_events():

        items = executor.list_calendar_events(
            DEMO_USER_ID
        )

        return {
            "count": len(items),
            "simulation": True,
            "items": items,
        }

    return app
