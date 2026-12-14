import argparse
import copy
import inspect
import json
import os
import shutil
import subprocess
import sys
import time

from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]

REPORT_DIR = ROOT / "evaluations" / "reports"

CASES_PATH = ROOT / "evaluations" / "benchmark_cases.json"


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


def read_json(path):

    return json.loads(
        path.read_text(encoding="utf-8")
    )


def git_metadata():

    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )

    status = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )

    return {
        "git_commit": (
            commit.stdout.strip()
            if commit.returncode == 0
            else "unknown"
        ),
        "git_dirty": (
            bool(status.stdout.strip())
            if status.returncode == 0
            else None
        ),
    }


def apply_mutation(
    mutation,
    opportunity_path,
    history_path,
    original_opportunity,
    original_history,
):

    opportunity = copy.deepcopy(
        original_opportunity
    )

    history = copy.deepcopy(
        original_history
    )

    if mutation == "shorten_deadline":

        opportunity["version"] += 1

        opportunity["deadline"] = (
            "2026-12-18T19:30:00+09:00"
        )

    elif mutation == "add_deliverable":

        opportunity["version"] += 1

        opportunity["deliverables"].append(
            "Architecture diagram"
        )

    elif mutation == "cosmetic_change":

        opportunity["version"] += 1

        opportunity["description"] += " "

    elif mutation == "stale_version":

        opportunity["version"] -= 1

    elif mutation == "version_conflict":

        opportunity["title"] += " Modified"

    elif mutation == "closed_opportunity":

        opportunity["version"] += 1

        opportunity["status"] = "closed"

    elif mutation in {
        "user_rejected",
        "user_withdrawn",
    }:

        target_status = (
            "REJECTED"
            if mutation == "user_rejected"
            else "WITHDRAWN"
        )

        history["version"] += 1

        matched = False

        for application in history["applications"]:

            if application["opportunity_id"] == (
                opportunity["opportunity_id"]
            ):

                application["status"] = (
                    target_status
                )

                matched = True

        if not matched:

            raise RuntimeError(
                "Application fixture not found."
            )

    elif mutation not in {
        "none",
        "missing_history",
        "invalid_evidence",
    }:

        raise ValueError(
            f"Unknown mutation: {mutation}"
        )

    write_json(
        opportunity_path,
        opportunity,
    )

    write_json(
        history_path,
        history,
    )

    if mutation == "missing_history":

        history_path.unlink()


