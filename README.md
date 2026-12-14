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

## Frontend Dashboard

OpportunityPilot includes a Next.js dashboard for interacting
with the event-driven personal agent.

### Features

- Opportunity analysis and evidence inspection
- ACT, SILENT, and HOLD decision visualization
- Personalized preparation schedules
- Explicit human approval and rejection
- Separate simulated action execution
- Execution audit history
- Archived trace and evaluation exploration

### Run the dashboard

Terminal 1 (repository root):

```bash
source .venv/bin/activate
python -m uvicorn backend.replay_server:app \
  --host 127.0.0.1 --port 8001
```

Terminal 2 (repository root):

```bash
cd frontend
npm ci
cp .env.example .env.local
npm run dev -- --port 3000
```

Open http://localhost:3000.

See [Frontend README](frontend/README.md)
for production build instructions and limitations.

### Frontend verification

| Scenario | Observed result |
|---|---|
| Production build | PASS |
| Dashboard routing | 6/6 HTTP 200 |
| New opportunity analysis | ACT |
| Duplicate opportunity | SILENT, no LLM invocation |
| Approved simulated execution | 9 calendar events |
| Rejected action execution attempt | HTTP 409 |
| Calendar events after rejection | 0 |

Additional frontend evidence is stored in:

- `evaluations/frontend_evidence/approval_flow.json`
- `evaluations/frontend_evidence/rejection_flow.json`

These two verification records are separate from the
13 archived submission traces.

## Technical Documentation

- [System Architecture](docs/architecture.md)
- [Reproducibility Report](docs/reproducibility.md)
- [Demonstration Guide](docs/demo-guide.md)
- [Implementation Scope and Limitations](docs/limitations.md)

### Clean Checkout Verification

Independent verification was performed on December 15, 2026,
using commit d994cdb58c7b542d890fd56e91d5fbca81f23b55.

- Offline automated tests: 92/92 PASS
- Python dependency consistency: PASS
- Frontend dependency installation: PASS
- ESLint and TypeScript: PASS
- Production build: PASS
- Archived trace SHA-256 integrity: 13/13 PASS
- Frontend evidence consistency: 2/2 PASS

Clean-checkout reports are preserved separately in
`evaluations/reproducibility/`.

Historical live evaluation results were not rerun
in the independent verification checkout.
