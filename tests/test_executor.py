import json
import unittest

from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from backend.engine.approval import (
    ActionType,
    ApprovalError,
    ApprovalStatus,
    create_action_proposal,
)

from backend.engine.ledger import (
    EventLedger,
    fingerprint,
)

from backend.engine.executor import ActionExecutor

from backend.services.approval_store import ApprovalStore
from backend.services.approval_service import ApprovalService
from backend.services.user_context import read_user_context


NOW = datetime.fromisoformat(
    "2026-12-14T20:00:00+09:00"
)


class ActionExecutorTests(unittest.TestCase):

    def setUp(self):

        self.temp_dir = TemporaryDirectory()

        self.addCleanup(
            self.temp_dir.cleanup
        )

        self.ledger = EventLedger(
            db_path=(
                Path(self.temp_dir.name)
                / "executor-test.db"
            )
        )

        self.store = ApprovalStore(
            ledger=self.ledger
        )

        self.service = ApprovalService(
            store=self.store
        )

        self.executor = ActionExecutor(
            store=self.store
        )

        # Fixed replay clock for reproducible tests.
        for target in [
            "backend.engine.approval.utc_now",
            "backend.services.approval_store.utc_now",
            "backend.services.approval_service.utc_now",
            "backend.engine.executor.utc_now",
        ]:

            self.enterContext(
                patch(
                    target,
                    return_value=NOW,
                )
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

        self.proposal = self.make_proposal()

    def make_proposal(
        self,
        events=None,
        event_id="event-001",
        context_hash=None,
        opportunity_hash=None,
    ):

        if events is None:

            events = [
                {
                    "title": "Personalization workflow",
                    "start": "2026-12-15T20:00:00+09:00",
                    "end": "2026-12-15T21:30:00+09:00",
                }
            ]

        proposal = create_action_proposal(
            user_id="developer-001",
            opportunity_id="hackathon-001",
            event_id=event_id,
            action_type=ActionType.CREATE_CALENDAR_EVENTS,
            title="Preparation schedule",
            description="Simulated calendar registration",
            payload={
                "events": events,
                "deadline": self.opportunity["deadline"],
                "opportunity_fingerprint": (
                    opportunity_hash
                    if opportunity_hash is not None
                    else fingerprint(self.opportunity)
                ),
            },
            context_fingerprint=(
                context_hash
                if context_hash is not None
                else self.context["fingerprint"]
            ),
        )

        return self.store.create(
            proposal
        )

    def approve(self, proposal=None):

        proposal = proposal or self.proposal

        return self.service.approve(
            approval_id=proposal.approval_id,
            user_id=proposal.user_id,
            expected_payload_hash=proposal.payload_hash,
        )

    def execute(self, proposal=None):

        proposal = proposal or self.proposal

        return self.executor.execute(
            approval_id=proposal.approval_id,
            user_id=proposal.user_id,
        )

    def calendar_events(self):

        return self.executor.list_calendar_events(
            "developer-001"
        )

    def test_t85_execution_without_approval_blocked(self):

        with self.assertRaises(ApprovalError):

            self.execute()

        self.assertEqual(
            self.calendar_events(),
            [],
        )

        audit = self.store.get_audit(
            self.proposal.approval_id
        )

        self.assertEqual(
            audit[-1]["event_type"],
            "EXECUTION_BLOCKED",
        )

    def test_t86_approved_action_executes(self):

        self.approve()

        result = self.execute()

        self.assertEqual(
            result.status,
            ApprovalStatus.EXECUTED,
        )

        self.assertIsNotNone(
            result.executed_at
        )

        self.assertTrue(
            result.execution_result[
                "simulated_action_executed"
            ]
        )

        self.assertFalse(
            result.execution_result[
                "external_action_executed"
            ]
        )

        self.assertEqual(
            len(self.calendar_events()),
            1,
        )

    def test_t87_rejected_action_blocked(self):

        self.service.reject(
            approval_id=self.proposal.approval_id,
            user_id=self.proposal.user_id,
        )

        with self.assertRaises(ApprovalError):

            self.execute()

        self.assertEqual(
            self.calendar_events(),
            [],
        )

    def test_t88_cancelled_action_blocked(self):

        self.approve()

        self.service.cancel(
            approval_id=self.proposal.approval_id,
            user_id=self.proposal.user_id,
        )

        with self.assertRaises(ApprovalError):

            self.execute()

        self.assertEqual(
            self.calendar_events(),
            [],
        )

    def test_t89_expired_approval_blocked(self):

        self.approve()

        future = (
            self.proposal.expires_at
            + timedelta(seconds=1)
        )

        with patch(
            "backend.services.approval_service.utc_now",
            return_value=future,
        ), patch(
            "backend.engine.executor.utc_now",
            return_value=future,
        ):

            with self.assertRaises(ApprovalError):

                self.execute()

        stored = self.store.get(
            self.proposal.approval_id
        )

        self.assertEqual(
            stored.status,
            ApprovalStatus.EXPIRED,
        )

        self.assertEqual(
            self.calendar_events(),
            [],
        )

    def test_t90_other_user_execution_blocked(self):

        self.approve()

        with self.assertRaises(ApprovalError):

            self.executor.execute(
                approval_id=self.proposal.approval_id,
                user_id="another-user",
            )

        self.assertEqual(
            self.calendar_events(),
            [],
        )

    def test_t91_duplicate_execution_blocked(self):

        self.approve()

        self.execute()

        with self.assertRaises(ApprovalError):

            self.execute()

        self.assertEqual(
            len(self.calendar_events()),
            1,
        )

    def test_t92_changed_context_blocks_execution(self):

        self.approve()

        changed_context = {
            **self.context,
            "fingerprint": "changed-context",
        }

        with patch(
            "backend.engine.executor.read_user_context",
            return_value=changed_context,
        ):

            with self.assertRaises(ApprovalError):

                self.execute()

        self.assertEqual(
            self.calendar_events(),
            [],
        )

    def test_t93_payload_tampering_blocked(self):

        self.approve()

        stored = self.store.get(
            self.proposal.approval_id
        )

        stored.payload["events"][0]["title"] = (
            "Unauthorized modified event"
        )

        with self.ledger.connect() as conn:

            conn.execute(
                """
                UPDATE approval_requests
                SET proposal = ?
                WHERE approval_id = ?
                """,
                (
                    stored.model_dump_json(),
                    stored.approval_id,
                ),
            )

        with self.assertRaises(ApprovalError):

            self.execute()

        self.assertEqual(
            self.calendar_events(),
            [],
        )

    def test_t94_overlapping_events_blocked(self):

        proposal = self.make_proposal(
            events=[
                {
                    "title": "Task A",
                    "start": "2026-12-15T20:00:00+09:00",
                    "end": "2026-12-15T21:30:00+09:00",
                },
                {
                    "title": "Task B",
                    "start": "2026-12-15T21:00:00+09:00",
                    "end": "2026-12-15T22:00:00+09:00",
                },
            ]
        )

        self.approve(proposal)

        with self.assertRaises(ApprovalError):

            self.execute(proposal)

        self.assertEqual(
            self.calendar_events(),
            [],
        )

    def test_t95_execution_failure_rolls_back(self):

        self.approve()

        original_audit = self.store._audit

        def fail_completion(*args, **kwargs):

            if kwargs.get("event_type") == (
                "EXECUTION_COMPLETED"
            ):

                raise RuntimeError(
                    "Simulated audit failure"
                )

            return original_audit(
                *args,
                **kwargs,
            )

        with patch.object(
            self.store,
            "_audit",
            side_effect=fail_completion,
        ):

            with self.assertRaises(RuntimeError):

                self.execute()

        stored = self.store.get(
            self.proposal.approval_id
        )

        self.assertEqual(
            stored.status,
            ApprovalStatus.APPROVED,
        )

        self.assertEqual(
            self.calendar_events(),
            [],
        )

    def test_t96_existing_calendar_conflict_blocked(self):

        self.approve()

        self.execute()

        second = self.make_proposal(
            event_id="event-002",
            events=[
                {
                    "title": "Overlapping new task",
                    "start": "2026-12-15T21:00:00+09:00",
                    "end": "2026-12-15T22:00:00+09:00",
                },
            ],
        )

        self.approve(second)

        with self.assertRaises(ApprovalError):

            self.execute(second)

        self.assertEqual(
            len(self.calendar_events()),
            1,
        )

    def test_t97_changed_opportunity_blocked(self):

        proposal = self.make_proposal(
            opportunity_hash="stale-opportunity-hash",
        )

        self.approve(proposal)

        with self.assertRaises(ApprovalError):

            self.execute(proposal)

        self.assertEqual(
            self.calendar_events(),
            [],
        )

    def test_t98_busy_time_execution_blocked(self):

        proposal = self.make_proposal(
            events=[
                {
                    "title": "Conflicting task",
                    "start": "2026-12-16T21:00:00+09:00",
                    "end": "2026-12-16T22:00:00+09:00",
                }
            ]
        )

        self.approve(proposal)

        with self.assertRaises(ApprovalError):

            self.execute(proposal)

        self.assertEqual(
            self.calendar_events(),
            [],
        )

    def test_t99_execution_audit_preserved(self):

        self.approve()

        self.execute()

        audit = self.store.get_audit(
            self.proposal.approval_id
        )

        self.assertEqual(
            [item["event_type"] for item in audit],
            [
                "APPROVAL_REQUESTED",
                "APPROVAL_APPROVED",
                "EXECUTION_STARTED",
                "EXECUTION_COMPLETED",
            ],
        )

        self.assertFalse(
            audit[-1]["details"][
                "external_action_executed"
            ]
        )


if __name__ == "__main__":

    unittest.main()
