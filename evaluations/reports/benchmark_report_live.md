# OpportunityPilot Benchmark Report

## Evaluation Environment

- Generated at: 2026-12-14T15:00:09.514363+00:00
- Git commit: `5934c3440a5941bfe51447d42c5e0a5b62597b6d`
- Working tree dirty: True
- Python version: 3.15.2
- Evaluation mode: offline_and_live
- Execution mode: SIMULATION

## Automated Test Suite

- Status: PASS
- Discovered: 92
- Passed: 92/92
- Pass rate: 100.0%
- Failures: 0
- Errors: 0
- Skipped: 0
- Duration: 1.481 seconds

## Real Deep Agents End-to-End

- Status: PASS
- Passed: 19/19
- Executed assertions: 19
- Not run: 0
- Pass rate: 100.0%
- Duration: 19.632 seconds

### Assertion Results

- T112: Real Deep Agents returns ACT (PASS)
- T113: Evidence provenance validation passed (PASS)
- T114: Verified personalized schedule attached (PASS)
- T115: Approval request automatically created (PASS)
- T116: Initial status is PENDING_APPROVAL (PASS)
- T117: No calendar events before approval (PASS)
- T118: Execution before approval blocked (PASS)
- T119: Explicit approval recorded (PASS)
- T120: Approval alone does not execute (PASS)
- T121: Approved action reaches EXECUTED (PASS)
- T122: All approved calendar events saved (PASS)
- T123: No real external action executed (PASS)
- T124: Duplicate execution blocked (PASS)
- T125: Duplicate event stays silent (PASS)
- T126: Duplicate event creates no approval (PASS)
- T127: Complete execution audit trail preserved (PASS)
- T128: Rejection replay proposal created (PASS)
- T129: User rejection persisted (PASS)
- T130: Rejected action never executes (PASS)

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
