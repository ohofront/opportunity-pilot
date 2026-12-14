import json
import os
import re

from datetime import datetime, timezone
from pathlib import Path
from typing import Literal
from uuid import uuid4

from deepagents import create_deep_agent
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.messages import ToolMessage
from langchain_core.tools import tool
from pydantic import BaseModel, Field

from backend.agent.prompts import SYSTEM_PROMPT
from backend.agent.tools import AGENT_TOOLS
from backend.engine.validator import validate_evidence
from backend.engine.evidence_enricher import (
    collect_update_evidence,
    enrich_evidence,
    is_cosmetic_description_update,
)
from backend.services.application_history import get_application
from backend.services.calendar_service import calculate_availability
from backend.services.scheduler import generate_schedule


PROJECT_ROOT = Path(__file__).resolve().parents[2]
TRACES_DIR = PROJECT_ROOT / "traces"

load_dotenv(dotenv_path=PROJECT_ROOT / ".env")


class Evidence(BaseModel):
    source_id: str
    fact: str


class AgentDecision(BaseModel):
    decision: Literal["ACT", "SILENT", "HOLD"]
    opportunity_id: str
    eligible: bool | None

    relevance_score: int = Field(
        ge=0,
        le=100,
        description=(
            "Opportunity relevance score on a "
            "0 to 100 scale. "
            "Never use a 0 to 10 scale."
        ),
    )

    reason: str
    evidence: list[Evidence]
    next_steps: list[str]
    deliverable_checklist: list[str]
    requires_approval: bool

    change_summary: str = ""
    impact_analysis: list[str] = Field(default_factory=list)
    revised_plan: list[str] = Field(default_factory=list)
    schedule: dict | None = None
    evidence_validation: dict = Field(default_factory=dict)


