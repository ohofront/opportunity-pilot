import argparse
import json
import re

from pathlib import Path
from uuid import uuid4

from backend.agent.deep_agent import run_agent
from backend.engine.ledger import (
    EventLedger,
    fingerprint,
    utc_now,
)
from backend.services.context_store import ContextStore
from backend.services.user_context import read_user_context


PROJECT_ROOT = Path(__file__).resolve().parents[2]

OPPORTUNITIES_DIR = (
    PROJECT_ROOT / "fixtures" / "opportunities"
)

TRACES_DIR = PROJECT_ROOT / "traces"


class EventProcessor:

    def __init__(
        self,
        ledger=None,
        agent_runner=None,
    ):
        self.ledger = ledger or EventLedger()
        self.agent_runner = agent_runner or run_agent
        self.context_store = ContextStore(self.ledger)

    def save_result(
        self,
        event: dict,
        result: dict,
    ) -> dict:

        self.ledger.record_event(
            event_id=event["event_id"],
            opportunity_id=event["opportunity_id"],
            event_type=event["event_type"],
            decision=result["decision"],
            reason=result["reason"],
            llm_called=result["llm_called"],
        )

        trace = {
            "timestamp": utc_now(),
            "event": event,
            "result": result,
            "external_action_executed": False,
        }

        TRACES_DIR.mkdir(
            parents=True,
            exist_ok=True,
        )

        path = (
            TRACES_DIR
            / f"event-{event['event_id']}.json"
        )

        path.write_text(
            json.dumps(
                trace,
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

        return trace

    def process(
        self,
        opportunity_id: str,
    ) -> dict:

        event = {
            "event_id": str(uuid4()),
            "opportunity_id": opportunity_id,
            "event_type": "OPPORTUNITY_RECEIVED",
            "received_at": utc_now(),
        }

        if not re.fullmatch(
            r"[a-zA-Z0-9_-]+",
            opportunity_id,
        ):
            return self.save_result(
                event,
                {
                    "decision": "HOLD",
                    "reason": "유효하지 않은 공고 ID입니다.",
                    "llm_called": False,
                },
            )

        path = (
            OPPORTUNITIES_DIR
            / f"{opportunity_id}.json"
        )

        if not path.is_file():
            return self.save_result(
                event,
                {
                    "decision": "HOLD",
                    "reason": "공고 원문을 찾을 수 없습니다.",
                    "llm_called": False,
                },
            )

        try:

            opportunity = json.loads(
                path.read_text(encoding="utf-8")
            )

            if opportunity["opportunity_id"] != opportunity_id:
                raise ValueError("Opportunity ID mismatch")

            if type(opportunity["version"]) is not int:
                raise ValueError("Invalid version")

            if opportunity["version"] < 1:
                raise ValueError("Invalid version")

        except (OSError, ValueError, KeyError, TypeError):

            return self.save_result(
                event,
                {
                    "decision": "HOLD",
                    "reason": "공고 데이터 형식이 올바르지 않습니다.",
                    "llm_called": False,
                },
            )

        previous = self.ledger.get_opportunity(
            opportunity_id
        )

        current_hash = fingerprint(opportunity)

        event["version"] = opportunity["version"]
        event["fingerprint"] = current_hash

        # Reject stale opportunity versions.
        if previous is not None:

            if opportunity["version"] < previous["version"]:

                event["event_type"] = "STALE_EVENT"

                return self.save_result(
                    event,
                    {
                        "decision": "SILENT",
                        "reason": "이미 더 최신 버전이 저장되어 있습니다.",
                        "llm_called": False,
                    },
                )

            if (
                opportunity["version"] == previous["version"]
                and current_hash != previous["fingerprint"]
            ):

                event["event_type"] = "VERSION_CONFLICT"

                return self.save_result(
                    event,
                    {
                        "decision": "HOLD",
                        "reason": "동일 버전의 공고 내용이 서로 다릅니다.",
                        "llm_called": False,
                    },
                )

        # Read the current user context.
        current_context = read_user_context(
            opportunity_id
        )

        if current_context.get("available") is not True:

            event["event_type"] = "USER_CONTEXT_UNAVAILABLE"

            return self.save_result(
                event,
                {
                    "decision": "HOLD",
                    "reason": "사용자 프로필 또는 지원 이력을 확인할 수 없습니다.",
                    "llm_called": False,
                },
            )

        previous_context = self.context_store.get(
            opportunity_id
        )

        context_hash = current_context["fingerprint"]

        event["user_context_fingerprint"] = context_hash

        opportunity_changed = (
            previous is not None
            and current_hash != previous["fingerprint"]
        )

        context_changed = (
            previous_context is not None
            and context_hash != previous_context["fingerprint"]
        )

        context_initialized = (
            previous_context is None
        )

        event["opportunity_changed"] = opportunity_changed
        event["user_context_changed"] = context_changed
        event["user_context_initialized"] = context_initialized

        event["changes"] = []
        event["user_context_changes"] = []

        if opportunity_changed:

            event["changes"] = self.detect_changes(
                previous["payload"],
                opportunity,
            )

        if context_changed:

            event["user_context_changes"] = self.detect_context_changes(
                previous_context["payload"],
                current_context["data"],
            )

        # Classify the event.
        if previous is None:

            event["event_type"] = "OPPORTUNITY_CREATED"

        elif opportunity_changed:

            event["event_type"] = "OPPORTUNITY_UPDATED"

        elif context_changed:

            event["event_type"] = "USER_CONTEXT_UPDATED"

        elif context_initialized:

            event["event_type"] = "USER_CONTEXT_INITIALIZED"

        elif previous["decision"] == "HOLD":

            event["event_type"] = "OPPORTUNITY_RETRY"

        else:

            event["event_type"] = "DUPLICATE_EVENT"

            return self.save_result(
                event,
                {
                    "decision": "SILENT",
                    "reason": (
                        "공고와 사용자 문맥이 모두 동일하여 "
                        "불필요한 재평가를 수행하지 않습니다."
                    ),
                    "llm_called": False,
                },
            )

        # USER_DECISION_RESPECT_POLICY
        # Explicit rejection and withdrawal are hard constraints.
        # No LLM is needed to respect an explicit user decision.
        application = current_context["data"].get(
            "application_history",
            {},
        )

        application_status = application.get("status")

        if (
            application.get("opportunity_id") == opportunity_id
            and application_status in {
                "REJECTED",
                "WITHDRAWN",
            }
        ):

            result = {
                "decision": "SILENT",
                "opportunity_id": opportunity_id,
                "eligible": None,
                "relevance_score": 0,
                "reason": (
                    "사용자가 이미 참여를 거절하거나 "
                    "철회한 공고이므로 개입하지 않습니다."
                ),
                "evidence": [
                    {
                        "source_id": "application_history",
                        "fact": (
                            "사용자 지원 상태: "
                            + application_status
                        ),
                    }
                ],
                "next_steps": [],
                "deliverable_checklist": [],
                "requires_approval": False,
                "change_summary": "",
                "impact_analysis": [],
                "revised_plan": [],
                "schedule": None,
                "evidence_validation": {
                    "valid": None,
                    "skipped": True,
                    "reason": (
                        "Deterministic application status policy."
                    ),
                },
                "decision_source": "deterministic_policy",
                "policy": "USER_DECISION_RESPECT",
                "llm_called": False,
            }

        # Closed opportunities do not require preparation.
        elif opportunity.get("status") != "open":

            result = {
                "decision": "SILENT",
                "reason": "현재 지원 가능한 상태의 공고가 아닙니다.",
                "llm_called": False,
            }

        else:

            try:

                agent_decision = self.agent_runner(
                    opportunity_id,
                    event_context={
                        **event,

                        "previous_opportunity": (
                            previous["payload"]
                            if previous is not None
                            else None
                        ),

                        "previous_user_context": (
                            previous_context["payload"]
                            if previous_context is not None
                            else None
                        ),

                        "current_user_context": (
                            current_context["data"]
                        ),
                    },
                )

                result = agent_decision.model_dump()

                result["llm_called"] = True

            except Exception as exc:

                print(
                    f"Agent execution failed: "
                    f"{type(exc).__name__}"
                )

                return self.save_result(
                    event,
                    {
                        "decision": "HOLD",
                        "reason": "에이전트 실행에 실패했습니다. 재시도가 필요합니다.",
                        "llm_called": True,
                    },
                )

        # Preserve the previous successful snapshot on HOLD.
        # This allows the original change to be retried.
        if result["decision"] != "HOLD":

            self.ledger.save_opportunity(
                opportunity,
                result["decision"],
            )

            self.context_store.save(
                opportunity_id,
                current_context,
            )

        return self.save_result(
            event,
            result,
        )

    @staticmethod
    def detect_changes(
        previous: dict,
        current: dict,
    ) -> list[dict]:

        changes = []

        for key in sorted(
            set(previous) | set(current)
        ):

            if key == "version":
                continue

            if previous.get(key) != current.get(key):

                changes.append({
                    "field": key,
                    "before": previous.get(key),
                    "after": current.get(key),
                })

        return changes

    @staticmethod
    def detect_context_changes(
        previous: dict,
        current: dict,
        prefix: str = "",
    ) -> list[dict]:

        changes = []

        for key in sorted(
            set(previous) | set(current)
        ):

            field = (
                f"{prefix}.{key}"
                if prefix
                else key
            )

            before = previous.get(key)
            after = current.get(key)

            if (
                isinstance(before, dict)
                and isinstance(after, dict)
            ):

                changes.extend(
                    EventProcessor.detect_context_changes(
                        before,
                        after,
                        field,
                    )
                )

            elif before != after:

                changes.append({
                    "field": field,
                    "before": before,
                    "after": after,
                })

        return changes


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "opportunity_id",
        nargs="?",
        default="hackathon-001",
    )

    args = parser.parse_args()

    processor = EventProcessor()

    result = processor.process(
        args.opportunity_id
    )

    print(
        json.dumps(
            result,
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
