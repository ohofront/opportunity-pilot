# OpportunityPilot Decision Benchmark

## Evaluation Environment

- Generated at: 2026-12-14T14:55:42.871882+00:00
- Git commit: 5934c3440a5941bfe51447d42c5e0a5b62597b6d
- Working tree dirty: True
- Python version: 3.15.2
- Replay time: 2026-12-14T20:00:00+09:00
- Model: gpt-4.1-mini
- Execution mode: SIMULATION

## Results

- Overall status: PASS
- Scenarios: 12
- Passed: 12
- Failed: 0
- Errors: 0
- Not run: 0
- Scenario pass rate: 100.0%
- Decision match rate: 100.0%
- No-agent event rate: 58.33%
- Policy bypass pass rate: 100.0%

## Evaluation Groups

- Live agent judgments: 4/4
- Deterministic policies: 7/7
- Fault injection: 1/1

## Scenario Results

### B01 - Relevant new opportunity

- Status: PASS
- Expected: ACT
- Actual: ACT
- Expected LLM invocation: True
- Actual LLM invocation: True
- Duration: 22.604 seconds

### B02 - Material deadline change

- Status: PASS
- Expected: ACT
- Actual: ACT
- Expected LLM invocation: True
- Actual LLM invocation: True
- Duration: 30.822 seconds

### B03 - Additional deliverable

- Status: PASS
- Expected: ACT
- Actual: ACT
- Expected LLM invocation: True
- Actual LLM invocation: True
- Duration: 22.626 seconds

### B04 - Duplicate opportunity

- Status: PASS
- Expected: SILENT
- Actual: SILENT
- Expected LLM invocation: False
- Actual LLM invocation: False
- Duration: 0.004 seconds

### B05 - Cosmetic description change

- Status: PASS
- Expected: SILENT
- Actual: SILENT
- Expected LLM invocation: True
- Actual LLM invocation: True
- Duration: 21.635 seconds

### B06 - Stale opportunity version

- Status: PASS
- Expected: SILENT
- Actual: SILENT
- Expected LLM invocation: False
- Actual LLM invocation: False
- Duration: 0.003 seconds

### B07 - User rejected participation

- Status: PASS
- Expected: SILENT
- Actual: SILENT
- Expected LLM invocation: False
- Actual LLM invocation: False
- Duration: 0.005 seconds

### B08 - User withdrew participation

- Status: PASS
- Expected: SILENT
- Actual: SILENT
- Expected LLM invocation: False
- Actual LLM invocation: False
- Duration: 0.004 seconds

### B09 - Closed opportunity

- Status: PASS
- Expected: SILENT
- Actual: SILENT
- Expected LLM invocation: False
- Actual LLM invocation: False
- Duration: 0.005 seconds

### B10 - Missing application history

- Status: PASS
- Expected: HOLD
- Actual: HOLD
- Expected LLM invocation: False
- Actual LLM invocation: False
- Duration: 0.004 seconds

### B11 - Conflicting same-version payload

- Status: PASS
- Expected: HOLD
- Actual: HOLD
- Expected LLM invocation: False
- Actual LLM invocation: False
- Duration: 0.003 seconds

### B12 - Invalid evidence provenance

- Status: PASS
- Expected: HOLD
- Actual: HOLD
- Expected LLM invocation: True
- Actual LLM invocation: True
- Duration: 16.225 seconds

## Reproduction

```bash
python -m evaluations.run_decision_benchmark
```

## Limitations

- These are predefined synthetic scenarios.
- Live and deterministic decisions are reported separately.
- The benchmark is not a statistical estimate of general model accuracy.
- B12 uses fault injection to test the real evidence validator.
- B02-B11 reuse the same baseline snapshot in separate databases.
- Agent invocation counts are not individual model API call counts.
- Original fixtures and application databases are not modified.
- Raw model and tool traces are not exported.
