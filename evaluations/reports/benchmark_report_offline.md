# OpportunityPilot Benchmark Report

## Evaluation Environment

- Generated at: 2026-12-14T15:26:33.112708+00:00
- Git commit: `5934c3440a5941bfe51447d42c5e0a5b62597b6d`
- Working tree dirty: True
- Python version: 3.15.2
- Evaluation mode: offline
- Execution mode: SIMULATION

## Automated Test Suite

- Status: PASS
- Discovered: 92
- Passed: 92/92
- Pass rate: 100.0%
- Failures: 0
- Errors: 0
- Skipped: 0
- Duration: 1.399 seconds

## Real Deep Agents End-to-End

- Status: NOT_RUN
- Use --live to execute the real agent evaluation.

## Overall Status

- Result: PASS

## Reproduction

Offline automated tests:

```bash
python -m evaluations.run_benchmark
```

Automated tests with real agent E2E:

```bash
python -m evaluations.run_benchmark --live
```

## Evaluation Scope and Limitations

- Automated tests and live E2E assertions are reported separately.
- Assertions are not necessarily independent scenarios.
- A successful run is not a statistical estimate of model accuracy.
- Live evaluation requires valid OpenAI configuration.
- Live LLM behavior may vary across runs.
- Demo fixtures and a fixed replay clock are used by the live E2E.
- Calendar execution is simulated using SQLite.
- HTTP E2E is not included in this runner.
- Raw model and tool responses are not exported by this runner.
