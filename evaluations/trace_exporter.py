import json

from pathlib import Path


def read_json(path):

    return json.loads(
        path.read_text(encoding="utf-8")
    )


def write_json(path, data):

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    path.write_text(
        json.dumps(
            data,
            ensure_ascii=False,
            indent=2,
        ) + "\n",
        encoding="utf-8",
    )


def export_submission_traces(
    workspace,
    output_dir,
    results,
):

    workspace = Path(workspace)

    output_dir = Path(output_dir)

    trace_dir = workspace / "traces"

    output_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    agent_traces = {}

    for path in trace_dir.glob("*.json"):

        try:

            trace = read_json(path)

        except (OSError, ValueError, TypeError):

            continue

        if not isinstance(trace, dict):
            continue

        event = trace.get("event")

        if not isinstance(event, dict):
            continue

        event_id = event.get("event_id")

        if not event_id:
            continue

        if "run_id" in trace:

            agent_traces[event_id] = trace

    exported = []

    for case in results:

        if case.get("status") != "PASS":
            continue

        case_id = case["id"]

        event_id = case.get("event_id")

        if not event_id:
            continue

        event_path = (
            trace_dir / f"event-{event_id}.json"
        )

        if not event_path.is_file():
            continue

        event_trace = read_json(event_path)

        event = event_trace.get("event", {})

        decision = event_trace.get("result", {})

        if event.get("event_id") != event_id:
            continue

        if decision.get("decision") != (
            case.get("actual_decision")
        ):
            continue

        if event_trace.get(
            "external_action_executed"
        ) is not False:
            continue

        agent_trace = agent_traces.get(
            event_id, {}
        )

        schedule = decision.get("schedule")

        schedule_summary = None

        if isinstance(schedule, dict):

            schedule_summary = {
                key: schedule.get(key)
                for key in [
                    "total_available_hours",
                    "total_estimated_hours",
                    "required_hours",
                    "scheduled_hours",
                    "remaining_hours",
                    "required_tasks_feasible",
                    "all_tasks_feasible",
                ]
            }

        validation = (
            decision.get("evidence_validation")
            or {}
        )

        trace = {
            "schema_version": 1,
            "trace_type": "sanitized_event_trace",
            "case_id": case_id,
            "case_name": case["name"],
            "event_id": event_id,
            "agent_run_id": agent_trace.get("run_id"),
            "timestamp": event_trace.get("timestamp"),
            "simulation": True,
            "event": {
                key: event.get(key)
                for key in [
                    "opportunity_id",
                    "event_type",
                    "version",
                    "received_at",
                    "opportunity_changed",
                    "user_context_changed",
                ]
            },
            "decision": {
                "expected": case["expected_decision"],
                "actual": decision.get("decision"),
                "llm_called": decision.get("llm_called"),
                "eligible": decision.get("eligible"),
                "relevance_score": decision.get(
                    "relevance_score"
                ),
                "reason": decision.get("reason"),
                "change_summary": decision.get(
                    "change_summary"
                ),
                "requires_approval": decision.get(
                    "requires_approval"
                ),
                "next_steps_count": len(
                    decision.get("next_steps") or []
                ),
                "schedule_summary": schedule_summary,
            },
            "tool_calls": agent_trace.get(
                "tool_calls", []
            ),
            "evidence_validation": {
                key: validation.get(key)
                for key in [
                    "valid",
                    "verified_sources",
                    "missing_sources",
                    "enriched_sources",
                    "decision_policy",
                    "decision_before_cosmetic_policy",
                    "errors",
                    "skipped",
                ]
            },
            "evaluation": {
                "status": case["status"],
                "duration_seconds": case.get(
                    "duration_seconds"
                ),
                "fault_injection_count": case.get(
                    "fault_injection_count", 0
                ),
                "external_action_executed": False,
            },
        }

        filename = f"{case_id}_trace.json"

        write_json(
            output_dir / filename,
            trace,
        )

        exported.append({
            "case_id": case_id,
            "name": case["name"],
            "decision": decision.get("decision"),
            "llm_called": decision.get("llm_called"),
            "filename": filename,
            "event_id": event_id,
        })

    index = {
        "schema_version": 1,
        "project": "OpportunityPilot",
        "execution_mode": "SIMULATION",
        "trace_count": len(exported),
        "traces": exported,
        "limitations": [
            "Sanitized exports from synthetic replay events.",
            "Raw user profiles and tool responses are omitted.",
            "Fault-injection traces are explicitly labeled.",
            "No real external calendar actions were executed.",
            "Manual privacy review is required before publication.",
        ],
    }

    write_json(
        output_dir / "index.json",
        index,
    )

    print(
        f"\nExported submission traces: {len(exported)}"
    )

    return index