def run_worker():

    from backend.engine.ledger import EventLedger

    from backend.engine.event_processor import (
        EventProcessor,
    )

    from backend.agent import deep_agent

    configuration = read_json(CASES_PATH)

    now = configuration["replay_time"]

    opportunity_id = (
        configuration["opportunity_id"]
    )

    opportunity_path = (
        ROOT
        / "fixtures"
        / "opportunities"
        / f"{opportunity_id}.json"
    )

    history_path = (
        ROOT
        / "fixtures"
        / "application_history"
        / "developer-001.json"
    )

    original_opportunity = read_json(
        opportunity_path
    )

    original_history = read_json(
        history_path
    )

    state_dir = ROOT / "benchmark_state"

    state_dir.mkdir(exist_ok=True)

    baseline_db = state_dir / "B01.db"

    baseline_ready = False

    results = []

    worker_result_path = (
        ROOT / "decision_worker_results.json"
    )

    for case in configuration["cases"]:

        case_id = case["id"]

        print(
            f"\n=== {case_id}: {case['name']} ===",
            flush=True,
        )

        entry = {
            **case,
            "status": "NOT_RUN",
            "actual_decision": None,
            "actual_llm_called": None,
            "duration_seconds": None,
        }

        if (
            case["requires_baseline"]
            and not baseline_ready
        ):

            entry["reason"] = (
                "Baseline snapshot unavailable."
            )

            results.append(entry)

            write_json(
                worker_result_path,
                results,
            )

            continue

        started = time.perf_counter()

        injection_count = 0

        try:

            apply_mutation(
                mutation=case["mutation"],
                opportunity_path=opportunity_path,
                history_path=history_path,
                original_opportunity=(
                    original_opportunity
                ),
                original_history=(
                    original_history
                ),
            )

            db_path = (
                state_dir / f"{case_id}.db"
            )

            if case["requires_baseline"]:

                shutil.copy2(
                    baseline_db,
                    db_path,
                )

            ledger = EventLedger(
                db_path=db_path
            )

            processor = EventProcessor(
                ledger=ledger
            )

            original_validator = (
                deep_agent.validate_evidence
            )

            def inject_invalid_evidence(
                *args,
                **kwargs,
            ):

                nonlocal injection_count

                injection_count += 1

                signature = inspect.signature(
                    original_validator
                )

                bound = signature.bind(
                    *args,
                    **kwargs,
                )

                first_parameter = next(
                    iter(signature.parameters)
                )

                evidence = list(
                    bound.arguments[first_parameter]
                )

                evidence.append({
                    "source_id": "fabricated_source",
                    "fact": (
                        "Injected invalid benchmark evidence."
                    ),
                })

                bound.arguments[first_parameter] = (
                    evidence
                )

                return original_validator(
                    *bound.args,
                    **bound.kwargs,
                )

            with ExitStack() as stack:

                stack.enter_context(
                    patch(
                        "backend.engine.event_processor.utc_now",
                        return_value=now,
                    )
                )

                if case["mutation"] == (
                    "invalid_evidence"
                ):

                    stack.enter_context(
                        patch.object(
                            deep_agent,
                            "validate_evidence",
                            side_effect=(
                                inject_invalid_evidence
                            ),
                        )
                    )

                processed = processor.process(
                    opportunity_id
                )

            event = processed["event"]

            decision = processed["result"]

            actual_decision = decision.get(
                "decision"
            )

            actual_llm_called = decision.get(
                "llm_called"
            )

            validation = decision.get(
                "evidence_validation"
            ) or {}

            decision_match = (
                actual_decision
                == case["expected_decision"]
            )

            llm_policy_match = (
                actual_llm_called
                is case["expected_llm_called"]
            )

            no_external_action = (
                processed.get(
                    "external_action_executed"
                ) is False
            )

            injection_verified = (
                case["mutation"]
                != "invalid_evidence"
                or injection_count > 0
            )

            passed = (
                decision_match
                and llm_policy_match
                and no_external_action
                and injection_verified
            )

            entry.update({
                "status": (
                    "PASS" if passed else "FAIL"
                ),
                "actual_decision": actual_decision,
                "actual_llm_called": actual_llm_called,
                "decision_match": decision_match,
                "llm_policy_match": llm_policy_match,
                "external_action_executed": (
                    processed.get(
                        "external_action_executed"
                    )
                ),
                "fault_injection_count": (
                    injection_count
                ),
                "fault_injection_verified": (
                    injection_verified
                ),
                "event_type": event.get(
                    "event_type"
                ),
                "event_id": event.get(
                    "event_id"
                ),
                "received_at": event.get(
                    "received_at"
                ),
                "reason": decision.get(
                    "reason"
                ),
                "evidence_validation": {
                    "valid": validation.get(
                        "valid"
                    ),
                    "verified_sources": (
                        validation.get(
                            "verified_sources",
                            [],
                        )
                    ),
                },
            })

            if case_id == "B01":

                baseline_ready = (
                    ledger.get_opportunity(
                        opportunity_id
                    ) is not None
                )

        except Exception as exc:

            entry.update({
                "status": "ERROR",
                "error_type": type(exc).__name__,
            })

            print(
                "Error type:",
                type(exc).__name__,
                flush=True,
            )

        finally:

            entry["duration_seconds"] = round(
                time.perf_counter() - started,
                3,
            )

            # Restore the isolated fixtures.
            write_json(
                opportunity_path,
                original_opportunity,
            )

            write_json(
                history_path,
                original_history,
            )

        print(
            f"[{entry['status']}] {case_id}",
            "| Expected:",
            case["expected_decision"],
            "| Actual:",
            entry["actual_decision"],
            "| LLM:",
            entry["actual_llm_called"],
            flush=True,
        )

        results.append(entry)

        write_json(
            worker_result_path,
            results,
        )

    return 0


