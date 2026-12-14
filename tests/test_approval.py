import unittest

from pathlib import Path
from tempfile import TemporaryDirectory

from backend.engine.approval import (
    ActionType,
    ApprovalError,
    ApprovalStatus,
    create_action_proposal,
    verify_payload,
)

from backend.engine.ledger import EventLedger

from backend.services.approval_store import (
    ApprovalStore,
)


class ApprovalStoreTests(unittest.TestCase):

    def setUp(self):

        self.temp_dir = TemporaryDirectory()

        self.db_path = (
            Path(self.temp_dir.name)
            / "approval-test.db"
        )

        self.ledger = EventLedger(
            db_path=self.db_path
        )

        self.store = ApprovalStore(
            ledger=self.ledger
        )

    def tearDown(self):

        self.temp_dir.cleanup()

    def make_proposal(self, event_id="event-001"):

        return create_action_proposal(
            user_id="developer-001",
            opportunity_id="hackathon-001",
            event_id=event_id,
            action_type=(
                ActionType.CREATE_CALENDAR_EVENTS
            ),
            title="Hackathon preparation schedule",
            description=(
                "Register approved preparation tasks "
                "in a simulated calendar."
            ),
            payload={
                "events": [
                    {
                        "title": "Personalization workflow",
                        "start": (
                            "2026-12-15T20:00:00+09:00"
                        ),
                        "end": (
                            "2026-12-15T21:30:00+09:00"
                        ),
                    }
                ],
            },
            context_fingerprint="demo-context-v1",
        )

    def test_t61_proposal_requires_approval(self):

        proposal = self.make_proposal()

        self.assertEqual(
            proposal.status,
            ApprovalStatus.PENDING_APPROVAL,
        )

        self.assertTrue(
            proposal.simulation
        )

        self.assertIsNone(
            proposal.executed_at
        )

        self.assertTrue(
            verify_payload(proposal)
        )

        self.assertGreater(
            proposal.expires_at,
            proposal.created_at,
        )

    def test_t62_persistent_approval_request(self):

        proposal = self.make_proposal()

        saved = self.store.create(
            proposal
        )

        reopened = ApprovalStore(
            ledger=EventLedger(
                db_path=self.db_path
            )
        )

        loaded = reopened.get(
            saved.approval_id
        )

        self.assertIsNotNone(loaded)

        self.assertEqual(
            loaded.model_dump(mode="json"),
            saved.model_dump(mode="json"),
        )

    def test_t63_duplicate_request_prevention(self):

        first = self.store.create(
            self.make_proposal("event-001")
        )

        second = self.store.create(
            self.make_proposal("event-002")
        )

        self.assertEqual(
            first.approval_id,
            second.approval_id,
        )

        requests = self.store.list_requests(
            user_id="developer-001"
        )

        self.assertEqual(
            len(requests),
            1,
        )

        audit = self.store.get_audit(
            first.approval_id
        )

        self.assertEqual(
            len(audit),
            1,
        )

    def test_t64_payload_tampering_detected(self):

        proposal = self.make_proposal()

        proposal.payload["events"][0]["title"] = (
            "Modified unauthorized event"
        )

        self.assertFalse(
            verify_payload(proposal)
        )

        with self.assertRaises(ApprovalError):

            self.store.create(proposal)

    def test_t65_audit_log_created(self):

        proposal = self.store.create(
            self.make_proposal()
        )

        audit = self.store.get_audit(
            proposal.approval_id
        )

        self.assertEqual(
            len(audit),
            1,
        )

        self.assertEqual(
            audit[0]["event_type"],
            "APPROVAL_REQUESTED",
        )

        self.assertEqual(
            audit[0]["actor"],
            "system",
        )

        self.assertEqual(
            audit[0]["details"]["payload_hash"],
            proposal.payload_hash,
        )

    def test_t66_user_request_isolation(self):

        self.store.create(
            self.make_proposal()
        )

        requests = self.store.list_requests(
            user_id="another-user"
        )

        self.assertEqual(
            requests,
            [],
        )

    def test_t67_preapproved_proposal_rejected(self):

        proposal = self.make_proposal()

        proposal.status = ApprovalStatus.APPROVED

        with self.assertRaises(ApprovalError):

            self.store.create(proposal)

    def test_t68_status_filter(self):

        self.store.create(
            self.make_proposal()
        )

        pending = self.store.list_requests(
            user_id="developer-001",
            status=(
                ApprovalStatus.PENDING_APPROVAL
            ),
        )

        approved = self.store.list_requests(
            user_id="developer-001",
            status=ApprovalStatus.APPROVED,
        )

        self.assertEqual(
            len(pending),
            1,
        )

        self.assertEqual(
            approved,
            [],
        )


if __name__ == "__main__":

    unittest.main()
