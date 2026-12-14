# OpportunityPilot Dashboard

A personal AI agent dashboard for the LangChain Personal
Agent Hackathon.

OpportunityPilot evaluates opportunities against personal
goals, eligibility, application history, and availability.

## Features

- Opportunity discovery and Deep Agents analysis
- ACT, SILENT, and HOLD decisions
- Evidence provenance validation
- Personalized preparation scheduling
- Explicit approval and rejection
- Simulated calendar execution
- Execution audit history
- Archived trace exploration
- Reproducible evaluation dashboard

## Technology Stack

- Next.js 16.5.1
- React 19
- TypeScript
- Tailwind CSS 4
- shadcn/ui and Radix UI
- TanStack Query
- Recharts
- Lucide React
- FastAPI backend

## Prerequisites

- Node.js and npm
- Configured Python backend environment
- OpenAI API key configured in the backend
- Repository evaluation artifacts

## 1. Start the backend

From the repository root:

```bash
source .venv/bin/activate

python -m uvicorn backend.replay_server:app \
  --host 127.0.0.1 \
  --port 8001
```

The replay server creates an isolated SQLite database
for each server process.

The replay clock is fixed for reproducible demonstrations.

## 2. Configure the frontend

From the repository root:

```bash
cd frontend
npm ci
cp .env.example .env.local
```

Default API configuration:

```env
NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8001
```

Do not place API keys in frontend environment variables.

## 3. Start the development server

```bash
npm run dev -- --port 3000
```

Open http://localhost:3000.

Archived evaluation artifacts are synchronized automatically
before development startup and production builds.

## 4. Production build

```bash
npm run sync:evidence
npm run lint
npx tsc --noEmit
npm run build
npm run start -- --port 3000
```

NEXT_PUBLIC_API_BASE_URL is embedded at build time.
Rebuild the application if the API address changes.

## Dashboard Pages

| Route | Feature |
|---|---|
| / | Overview and replay status |
| /opportunities | Opportunity evaluation |
| /approvals | Human approval and execution |
| /calendar | Simulated preparation schedule |
| /traces | Archived execution evidence |
| /evaluation | Historical benchmark comparison |

## Demo Workflow

1. Open Opportunities.
2. Evaluate the available opportunity.
3. Inspect the agent decision and evidence.
4. Review the proposed preparation schedule.
5. Approve or reject the proposed action.
6. Execute the approved simulated action.
7. Inspect the calendar and audit history.
8. Evaluate the same opportunity again to verify
   duplicate-event handling.

Approval and execution are separate operations.

Rejected actions cannot be executed through the backend.

## Evaluation Evidence

Previously recorded backend evaluation results:

- Offline automated tests: 92/92
- Live agent E2E: 19/19
- HTTP replay E2E: 19/19
- Decision benchmark: 12/12
- Baseline scenario pass rate: 75%
- Improved scenario pass rate: 100%
- No-agent event rate: 58.33%

Frontend verification included:

- Successful production build
- HTTP 200 responses for all six dashboard routes
- Live opportunity analysis
- Explicit approval and simulated execution
- Nine registered calendar events totaling 8.5 hours
- Duplicate-event suppression
- Explicit rejection and HTTP 409 execution blocking
- Zero registered events after rejection

Frontend verification evidence:

- ../evaluations/frontend_evidence/approval_flow.json
- ../evaluations/frontend_evidence/rejection_flow.json

## Limitations

- This is a local, single-user hackathon prototype.
- Opportunity and user context fixtures are synthetic.
- Event replay is manually triggered in the dashboard.
- Calendar execution is simulated in SQLite.
- No real external calendar actions are performed.
- Trace Explorer displays archived evaluation artifacts,
  not current-session live traces.
- Evidence provenance validation does not independently
  establish the factual truth of every generated claim.
- Benchmark results apply only to predefined scenarios.
- No-agent event rate is not a monetary cost saving.
- Production authentication is outside the current scope.