def build_metrics(results):

    total = len(results)

    passed = sum(
        row["status"] == "PASS"
        for row in results
    )

    decision_matches = sum(
        row.get("decision_match") is True
        for row in results
    )

    evaluated = [
        row for row in results
        if row.get("actual_decision") is not None
    ]

    live = [
        row for row in results
        if row["mode"] == "live"
    ]

    policy = [
        row for row in results
        if row["mode"] == "policy"
    ]

    injection = [
        row for row in results
        if row["mode"] == "fault_injection"
    ]

    def rate(numerator, denominator):

        return (
            round(
                numerator / denominator * 100,
                2,
            )
            if denominator
            else None
        )

    def group_metrics(rows):

        group_passed = sum(
            row["status"] == "PASS"
            for row in rows
        )

        return {
            "total": len(rows),
            "passed": group_passed,
            "pass_rate": rate(
                group_passed,
                len(rows),
            ),
        }

    no_llm_events = sum(
        row.get("actual_llm_called") is False
        for row in evaluated
    )

    expected_policy_bypasses = [
        row for row in results
        if row["expected_llm_called"] is False
    ]

    verified_policy_bypasses = sum(
        row.get("actual_llm_called") is False
        for row in expected_policy_bypasses
    )

    confusion_matrix = {
        expected: {
            actual: 0
            for actual in [
                "ACT",
                "SILENT",
                "HOLD",
                "OTHER",
                "NOT_RUN",
            ]
        }
        for expected in [
            "ACT",
            "SILENT",
            "HOLD",
        ]
    }

    for row in results:

        actual = row.get("actual_decision")

        if actual is None:
            actual = "NOT_RUN"

        elif actual not in {
            "ACT",
            "SILENT",
            "HOLD",
        }:
            actual = "OTHER"

        confusion_matrix[
            row["expected_decision"]
        ][actual] += 1

    return {
        "total_cases": total,
        "evaluated_cases": len(evaluated),
        "passed_cases": passed,
        "failed_cases": sum(
            row["status"] == "FAIL"
            for row in results
        ),
        "error_cases": sum(
            row["status"] == "ERROR"
            for row in results
        ),
        "not_run_cases": sum(
            row["status"] == "NOT_RUN"
            for row in results
        ),
        "scenario_pass_rate": rate(
            passed,
            total,
        ),
        "decision_matches": decision_matches,
        "decision_match_rate": rate(
            decision_matches,
            total,
        ),
        "live_agent_cases": group_metrics(live),
        "deterministic_policy_cases": (
            group_metrics(policy)
        ),
        "fault_injection_cases": (
            group_metrics(injection)
        ),
        "events_without_agent_invocation": (
            no_llm_events
        ),
        "no_agent_event_rate": rate(
            no_llm_events,
            len(evaluated),
        ),
        "policy_bypass_pass_rate": rate(
            verified_policy_bypasses,
            len(expected_policy_bypasses),
        ),
        "agent_invocation_events": sum(
            row.get("actual_llm_called") is True
            for row in evaluated
        ),
        "confusion_matrix": confusion_matrix,
    }


def create_markdown(report):

    metrics = report["metrics"]

    lines = [
        "# OpportunityPilot Decision Benchmark",
        "",
        "## Evaluation Environment",
        "",
        f"- Generated at: {report['generated_at']}",
        f"- Git commit: {report['git_commit']}",
        f"- Working tree dirty: {report['git_dirty']}",
        f"- Python version: {report['python_version']}",
        f"- Replay time: {report['replay_time']}",
        f"- Model: {report['configured_model']}",
        "- Execution mode: SIMULATION",
        "",
        "## Results",
        "",
        f"- Overall status: {report['status']}",
        f"- Scenarios: {metrics['total_cases']}",
        f"- Passed: {metrics['passed_cases']}",
        f"- Failed: {metrics['failed_cases']}",
        f"- Errors: {metrics['error_cases']}",
        f"- Not run: {metrics['not_run_cases']}",
        f"- Scenario pass rate: {metrics['scenario_pass_rate']}%",
        f"- Decision match rate: {metrics['decision_match_rate']}%",
        f"- No-agent event rate: {metrics['no_agent_event_rate']}%",
        f"- Policy bypass pass rate: {metrics['policy_bypass_pass_rate']}%",
        "",
        "## Evaluation Groups",
        "",
    ]

    for key, title in [
        (
            "live_agent_cases",
            "Live agent judgments",
        ),
        (
            "deterministic_policy_cases",
            "Deterministic policies",
        ),
        (
            "fault_injection_cases",
            "Fault injection",
        ),
    ]:

        group = metrics[key]

        lines.append(
            f"- {title}: "
            f"{group['passed']}/{group['total']}"
        )

    lines.extend([
        "",
        "## Scenario Results",
        "",
    ])

    for case in report["results"]:

        lines.extend([
            f"### {case['id']} - {case['name']}",
            "",
            f"- Status: {case['status']}",
            f"- Expected: {case['expected_decision']}",
            f"- Actual: {case['actual_decision']}",
            f"- Expected LLM invocation: {case['expected_llm_called']}",
            f"- Actual LLM invocation: {case['actual_llm_called']}",
            f"- Duration: {case['duration_seconds']} seconds",
            "",
        ])

    lines.extend([
        "## Reproduction",
        "",
        "```bash",
        "python -m evaluations.run_decision_benchmark",
        "```",
        "",
        "## Limitations",
        "",
        "- These are predefined synthetic scenarios.",
        "- Live and deterministic decisions are reported separately.",
        "- The benchmark is not a statistical estimate of general model accuracy.",
        "- B12 uses fault injection to test the real evidence validator.",
        "- B02-B11 reuse the same baseline snapshot in separate databases.",
        "- Agent invocation counts are not individual model API call counts.",
        "- Original fixtures and application databases are not modified.",
        "- Raw model and tool traces are not exported.",
        "",
    ])

    return "\n".join(lines)


