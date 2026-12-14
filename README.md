# opportunity-pilot
A proactive personal AI agent for opportunity discovery and application readiness, powered by LangChain Deep Agents.

## Reproducible Evaluation

OpportunityPilot evaluates proactive personal agent behavior,
context-aware decisions, evidence provenance, personalized
scheduling, and human-controlled action execution.

### Verified Results

- Automated tests: 92/92 passed.
- Real Deep Agents E2E: 19/19 assertions passed.
- Decision benchmark: 12/12 scenarios passed.
- HTTP Replay E2E: 19/19 assertions passed.
- Decision traces: 12.
- Approval execution traces: 1.
- Simulated calendar events: 9.
- Real external actions: 0.

### Before and After

- Scenario pass rate: 75% to 100% (+25 percentage points).
- Live-agent case pass rate: 25% to 100%.
- Deterministic policy cases: 7/7 passed.
- Fault injection cases: 1/1 passed.
- Previously passing scenario regressions: 0.
- Events processed without agent invocation: 7/12 (58.33%).

The improvement was achieved through grounded evidence enrichment,
previous-state validation, and a narrow whitespace-only cosmetic
change policy.

### Offline Evaluation

No OpenAI API key is required for the offline automated test suite.

```bash
python -m evaluations.run_benchmark
```

### Live Agent Evaluation

Requires valid OpenAI configuration.

```bash
python -m evaluations.run_benchmark --live
```

### Decision Benchmark

```bash
python -m evaluations.run_decision_benchmark
```

The benchmark uses isolated temporary fixtures and databases.

It evaluates ACT, SILENT, and HOLD decisions without modifying
the original application fixtures or demo database.

### Before-and-After Comparison

```bash
python -m evaluations.compare_benchmarks
```

### Fixed-Time Replay Server

```bash
python -m uvicorn backend.replay_server:app \
  --host 127.0.0.1 \
  --port 8001
```

- Replay time: 2026-12-14 20:00 KST.
- Execution mode: SIMULATION.
- Model mode: LIVE.
- Database: isolated per server session.
- Real external actions: disabled.

Swagger UI: http://127.0.0.1:8001/docs

Replay metadata: http://127.0.0.1:8001/api/v1/replay/info

### HTTP End-to-End Evaluation

With a fresh replay server running:

```bash
OPPORTUNITY_PILOT_BASE_URL=http://127.0.0.1:8001 \
python -m evaluations.run_api_e2e
```

Restart the replay server before repeating this evaluation.

Each server session creates a new isolated database.
Repeated execution against a previously used session fails
the initial-state assertion because approval and calendar
records are intentionally persisted.

### Evaluation Artifacts

- `evaluations/benchmark_cases.json`
- `evaluations/reports/benchmark_report_live.md`
- `evaluations/reports/decision_benchmark_report.md`
- `evaluations/reports/benchmark_comparison.md`
- `evaluations/reports/baseline/`
- `evaluations/reports/improved/`
- `evaluations/submission_traces/manifest.json`
- `evaluations/submission_traces/approval_execution_trace.json`

### Privacy and Safety

- Explicit approval is required before action execution.
- Approval alone does not execute an action.
- Unauthorized and duplicate execution attempts are blocked.
- Missing or invalid evidence results in HOLD.
- Duplicate and rejected opportunities do not require agent invocation.
- Calendar registration is simulated using SQLite.
- API keys, local databases, and raw traces are excluded from Git.
- Evaluation fixtures represent synthetic demonstration data.

### Evaluation Limitations

- Benchmark results are based on 12 predefined synthetic scenarios.
- They do not represent general-purpose LLM accuracy.
- Live-agent cases include deterministic post-validation policies.
- Agent invocation rates are not monetary or token cost savings.
- Fixed replay time does not guarantee identical LLM responses.
- Evidence validation checks provenance but does not guarantee
  the semantic correctness of every model-generated statement.
- Newly added deliverables may require additional task estimates.
- Production authentication and external calendar integrations
  are outside the current implementation scope.
- Historical evaluation reports may reference dirty working trees.
- The replay server is designed for local single-user demonstration.