def build_agent(
    event_context: dict | None = None,
):

    context = event_context or {}

    @tool
    def read_previous_opportunity() -> str:
        """Read the previous stored version of the opportunity."""

        previous = context.get("previous_opportunity")

        if previous is None:
            return json.dumps({
                "available": False,
                "reason": "No previous version exists.",
            })

        return json.dumps(
            {
                "available": True,
                "source_id": "previous_opportunity",
                "data": previous,
            },
            ensure_ascii=False,
        )

    @tool
    def read_event_changes() -> str:
        """Read the detected changes and event metadata."""

        return json.dumps(
            {
                "source_id": "event_changes",
                "event_type": context.get(
                    "event_type",
                    "OPPORTUNITY_CREATED",
                ),
                "changes": context.get("changes", []),
            },
            ensure_ascii=False,
        )

    @tool
    def read_application_history() -> str:
        """Read the user's application status, completed tasks,
        pending tasks and notification preferences."""

        opportunity_id = context.get("opportunity_id")

        if not opportunity_id:
            return json.dumps({
                "available": False,
                "reason": "Opportunity ID is missing.",
            })

        result = get_application(
            opportunity_id=opportunity_id,
            user_id="developer-001",
        )

        return json.dumps(
            result,
            ensure_ascii=False,
        )

    @tool
    def read_user_context_changes() -> str:
        """Read changes to the user's goals, preferences,
        application status and completed tasks."""

        return json.dumps(
            {
                "available": (
                    context.get("current_user_context")
                    is not None
                ),
                "source_id": "user_context_changes",
                "event_type": context.get("event_type"),
                "changes": context.get(
                    "user_context_changes",
                    [],
                ),
                "previous": context.get(
                    "previous_user_context"
                ),
                "current": context.get(
                    "current_user_context"
                ),
            },
            ensure_ascii=False,
        )


    @tool
    def read_calendar_availability() -> str:
        """Calculate the user's available working hours
        before the current opportunity deadline."""

        try:
            opportunity_id = context.get("opportunity_id")

            if not isinstance(opportunity_id, str):
                raise ValueError("Missing opportunity ID")

            if not re.fullmatch(
                r"[a-zA-Z0-9_-]+",
                opportunity_id,
            ):
                raise ValueError("Invalid opportunity ID")

            opportunity_path = (
                PROJECT_ROOT
                / "fixtures"
                / "opportunities"
                / f"{opportunity_id}.json"
            )

            profile_path = (
                PROJECT_ROOT
                / "fixtures"
                / "user_profiles"
                / "developer.json"
            )

            opportunity = json.loads(
                opportunity_path.read_text(
                    encoding="utf-8"
                )
            )

            profile = json.loads(
                profile_path.read_text(
                    encoding="utf-8"
                )
            )

            if opportunity["opportunity_id"] != opportunity_id:
                raise ValueError("Opportunity ID mismatch")

            if profile["user_id"] != "developer-001":
                raise ValueError("User ID mismatch")

            preferences = profile.get("preferences", {})

            weekly_limit = preferences.get(
                "max_weekly_hours",
                profile.get("max_weekly_hours"),
            )

            availability = calculate_availability(
                deadline=opportunity["deadline"],
                user_id="developer-001",
                now=context.get("received_at"),
                max_weekly_hours=weekly_limit,
            )

            return json.dumps(
                availability,
                ensure_ascii=False,
            )

        except (OSError, ValueError, KeyError, TypeError):
            return json.dumps({
                "available": False,
                "source_id": "calendar",
                "reason": "Calendar context unavailable.",
            })


    @tool
    def read_personalized_schedule() -> str:
        """Generate a deterministic preparation schedule using
        the user's remaining tasks, calendar, deadline,
        workload limits, priorities and dependencies."""

        try:
            opportunity_id = context.get("opportunity_id")

            if not isinstance(opportunity_id, str):
                raise ValueError("Missing opportunity ID")

            if not re.fullmatch(
                r"[a-zA-Z0-9_-]+",
                opportunity_id,
            ):
                raise ValueError("Invalid opportunity ID")

            history = get_application(
                opportunity_id=opportunity_id,
                user_id="developer-001",
            )

            if history.get("available") is not True:
                raise ValueError("Application history unavailable")

            application = history["data"]

            if (
                application.get("status") not in {
                    "APPLIED",
                    "IN_PROGRESS",
                }
                or not application.get("pending_tasks")
            ):
                return json.dumps({
                    "available": True,
                    "applicable": False,
                    "source_id": "schedule",
                    "reason": "No active preparation tasks.",
                })

            calendar = json.loads(
                read_calendar_availability.invoke({})
            )

            if calendar.get("available") is not True:
                raise ValueError("Calendar unavailable")

            schedule = generate_schedule(
                opportunity_id=opportunity_id,
                deadline=calendar["deadline"],
                now=calendar["now"],
                user_id="developer-001",
                max_weekly_hours=calendar["max_weekly_hours"],
            )

            schedule["applicable"] = True

            return json.dumps(
                schedule,
                ensure_ascii=False,
            )

        except (OSError, ValueError, KeyError, TypeError):
            return json.dumps({
                "available": False,
                "source_id": "schedule",
                "reason": "Schedule context unavailable.",
            })

    model = ChatOpenAI(
        model=os.getenv(
            "OPENAI_MODEL",
            "gpt-4.1-mini",
        ),
        temperature=0,
    )

    tools = [
        *AGENT_TOOLS,
        read_previous_opportunity,
        read_event_changes,
        read_application_history,
        read_user_context_changes,
        read_calendar_availability,
        read_personalized_schedule,
    ]

    return create_deep_agent(
        model=model,
        tools=tools,
        system_prompt=SYSTEM_PROMPT,
        response_format=AgentDecision,
    )


