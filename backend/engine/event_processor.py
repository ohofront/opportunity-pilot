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

        except (ValueError, KeyError, TypeError):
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
                current_hash == previous["fingerprint"]
                and previous["decision"] != "HOLD"
            ):

                event["event_type"] = "DUPLICATE_EVENT"

                return self.save_result(
                    event,
                    {
                        "decision": "SILENT",
                        "reason": (
                            "이전에 처리한 동일한 공고입니다. "
                            "새로운 정보가 없어 개입하지 않습니다."
                        ),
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

            if current_hash != previous["fingerprint"]:

                event["event_type"] = "OPPORTUNITY_UPDATED"

                event["changes"] = self.detect_changes(
                    previous["payload"],
                    opportunity,
                )

            else:
                event["event_type"] = "OPPORTUNITY_RETRY"

        else:
            event["event_type"] = "OPPORTUNITY_CREATED"

        if opportunity.get("status") != "open":

            result = {
                "decision": "SILENT",
                "reason": "현재 지원 가능한 상태의 공고가 아닙니다.",
                "llm_called": False,
            }

        else:

            try:
                agent_decision = self.agent_runner(
                    opportunity_id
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

        self.ledger.save_opportunity(
            opportunity,
            result["decision"],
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
