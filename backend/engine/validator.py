from typing import Iterable


SOURCE_ALIASES = {
    "user_id": "user_profile",
    "read_user_profile": "user_profile",
    "opportunity_id": "opportunity",
    "read_opportunity": "opportunity",
    "read_application_history": "application_history",
    "read_previous_opportunity": "previous_opportunity",
    "read_event_changes": "event_changes",
    "read_user_context_changes": "user_context_changes",
    "read_calendar_availability": "calendar",
    "read_personalized_schedule": "schedule",
}


SOURCE_TO_TOOL = {
    "user_profile": "read_user_profile",
    "opportunity": "read_opportunity",
    "application_history": "read_application_history",
    "previous_opportunity": "read_previous_opportunity",
    "event_changes": "read_event_changes",
    "user_context_changes": "read_user_context_changes",
    "calendar": "read_calendar_availability",
    "schedule": "read_personalized_schedule",
}


def normalize_source_id(source_id: str) -> str:

    normalized = source_id.strip().lower()

    return SOURCE_ALIASES.get(
        normalized,
        normalized,
    )


def validate_evidence(
    evidence: list[dict],
    tool_calls: Iterable[str],
    required_sources: Iterable[str] = (),
) -> dict:

    executed_tools = set(tool_calls)

    normalized_evidence = []
    errors = []
    seen = set()
    verified_sources = set()

    for item in evidence:

        if not isinstance(item, dict):
            errors.append("Invalid evidence format.")
            continue

        source_id = item.get("source_id")
        fact = item.get("fact")

        if (
            not isinstance(source_id, str)
            or not source_id.strip()
        ):
            errors.append("Missing source ID.")
            continue

        if (
            not isinstance(fact, str)
            or not fact.strip()
        ):
            errors.append("Missing evidence fact.")
            continue

        source_id = normalize_source_id(source_id)

        expected_tool = SOURCE_TO_TOOL.get(
            source_id
        )

        if expected_tool is None:

            errors.append(
                f"Unknown source: {source_id}"
            )

            continue

        if expected_tool not in executed_tools:

            errors.append(
                f"Source tool not executed: {source_id}"
            )

            continue

        fact = fact.strip()

        key = (source_id, fact)

        if key in seen:
            continue

        seen.add(key)
        verified_sources.add(source_id)

        normalized_evidence.append({
            "source_id": source_id,
            "fact": fact,
        })

    required = {
        normalize_source_id(source)
        for source in required_sources
    }

    missing_sources = sorted(
        required - verified_sources
    )

    for source in missing_sources:

        errors.append(
            f"Required evidence missing: {source}"
        )

    return {
        "valid": not errors,
        "evidence": normalized_evidence,
        "errors": errors,
        "verified_sources": sorted(
            verified_sources
        ),
        "missing_sources": missing_sources,
    }
