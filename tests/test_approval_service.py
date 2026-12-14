import unittest

from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from backend.engine.approval import (
    ActionType,
    ApprovalError,
    ApprovalStatus,
    create_action_proposal,
)

from backend.engine.ledger import EventLedger

from backend.services.approval_store import (
    ApprovalStore,
)

from backend.services.approval_service import (
    ApprovalService,
)


class ApprovalServiceTests(unittest.TestCase):

    def setUp(self):

        self.temp_dir = TemporaryDirectory()

        self.ledger = EventLedger(
            db_path=(
                Path(self.temp_dir.name)
                / "approval-service-test.db"
            )
        )

        self.store = ApprovalStore(
            ledger=self.ledger
        )

        self.service = ApprovalService(
            store=self.store
        )

        self.proposal = self.store.create(
            create_action_proposal(
                user_id="developer-001",
                opportunity_id="hackathon-001",
                event_id="event-001",
                action_type=(
                    ActionType.CREATE_CALENDAR_EVENTS
                ),
                title="Preparation schedule",
                description="Simulated calendar registration",
                payload={
                    "events": [
                        {
                            "title": "Project preparation",
                            "start": (
                                "2026-12-15T20:00:00+09:00"
                            ),
                            "end": (
                                "2026-12-15T21:00:00+09:00"
                            ),
                        }
                    ],
                },
                context_fingerprint="demo-context-v1",
            )
        )

    def tearDown(self):

        self.temp_dir.cleanup()

    def approve(self):

        return self.service.approve(
            approval_id=self.proposal.approval_id,
            user_id=self.proposal.user_id,
            expected_payload_hash=(
                self.proposal.payload_hash
            ),
        )

    def reject(self):

        return self.service.reject(
            approval_id=self.proposal.approval_id,
            user_id=self.proposal.user_id,
            reason="Not needed.",
        )

    def test_t73_user_approval(self):

        approved = self.approve()

        self.assertEqual(
            approved.status,
            ApprovalStatus.APPROVED,
        )

        self.assertIsNotNone(
            approved.decided_at
        )

        self.assertIsNone(
            approved.executed_at
        )

        stored = self.store.get(
            approved.approval_id
        )

        self.assertEqual(
            stored.status,
            ApprovalStatus.APPROVED,
        )

    def test_t74_user_rejection(self):

        rejected = self.reject()

        self.assertEqual(
            rejected.status,
            ApprovalStatus.REJECTED,
        )

        self.assertEqual(
            rejected.decision_reason,
            "Not needed.",
        )

        self.assertIsNone(
            rejected.executed_at
        )

    def test_t75_rejected_request_cannot_be_approved(self):

        self.reject()

        with self.assertRaises(ApprovalError):

            self.approve()

        stored = self.store.get(
            self.proposal.approval_id
        )

        self.assertEqual(
            stored.status,
            ApprovalStatus.REJECTED,
        )

    def test_t76_duplicate_approval_blocked(self):

        self.approve()

        with self.assertRaises(ApprovalError):

            self.approve()

        audit = self.store.get_audit(
            self.proposal.approval_id
        )

        approved_events = [
            item
            for item in audit
            if item["event_type"]
            == "APPROVAL_APPROVED"
        ]

        self.assertEqual(
            len(approved_events),
            1,
        )

    def test_t77_other_user_cannot_approve(self):

        with self.assertRaises(ApprovalError):

            self.service.approve(
                approval_id=self.proposal.approval_id,
                user_id="another-user",
                expected_payload_hash=(
                    self.proposal.payload_hash
                ),
            )

        stored = self.store.get(
            self.proposal.approval_id
        )

        self.assertEqual(
            stored.status,
            ApprovalStatus.PENDING_APPROVAL,
        )

    def test_t78_payload_hash_mismatch_blocked(self):

        with self.assertRaises(ApprovalError):

            self.service.approve(
                approval_id=self.proposal.approval_id,
                user_id=self.proposal.user_id,
                expected_payload_hash="invalid-hash",
            )

        stored = self.store.get(
            self.proposal.approval_id
        )

        self.assertEqual(
            stored.status,
            ApprovalStatus.PENDING_APPROVAL,
        )

    def test_t79_expired_request_cannot_be_approved(self):

        future = (
            self.proposal.expires_at
            + timedelta(seconds=1)
        )

        with patch(
            "backend.services.approval_service.utc_now",
            return_value=future,
        ):

            expired = self.approve()

        self.assertEqual(
            expired.status,
            ApprovalStatus.EXPIRED,
        )

        stored = self.store.get(
            self.proposal.approval_id
        )

        self.assertEqual(
            stored.status,
            ApprovalStatus.EXPIRED,
        )

    def test_t80_approval_audit_preserved(self):

        approved = self.approve()

        audit = self.store.get_audit(
            approved.approval_id
        )

        self.assertEqual(
            [item["event_type"] for item in audit],
            [
                "APPROVAL_REQUESTED",
                "APPROVAL_APPROVED",
            ],
        )

        self.assertEqual(
            audit[-1]["actor"],
            "developer-001",
        )

        self.assertEqual(
            audit[-1]["details"]["from_status"],
            "PENDING_APPROVAL",
        )

        self.assertEqual(
            audit[-1]["details"]["to_status"],
            "APPROVED",
        )

    def test_t81_approved_request_can_be_cancelled(self):

        self.approve()

        cancelled = self.service.cancel(
            approval_id=self.proposal.approval_id,
            user_id=self.proposal.user_id,
            reason="Schedule no longer needed.",
        )

        self.assertEqual(
            cancelled.status,
            ApprovalStatus.CANCELLED,
        )

        self.assertIsNone(
            cancelled.executed_at
        )

        with self.assertRaises(ApprovalError):

            self.approve()

    def test_t82_approved_request_can_expire(self):

        self.approve()

        future = (
            self.proposal.expires_at
            + timedelta(seconds=1)
        )

        with patch(
            "backend.services.approval_service.utc_now",
            return_value=future,
        ):

            expired = self.service.refresh_status(
                approval_id=self.proposal.approval_id,
                user_id=self.proposal.user_id,
            )

        self.assertEqual(
            expired.status,
            ApprovalStatus.EXPIRED,
        )

        self.assertIsNone(
            expired.executed_at
        )

    def test_t83_other_user_cannot_reject(self):

        with self.assertRaises(ApprovalError):

            self.service.reject(
                approval_id=self.proposal.approval_id,
                user_id="another-user",
            )

        stored = self.store.get(
            self.proposal.approval_id
        )

        self.assertEqual(
            stored.status,
            ApprovalStatus.PENDING_APPROVAL,
        )

    def test_t84_failed_audit_rolls_back_approval(self):

        with patch.object(
            self.store,
            "_audit",
            side_effect=RuntimeError(
                "Simulated audit failure"
            ),
        ):

            with self.assertRaises(RuntimeError):

                self.approve()

        stored = self.store.get(
            self.proposal.approval_id
        )

        self.assertEqual(
            stored.status,
            ApprovalStatus.PENDING_APPROVAL,
        )

        audit = self.store.get_audit(
            self.proposal.approval_id
        )

        self.assertEqual(
            len(audit),
            1,
        )


if __name__ == "__main__":

    unittest.main()