def save_trace(
    run_id: str,
    event: dict,
    decision: AgentDecision,
    tool_calls: list[str],
) -> Path:

    TRACES_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    trace = {
        "run_id": run_id,
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "event": event,
        "tool_calls": tool_calls,
        "decision": decision.model_dump(),
        "external_action_executed": False,
    }

    path = TRACES_DIR / f"{run_id}.json"

    path.write_text(
        json.dumps(
            trace,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    return path


def create_hold_decision(
    opportunity_id: str,
    reason: str,
) -> AgentDecision:

    return AgentDecision(
        decision="HOLD",
        opportunity_id=opportunity_id,
        eligible=None,
        relevance_score=0,
        reason=reason,
        evidence=[],
        next_steps=[],
        deliverable_checklist=[],
        requires_approval=False,
        change_summary="",
        impact_analysis=[],
        revised_plan=[],
    )


def run_agent(
    opportunity_id: str,
    event_context: dict | None = None,
) -> AgentDecision:

    run_id = str(uuid4())

    context = event_context or {}

    event = {
        "event_id": str(uuid4()),
        "event_type": "OPPORTUNITY_CREATED",
        "received_at": datetime.now(
            timezone.utc
        ).isoformat(),
        **context,
        "opportunity_id": opportunity_id,
    }

    agent = build_agent(
        event_context=event
    )

    result = agent.invoke(
        {
            "messages": [
                {
                    "role": "user",
                    "content": (
                        "An opportunity event occurred.\n"
                        f"Event type: {event['event_type']}\n"
                        f"Opportunity ID: {opportunity_id}\n"
                        "Read the user profile and current "
                        "opportunity using the supplied tools.\n"
                        "Always read the user's application "
                        "history before making a decision.\n"
                        "You MUST call read_calendar_availability "
                        "before producing the structured response.\n"
                        "Use the actual available working hours "
                        "and deadline reported by the calendar tool.\n"
                        "Do not skip this mandatory tool.\n"
                        "For active preparation tasks, you MUST "
                        "call read_personalized_schedule.\n"
                        "Use its verified task allocation and "
                        "never invent available hours.\n"
                        "For updated events, also read the "
                        "previous opportunity and event changes.\n"
                        "If the event type is USER_CONTEXT_UPDATED "
                        "or the user context has changed, "
                        "you MUST call read_user_context_changes "
                        "before producing the final decision.\n"
                        f"User context changed: "
                        f"{event.get('user_context_changed', False)}\n"
                        "Do not skip mandatory context tools.\n"
                        "Evaluate the need for intervention.\n"
                        "Respect completed registration and "
                        "completed tasks.\n"
                        "Focus on pending tasks and prepare "
                        "a personalized action plan.\n"
                        "Analyze the impact of any changes "
                        "and prepare a revised action plan "
                        "when necessary."
                    ),
                }
            ]
        },
        config={
            "run_name": "OpportunityPilot Decision",
            "tags": [
                "opportunity-pilot",
                "phase-4",
                "context-aware",
                "application-history",
            ],
            "metadata": {
                "event_id": event["event_id"],
                "event_type": event["event_type"],
                "opportunity_id": opportunity_id,
                "version": event.get("version"),
            },
        },
    )

    # Debug tool execution results.
    if os.getenv("DEBUG_AGENT_TOOLS") == "true":

        print("\n=== Raw Tool Execution Results ===")

        for message in result["messages"]:

            if isinstance(message, ToolMessage):

                print("Tool:", message.name)
                print(
                    "Status:",
                    getattr(message, "status", "unknown"),
                )

                if (
                    message.name in {
                        "read_calendar_availability",
                        "read_personalized_schedule",
                    }
                    or getattr(message, "status", None) == "error"
                ):
                    print("Content:", message.content)

                print("-" * 40)

    tool_messages = [
        message
        for message in result["messages"]
        if isinstance(message, ToolMessage)
        and message.name
        and getattr(message, "status", None) != "error"
    ]

    tool_calls = [
        message.name
        for message in tool_messages
    ]

    decision = AgentDecision.model_validate(
        result["structured_response"]
    )

    # Mandatory evidence retrieval tools
    required_tools = {
        "read_user_profile",
        "read_opportunity",
        "read_application_history",
        "read_calendar_availability",
    }

    # Updated events require previous-state retrieval.
    if event["event_type"] == "OPPORTUNITY_UPDATED":
        required_tools.update({
            "read_previous_opportunity",
            "read_event_changes",
        })

    if (
        event["event_type"] == "USER_CONTEXT_UPDATED"
        or event.get("user_context_changed") is True
    ):
        required_tools.add(
            "read_user_context_changes"
        )

    # Fail closed when mandatory tools were not called.
    if not required_tools.issubset(set(tool_calls)):

        missing_tools = sorted(
            required_tools - set(tool_calls)
        )

        decision = create_hold_decision(
            opportunity_id=opportunity_id,
            reason=(
                "필수 근거 조회 도구가 실행되지 않았습니다: "
                + ", ".join(missing_tools)
            ),
        )

    # Validate opportunity identity.
    if decision.opportunity_id != opportunity_id:

        decision = create_hold_decision(
            opportunity_id=opportunity_id,
            reason="공고 ID가 일치하지 않습니다.",
        )

    # Updated events must have previous source data.
    if (
        event["event_type"] == "OPPORTUNITY_UPDATED"
        and not event.get("previous_opportunity")
    ):

        decision = create_hold_decision(
            opportunity_id=opportunity_id,
            reason="변경 전 공고 데이터를 확인할 수 없습니다.",
        )

    # Validate application history tool output.
    application_history = None

    for message in tool_messages:

        if message.name != "read_application_history":
            continue

        try:
            payload = json.loads(message.content)

            if (
                isinstance(payload, dict)
                and payload.get("available") is True
                and isinstance(payload.get("data"), dict)
                and payload["data"].get("opportunity_id")
                == opportunity_id
            ):
                application_history = payload["data"]

        except (ValueError, TypeError):
            continue

    # Missing application history must result in HOLD.
    if application_history is None:

        decision = create_hold_decision(
            opportunity_id=opportunity_id,
            reason="사용자 지원 이력을 확인할 수 없습니다.",
        )

    else:

        application_status = application_history.get(
            "status"
        )

        valid_statuses = {
            "NOT_APPLIED",
            "APPLIED",
            "IN_PROGRESS",
            "SUBMITTED",
            "REJECTED",
            "WITHDRAWN",
        }

        if application_status not in valid_statuses:

            decision = create_hold_decision(
                opportunity_id=opportunity_id,
                reason="유효하지 않은 사용자 지원 상태입니다.",
            )

        # Respect explicit rejection and withdrawal.
        elif (
            application_status in {
                "REJECTED",
                "WITHDRAWN",
            }
            and decision.decision != "HOLD"
        ):

            decision = decision.model_copy(
                update={
                    "decision": "SILENT",
                    "reason": (
                        "사용자가 이미 참여를 거절하거나 "
                        "철회한 공고이므로 개입하지 않습니다."
                    ),
                    "evidence": [
                        Evidence(
                            source_id="application_history",
                            fact=(
                                "사용자 지원 상태: "
                                + application_status
                            ),
                        )
                    ],
                    "next_steps": [],
                    "deliverable_checklist": [],
                    "requires_approval": False,
                    "revised_plan": [],
                }
            )

    # ACT requires confirmed eligibility.
    if (
        decision.decision == "ACT"
        and decision.eligible is not True
    ):

        decision = create_hold_decision(
            opportunity_id=opportunity_id,
            reason="지원 자격이 확인되지 않았습니다.",
        )

    # Validate the change analysis for updated ACT events.
    if (
        event["event_type"] == "OPPORTUNITY_UPDATED"
        and decision.decision == "ACT"
    ):

        if (
            not decision.change_summary.strip()
            or not decision.impact_analysis
            or not decision.revised_plan
        ):

            decision = create_hold_decision(
                opportunity_id=opportunity_id,
                reason=(
                    "변경사항 요약, 영향 분석 또는 "
                    "수정 계획이 충분하지 않습니다."
                ),
            )


    # Validate calendar availability.
    calendar_availability = None

    for message in tool_messages:

        if message.name != "read_calendar_availability":
            continue

        try:
            payload = json.loads(message.content)

            if (
                isinstance(payload, dict)
                and payload.get("available") is True
                and type(payload.get("total_available_hours"))
                in (int, float)
                and payload["total_available_hours"] >= 0
                and isinstance(
                    payload.get("available_slots"),
                    list,
                )
            ):
                calendar_availability = payload

        except (ValueError, TypeError):
            continue

    if calendar_availability is None:

        decision = create_hold_decision(
            opportunity_id=opportunity_id,
            reason="사용자의 가용 시간을 확인할 수 없습니다.",
        )

    elif (
        calendar_availability.get("deadline_passed") is True
        and decision.decision == "ACT"
    ):

        decision = decision.model_copy(
            update={
                "decision": "SILENT",
                "reason": "이미 마감된 공고입니다.",
                "evidence": [
                    Evidence(
                        source_id="calendar",
                        fact="공고 마감일이 경과했습니다.",
                    )
                ],
            }
        )


    # Never trust a model-generated schedule directly.
    decision = decision.model_copy(
        update={"schedule": None}
    )

    active_preparation = (
        application_history is not None
        and application_history.get("status") in {
            "APPLIED",
            "IN_PROGRESS",
        }
        and bool(application_history.get("pending_tasks"))
    )

    if decision.decision == "ACT" and active_preparation:

        verified_schedule = None

        for message in tool_messages:

            if message.name != "read_personalized_schedule":
                continue

            try:
                payload = json.loads(message.content)

                if (
                    isinstance(payload, dict)
                    and payload.get("available") is True
                    and payload.get("applicable") is True
                    and payload.get("opportunity_id")
                    == opportunity_id
                    and calendar_availability is not None
                    and payload.get("deadline")
                    == calendar_availability["deadline"]
                    and payload.get("total_available_hours")
                    == calendar_availability["total_available_hours"]
                    and isinstance(
                        payload.get("scheduled_tasks"), list
                    )
                    and isinstance(
                        payload.get("unscheduled_tasks"), list
                    )
                    and type(
                        payload.get("required_tasks_feasible")
                    ) is bool
                ):
                    verified_schedule = payload

            except (ValueError, TypeError):
                continue

        if verified_schedule is None:

            decision = create_hold_decision(
                opportunity_id=opportunity_id,
                reason="검증된 개인화 작업 일정을 확인할 수 없습니다.",
            )

        else:

            decision = decision.model_copy(
                update={
                    "schedule": verified_schedule,
                }
            )


    # Validate evidence provenance.
    # HOLD decisions remain fail-closed.
    if decision.decision != "HOLD":

        required_sources = set()

        if decision.decision == "ACT":

            required_sources.update({
                "user_profile",
                "opportunity",
                "application_history",
                "calendar",
            })

            if decision.schedule is not None:
                required_sources.add("schedule")

            if event["event_type"] == "OPPORTUNITY_UPDATED":
                required_sources.update({
                    "previous_opportunity",
                    "event_changes",
                })

            if (
                event["event_type"] == "USER_CONTEXT_UPDATED"
                or event.get("user_context_changed") is True
            ):
                required_sources.add("user_context_changes")

        # Updated decisions require grounded change evidence.
        grounded = {}

        validation_tool_calls = list(tool_calls)

        if event["event_type"] == "OPPORTUNITY_UPDATED":

            required_sources.update({
                "previous_opportunity",
                "event_changes",
            })

            grounded = collect_update_evidence(
                tool_messages=tool_messages,
                event=event,
                opportunity_id=opportunity_id,
            )

            update_sources = {
                "previous_opportunity": "read_previous_opportunity",
                "event_changes": "read_event_changes",
            }

            # A successful tool name alone is insufficient
            # when its returned change data is invalid.

            for source_id, tool_name in update_sources.items():

                if source_id not in grounded:

                    validation_tool_calls = [
                        name
                        for name in validation_tool_calls
                        if name != tool_name
                    ]

        evidence, enriched_sources = enrich_evidence(
            evidence=[
                item.model_dump()
                for item in decision.evidence
            ],
            grounded=grounded,
            required_sources=required_sources,
        )

        validation = validate_evidence(
            evidence=evidence,
            tool_calls=validation_tool_calls,
            required_sources=required_sources,
        )

        validation_summary = {
            "valid": validation["valid"],
            "verified_sources": validation["verified_sources"],
            "missing_sources": validation["missing_sources"],
            "errors": validation["errors"],
            "enriched_sources": enriched_sources,
        }

        if not validation["valid"]:

            decision = create_hold_decision(
                opportunity_id=opportunity_id,
                reason=(
                    "판단 근거 검증에 실패했습니다: "
                    + "; ".join(validation["errors"])
                ),
            )

        else:

            decision = decision.model_copy(
                update={
                    "evidence": [
                        Evidence(**item)
                        for item in validation["evidence"]
                    ],
                }
            )

        decision = decision.model_copy(
            update={
                "evidence_validation": validation_summary,
            }
        )

    else:

        decision = decision.model_copy(
            update={
                "evidence_validation": {
                    "valid": None,
                    "skipped": True,
                    "reason": "Decision already on HOLD.",
                }
            }
        )

    # Apply the narrow cosmetic-update policy only
    # after successful evidence validation.
    if (
        decision.decision != "HOLD"
        and decision.evidence_validation.get("valid") is True
        and is_cosmetic_description_update(
            tool_messages=tool_messages,
            event=event,
            opportunity_id=opportunity_id,
        )
    ):

        previous_decision = decision.decision

        decision = decision.model_copy(
            update={
                "decision": "SILENT",
                "reason": (
                    "공고 설명문의 앞뒤 공백만 변경되었으며 "
                    "사용자 문맥 및 실질적인 공고 정보에는 "
                    "변경이 없어 개입하지 않습니다."
                ),
                "change_summary": "설명문의 공백 변경",
                "impact_analysis": [],
                "revised_plan": [],
                "next_steps": [],
                "deliverable_checklist": [],
                "requires_approval": False,
                "schedule": None,
                "evidence_validation": {
                    **decision.evidence_validation,
                    "decision_before_cosmetic_policy": (
                        previous_decision
                    ),
                    "decision_policy": (
                        "COSMETIC_DESCRIPTION_CHANGE"
                    ),
                },
            }
        )

    # Do not generate unnecessary deliverables.
    if decision.decision != "ACT":

        decision = decision.model_copy(
            update={
                "next_steps": [],
                "deliverable_checklist": [],
                "revised_plan": [],
                "requires_approval": False,
                "schedule": None,
            }
        )

    path = save_trace(
        run_id,
        event,
        decision,
        tool_calls,
    )

    print(f"\nTrace saved: {path}")

    return decision


if __name__ == "__main__":

    decision = run_agent("hackathon-001")

    print("\n=== OpportunityPilot Decision ===\n")

    print(
        decision.model_dump_json(indent=2)
    )
