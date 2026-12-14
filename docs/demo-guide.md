# OpportunityPilot Demonstration Guide

## 1. Demonstration Objective

OpportunityPilot demonstrates how a personal AI agent
can decide when to intervene, when to remain silent,
and when to defer a decision.

The demonstration focuses on:

- Personal context
- Grounded agent decisions
- Personalized preparation
- Human approval
- Safe simulated execution
- Duplicate-event suppression
- Reproducible evaluation evidence

## 2. Prerequisites

Tested environment:

- Python 3.15.2
- Node.js 22.13.1
- npm 10.9.2
- macOS arm64

A valid OpenAI API key is required for live agent
evaluation.

Archived evaluation inspection does not require
a new LLM invocation.

## 3. Backend Setup

From the repository root:

~~~bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
~~~

Configure the backend environment file with a
valid OpenAI API key.

Do not expose or commit the configured .env file.

LangSmith tracing can be configured when available.

Start a fresh replay server:

~~~bash
python -m uvicorn backend.replay_server:app \
  --host 127.0.0.1 \
  --port 8001
~~~

The replay clock is fixed to:

2026-12-14 20:00 KST

Each new server process creates an isolated
SQLite database.

## 4. Frontend Setup

In another terminal:

~~~bash
cd frontend
npm ci
cp .env.example .env.local
npm run dev -- --port 3000
~~~

Open:

http://localhost:3000

Verify that the backend status is connected.

## 5. Scenario A: Relevant Opportunity

Navigate to Opportunities and evaluate the available
synthetic hackathon opportunity.

Inspect:

- ACT decision
- Personalized relevance score
- Eligibility
- Agent reasoning
- Evidence provenance
- Recommended next steps
- Required preparation tasks
- Proposed preparation schedule

Previously observed demonstration result:

- Available hours: 9
- Scheduled hours: 8.5
- Required tasks scheduled: 6
- Optional tasks deferred: 1
- Proposed calendar events: 9

Live model output may vary between runs.

## 6. Scenario B: Explicit Approval

Navigate to the Approval Center.

1. Inspect the proposed calendar events.
2. Confirm that the proposal has been reviewed.
3. Approve the proposal.
4. Verify that approval alone does not create events.
5. Explicitly execute the approved action.
6. Navigate to Calendar.

Previously observed result:

~~~text
Approval status: EXECUTED
Calendar events: 9
Scheduled hours: 8.5
External action executed: False
~~~

Inspect the execution audit:

~~~text
APPROVAL_REQUESTED
APPROVAL_APPROVED
EXECUTION_STARTED
EXECUTION_COMPLETED
~~~

## 7. Scenario C: Duplicate Event

Return to Opportunities and evaluate the same
opportunity again.

Expected behavior:

~~~text
Event: DUPLICATE_EVENT
Decision: SILENT
LLM invoked: No
Additional approvals: 0
Additional calendar events: 0
~~~

The agent avoids unnecessary intervention and
preserves the previous execution state.

## 8. Scenario D: Explicit Rejection

Start a separate replay server:

~~~bash
python -m uvicorn backend.replay_server:app \
  --host 127.0.0.1 \
  --port 8002
~~~

Stop the existing frontend server.

From the frontend directory:

~~~bash
NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8002 \
npm run dev -- --port 3000
~~~

Evaluate the opportunity in the fresh session,
inspect the proposal, and reject it.

Previously observed result:

~~~text
Approval status: REJECTED
Execution attempt: HTTP 409
Calendar events: 0
~~~

A direct execution attempt against the rejected
approval is blocked by the backend.

## 9. Scenario E: Trace Inspection

Navigate to Traces.

Recommended archived cases:

- B01: Relevant new opportunity, ACT
- B02: Material deadline change, ACT
- B04: Duplicate opportunity, SILENT
- B05: Cosmetic description change, SILENT
- B07: Rejected participation, SILENT
- B10: Missing application history, HOLD
- B12: Invalid evidence provenance, HOLD

Inspect decision reasoning, tool invocation metadata,
evidence validation, and fault-injection details.

These traces are historical evaluation evidence.

## 10. Scenario F: Evaluation Dashboard

Navigate to Evaluation.

Review:

- Scenario pass rate: 75% to 100%
- Live-agent case pass rate: 25% to 100%
- Decision benchmark: 12/12
- No-agent events: 7/12
- Previously passing scenario regressions: 0

The evaluation uses predefined synthetic scenarios.

The no-agent event rate is not a monetary cost
saving or a token reduction measurement.

## 11. Offline Verification

From the repository root:

~~~bash
python -m evaluations.run_benchmark
~~~

Previously reproduced result:

~~~text
Automated tests: 92/92
Live E2E: NOT_RUN
Overall: PASS
~~~

No OpenAI API key is required for the offline suite.

## 12. Production Mode

Stop the development server before building.

From the frontend directory:

~~~bash
npm run sync:evidence
npm run lint
npx tsc --noEmit

NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8001 \
npm run build

npm run start -- --port 3000
~~~

Keep the backend replay server running.

## 13. Troubleshooting

### Backend Disconnected

Check backend availability:

~~~bash
curl -i http://127.0.0.1:8001/health
~~~

If the replay server is stopped, start a new session.

Restarting the server creates a new isolated database.
Previous replay database files are not deleted.

### Missing Frontend Evidence

~~~bash
npm run sync:evidence
~~~

### Invalid Live Agent Configuration

Verify backend OpenAI environment configuration
without exposing API keys.

### Unexpected Previous Session State

Use a fresh replay session for a new complete
approval or rejection demonstration.

### Production API Address Changed

Rebuild the frontend with the intended
NEXT_PUBLIC_API_BASE_URL.

## 14. Safety Notice

OpportunityPilot is a local, single-user prototype.

All opportunity and personal context fixtures
are synthetic.

Calendar execution is simulated. No real external
calendar actions are performed.