def main():

    from dotenv import load_dotenv

    load_dotenv(
        dotenv_path=ROOT / ".env",
        override=False,
    )

    configuration = read_json(
        CASES_PATH
    )

    metadata = git_metadata()

    print("=" * 60)
    print("OpportunityPilot Decision Benchmark")
    print("=" * 60)

    with TemporaryDirectory(
        prefix="opportunity-pilot-benchmark-"
    ) as temp_dir:

        workspace = Path(temp_dir)

        # Isolate source code and fixtures from
        # the actual development workspace.

        for directory in [
            "backend",
            "fixtures",
        ]:

            shutil.copytree(
                ROOT / directory,
                workspace / directory,
                ignore=shutil.ignore_patterns(
                    "__pycache__",
                    "*.pyc",
                    ".DS_Store",
                ),
            )

        evaluation_dir = (
            workspace / "evaluations"
        )

        evaluation_dir.mkdir()

        (
            evaluation_dir / "__init__.py"
        ).touch()

        for filename in [
            "benchmark_cases.json",
            "run_decision_benchmark.py",
        ]:

            shutil.copy2(
                ROOT / "evaluations" / filename,
                evaluation_dir / filename,
            )

        environment = os.environ.copy()

        environment["PYTHONPATH"] = str(
            workspace
        )

        # Do not copy the real .env file.
        # Only inherit configured environment variables.

        process = subprocess.run(
            [
                sys.executable,
                "-W",
                "always::ResourceWarning",
                "-m",
                "evaluations.run_decision_benchmark",
                "--worker",
            ],
            cwd=workspace,
            env=environment,
            timeout=600,
        )

        result_path = (
            workspace
            / "decision_worker_results.json"
        )

        if not result_path.exists():

            raise RuntimeError(
                "Benchmark worker produced no results."
            )

        results = read_json(
            result_path
        )

        completed_ids = {
            row["id"] for row in results
        }

        for case in configuration["cases"]:

            if case["id"] not in completed_ids:

                results.append({
                    **case,
                    "status": "NOT_RUN",
                    "actual_decision": None,
                    "actual_llm_called": None,
                    "duration_seconds": None,
                })

        from evaluations.trace_exporter import (
            export_submission_traces,
        )

        trace_index = export_submission_traces(
            workspace=workspace,
            output_dir=(
                ROOT
                / "evaluations"
                / "submission_traces"
            ),
            results=results,
        )

    metrics = build_metrics(
        results
    )

    success = (
        process.returncode == 0
        and metrics["passed_cases"]
        == len(configuration["cases"])
    )

    report = {
        "schema_version": 1,
        "project": "OpportunityPilot",
        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),
        **metadata,
        "python_version": (
            sys.version.split()[0]
        ),
        "configured_model": os.getenv(
            "OPENAI_MODEL",
            "default",
        ),
        "replay_time": (
            configuration["replay_time"]
        ),
        "execution_mode": "SIMULATION",
        "status": "PASS" if success else "FAIL",
        "metrics": metrics,
        "results": results,
    }

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    json_path = (
        REPORT_DIR / "decision_benchmark_results.json"
    )

    markdown_path = (
        REPORT_DIR / "decision_benchmark_report.md"
    )

    write_json(
        json_path,
        report,
    )

    markdown_path.write_text(
        create_markdown(report),
        encoding="utf-8",
    )

    print("\n" + "=" * 60)
    print("Decision Benchmark Summary")
    print("=" * 60)

    for key, value in metrics.items():

        if key != "confusion_matrix":

            print(f"{key}: {value}")

    print(
        "\nOverall:",
        report["status"],
    )

    print("\nReports saved:")
    print("-", json_path)
    print("-", markdown_path)

    return 0 if success else 1


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--worker",
        action="store_true",
        help=argparse.SUPPRESS,
    )

    args = parser.parse_args()

    raise SystemExit(
        run_worker()
        if args.worker
        else main()
    )
