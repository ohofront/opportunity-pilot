# OpportunityPilot Implementation Scope and Limitations

## 1. Implemented Scope

- Event-driven opportunity evaluation
- Opportunity and user context change detection
- Personal profile and application history tools
- Deep Agents integration
- ACT, SILENT, and HOLD decisions
- Deterministic policy gates
- Grounded evidence enrichment
- Evidence provenance validation
- Calendar-aware preparation scheduling
- Persistent approval requests
- Explicit approval and rejection
- Separate execution operations
- Simulated calendar execution
- Execution audit records
- Fixed-time isolated replay environment
- Reproducible evaluation framework
- Archived submission traces
- Six-page interactive frontend dashboard

## 2. Opportunity Data

Opportunity data is supplied through synthetic
demonstration fixtures.

The current system does not continuously monitor
external competition, job, or hackathon platforms.

The frontend manually triggers event replay.

Synthetic deadline changes and deliverables are
used for reproducible demonstrations and should
not be interpreted as verified organizer announcements.

## 3. Personal Context

User profiles, application histories, availability,
and task estimates are synthetic demonstration data.

The current implementation does not connect to
a real user's private email, calendar, or account
information.

## 4. Agent Decisions

The agent combines model-generated reasoning with
deterministic policies and evidence validation.

Live model responses may vary.

The observed relevance score is a model-generated
assessment rather than a calibrated probability.

Evidence provenance validation verifies selected
source and tool-response consistency conditions.

It does not guarantee the factual correctness
of every generated statement.

## 5. Scheduling

The scheduling engine depends on predefined task
duration estimates and calendar availability.

Known constraints include:

- Greedy scheduling rather than global optimization
- Dependence on accurate task estimates
- Newly added deliverables may require estimates
- Limited treatment of previously consumed weekly workload
- Limited support for overnight availability intervals

Deterministic schedule segments should be treated
as authoritative over informal model-generated
schedule descriptions.

## 6. Human Approval

The current implementation supports explicit approval,
rejection, cancellation, and applicable expiration rules.

Approval and execution are separate operations.

Payload integrity, context freshness, and execution
state are validated before simulated execution.

The local approval system is not a substitute for
production authentication or authorization infrastructure.

## 7. External Execution

Calendar execution is simulated in SQLite.

The current implementation does not:

- Create real Google Calendar events
- Create real Outlook Calendar events
- Submit external applications
- Register users for competitions
- Send external messages
- Perform financial transactions

No real external actions were executed in the
recorded demonstration scenarios.

## 8. Persistence and Concurrency

The replay server is intended for a local,
single-user demonstration.

Opportunity processing and approval creation are
not a single atomic transaction.

Broader concurrent multi-user workloads and aggregate
weekly capacity across multiple proposals have not
been comprehensively evaluated.

Production concurrency and scaling guarantees are
outside the current scope.

## 9. Evaluation

The decision benchmark contains twelve predefined
synthetic scenarios.

The reported results do not establish:

- General-purpose LLM accuracy
- Accuracy on unseen opportunity categories
- Production reliability guarantees
- Monetary cost savings
- Token consumption reductions

Live-agent cases include deterministic
post-validation policies.

Historical baseline and improved reports may
reference dirty working trees.

Fixed replay timestamps do not guarantee identical
model outputs.

## 10. Frontend Verification

The frontend was validated through:

- ESLint
- TypeScript type checking
- Production builds
- HTTP route checks
- Manual browser integration checks
- API-level execution restriction checks

A comprehensive automated browser testing suite
is not included.

Trace Explorer displays archived execution evidence,
not current-session live traces.

The frontend evidence synchronization script checks
selected consistency conditions rather than replacing
full integrity manifest validation.

## 11. Reproducibility

Clean-checkout verification was performed on
macOS arm64 using Python 3.15.2 and Node.js 22.13.1.

The offline automated test suite and frontend
production build were successfully reproduced.

Live benchmarks were not rerun in the independent
verification checkout.

Cross-platform reproducibility has not been established.

## 12. Security and Privacy

Local environment files, raw runtime traces, databases,
installed dependencies, and generated frontend data
are intended to remain excluded from Git.

The recorded secret-pattern checks cover selected
patterns in the verified revision.

These checks do not constitute a comprehensive
security audit.

Archived model-generated text and evaluation evidence
require manual privacy review before public release.

Production authentication is not implemented.

## 13. Future Work

- Continuous opportunity monitoring
- Real user-authorized personal context integrations
- Real calendar connectors
- Production authentication and authorization
- Stronger transactional coordination
- Concurrent multi-user validation
- Improved scheduling optimization
- Automated browser-based integration tests
- Live trace visualization
- Larger and unseen evaluation datasets
- Cross-platform reproducibility testing
- Supported dependency upgrades

These items are proposed future work and are not
claimed as implemented functionality.
