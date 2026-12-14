import json
import re

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]

APPLICATION_HISTORY_DIR = (
    PROJECT_ROOT
    / "fixtures"
    / "application_history"
)


def read_application_history(
    user_id: str = "developer-001",
) -> dict:

    if not re.fullmatch(
        r"[a-zA-Z0-9_-]+",
        user_id,
    ):
        return {
            "available": False,
            "reason": "Invalid user ID.",
        }

    path = (
        APPLICATION_HISTORY_DIR
        / f"{user_id}.json"
    )

    if not path.is_file():
        return {
            "available": False,
            "reason": "Application history not found.",
        }

    try:
        data = json.loads(
            path.read_text(encoding="utf-8")
        )

        if data["user_id"] != user_id:
            raise ValueError("User ID mismatch")

        if not isinstance(data["applications"], list):
            raise ValueError("Invalid applications")

        return {
            "available": True,
            "source_id": "application_history",
            "data": data,
        }

    except (OSError, ValueError, KeyError, TypeError):
        return {
            "available": False,
            "reason": "Invalid application history.",
        }


def get_application(
    opportunity_id: str,
    user_id: str = "developer-001",
) -> dict:

    history = read_application_history(user_id)

    if not history["available"]:
        return history

    for application in history["data"]["applications"]:

        if application.get("opportunity_id") == opportunity_id:

            return {
                "available": True,
                "source_id": "application_history",
                "found": True,
                "data": application,
            }

    return {
        "available": True,
        "source_id": "application_history",
        "found": False,
        "data": {
            "opportunity_id": opportunity_id,
            "status": "NOT_APPLIED",
            "registration_completed": False,
            "completed_tasks": [],
            "pending_tasks": [],
        },
    }
