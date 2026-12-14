import copy
import json
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from backend.engine.approval import (
    ApprovalError,
    ApprovalStatus,
)

from backend.engine.ledger import (
    EventLedger,
    fingerprint,
)

from backend.engine.executor import ActionExecutor

from backend.services.approval_store import ApprovalStore
from backend.services.approval_coordinator import (
    ApprovalCoordinator,
)
from backend.services.user_context import read_user_context
from backend.services.scheduler import generate_schedule


NOW = "2026-12-14T20:00:00+09:00"


class ApprovalCoordinatorTests(unittest.TestCase):

    def setUp(self):

        self.temp_dir = TemporaryDirectory()

        self.addCleanup(
            self.temp_dir.cleanup
        )

        self.ledger = EventLedger(
            db_path=(
                Path(self.temp_dir.name)
                / "coordinator-test.db"
            )
        )

        self.store = ApprovalStore(
            ledger=self.ledger
        )

        self.coordinator = ApprovalCoordinator(
            store=self.store
        )

        self.executor = ActionExecutor(
            store=self.store
        )

        self.context = read_user_context(
            "hackathon-001"
        )

        self.assertTrue(
            self.context["available"]
        )

        self.opportunity = json.loads(
            Path(
                "fixtures/opportunities/hackathon-001.json"
            ).read_text(encoding="utf-8")
        )

        schedule = generate_schedule(
            opportunity_id="hackathon-001",
            deadline=self.opportunity["deadline"],
            now=NOW,
        )

        self.assertTrue(
            schedule["available"]
        )

        schedule["applicable"] = True

        self.processed = {
            "event": {
                "event_id": "event-001",
                "event_type": "OPPORTUNITY_CREATED",
                "opportunity_id": "hackathon-001",
                "received_at": NOW,
                "fingerprint": fingerprint(
                    self.opportunity
                ),
                "user_context_fingerprint": (
                    self.context["fingerprint"]
                ),
            },
            "result": {
                "decision": "ACT",
                "opportunity_id": "hackathon-001",
                "eligible": True,
                "schedule": schedule,
                "evidence_validation": {
                    "valid": True,
                    "verified_sources": [
                        "user_profile",
                        "opportunity",
                        "application_history",
                        "calendar",
                        "schedule",
                    ],
                    "errors": [],
                },
            },
            "external_action_executed": False,
        }

    def create(self):

        return self.coordinator.create_from_decision(
            self.processed
        )

    def requests(self):

        return self.store.list_requests(
            user_id="developer-001"
        )

    def test_t100_valid_act_creates_approval(self):

        proposal = self.create()

        self.assertIsNotNone(proposal)

        self.assertEqual(
            proposal.status,
            ApprovalStatus.PENDING_APPROVAL,
        )

        self.assertEqual(
            proposal.payload["scheduled_hours"],
            8.5,
        )

        self.assertEqual(
            proposal.payload[
                "scheduled_task_count"
            ],
            6,
        )

        self.assertEqual(
            len(proposal.payload["events"]),
            9,
        )

    def test_t101_silent_creates_no_approval(self):

        self.processed["result"]["decision"] = (
            "SILENT"
        )

        self.assertIsNone(
            self.create()
        )

        self.assertEqual(
            self.requests(), []
        )

    def test_t102_hold_creates_no_approval(self):

        self.processed["result"]["decision"] = (
            "HOLD"
        )

        self.assertIsNone(
            self.create()
        )

        self.assertEqual(
            self.requests(), []
        )

    def test_t103_invalid_evidence_creates_no_approval(self):

        self.processed["result"][
            "evidence_validation"
        ]["valid"] = False

        self.assertIsNone(
            self.create()
        )

        self.assertEqual(
            self.requests(), []
        )

    def test_t104_missing_schedule_creates_no_approval(self):

        self.processed["result"]["schedule"] = None

        self.assertIsNone(
            self.create()
        )

    def test_t105_infeasible_required_tasks_blocked(self):

        self.processed["result"]["schedule"][
            "required_tasks_feasible"
        ] = False

        self.assertIsNone(
            self.create()
        )

    def test_t106_duplicate_approval_prevented(self):

        first = self.create()

        self.processed["event"]["event_id"] = (
            "event-002"
        )

        second = self.create()

        self.assertEqual(
            first.approval_id,
            second.approval_id,
        )

        self.assertEqual(
            len(self.requests()),
            1,
        )

    def test_t107_schedule_tampering_blocked(self):

        self.processed["result"]["schedule"][
            "scheduled_tasks"
        ][0]["segments"][0]["end"] = (
            "2026-12-15T23:59:00+09:00"
        )

        with self.assertRaises(ApprovalError):

            self.create()

        self.assertEqual(
            self.requests(), []
        )

    def test_t108_changed_context_blocked(self):

        changed = {
            **self.context,
            "fingerprint": "changed-context",
        }

        with patch(
            "backend.services.approval_coordinator.read_user_context",
            return_value=changed,
        ):

            with self.assertRaises(ApprovalError):

                self.create()

        self.assertEqual(
            self.requests(), []
        )

    def test_t109_proposal_does_not_execute(self):

        proposal = self.create()

        self.assertIsNone(
            proposal.executed_at
        )

        self.assertIsNone(
            proposal.execution_result
        )

        self.assertEqual(
            self.executor.list_calendar_events(
                "developer-001"
            ),
            [],
        )

    def test_t110_changed_opportunity_blocked(self):

        self.processed["event"]["fingerprint"] = (
            "stale-opportunity"
        )

        with self.assertRaises(ApprovalError):

            self.create()

        self.assertEqual(
            self.requests(), []
        )

    def test_t111_pipeline_attaches_approval(self):

        processor = Mock()

        processor.process.return_value = (
            copy.deepcopy(self.processed)
        )

        result = self.coordinator.process(
            processor,
            "hackathon-001",
        )

        processor.process.assert_called_once_with(
            "hackathon-001"
        )

        self.assertIsNotNone(
            result["approval_request"]
        )

        self.assertEqual(
            result["approval_request"]["status"],
            "PENDING_APPROVAL",
        )

        self.assertFalse(
            result["external_action_executed"]
        )

        self.assertIsNone(
            result["approval_error"]
        )


if __name__ == "__main__":

    unittest.main()
