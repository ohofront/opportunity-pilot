import argparse
import io
import json
import re
import subprocess
import sys
import time
import unittest

from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

REPORT_DIR = ROOT / "evaluations" / "reports"


def get_git_commit():

    result = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )

    if result.returncode != 0:
        return "unknown"

    return result.stdout.strip()


def get_git_dirty():

    result = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )

    if result.returncode != 0:
        return None

    return bool(result.stdout.strip())


def calculate_rate(passed, total):

    if total == 0:
        return None

    return round(
        passed / total * 100,
        2,
    )


def run_automated_tests():

    print("\n=== Automated Test Suite ===")

    started = time.perf_counter()

    suite = unittest.defaultTestLoader.discover(
        str(ROOT / "tests")
    )

    discovered = suite.countTestCases()

    stream = io.StringIO()

    runner = unittest.TextTestRunner(
        stream=stream,
        verbosity=2,
    )

    result = runner.run(suite)

    elapsed = time.perf_counter() - started

    print(stream.getvalue())

    failures = len(result.failures)
    errors = len(result.errors)
    skipped = len(result.skipped)
    expected_failures = len(result.expectedFailures)
    unexpected_successes = len(result.unexpectedSuccesses)

    total = result.testsRun

    passed = (
        total
        - failures
        - errors
        - skipped
        - expected_failures
        - unexpected_successes
    )

    success = (
        result.wasSuccessful()
        and total == discovered
        and total > 0
        and passed == total
    )

    return {
        "name": "automated_tests",
        "status": "PASS" if success else "FAIL",
        "discovered": discovered,
        "total": total,
        "passed": passed,
        "failures": failures,
        "errors": errors,
        "skipped": skipped,
        "expected_failures": expected_failures,
        "unexpected_successes": unexpected_successes,
        "pass_rate": calculate_rate(passed, total),
        "duration_seconds": round(elapsed, 3),
        "llm_mode": "offline",
    }


