import json
import os

from datetime import datetime, timezone
from pathlib import Path
from typing import Literal
from uuid import uuid4

from deepagents import create_deep_agent
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.messages import ToolMessage
from pydantic import BaseModel, Field

from backend.agent.prompts import SYSTEM_PROMPT
from backend.agent.tools import AGENT_TOOLS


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
    relevance_score: int = Field(ge=0, le=100)
    reason: str
    evidence: list[Evidence]
    next_steps: list[str]
    deliverable_checklist: list[str]
    requires_approval: bool


def build_agent():

    model = ChatOpenAI(
        model=os.getenv(
            "OPENAI_MODEL",
            "gpt-4.1-mini",
        ),
        temperature=0,
    )

    return create_deep_agent(
        model=model,
        tools=AGENT_TOOLS,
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


def run_agent(opportunity_id: str) -> AgentDecision:

    run_id = str(uuid4())

    event = {
        "event_id": str(uuid4()),
        "event_type": "OPPORTUNITY_CREATED",
        "opportunity_id": opportunity_id,
        "received_at": datetime.now(
            timezone.utc
        ).isoformat(),
    }

    agent = build_agent()

    result = agent.invoke(
        {
            "messages": [
                {
                    "role": "user",
                    "content": (
                        "A new opportunity event occurred.\n"
                        f"{json.dumps(event)}\n"
                        "Read the user profile and opportunity. "
                        "Evaluate the need for intervention "
                        "and prepare practical next steps."
                    ),
                }
            ]
        },
        config={
            "run_name": "OpportunityPilot Decision",
            "tags": [
                "opportunity-pilot",
                "phase-2",
            ],
            "metadata": {
                "event_type": event["event_type"],
                "opportunity_id": opportunity_id,
            },
        },
    )

    tool_calls = [
        message.name
        for message in result["messages"]
        if isinstance(message, ToolMessage)
        and message.name
    ]

    decision = AgentDecision.model_validate(
        result["structured_response"]
    )

    # Fail closed when mandatory tools were not called.
    required_tools = {
        "read_user_profile",
        "read_opportunity",
    }

    if not required_tools.issubset(set(tool_calls)):
        decision = AgentDecision(
            decision="HOLD",
            opportunity_id=opportunity_id,
            eligible=None,
            relevance_score=0,
            reason="필수 근거 조회 도구가 실행되지 않았습니다.",
            evidence=[],
            next_steps=[],
            deliverable_checklist=[],
            requires_approval=False,
        )

    if decision.opportunity_id != opportunity_id:
        decision = AgentDecision(
            decision="HOLD",
            opportunity_id=opportunity_id,
            eligible=None,
            relevance_score=0,
            reason="공고 ID가 일치하지 않습니다.",
            evidence=[],
            next_steps=[],
            deliverable_checklist=[],
            requires_approval=False,
        )

    if decision.decision == "ACT" and decision.eligible is not True:
        decision = decision.model_copy(
            update={
                "decision": "HOLD",
                "next_steps": [],
                "deliverable_checklist": [],
                "requires_approval": False,
            }
        )

    if decision.decision != "ACT":
        decision = decision.model_copy(
            update={
                "next_steps": [],
                "deliverable_checklist": [],
                "requires_approval": False,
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