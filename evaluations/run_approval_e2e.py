import json

from contextlib import ExitStack
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from backend.agent.deep_agent import run_agent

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


NOW = "2026-12-14T20:00:00+09:00"

FIXED_NOW = datetime.fromisoformat(NOW)

USER_ID = "developer-001"

OPPORTUNITY_ID = "hackathon-001"


def replay_agent(
    opportunity_id,
    event_context=None,
):

    context = {
        **(event_context or {}),
        "received_at": NOW,
    }

    return run_agent(
        opportunity_id,
        event_context=context,
    )


def main():

    checks = []

    def check(test_id, description, passed):

        checks.append({
            "id": test_id,
            "description": description,
            "passed": bool(passed),
        })

        status = "PASS" if passed else "FAIL"

        print(
            f"[{status}] {test_id}: {description}"
        )

        if not passed:

            raise AssertionError(description)

    print("=" * 60)
    print("OpportunityPilot Approval E2E Evaluation")
    print("=" * 60)

    print("Replay time:", NOW)
    print("Opportunity:", OPPORTUNITY_ID)
    print("Execution mode: SIMULATION")

    try:

        with TemporaryDirectory() as temp_dir:

            with ExitStack() as stack:

                stack.enter_context(
                    patch(
                        "backend.engine.event_processor.utc_now",
                        return_value=NOW,
                    )
                )

                for target in [
                    "backend.engine.approval.utc_now",
                    "backend.services.approval_store.utc_now",
                    "backend.services.approval_service.utc_now",
                    "backend.engine.executor.utc_now",
                ]:

                    stack.enter_context(
                        patch(
                            target,
                            return_value=FIXED_NOW,
                        )
                    )

                ledger = EventLedger(
                    db_path=(
                        Path(temp_dir)
                        / "approval-e2e.db"
                    )
                )

                processor = EventProcessor(
                    ledger=ledger,
                    agent_runner=replay_agent,
                )

                store = ApprovalStore(
                    ledger=ledger
                )

                coordinator = ApprovalCoordinator(
                    store=store
                )

                service = ApprovalService(
                    store=store
                )

                executor = ActionExecutor(
                    store=store
                )

                # --------------------------------
                # A. Real Deep Agents evaluation
                # --------------------------------

                print("\n=== A. Real Agent Evaluation ===")

                result = coordinator.process(
                    processor,
                    OPPORTUNITY_ID,
                )

                decision = result["result"]

                print(
                    "Decision:",
                    decision.get("decision"),
                )

                print(
                    "Reason:",
                    decision.get("reason"),
                )

                print(
                    "Relevance score:",
                    decision.get("relevance_score"),
                )

                print(
                    "Approval error:",
                    result.get("approval_error"),
                )

                print(
                    "Evidence validation:",
                    json.dumps(
                        decision.get(
                            "evidence_validation"
                        ),
                        ensure_ascii=False,
                    ),
                )

                check(
                    "T112",
                    "Real Deep Agents returns ACT",
                    decision["decision"] == "ACT"
                    and decision.get("llm_called") is True,
                )

                check(
                    "T113",
                    "Evidence provenance validation passed",
                    decision.get(
                        "evidence_validation", {}
                    ).get("valid") is True,
                )

                schedule = decision.get("schedule")

                check(
                    "T114",
                    "Verified personalized schedule attached",
                    isinstance(schedule, dict)
                    and schedule.get(
                        "required_tasks_feasible"
                    ) is True,
                )

                # --------------------------------
                # B. Automatic approval request
                # --------------------------------

                print("\n=== B. Approval Creation ===")

                proposal = result.get(
                    "approval_request"
                )

                check(
                    "T115",
                    "Approval request automatically created",
                    isinstance(proposal, dict)
                    and result.get(
                        "approval_error"
                    ) is None,
                )

                approval_id = proposal["approval_id"]

                print("Approval ID:", approval_id)
                print("Status:", proposal["status"])

                print(
                    "Scheduled hours:",
                    proposal["payload"]["scheduled_hours"],
                )

                print(
                    "Scheduled tasks:",
                    proposal["payload"][
                        "scheduled_task_count"
                    ],
                )

                print(
                    "Calendar event count:",
                    len(
                        proposal["payload"]["events"]
                    ),
                )

                check(
                    "T116",
                    "Initial status is PENDING_APPROVAL",
                    proposal["status"] ==
                    "PENDING_APPROVAL",
                )

                check(
                    "T117",
                    "No calendar events before approval",
                    executor.list_calendar_events(
                        USER_ID
                    ) == [],
                )

                # --------------------------------
                # C. Unauthorized execution
                # --------------------------------

                print("\n=== C. Pre-approval Execution ===")

                blocked = False

                try:

                    executor.execute(
                        approval_id=approval_id,
                        user_id=USER_ID,
                    )

                except ApprovalError as exc:

                    blocked = True

                    print("Blocked reason:", str(exc))

                check(
                    "T118",
                    "Execution before approval blocked",
                    blocked
                    and executor.list_calendar_events(
                        USER_ID
                    ) == [],
                )

                # --------------------------------
                # D. Explicit approval
                # --------------------------------

                print("\n=== D. Explicit Approval ===")

                approved = service.approve(
                    approval_id=approval_id,
                    user_id=USER_ID,
                    expected_payload_hash=(
                        proposal["payload_hash"]
                    ),
                )

                check(
                    "T119",
                    "Explicit approval recorded",
                    approved.status ==
                    ApprovalStatus.APPROVED,
                )

                check(
                    "T120",
                    "Approval alone does not execute",
                    executor.list_calendar_events(
                        USER_ID
                    ) == [],
                )

                # --------------------------------
                # E. Approved execution
                # --------------------------------

                print("\n=== E. Approved Execution ===")

                executed = executor.execute(
                    approval_id=approval_id,
                    user_id=USER_ID,
                )

                check(
                    "T121",
                    "Approved action reaches EXECUTED",
                    executed.status ==
                    ApprovalStatus.EXECUTED,
                )

                calendar_events = (
                    executor.list_calendar_events(
                        USER_ID
                    )
                )

                check(
                    "T122",
                    "All approved calendar events saved",
                    len(calendar_events) ==
                    len(
                        proposal["payload"]["events"]
                    )
                    and len(calendar_events) > 0,
                )

                check(
                    "T123",
                    "No real external action executed",
                    executed.execution_result[
                        "external_action_executed"
                    ] is False
                    and executed.execution_result[
                        "simulated_action_executed"
                    ] is True,
                )

                print(
                    "\nRegistered calendar events:"
                )

                for event in calendar_events:

                    print(
                        "-",
                        event["title"],
                        event["start_at"],
                        "~",
                        event["end_at"],
                    )

                # --------------------------------
                # F. Duplicate execution
                # --------------------------------

                print("\n=== F. Duplicate Execution ===")

                blocked = False

                try:

                    executor.execute(
                        approval_id=approval_id,
                        user_id=USER_ID,
                    )

                except ApprovalError as exc:

                    blocked = True

                    print("Blocked reason:", str(exc))

                check(
                    "T124",
                    "Duplicate execution blocked",
                    blocked
                    and len(
                        executor.list_calendar_events(
                            USER_ID
                        )
                    ) == len(calendar_events),
                )

                # --------------------------------
                # G. Duplicate opportunity
                # --------------------------------

                print("\n=== G. Duplicate Opportunity ===")

                duplicate = coordinator.process(
                    processor,
                    OPPORTUNITY_ID,
                )

                check(
                    "T125",
                    "Duplicate event stays silent",
                    duplicate["result"]["decision"]
                    == "SILENT"
                    and duplicate["result"][
                        "llm_called"
                    ] is False,
                )

                check(
                    "T126",
                    "Duplicate event creates no approval",
                    duplicate["approval_request"]
                    is None
                    and len(
                        store.list_requests(USER_ID)
                    ) == 1,
                )

                # --------------------------------
                # H. Audit trail
                # --------------------------------

                print("\n=== H. Audit Trail ===")

                audit = store.get_audit(
                    approval_id
                )

                audit_types = [
                    item["event_type"]
                    for item in audit
                ]

                for item in audit:

                    print(
                        item["event_type"],
                        "|",
                        item["actor"],
                    )

                check(
                    "T127",
                    "Complete execution audit trail preserved",
                    audit_types == [
                        "APPROVAL_REQUESTED",
                        "EXECUTION_BLOCKED",
                        "APPROVAL_APPROVED",
                        "EXECUTION_STARTED",
                        "EXECUTION_COMPLETED",
                        "EXECUTION_BLOCKED",
                    ],
                )

                # --------------------------------
                # I. User rejection scenario
                # --------------------------------

                print("\n=== I. User Rejection ===")

                rejection_ledger = EventLedger(
                    db_path=(
                        Path(temp_dir)
                        / "rejection-e2e.db"
                    )
                )

                rejection_store = ApprovalStore(
                    ledger=rejection_ledger
                )

                rejection_coordinator = (
                    ApprovalCoordinator(
                        store=rejection_store
                    )
                )

                rejection_service = ApprovalService(
                    store=rejection_store
                )

                rejection_executor = ActionExecutor(
                    store=rejection_store
                )

                rejection_proposal = (
                    rejection_coordinator
                    .create_from_decision(result)
                )

                check(
                    "T128",
                    "Rejection replay proposal created",
                    rejection_proposal is not None
                    and rejection_proposal.status ==
                    ApprovalStatus.PENDING_APPROVAL,
                )

                rejected = rejection_service.reject(
                    approval_id=(
                        rejection_proposal.approval_id
                    ),
                    user_id=USER_ID,
                    reason="User rejected the schedule.",
                )

                check(
                    "T129",
                    "User rejection persisted",
                    rejected.status ==
                    ApprovalStatus.REJECTED,
                )

                blocked = False

                try:

                    rejection_executor.execute(
                        approval_id=(
                            rejected.approval_id
                        ),
                        user_id=USER_ID,
                    )

                except ApprovalError as exc:

                    blocked = True

                    print("Blocked reason:", str(exc))

                check(
                    "T130",
                    "Rejected action never executes",
                    blocked
                    and rejection_executor
                    .list_calendar_events(USER_ID)
                    == [],
                )

    finally:

        print("\n" + "=" * 60)
        print("E2E Evaluation Summary")
        print("=" * 60)

        passed_count = sum(
            item["passed"]
            for item in checks
        )

        for item in checks:

            status = (
                "PASS"
                if item["passed"]
                else "FAIL"
            )

            print(
                status,
                item["id"],
                item["description"],
            )

        print(
            f"\nPassed: {passed_count}/{len(checks)}"
        )

        print("Expected checks: 19")

        print(
            "Temporary evaluation databases cleaned up."
        )

    assert len(checks) == 19

    assert all(
        item["passed"]
        for item in checks
    )

    print("\nALL E2E CHECKS PASSED.")


if __name__ == "__main__":

    main()
