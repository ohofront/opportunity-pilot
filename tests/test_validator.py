import unittest

from backend.engine.validator import (
    normalize_source_id,
    validate_evidence,
)


class EvidenceValidatorTests(unittest.TestCase):

    def test_t39_source_normalization(self):

        self.assertEqual(
            normalize_source_id("user_id"),
            "user_profile",
        )

        self.assertEqual(
            normalize_source_id("opportunity_id"),
            "opportunity",
        )

        self.assertEqual(
            normalize_source_id(
                "read_personalized_schedule"
            ),
            "schedule",
        )

    def test_t40_valid_evidence(self):

        result = validate_evidence(
            evidence=[
                {
                    "source_id": "user_profile",
                    "fact": "Frontend Developer",
                },
                {
                    "source_id": "calendar",
                    "fact": "9 available hours",
                },
            ],
            tool_calls=[
                "read_user_profile",
                "read_calendar_availability",
            ],
            required_sources=[
                "user_profile",
                "calendar",
            ],
        )

        self.assertTrue(result["valid"])
        self.assertEqual(
            len(result["evidence"]),
            2,
        )

    def test_t41_unknown_source(self):

        result = validate_evidence(
            evidence=[
                {
                    "source_id": "unknown_source",
                    "fact": "Unverified information",
                },
            ],
            tool_calls=[],
        )

        self.assertFalse(result["valid"])

    def test_t42_uncalled_tool(self):

        result = validate_evidence(
            evidence=[
                {
                    "source_id": "calendar",
                    "fact": "9 available hours",
                },
            ],
            tool_calls=[
                "read_user_profile",
            ],
        )

        self.assertFalse(result["valid"])

    def test_t43_missing_required_source(self):

        result = validate_evidence(
            evidence=[
                {
                    "source_id": "user_profile",
                    "fact": "Frontend Developer",
                },
            ],
            tool_calls=[
                "read_user_profile",
                "read_opportunity",
            ],
            required_sources=[
                "user_profile",
                "opportunity",
            ],
        )

        self.assertFalse(result["valid"])

        self.assertIn(
            "opportunity",
            result["missing_sources"],
        )

    def test_t44_empty_fact(self):

        result = validate_evidence(
            evidence=[
                {
                    "source_id": "calendar",
                    "fact": " ",
                },
            ],
            tool_calls=[
                "read_calendar_availability",
            ],
        )

        self.assertFalse(result["valid"])

    def test_t45_duplicate_evidence(self):

        item = {
            "source_id": "calendar",
            "fact": "9 available hours",
        }

        result = validate_evidence(
            evidence=[item, item],
            tool_calls=[
                "read_calendar_availability",
            ],
        )

        self.assertTrue(result["valid"])

        self.assertEqual(
            len(result["evidence"]),
            1,
        )

    def test_t46_alias_evidence(self):

        result = validate_evidence(
            evidence=[
                {
                    "source_id": "user_id",
                    "fact": "Frontend Developer",
                },
                {
                    "source_id": "opportunity_id",
                    "fact": "Online hackathon",
                },
            ],
            tool_calls=[
                "read_user_profile",
                "read_opportunity",
            ],
            required_sources=[
                "user_profile",
                "opportunity",
            ],
        )

        self.assertTrue(result["valid"])

        self.assertEqual(
            result["verified_sources"],
            ["opportunity", "user_profile"],
        )

    def test_t47_missing_schedule_evidence(self):

        result = validate_evidence(
            evidence=[
                {
                    "source_id": "calendar",
                    "fact": "9 available hours",
                },
            ],
            tool_calls=[
                "read_calendar_availability",
                "read_personalized_schedule",
            ],
            required_sources=[
                "calendar",
                "schedule",
            ],
        )

        self.assertFalse(result["valid"])

        self.assertIn(
            "schedule",
            result["missing_sources"],
        )


if __name__ == "__main__":
    unittest.main()
