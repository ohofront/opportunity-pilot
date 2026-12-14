# OpportunityPilot System Architecture

## 1. Overview

OpportunityPilot is an event-driven personal AI agent
designed to help an individual identify relevant
opportunities, evaluate material changes, prepare
personalized schedules, and safely execute approved actions.

The system combines deterministic policies, Deep Agents,
grounded evidence validation, calendar-aware scheduling,
and explicit human approval.

## 2. Design Principles

- Context-aware opportunity evaluation
- Selective intervention instead of constant notification
- Evidence-grounded agent decisions
- Deterministic policies for predictable safety conditions
- Personalized preparation planning
- Explicit human control over proposed actions
- Separation of approval and execution
- Reproducible evaluation
- Inspectable execution evidence
- Fail-closed behavior when required context is unavailable

## 3. Technology Stack

| Layer | Technology |
|---|---|
| Frontend | Next.js 16.5.1 |
| UI | React 19, TypeScript, Tailwind CSS |
| Components | shadcn/ui, Radix UI |
| Server State | TanStack Query |
| Visualization | Recharts |
| Backend | FastAPI |
| Agent Framework | Deep Agents |
| LLM Integration | LangChain OpenAI |
| Observability | LangSmith |
| Persistence | SQLite |
| Evaluation | Python unittest and custom benchmarks |
| Runtime | Python 3.15.2, Node.js 22.13.1 |

## 4. High-Level Architecture

~~~text
Synthetic Opportunity Event
            |
       Next.js UI
            |
        FastAPI
            |
   Fixed-Time Replay Server
            |
      Event Processor
            |
   Event and Context Detection
            |
   Deterministic Policy Gate
            |
            +-- Duplicate / Rejected --> SILENT
            |
            +-- Missing Context -------> HOLD
            |
         Deep Agents
            |
      Verified Read Tools
            |
   Evidence Enrichment
            |
     Evidence Validator
            |
     ACT / SILENT / HOLD
            |
       Valid ACT Proposal
            |
    Approval Coordinator
            |
    Human Approval Gate
            |
      Explicit Execution
            |
       Execution Gate
            |
     Simulated Calendar
            |
       SQLite + Audit
~~~

This is a conceptual architecture. Tool invocation
and validation order depend on the actual event,
agent response, and deterministic policies.

## 5. Event Processing Layer

The event processor maintains persistent opportunity
snapshots, versions, fingerprints, and decision history.

Supported event classifications include:

- OPPORTUNITY_CREATED
- OPPORTUNITY_UPDATED
- USER_CONTEXT_UPDATED
- USER_CONTEXT_INITIALIZED
- OPPORTUNITY_RETRY
- DUPLICATE_EVENT

Duplicate events and stale opportunity versions
can be suppressed without invoking the LLM.

Conflicting same-version payloads and missing required
user context can result in HOLD.

## 6. Personal Context Layer

Agent decisions use synthetic demonstration data
representing a single user's personal context.

| Context | Purpose |
|---|---|
| User profile | Skills, employment, goals, preferences |
| Opportunity | Eligibility, deadline, deliverables |
| Application history | Participation and completed work |
| Calendar | Available time and existing commitments |
| Task estimates | Duration, priority, dependencies |

Context fingerprints are used to detect relevant
changes and validate proposed actions.

## 7. Decision Intelligence

### ACT

Intervention is appropriate when an opportunity or
material change is relevant and sufficiently supported
by available evidence.

ACT may produce a personalized preparation proposal.

ACT alone does not authorize execution.

### SILENT

Intervention is unnecessary or contrary to an
existing user decision.

Examples include:

- Duplicate opportunities
- Stale opportunity versions
- Rejected participation
- Withdrawn participation
- Closed opportunities
- Validated whitespace-only cosmetic changes

### HOLD

The system lacks sufficient reliable evidence or
encounters an inconsistent state.

Examples include:

- Missing application history
- Conflicting same-version payloads
- Invalid evidence provenance
- Agent or required context failures

HOLD prevents unsupported execution proposals.

## 8. Grounded Evidence Validation

The agent uses read tools to retrieve personal
context and opportunity information.

The validation layer checks:

- Successful tool invocation
- Required evidence source availability
- Canonical source identifiers
- Previous opportunity snapshots
- Event change payload consistency
- Missing or fabricated source references
- Schedule evidence requirements

Evidence enrichment uses actual successful tool
responses rather than invented source data.

Evidence provenance validation does not independently
establish the semantic truth of every generated claim.

## 9. Personalized Scheduling

The scheduling engine considers:

- Opportunity deadline
- Application progress
- Completed and pending tasks
- Required and optional tasks
- Task duration estimates
- Task dependencies
- Calendar availability
- Existing busy intervals
- Weekly availability limits

Required preparation tasks receive priority.

Optional tasks may be deferred when available
preparation time is insufficient.

The scheduler uses deterministic allocation rules
and does not claim globally optimal scheduling.

## 10. Human Approval and Execution

The approval coordinator validates eligible ACT
decisions and proposed preparation schedules before
creating persistent approval requests.

Proposal integrity is protected using payload hashes
and idempotency keys.

~~~text
PENDING_APPROVAL
        |
        +-- Reject --> REJECTED
        |
        +-- Approve --> APPROVED
                            |
                       Explicit Execute
                            |
                        EXECUTING
                            |
                   +--------+--------+
                   |                 |
                EXECUTED           FAILED
~~~

Cancellation and expiration are also supported
under the applicable approval transition rules.

Execution validates approval status, payload
integrity, relevant context, current opportunity
state, schedule feasibility, and conflicts.

Rejected and unauthorized execution attempts
are blocked by the backend.

Approval does not automatically execute an action.

## 11. Persistence and Replay

SQLite is used for:

- Opportunity snapshots
- Event history
- User context fingerprints
- Approval requests
- Approval audit records
- Simulated calendar events

The dedicated replay server uses a fixed clock:

2026-12-14 20:00 KST

Each replay process creates an isolated database.

The system does not perform real external calendar
actions.

## 12. Frontend Architecture

| Route | Responsibility |
|---|---|
| / | Overview and environment status |
| /opportunities | Live evaluation and decision inspection |
| /approvals | Approval, rejection, and execution |
| /calendar | Simulated preparation schedule |
| /traces | Archived trace inspection |
| /evaluation | Historical benchmark visualization |

The frontend communicates with FastAPI through
a centralized API client and TanStack Query.

The application runs in both development and
production modes.

## 13. Evaluation Evidence Flow

~~~text
Archived Evaluation Artifacts
             |
   Evidence Synchronization
             |
    Consistency Validation
             |
    Generated Frontend Data
             |
     +-------+-------+
     |               |
Trace Explorer   Evaluation Dashboard
~~~

Generated frontend data is recreated from archived
evaluation artifacts.

The archived Trace Explorer does not represent
current-session live tracing.

## 14. Safety Boundaries

- Synthetic demonstration fixtures
- Local single-user execution
- Explicit approval and separate execution
- Backend enforcement of rejection
- Payload integrity validation
- Duplicate-event suppression
- Simulated calendar integration
- No production authentication
- No continuous external opportunity monitoring

## 15. Implementation Scope

The current architecture is intended for a reproducible
personal agent hackathon demonstration.

Production authentication, continuous monitoring,
real calendar integrations, and broader multi-user
deployment remain outside the implementation scope.
