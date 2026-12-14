import json

from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

REPORT_DIR = ROOT / "evaluations" / "reports"

BASELINE = (
    REPORT_DIR
    / "baseline"
    / "decision_benchmark_results_v1.json"
)

IMPROVED = (
    REPORT_DIR
    / "improved"
    / "decision_benchmark_results_v2.json"
)


def read_json(path):

    return json.loads(
        path.read_text(encoding="utf-8")
    )


def main():

    before = read_json(BASELINE)
    after = read_json(IMPROVED)

    before_cases = {
        case["id"]: case
        for case in before["results"]
    }

    after_cases = {
        case["id"]: case
        for case in after["results"]
    }

    if before_cases.keys() != after_cases.keys():

        raise ValueError(
            "Benchmark case IDs do not match."
        )

    if (
        before.get("replay_time")
        != after.get("replay_time")
    ):

        raise ValueError(
            "Replay times do not match."
        )

    if (
        before.get("configured_model")
        != after.get("configured_model")
    ):

        raise ValueError(
            "Configured models do not match."
        )

    fields = [
        "name",
        "mutation",
        "expected_decision",
        "expected_llm_called",
        "mode",
        "requires_baseline",
    ]

    cases = []

    for case_id in before_cases:

        old = before_cases[case_id]
        new = after_cases[case_id]

        for field in fields:

            if old.get(field) != new.get(field):

                raise ValueError(
                    f"Case configuration changed: "
                    f"{case_id}/{field}"
                )

        cases.append({
            "id": case_id,
            "name": old["name"],
            "expected_decision": old["expected_decision"],
            "before_decision": old["actual_decision"],
            "after_decision": new["actual_decision"],
            "before_status": old["status"],
            "after_status": new["status"],
            "resolved": (
                old["status"] != "PASS"
                and new["status"] == "PASS"
            ),
            "regression": (
                old["status"] == "PASS"
                and new["status"] != "PASS"
            ),
        })

    before_metrics = before["metrics"]
    after_metrics = after["metrics"]

    def comparison(old, new):

        return {
            "before": old,
            "after": new,
            "improvement_percentage_points": round(
                new - old,
                2,
            ),
        }

    metrics = {
        "scenario_pass_rate": comparison(
            before_metrics["scenario_pass_rate"],
            after_metrics["scenario_pass_rate"],
        ),
        "decision_match_rate": comparison(
            before_metrics["decision_match_rate"],
            after_metrics["decision_match_rate"],
        ),
        "live_agent_case_pass_rate": comparison(
            before_metrics["live_agent_cases"]["pass_rate"],
            after_metrics["live_agent_cases"]["pass_rate"],
        ),
        "deterministic_policy_pass_rate": comparison(
            before_metrics["deterministic_policy_cases"]["pass_rate"],
            after_metrics["deterministic_policy_cases"]["pass_rate"],
        ),
        "fault_injection_pass_rate": comparison(
            before_metrics["fault_injection_cases"]["pass_rate"],
            after_metrics["fault_injection_cases"]["pass_rate"],
        ),
        "no_agent_event_rate": comparison(
            before_metrics["no_agent_event_rate"],
            after_metrics["no_agent_event_rate"],
        ),
    }

    resolved = [
        case["id"]
        for case in cases
        if case["resolved"]
    ]

    regressions = [
        case["id"]
        for case in cases
        if case["regression"]
    ]

    report = {
        "schema_version": 1,
        "project": "OpportunityPilot",
        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "comparison": {
            "before_commit": before.get("git_commit"),
            "after_commit": after.get("git_commit"),
            "before_git_dirty": before.get("git_dirty"),
            "after_git_dirty": after.get("git_dirty"),
            "replay_time": after.get("replay_time"),
            "configured_model": after.get("configured_model"),
            "scenario_count": len(cases),
            "resolved_cases": resolved,
            "regression_cases": regressions,
        },
        "metrics": metrics,
        "cases": cases,
        "limitations": [
            "Predefined synthetic scenarios.",
            "Single observed run per version.",
            "Not a general model accuracy estimate.",
            "Live-agent cases include deterministic post-validation policies.",
            "No-agent event rate is not token or monetary cost savings.",
            "Dirty working trees do not uniquely identify source versions.",
        ],
    }

    json_path = (
        REPORT_DIR
        / "benchmark_comparison.json"
    )

    json_path.write_text(
        json.dumps(
            report,
            ensure_ascii=False,
            indent=2,
        ) + "\n",
        encoding="utf-8",
    )

    lines = [
        "# OpportunityPilot Before & After",
        "",
        "## Improvement Summary",
        "",
        f"- Scenarios: {len(cases)}",
        f"- Resolved cases: {', '.join(resolved) or 'None'}",
        f"- Regression cases: {', '.join(regressions) or 'None'}",
        "",
        "## Quantitative Results",
        "",
    ]

    for name, metric in metrics.items():

        lines.append(
            f"- {name}: "
            f"{metric['before']}% -> "
            f"{metric['after']}% "
            f"({metric['improvement_percentage_points']:+g} pp)"
        )

    lines.extend([
        "",
        "## Scenario Results",
        "",
    ])

    for case in cases:

        lines.append(
            f"- {case['id']} {case['name']}: "
            f"{case['before_decision']} -> "
            f"{case['after_decision']} "
            f"({case['before_status']} -> "
            f"{case['after_status']})"
        )

    lines.extend([
        "",
        "## Engineering Changes",
        "",
        "- Grounded evidence enrichment.",
        "- Previous opportunity snapshot validation.",
        "- Event change payload validation.",
        "- Narrow whitespace-only cosmetic change policy.",
        "- Existing fail-closed validation preserved.",
        "",
        "## Limitations",
        "",
    ])

    for limitation in report["limitations"]:

        lines.append(f"- {limitation}")

    markdown_path = (
        REPORT_DIR
        / "benchmark_comparison.md"
    )

    markdown_path.write_text(
        "\n".join(lines) + "\n",
        encoding="utf-8",
    )

    print("=" * 60)
    print("OpportunityPilot Benchmark Comparison")
    print("=" * 60)

    for name, metric in metrics.items():

        print(
            f"{name}: "
            f"{metric['before']}% -> "
            f"{metric['after']}% "
            f"({metric['improvement_percentage_points']:+g} pp)"
        )

    print("\nResolved:", resolved)
    print("Regressions:", regressions)

    print("\nReports saved:")
    print("-", json_path)
    print("-", markdown_path)

    return 1 if regressions else 0


if __name__ == "__main__":

    raise SystemExit(main())
