import json
import re
from pathlib import Path

from langchain_core.tools import tool


PROJECT_ROOT = Path(__file__).resolve().parents[2]
FIXTURES_DIR = PROJECT_ROOT / "fixtures"


def load_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


@tool
def read_user_profile() -> str:
    """Read the user's profile, skills, goals, preferences and constraints."""

    path = (
        FIXTURES_DIR
        / "user_profiles"
        / "developer.json"
    )

    return json.dumps(
        load_json(path),
        ensure_ascii=False,
        indent=2,
    )


@tool
def read_opportunity(opportunity_id: str) -> str:
    """Read an opportunity's source data using its unique ID."""

    if not re.fullmatch(r"[a-zA-Z0-9_-]+", opportunity_id):
        return json.dumps({
            "error": "Invalid opportunity ID"
        })

    path = (
        FIXTURES_DIR
        / "opportunities"
        / f"{opportunity_id}.json"
    )

    if not path.is_file():
        return json.dumps({
            "error": "Opportunity not found",
            "opportunity_id": opportunity_id,
        })

    return json.dumps(
        load_json(path),
        ensure_ascii=False,
        indent=2,
    )


AGENT_TOOLS = [
    read_user_profile,
    read_opportunity,
]