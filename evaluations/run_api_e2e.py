import os
import json

import httpx


BASE_URL = os.getenv(
    "OPPORTUNITY_PILOT_BASE_URL",
    "http://127.0.0.1:8000",
)
OPPORTUNITY_ID = "hackathon-001"


def main():

    checks = []

    def check(test_id, description, passed):

        passed = bool(passed)

        checks.append({
            "id": test_id,
            "description": description,
            "passed": passed,
        })

        status = "PASS" if passed else "FAIL"

        print(f"[{status}] {test_id}: {description}")

        if not passed:
            raise AssertionError(description)

    print("=" * 60)
    print("OpportunityPilot HTTP API E2E")
    print("=" * 60)

    try:

        with httpx.Client(
            base_url=BASE_URL,
            timeout=180.0,
        ) as client:

            # A. Server health

            print("\n=== A. Server Health ===")

            response = client.get("/health")

            response.raise_for_status()

            health = response.json()

            check(
                "T147",
                "API server is healthy",
                health["status"] == "ok",
            )

            check(
                "T148",
                "External actions are disabled",
                health["external_actions_enabled"]
                is False,
            )

            # B. Initial state

            print("\n=== B. Initial State ===")

            approvals = client.get(
                "/api/v1/approvals"
            )

            approvals.raise_for_status()

            calendar = client.get(
                "/api/v1/calendar/events"
            )

            calendar.raise_for_status()

            check(
                "T149",
                "Initial demo state is empty",
                approvals.json()["count"] == 0
                and calendar.json()["count"] == 0,
            )

            # C. Real agent evaluation

            print("\n=== C. Real Agent Evaluation ===")

            response = client.post(
                f"/api/v1/opportunities/"
                f"{OPPORTUNITY_ID}/evaluate"
            )

            response.raise_for_status()

            evaluated = response.json()

            decision = evaluated["result"]

            print(
                "Decision:",
                decision.get("decision"),
            )

            print(
                "Reason:",
                decision.get("reason"),
            )

            print(
                "Approval error:",
                evaluated.get("approval_error"),
            )

            check(
                "T150",
                "Real agent returns ACT through HTTP",
                decision["decision"] == "ACT"
                and decision.get("llm_called") is True,
            )

            check(
                "T151",
                "Evidence validation succeeds",
                decision.get(
                    "evidence_validation", {}
                ).get("valid") is True,
            )

            proposal = evaluated.get(
                "approval_request"
            )

            check(
                "T152",
                "Approval request generated",
                isinstance(proposal, dict)
                and evaluated.get(
                    "approval_error"
                ) is None,
            )

            approval_id = proposal["approval_id"]

            approval_url = (
                "/api/v1/approvals/"
                + approval_id
            )

            print("Approval ID:", approval_id)

            # D. Approval details

            print("\n=== D. Approval Details ===")

            response = client.get(approval_url)

            response.raise_for_status()

            stored = response.json()

            check(
                "T153",
                "Approval is persisted",
                stored["approval_id"] == approval_id
                and stored["status"]
                == "PENDING_APPROVAL",
            )

            # E. Unauthorized execution

            print("\n=== E. Unauthorized Execution ===")

            response = client.post(
                approval_url + "/execute"
            )

            check(
                "T154",
                "Execution without approval returns 409",
                response.status_code == 409,
            )

            calendar = client.get(
                "/api/v1/calendar/events"
            )

            calendar.raise_for_status()

            check(
                "T155",
                "No calendar events before approval",
                calendar.json()["count"] == 0,
            )

            # F. Explicit approval

            print("\n=== F. Explicit Approval ===")

            response = client.post(
                approval_url + "/approve",
                json={
                    "expected_payload_hash": (
                        proposal["payload_hash"]
                    ),
                },
            )

            response.raise_for_status()

            approved = response.json()

            check(
                "T156",
                "Approval endpoint changes status",
                approved["status"] == "APPROVED",
            )

            calendar = client.get(
                "/api/v1/calendar/events"
            )

            calendar.raise_for_status()

            check(
                "T157",
                "Approval alone does not execute",
                calendar.json()["count"] == 0,
            )

            # G. Approved execution

            print("\n=== G. Approved Execution ===")

            response = client.post(
                approval_url + "/execute"
            )

            response.raise_for_status()

            executed = response.json()

            check(
                "T158",
                "Approved action reaches EXECUTED",
                executed["status"] == "EXECUTED",
            )

            check(
                "T159",
                "Only simulated execution performed",
                executed["execution_result"][
                    "simulation"
                ] is True
                and executed["execution_result"][
                    "external_action_executed"
                ] is False,
            )

            calendar = client.get(
                "/api/v1/calendar/events"
            )

            calendar.raise_for_status()

            events = calendar.json()["items"]

            check(
                "T160",
                "Approved calendar events persisted",
                len(events)
                == len(proposal["payload"]["events"])
                and len(events) > 0,
            )

            print("\nRegistered events:")

            for event in events:

                print(
                    "-",
                    event["title"],
                    event["start_at"],
                    "~",
                    event["end_at"],
                )

            # H. Duplicate execution

            print("\n=== H. Duplicate Execution ===")

            response = client.post(
                approval_url + "/execute"
            )

            check(
                "T161",
                "Duplicate execution returns 409",
                response.status_code == 409,
            )

            calendar = client.get(
                "/api/v1/calendar/events"
            )

            calendar.raise_for_status()

            check(
                "T162",
                "Duplicate execution creates no events",
                calendar.json()["count"] == len(events),
            )

            # I. Duplicate opportunity

            print("\n=== I. Duplicate Opportunity ===")

            response = client.post(
                f"/api/v1/opportunities/"
                f"{OPPORTUNITY_ID}/evaluate"
            )

            response.raise_for_status()

            duplicate = response.json()

            check(
                "T163",
                "Duplicate opportunity stays silent",
                duplicate["result"]["decision"]
                == "SILENT"
                and duplicate["result"]["llm_called"]
                is False,
            )

            approvals = client.get(
                "/api/v1/approvals"
            )

            approvals.raise_for_status()

            check(
                "T164",
                "Duplicate opportunity creates no approval",
                duplicate["approval_request"] is None
                and approvals.json()["count"] == 1,
            )

            # J. Audit trail

            print("\n=== J. Audit Trail ===")

            response = client.get(
                approval_url + "/audit"
            )

            response.raise_for_status()

            audit = response.json()["items"]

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
                "T165",
                "Complete HTTP execution audit preserved",
                audit_types == [
                    "APPROVAL_REQUESTED",
                    "EXECUTION_BLOCKED",
                    "APPROVAL_APPROVED",
                    "EXECUTION_STARTED",
                    "EXECUTION_COMPLETED",
                    "EXECUTION_BLOCKED",
                ],
            )

    finally:

        print("\n" + "=" * 60)
        print("HTTP API E2E Summary")
        print("=" * 60)

        passed = sum(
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
            f"\nPassed: {passed}/{len(checks)}"
        )

        print("Expected checks: 19")

    assert len(checks) == 19

    assert all(
        item["passed"]
        for item in checks
    )

    print("\nALL HTTP API E2E CHECKS PASSED.")


if __name__ == "__main__":

    main()
