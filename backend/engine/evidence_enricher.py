import json

from backend.engine.validator import normalize_source_id


def read_tool_payloads(tool_messages, tool_name):

    for message in tool_messages:

        if getattr(message, "name", None) != tool_name:
            continue

        if getattr(message, "status", None) == "error":
            continue

        try:

            payload = json.loads(message.content)

        except (ValueError, TypeError, AttributeError):

            continue

        if not isinstance(payload, dict):
            continue

        if payload.get("available") is False:
            continue

        yield payload


def collect_update_evidence(
    tool_messages,
    event,
    opportunity_id,
):

    grounded = {}

    if event.get("event_type") != "OPPORTUNITY_UPDATED":

        return grounded

    # Verify the previous opportunity against the
    # event processor's stored snapshot.

    for payload in read_tool_payloads(
        tool_messages,
        "read_previous_opportunity",
    ):

        previous = payload.get("data")

        if (
            payload.get("available") is not True
            or payload.get("source_id") != "previous_opportunity"
            or not isinstance(previous, dict)
            or previous.get("opportunity_id") != opportunity_id
            or previous != event.get("previous_opportunity")
            or not previous.get("deadline")
        ):

            continue

        snapshot = {
            key: previous[key]
            for key in (
                "opportunity_id",
                "version",
                "deadline",
                "status",
                "deliverables",
                "description",
            )
            if key in previous
        }

        grounded["previous_opportunity"] = {
            "source_id": "previous_opportunity",
            "fact": (
                "이전 공고 조회 결과: "
                + json.dumps(
                    snapshot,
                    ensure_ascii=False,
                    sort_keys=True,
                )
            ),
        }

        break

    # Verify detected changes against the actual event.

    for payload in read_tool_payloads(
        tool_messages,
        "read_event_changes",
    ):

        changes = payload.get("changes")

        if (
            payload.get("source_id") != "event_changes"
            or payload.get("event_type") != "OPPORTUNITY_UPDATED"
            or not isinstance(changes, list)
            or not changes
            or not all(
                isinstance(change, dict)
                for change in changes
            )
            or changes != event.get("changes")
        ):

            continue

        grounded["event_changes"] = {
            "source_id": "event_changes",
            "fact": (
                "공고 변경 감지 결과: "
                + json.dumps(
                    changes,
                    ensure_ascii=False,
                    sort_keys=True,
                )
            ),
        }

        break

    return grounded


def enrich_evidence(
    evidence,
    grounded,
    required_sources,
):

    # Preserve existing evidence, including invalid
    # entries, so the validator can reject them.

    enriched = list(evidence)

    existing_sources = set()

    for item in evidence:

        if not isinstance(item, dict):
            continue

        source_id = item.get("source_id")

        if isinstance(source_id, str):

            existing_sources.add(
                normalize_source_id(source_id)
            )

    added_sources = []

    for source_id in sorted(required_sources):

        if source_id in existing_sources:
            continue

        if source_id not in grounded:
            continue

        enriched.append(
            dict(grounded[source_id])
        )

        existing_sources.add(source_id)

        added_sources.append(source_id)

    return enriched, added_sources


def is_cosmetic_description_update(
    tool_messages,
    event,
    opportunity_id,
):

    # This is intentionally a narrow policy.
    # It does not classify arbitrary text edits
    # as semantically equivalent.

    if (
        event.get("event_type") != "OPPORTUNITY_UPDATED"
        or event.get("user_context_changed") is True
        or event.get("user_context_changes")
    ):

        return False

    grounded = collect_update_evidence(
        tool_messages,
        event,
        opportunity_id,
    )

    if not {
        "previous_opportunity",
        "event_changes",
    }.issubset(grounded):

        return False

    previous = event.get(
        "previous_opportunity"
    )

    if not isinstance(previous, dict):

        return False

    for payload in read_tool_payloads(
        tool_messages,
        "read_opportunity",
    ):

        if "data" in payload:

            if payload.get("available") is not True:
                continue

            current = payload["data"]

        else:

            current = payload

        if not isinstance(current, dict):
            continue

        if current.get("opportunity_id") != opportunity_id:
            continue

        previous_version = previous.get("version")
        current_version = current.get("version")

        if (
            type(previous_version) is not int
            or type(current_version) is not int
            or current_version <= previous_version
        ):

            continue

        old_description = previous.get("description")
        new_description = current.get("description")

        if (
            not isinstance(old_description, str)
            or not isinstance(new_description, str)
            or old_description == new_description
        ):

            continue

        # Ignore only leading and trailing whitespace.

        if old_description.strip() != new_description.strip():

            continue

        previous_material = {
            key: value
            for key, value in previous.items()
            if key not in {"version", "description"}
        }

        current_material = {
            key: value
            for key, value in current.items()
            if key not in {"version", "description"}
        }

        if previous_material == current_material:

            return True

    return False
