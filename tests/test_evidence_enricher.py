import copy
import json
import unittest

from types import SimpleNamespace

from backend.engine.evidence_enricher import (
    collect_update_evidence,
    enrich_evidence,
    is_cosmetic_description_update,
)

from backend.engine.validator import validate_evidence


class EvidenceEnricherTests(unittest.TestCase):

    def setUp(self):

        self.opportunity_id = "hackathon-001"

        self.previous = {
            "opportunity_id": self.opportunity_id,
            "version": 4,
            "deadline": "2026-12-18T20:00:00+09:00",
            "description": "Personal AI agent",
            "status": "open",
            "deliverables": [
                "Project document",
                "Demo video",
            ],
        }

        self.current = {
            **self.previous,
            "version": 5,
            "deadline": "2026-12-18T19:30:00+09:00",
        }

        self.event = {
            "event_type": "OPPORTUNITY_UPDATED",
            "opportunity_id": self.opportunity_id,
            "previous_opportunity": self.previous,
            "user_context_changed": False,
            "changes": [
                {
                    "field": "deadline",
                    "before": self.previous["deadline"],
                    "after": self.current["deadline"],
                }
            ],
        }

        self.required = {
            "previous_opportunity",
            "event_changes",
        }

        self.messages = [
            self.message(
                "read_previous_opportunity",
                {
                    "available": True,
                    "source_id": "previous_opportunity",
                    "data": self.previous,
                },
            ),
            self.message(
                "read_event_changes",
                {
                    "source_id": "event_changes",
                    "event_type": "OPPORTUNITY_UPDATED",
                    "changes": self.event["changes"],
                },
            ),
            self.message(
                "read_opportunity",
                self.current,
            ),
        ]

    def message(
        self,
        name,
        payload,
        status="success",
    ):

        return SimpleNamespace(
            name=name,
            content=json.dumps(
                payload,
                ensure_ascii=False,
            ),
            status=status,
        )

    def collect(self, messages=None):

        return collect_update_evidence(
            tool_messages=(
                self.messages
                if messages is None
                else messages
            ),
            event=self.event,
            opportunity_id=self.opportunity_id,
        )

    def enrich(
        self,
        evidence=None,
        messages=None,
    ):

        grounded = self.collect(messages)

        return enrich_evidence(
            evidence=(
                [] if evidence is None
                else evidence
            ),
            grounded=grounded,
            required_sources=self.required,
        )

    def cosmetic_fixture(self):

        current = copy.deepcopy(
            self.previous
        )

        current["version"] += 1

        current["description"] += " "

        event = copy.deepcopy(
            self.event
        )

        event["changes"] = [
            {
                "field": "description",
                "before": self.previous["description"],
                "after": current["description"],
            }
        ]

        messages = [
            self.messages[0],
            self.message(
                "read_event_changes",
                {
                    "source_id": "event_changes",
                    "event_type": "OPPORTUNITY_UPDATED",
                    "changes": event["changes"],
                },
            ),
            self.message(
                "read_opportunity",
                current,
            ),
        ]

        return current, event, messages

    def test_t166_previous_evidence_enriched(self):

        evidence, added = self.enrich()

        self.assertIn(
            "previous_opportunity",
            added,
        )

        previous = next(
            item for item in evidence
            if item["source_id"]
            == "previous_opportunity"
        )

        self.assertIn(
            self.previous["deadline"],
            previous["fact"],
        )

    def test_t167_event_changes_enriched(self):

        evidence, added = self.enrich()

        self.assertIn(
            "event_changes",
            added,
        )

        changes = next(
            item for item in evidence
            if item["source_id"]
            == "event_changes"
        )

        self.assertIn(
            self.current["deadline"],
            changes["fact"],
        )

    def test_t168_existing_evidence_preserved(self):

        existing = {
            "source_id": "previous_opportunity",
            "fact": "Original deadline verified.",
        }

        evidence, added = self.enrich(
            evidence=[existing],
        )

        self.assertIn(existing, evidence)

        self.assertEqual(
            added,
            ["event_changes"],
        )

    def test_t169_uncalled_tool_not_enriched(self):

        evidence, added = self.enrich(
            messages=[],
        )

        self.assertEqual(evidence, [])
        self.assertEqual(added, [])

    def test_t170_failed_tool_not_enriched(self):

        messages = [
            self.message(
                "read_previous_opportunity",
                {
                    "available": True,
                    "source_id": "previous_opportunity",
                    "data": self.previous,
                },
                status="error",
            )
        ]

        evidence, added = self.enrich(
            messages=messages,
        )

        self.assertEqual(evidence, [])
        self.assertEqual(added, [])

    def test_t171_unavailable_or_empty_data_not_enriched(self):

        messages = [
            self.message(
                "read_previous_opportunity",
                {
                    "available": False,
                    "data": None,
                },
            ),
            self.message(
                "read_event_changes",
                {
                    "source_id": "event_changes",
                    "event_type": "OPPORTUNITY_UPDATED",
                    "changes": [],
                },
            ),
        ]

        evidence, added = self.enrich(
            messages=messages,
        )

        self.assertEqual(evidence, [])
        self.assertEqual(added, [])

    def test_t172_unknown_source_still_rejected(self):

        evidence, _ = self.enrich(
            evidence=[
                {
                    "source_id": "fabricated_source",
                    "fact": "Unsupported evidence.",
                }
            ]
        )

        result = validate_evidence(
            evidence=evidence,
            tool_calls=[
                message.name
                for message in self.messages
            ],
            required_sources=self.required,
        )

        self.assertFalse(
            result["valid"]
        )

        self.assertIn(
            "Unknown source: fabricated_source",
            result["errors"],
        )

    def test_t173_alias_does_not_duplicate_evidence(self):

        existing = {
            "source_id": "read_previous_opportunity",
            "fact": "Previous opportunity verified.",
        }

        evidence, added = self.enrich(
            evidence=[existing]
        )

        self.assertEqual(
            added,
            ["event_changes"],
        )

        self.assertEqual(
            len(evidence),
            2,
        )

    def test_t174_snapshot_mismatch_rejected(self):

        incorrect = {
            **self.previous,
            "deadline": "2026-12-19T20:00:00+09:00",
        }

        messages = [
            self.message(
                "read_previous_opportunity",
                {
                    "available": True,
                    "source_id": "previous_opportunity",
                    "data": incorrect,
                },
            )
        ]

        grounded = self.collect(
            messages
        )

        self.assertNotIn(
            "previous_opportunity",
            grounded,
        )

    def test_t175_change_mismatch_rejected(self):

        messages = [
            self.message(
                "read_event_changes",
                {
                    "source_id": "event_changes",
                    "event_type": "OPPORTUNITY_UPDATED",
                    "changes": [
                        {
                            "field": "deadline",
                            "before": "Incorrect value",
                            "after": "Incorrect value",
                        }
                    ],
                },
            )
        ]

        grounded = self.collect(
            messages
        )

        self.assertNotIn(
            "event_changes",
            grounded,
        )

    def test_t176_whitespace_only_is_cosmetic(self):

        current, event, messages = (
            self.cosmetic_fixture()
        )

        self.assertTrue(
            is_cosmetic_description_update(
                messages,
                event,
                self.opportunity_id,
            )
        )

    def test_t177_material_change_is_not_cosmetic(self):

        self.assertFalse(
            is_cosmetic_description_update(
                self.messages,
                self.event,
                self.opportunity_id,
            )
        )

    def test_t178_context_change_prevents_cosmetic_policy(self):

        current, event, messages = (
            self.cosmetic_fixture()
        )

        event["user_context_changed"] = True

        self.assertFalse(
            is_cosmetic_description_update(
                messages,
                event,
                self.opportunity_id,
            )
        )

    def test_t179_whitespace_and_deadline_change_is_material(self):

        current, event, messages = (
            self.cosmetic_fixture()
        )

        current["deadline"] = (
            "2026-12-18T19:00:00+09:00"
        )

        event["changes"].append({
            "field": "deadline",
            "before": self.previous["deadline"],
            "after": current["deadline"],
        })

        messages[1] = self.message(
            "read_event_changes",
            {
                "source_id": "event_changes",
                "event_type": "OPPORTUNITY_UPDATED",
                "changes": event["changes"],
            },
        )

        messages[2] = self.message(
            "read_opportunity",
            current,
        )

        self.assertFalse(
            is_cosmetic_description_update(
                messages,
                event,
                self.opportunity_id,
            )
        )


if __name__ == "__main__":

    unittest.main()
