import json
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from backend.engine.ledger import EventLedger
from backend.engine.event_processor import EventProcessor
from backend.services.user_context import read_user_context


class UserDecisionPolicyTests(unittest.TestCase):

    def verify_status(self, status):

        opportunity_id = "hackathon-001"

        context = read_user_context(opportunity_id)

        self.assertTrue(context["available"])

        context["data"]["application_history"]["status"] = status

        agent_runner = Mock(
            side_effect=AssertionError(
                "LLM must not be called."
            )
        )

        with TemporaryDirectory() as temp_dir:

            ledger = EventLedger(
                db_path=Path(temp_dir) / "test.db"
            )

            processor = EventProcessor(
                ledger=ledger,
                agent_runner=agent_runner,
            )

            with patch(
                "backend.engine.event_processor.read_user_context",
                return_value=context,
            ), patch(
                "backend.engine.event_processor.TRACES_DIR",
                Path(temp_dir) / "traces",
            ):

                result = processor.process(
                    opportunity_id
                )

            decision = result["result"]

            self.assertEqual(
                decision["decision"],
                "SILENT",
            )

            self.assertFalse(
                decision["llm_called"]
            )

            self.assertEqual(
                decision["decision_source"],
                "deterministic_policy",
            )

            self.assertEqual(
                decision["next_steps"],
                [],
            )

            self.assertEqual(
                decision["deliverable_checklist"],
                [],
            )

            self.assertIsNone(
                decision["schedule"]
            )

            self.assertFalse(
                decision["requires_approval"]
            )

            self.assertFalse(
                result["external_action_executed"]
            )

            agent_runner.assert_not_called()

    def test_t59_rejected_without_llm(self):

        self.verify_status("REJECTED")

    def test_t60_withdrawn_without_llm(self):

        self.verify_status("WITHDRAWN")


if __name__ == "__main__":
    unittest.main()