def run_live_e2e():

    print("\n=== Real Deep Agents E2E ===")

    started = time.perf_counter()

    expected = 19

    try:

        process = subprocess.run(
            [
                sys.executable,
                "-W",
                "always::ResourceWarning",
                "-m",
                "evaluations.run_approval_e2e",
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=300,
        )

    except subprocess.TimeoutExpired:

        return {
            "name": "live_agent_e2e",
            "status": "FAIL",
            "reason": "Evaluation timed out.",
            "expected": expected,
            "total": 0,
            "passed": 0,
            "not_run": expected,
            "pass_rate": None,
            "duration_seconds": round(
                time.perf_counter() - started,
                3,
            ),
            "llm_mode": "live",
        }

    output = process.stdout

    matches = re.findall(
        r"^Passed:\s*(\d+)/(\d+)\s*$",
        output,
        flags=re.MULTILINE,
    )

    if matches:

        passed, total = map(
            int,
            matches[-1],
        )

    else:

        passed = 0
        total = 0

    success = (
        process.returncode == 0
        and total == expected
        and passed == expected
        and "ALL E2E CHECKS PASSED." in output
    )

    elapsed = time.perf_counter() - started

    # Keep only assertion summaries in the report.
    # Do not export raw model or tool output.

    assertions = []

    for line in output.splitlines():

        match = re.match(
            r"^\[(PASS|FAIL)\]\s+(T\d+):\s*(.+)$",
            line,
        )

        if match:

            status, test_id, description = (
                match.groups()
            )

            assertions.append({
                "id": test_id,
                "description": description,
                "status": status,
            })

            print(
                f"[{status}] {test_id}: {description}"
            )

    print(
        f"Live E2E: {passed}/{expected}"
    )

    return {
        "name": "live_agent_e2e",
        "status": "PASS" if success else "FAIL",
        "expected": expected,
        "total": total,
        "passed": passed,
        "not_run": max(0, expected - total),
        "pass_rate": calculate_rate(
            passed,
            expected,
        ),
        "duration_seconds": round(elapsed, 3),
        "return_code": process.returncode,
        "llm_mode": "live",
        "assertions": assertions,
    }


def create_markdown(report):

    lines = [
        "# OpportunityPilot Benchmark Report",
        "",
        "## Evaluation Environment",
        "",
        f"- Generated at: {report['generated_at']}",
        f"- Git commit: `{report['git_commit']}`",
        f"- Working tree dirty: {report['git_dirty']}",
        f"- Python version: {report['python_version']}",
        f"- Evaluation mode: {report['mode']}",
        "- Execution mode: SIMULATION",
        "",
        "## Automated Test Suite",
        "",
    ]

    automated = report["automated_tests"]

    lines.extend([
        f"- Status: {automated['status']}",
        f"- Discovered: {automated['discovered']}",
        f"- Passed: {automated['passed']}/{automated['total']}",
        f"- Pass rate: {automated['pass_rate']}%",
        f"- Failures: {automated['failures']}",
        f"- Errors: {automated['errors']}",
        f"- Skipped: {automated['skipped']}",
        f"- Duration: {automated['duration_seconds']} seconds",
        "",
        "## Real Deep Agents End-to-End",
        "",
    ])

    live = report["live_agent_e2e"]

    if live["status"] == "NOT_RUN":

        lines.extend([
            "- Status: NOT_RUN",
            "- Use --live to execute the real agent evaluation.",
            "",
        ])

    else:

        lines.extend([
            f"- Status: {live['status']}",
            f"- Passed: {live['passed']}/{live['expected']}",
            f"- Executed assertions: {live['total']}",
            f"- Not run: {live['not_run']}",
            f"- Pass rate: {live['pass_rate']}%",
            f"- Duration: {live['duration_seconds']} seconds",
            "",
            "### Assertion Results",
            "",
        ])

        for item in live.get("assertions", []):

            lines.append(
                f"- {item['id']}: "
                f"{item['description']} "
                f"({item['status']})"
            )

        lines.append("")

    lines.extend([
        "## Overall Status",
        "",
        f"- Result: {report['status']}",
        "",
        "## Reproduction",
        "",
        "Offline automated tests:",
        "",
        "```bash",
        "python -m evaluations.run_benchmark",
        "```",
        "",
        "Automated tests with real agent E2E:",
        "",
        "```bash",
        "python -m evaluations.run_benchmark --live",
        "```",
        "",
        "## Evaluation Scope and Limitations",
        "",
        "- Automated tests and live E2E assertions are reported separately.",
        "- Assertions are not necessarily independent scenarios.",
        "- A successful run is not a statistical estimate of model accuracy.",
        "- Live evaluation requires valid OpenAI configuration.",
        "- Live LLM behavior may vary across runs.",
        "- Demo fixtures and a fixed replay clock are used by the live E2E.",
        "- Calendar execution is simulated using SQLite.",
        "- HTTP E2E is not included in this runner.",
        "- Raw model and tool responses are not exported by this runner.",
        "",
    ])

    return "\n".join(lines)


def main():

    parser = argparse.ArgumentParser(
        description="OpportunityPilot benchmark runner."
    )

    parser.add_argument(
        "--live",
        action="store_true",
        help="Include real Deep Agents E2E evaluation.",
    )

    args = parser.parse_args()

    print("=" * 60)
    print("OpportunityPilot Reproducible Benchmark")
    print("=" * 60)

    git_commit = get_git_commit()
    git_dirty = get_git_dirty()

    automated = run_automated_tests()

    live = {
        "name": "live_agent_e2e",
        "status": "NOT_RUN",
        "reason": "Live evaluation not requested.",
    }

    if args.live:

        live = run_live_e2e()

    success = (
        automated["status"] == "PASS"
        and (
            not args.live
            or live["status"] == "PASS"
        )
    )

    report = {
        "schema_version": 1,
        "project": "OpportunityPilot",
        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "git_commit": git_commit,
        "git_dirty": git_dirty,
        "python_version": sys.version.split()[0],
        "mode": (
            "offline_and_live"
            if args.live
            else "offline"
        ),
        "execution_mode": "SIMULATION",
        "status": "PASS" if success else "FAIL",
        "automated_tests": automated,
        "live_agent_e2e": live,
    }

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    suffix = (
        "live" if args.live else "offline"
    )

    json_path = (
        REPORT_DIR
        / f"benchmark_results_{suffix}.json"
    )

    markdown_path = (
        REPORT_DIR
        / f"benchmark_report_{suffix}.md"
    )

    json_path.write_text(
        json.dumps(
            report,
            ensure_ascii=False,
            indent=2,
        ) + "\n",
        encoding="utf-8",
    )

    markdown_path.write_text(
        create_markdown(report),
        encoding="utf-8",
    )

    print("\n" + "=" * 60)
    print("Benchmark Summary")
    print("=" * 60)

    print(
        "Automated tests:",
        f"{automated['passed']}/{automated['total']}",
    )

    if args.live:

        print(
            "Live E2E:",
            f"{live['passed']}/{live['expected']}",
        )

    else:

        print("Live E2E: NOT_RUN")

    print("Overall:", report["status"])

    print("\nReports saved:")

    print("-", json_path)
    print("-", markdown_path)

    return 0 if success else 1


if __name__ == "__main__":

    raise SystemExit(main())
