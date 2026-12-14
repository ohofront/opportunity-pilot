import json
import re

from pathlib import Path

from backend.engine.approval import (
    ActionType,
    ActionProposal,
    ApprovalError,
    create_action_proposal,
)

from backend.engine.ledger import fingerprint

from backend.services.approval_store import ApprovalStore
from backend.services.user_context import read_user_context
from backend.services.scheduler import generate_schedule


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class ApprovalCoordinator:

    def __init__(
        self,
        store: ApprovalStore | None = None,
    ):

        self.store = (
            store if store is not None
            else ApprovalStore()
        )

    def create_from_decision(
        self,
        processed_event: dict,
    ) -> ActionProposal | None:

        event = processed_event["event"]
        decision = processed_event["result"]

        # SILENT and HOLD must never create actions.
        if decision.get("decision") != "ACT":
            return None

        if decision.get("eligible") is not True:
            return None

        if processed_event.get(
            "external_action_executed"
        ) is not False:
            return None

        validation = decision.get(
            "evidence_validation", {}
        )

        if validation.get("valid") is not True:
            return None

        required_sources = {
            "user_profile",
            "opportunity",
            "application_history",
            "calendar",
            "schedule",
        }

        if not required_sources.issubset(
            validation.get("verified_sources", [])
        ):
            return None

        schedule = decision.get("schedule")

        if not isinstance(schedule, dict):
            return None

        if schedule.get("available") is not True:
            return None

        if schedule.get("applicable") is not True:
            return None

        if schedule.get(
            "required_tasks_feasible"
        ) is not True:
            return None

        if not schedule.get("scheduled_tasks"):
            return None

        opportunity_id = event.get("opportunity_id")

        if (
            not isinstance(opportunity_id, str)
            or not re.fullmatch(
                r"[a-zA-Z0-9_-]+",
                opportunity_id,
            )
        ):
            raise ApprovalError(
                "Invalid opportunity ID."
            )

        if (
            decision.get("opportunity_id")
            != opportunity_id
            or schedule.get("opportunity_id")
            != opportunity_id
        ):
            raise ApprovalError(
                "Opportunity ID mismatch."
            )

        context = read_user_context(
            opportunity_id
        )

        if context.get("available") is not True:
            raise ApprovalError(
                "User context unavailable."
            )

        if context.get("fingerprint") != event.get(
            "user_context_fingerprint"
        ):
            raise ApprovalError(
                "User context changed. Re-evaluation required."
            )

        profile = context["data"]["user_profile"]

        user_id = profile["user_id"]

        application = context["data"][
            "application_history"
        ]

        if application.get("status") not in {
            "APPLIED",
            "IN_PROGRESS",
        }:
            return None

        opportunity_path = (
            PROJECT_ROOT
            / "fixtures"
            / "opportunities"
            / f"{opportunity_id}.json"
        )

        try:

            opportunity = json.loads(
                opportunity_path.read_text(
                    encoding="utf-8"
                )
            )

        except (OSError, ValueError) as exc:

            raise ApprovalError(
                "Opportunity information unavailable."
            ) from exc

        if opportunity.get("status") != "open":
            return None

        opportunity_hash = fingerprint(
            opportunity
        )

        if opportunity_hash != event.get(
            "fingerprint"
        ):
            raise ApprovalError(
                "Opportunity changed. Re-evaluation required."
            )

        if schedule.get("deadline") != opportunity.get(
            "deadline"
        ):
            raise ApprovalError(
                "Schedule deadline mismatch."
            )

        # Recompute the schedule instead of trusting
        # a model-generated or modified payload.
        preferences = profile.get(
            "preferences", {}
        )

        weekly_limit = preferences.get(
            "max_weekly_hours",
            profile.get("max_weekly_hours"),
        )

        verified_schedule = generate_schedule(
            opportunity_id=opportunity_id,
            deadline=opportunity["deadline"],
            now=event["received_at"],
            user_id=user_id,
            max_weekly_hours=weekly_limit,
        )

        if verified_schedule.get(
            "available"
        ) is not True:
            raise ApprovalError(
                "Schedule verification failed."
            )

        if verified_schedule.get(
            "required_tasks_feasible"
        ) is not True:
            return None

        if (
            schedule.get("scheduled_tasks")
            != verified_schedule.get("scheduled_tasks")
            or schedule.get("unscheduled_tasks")
            != verified_schedule.get("unscheduled_tasks")
        ):
            raise ApprovalError(
                "Schedule contents do not match."
            )

        events = []

        for task in verified_schedule["scheduled_tasks"]:

            for segment in task["segments"]:

                events.append({
                    "title": task["title"],
                    "start": segment["start"],
                    "end": segment["end"],
                })

        if not events:
            return None

        if len(events) > 100:
            raise ApprovalError(
                "Too many proposed calendar events."
            )

        proposal = create_action_proposal(
            user_id=user_id,
            opportunity_id=opportunity_id,
            event_id=event["event_id"],
            action_type=(
                ActionType.CREATE_CALENDAR_EVENTS
            ),
            title="개인 맞춤형 준비 일정 등록",
            description=(
                "검증된 준비 일정을 모의 캘린더에 "
                "등록하기 위한 사용자 승인 요청입니다."
            ),
            payload={
                "events": events,
                "deadline": opportunity["deadline"],
                "opportunity_fingerprint": (
                    opportunity_hash
                ),
                "scheduled_hours": (
                    verified_schedule["scheduled_hours"]
                ),
                "scheduled_task_count": len(
                    verified_schedule["scheduled_tasks"]
                ),
            },
            context_fingerprint=(
                context["fingerprint"]
            ),
            expires_in_minutes=60,
        )

        return self.store.create(proposal)

    def process(
        self,
        processor,
        opportunity_id: str,
    ) -> dict:

        processed = processor.process(
            opportunity_id
        )

        processed["approval_request"] = None

        processed["approval_error"] = None

        try:

            proposal = self.create_from_decision(
                processed
            )

        except (
            ApprovalError,
            KeyError,
            ValueError,
            TypeError,
        ) as exc:

            processed["approval_error"] = str(exc)

            return processed

        if proposal is not None:

            processed["approval_request"] = (
                proposal.model_dump(mode="json")
            )

        return processed
