import hashlib
import json

from pathlib import Path

from backend.services.application_history import get_application
from backend.services.calendar_service import read_calendar
from backend.services.scheduler import read_task_estimates


PROJECT_ROOT = Path(__file__).resolve().parents[2]

USER_PROFILES_DIR = (
    PROJECT_ROOT / "fixtures" / "user_profiles"
)


def read_user_context(
    opportunity_id: str,
) -> dict:

    profile_path = (
        USER_PROFILES_DIR / "developer.json"
    )

    try:
        profile = json.loads(
            profile_path.read_text(encoding="utf-8")
        )

        if profile.get("user_id") != "developer-001":
            raise ValueError("Invalid user ID")

        application = get_application(
            opportunity_id=opportunity_id,
            user_id="developer-001",
        )

        if application.get("available") is not True:
            raise ValueError(
                "Application history unavailable"
            )

        calendar = read_calendar("developer-001")

        if calendar.get("available") is not True:
            raise ValueError("Calendar unavailable")

        context = {
            "user_profile": profile,
            "application_history": application["data"],
            "calendar": calendar["data"],
            "task_estimates": read_task_estimates(
                opportunity_id
            ),
        }

        serialized = json.dumps(
            context,
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
        )

        context_hash = hashlib.sha256(
            serialized.encode("utf-8")
        ).hexdigest()

        return {
            "available": True,
            "source_id": "user_context",
            "fingerprint": context_hash,
            "data": context,
        }

    except (OSError, ValueError, KeyError, TypeError):

        return {
            "available": False,
            "source_id": "user_context",
            "fingerprint": None,
            "data": None,
            "reason": "User context unavailable.",
        }
