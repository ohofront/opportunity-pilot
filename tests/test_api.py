import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.main import create_app

from backend.engine.approval import (
    ActionType,
    ApprovalStatus,
    create_action_proposal,
)

from backend.engine.ledger import EventLedger

from backend.services.approval_store import ApprovalStore


class APITests(unittest.TestCase):

    def setUp(self):

        self.temp_dir = TemporaryDirectory()

        self.addCleanup(
            self.temp_dir.cleanup
        )

        self.ledger = EventLedger(
            db_path=(
                Path(self.temp_dir.name)
                / "api-test.db"
            )
        )

        self.app = create_app(
            ledger=self.ledger
        )

        self.client = self.enterContext(
            TestClient(self.app)
        )

        self.store = ApprovalStore(
            ledger=self.ledger
        )

        self.proposal = self.make_proposal(
            "developer-001"
        )

        self.url = (
            "/api/v1/approvals/"
            + self.proposal.approval_id
        )

    def make_proposal(self, user_id):

        return self.store.create(
            create_action_proposal(
                user_id=user_id,
                opportunity_id="hackathon-001",
                event_id="api-event-001",
                action_type=(
                    ActionType.CREATE_CALENDAR_EVENTS
                ),
                title="API test schedule",
                description="Simulated calendar registration",
                payload={
                    "events": [
                        {
                            "title": "Preparation",
                            "start": (
                                "2026-12-15T20:00:00+09:00"
                            ),
                            "end": (
                                "2026-12-15T21:00:00+09:00"
                            ),
                        }
                    ],
                },
                context_fingerprint="api-test-context",
            )
        )

    def approve(self):

        return self.client.post(
            self.url + "/approve",
            json={
                "expected_payload_hash": (
                    self.proposal.payload_hash
                ),
            },
        )

    def test_t131_health_endpoint(self):

        response = self.client.get("/health")

        self.assertEqual(
            response.status_code, 200
        )

        self.assertEqual(
            response.json()["status"], "ok"
        )

        self.assertFalse(
            response.json()[
                "external_actions_enabled"
            ]
        )

    def test_t132_opportunity_listing(self):

        response = self.client.get(
            "/api/v1/opportunities"
        )

        self.assertEqual(
            response.status_code, 200
        )

        ids = [
            item["opportunity_id"]
            for item in response.json()["items"]
        ]

        self.assertIn(
            "hackathon-001", ids
        )

    def test_t133_opportunity_detail(self):

        response = self.client.get(
            "/api/v1/opportunities/hackathon-001"
        )

        self.assertEqual(
            response.status_code, 200
        )

        self.assertTrue(
            response.json()["is_demo_fixture"]
        )

    def test_t134_unknown_opportunity(self):

        response = self.client.get(
            "/api/v1/opportunities/not-found"
        )

        self.assertEqual(
            response.status_code, 404
        )

    def test_t135_approval_listing(self):

        response = self.client.get(
            "/api/v1/approvals"
        )

        self.assertEqual(
            response.status_code, 200
        )

        self.assertEqual(
            response.json()["count"], 1
        )

    def test_t136_approval_detail(self):

        response = self.client.get(
            self.url
        )

        self.assertEqual(
            response.status_code, 200
        )

        self.assertEqual(
            response.json()["status"],
            "PENDING_APPROVAL",
        )

    def test_t137_approve_endpoint(self):

        response = self.approve()

        self.assertEqual(
            response.status_code, 200
        )

        self.assertEqual(
            response.json()["status"],
            "APPROVED",
        )

    def test_t138_reject_endpoint(self):

        response = self.client.post(
            self.url + "/reject",
            json={"reason": "Not needed."},
        )

        self.assertEqual(
            response.status_code, 200
        )

        self.assertEqual(
            response.json()["status"],
            "REJECTED",
        )

    def test_t139_unapproved_execution_blocked(self):

        response = self.client.post(
            self.url + "/execute"
        )

        self.assertEqual(
            response.status_code, 409
        )

        calendar = self.client.get(
            "/api/v1/calendar/events"
        )

        self.assertEqual(
            calendar.json()["count"], 0
        )

    def test_t140_other_user_access_blocked(self):

        other = self.make_proposal(
            "another-user"
        )

        url = (
            "/api/v1/approvals/"
            + other.approval_id
        )

        for suffix in ["", "/audit"]:

            response = self.client.get(
                url + suffix
            )

            self.assertEqual(
                response.status_code, 404
            )

        response = self.client.post(
            url + "/execute"
        )

        self.assertEqual(
            response.status_code, 404
        )

    def test_t141_wrong_payload_hash(self):

        response = self.client.post(
            self.url + "/approve",
            json={
                "expected_payload_hash": "0" * 64
            },
        )

        self.assertEqual(
            response.status_code, 409
        )

        self.assertEqual(
            self.store.get(
                self.proposal.approval_id
            ).status,
            ApprovalStatus.PENDING_APPROVAL,
        )

    def test_t142_invalid_payload_rejected(self):

        response = self.client.post(
            self.url + "/approve",
            json={
                "expected_payload_hash": "invalid"
            },
        )

        self.assertEqual(
            response.status_code, 422
        )

    def test_t143_audit_endpoint(self):

        self.approve()

        response = self.client.get(
            self.url + "/audit"
        )

        self.assertEqual(
            response.status_code, 200
        )

        self.assertEqual(
            response.json()["count"], 2
        )

        self.assertEqual(
            response.json()["items"][-1]["event_type"],
            "APPROVAL_APPROVED",
        )

    def test_t144_cancel_endpoint(self):

        self.approve()

        response = self.client.post(
            self.url + "/cancel",
            json={"reason": "Schedule changed."},
        )

        self.assertEqual(
            response.status_code, 200
        )

        self.assertEqual(
            response.json()["status"],
            "CANCELLED",
        )

    def test_t145_evaluate_endpoint(self):

        expected = {
            "event": {
                "opportunity_id": "hackathon-001",
            },
            "result": {
                "decision": "SILENT",
                "llm_called": False,
            },
            "approval_request": None,
            "approval_error": None,
            "external_action_executed": False,
        }

        with patch(
            "backend.main.ApprovalCoordinator.process",
            return_value=expected,
        ) as process:

            response = self.client.post(
                "/api/v1/opportunities/"
                "hackathon-001/evaluate"
            )

        self.assertEqual(
            response.status_code, 200
        )

        self.assertEqual(
            response.json(), expected
        )

        process.assert_called_once()

    def test_t146_calendar_endpoint(self):

        response = self.client.get(
            "/api/v1/calendar/events"
        )

        self.assertEqual(
            response.status_code, 200
        )

        self.assertTrue(
            response.json()["simulation"]
        )

        self.assertEqual(
            response.json()["items"], []
        )


if __name__ == "__main__":

    unittest.main()
