# OpportunityPilot Reproducibility Report

## 1. Verification Overview

Independent clean-checkout verification was performed
on December 15, 2026, after merging Pull Request #5.

The objective was to verify that OpportunityPilot
could be installed, tested, and built using only
the files available from the Git repository.

## 2. Verified Source Revision

- Repository: ohofront/opportunity-pilot
- Branch: main
- Pull Request: #5
- Commit: d994cdb58c7b542d890fd56e91d5fbca81f23b55

The original development repository and the clean
verification checkout referenced the same commit.

The verification checkout initially had a clean
working tree.

## 3. Verification Environment

| Component | Observed Version |
|---|---|
| Operating System | macOS |
| Architecture | arm64 |
| Python | 3.15.2 |
| Node.js | 22.13.1 |
| npm | 10.9.2 |
| Git | 2.47.0 |
| Next.js | 16.5.1 |

A new Python virtual environment and new frontend
dependencies were installed in the verification checkout.

The existing development environment was not used
as the source of installed project dependencies.

## 4. Dependency Verification

### Backend

- Python virtual environment: Created
- requirements.txt installation: PASS
- pip check: PASS
- Broken requirements: None reported

### Frontend

- npm ci: PASS
- Packages added: 678
- Packages audited: 679
- Reported vulnerabilities: 0
- package-lock.json: Used for installation

Observed non-blocking warnings:

- ESLint 9.39.5 is no longer supported.
- Two packages were reported as extraneous.

The warnings did not prevent successful linting,
type checking, or production compilation.

The underlying extraneous package cause was not
independently investigated.

## 5. Clean Checkout Automated Tests

| Test Group | Result |
|---|---:|
| Evidence validator | 9/9 |
| User decision policy | 2/2 |
| Approval persistence | 8/8 |
| Database lifecycle | 4/4 |
| Approval service | 12/12 |
| Action executor | 15/15 |
| Approval coordinator | 12/12 |
| FastAPI endpoints | 16/16 |
| Evidence enrichment | 14/14 |
| Total | 92/92 |

- Test status: PASS
- Test execution time: 0.372 seconds
- Test failures: 0
- Live E2E: NOT_RUN

The clean-checkout offline suite reproduced the
previously recorded 92/92 passing automated tests.

## 6. Frontend Production Verification

| Verification | Result |
|---|---|
| Dependency installation | PASS |
| Evidence synchronization | PASS |
| ESLint | PASS |
| TypeScript type checking | PASS |
| Production compilation | PASS |
| Static page generation | PASS |
| Six core dashboard routes built | PASS |

The production build completed successfully from
the independent verification checkout.

Previously recorded browser-based production API
connectivity and HTTP route checks were performed
in the original development environment.

## 7. Trace Integrity Verification

All thirteen archived submission traces were
verified using SHA-256 hashes.

| Trace Type | Verified |
|---|---:|
| ACT | 3/3 |
| SILENT | 6/6 |
| HOLD | 3/3 |
| Approval execution | 1/1 |
| Total | 13/13 |

Additional checks:

- Unique trace identifiers: PASS
- Unique trace filenames: PASS
- Trace file existence: PASS
- Trace directory containment: PASS
- Manifest count consistency: PASS
- SHA-256 hash matching: PASS

The existing trace files and manifest were not
modified during verification.

## 8. Frontend Evidence Verification

The two previously recorded frontend verification
records were inspected in the clean checkout.

### Approval Evidence

- Approval status: EXECUTED
- Registered simulated calendar events: 9
- Scheduled preparation hours: 8.5
- Real external actions: 0
- Verification: PASS

### Rejection Evidence

- Approval status: REJECTED
- Recorded execution blocking: HTTP 409
- Registered calendar events: 0
- Real external actions: 0
- Verification: PASS

These are archived evidence consistency checks,
not newly executed browser interaction tests.

## 9. Privacy and Repository Checks

- Specified sensitive tracked-file patterns: No matches
- Specified OpenAI and LangSmith key patterns: No matches
- Local environment files: Excluded
- Local databases: Excluded
- Runtime traces: Excluded
- Frontend generated data: Excluded
- Installed dependencies and build artifacts: Excluded

These checks cover selected patterns in the verified
source revision.

They do not constitute a comprehensive security audit
or full Git history secret scan.

Manual privacy review remains necessary before
public distribution.

## 10. Historical Evaluation Comparison

| Metric | Original | Clean Checkout |
|---|---|---|
| Offline tests | 92/92 | 92/92 |
| Offline execution time | 0.399s | 0.372s |
| Production build | PASS | PASS |
| Evidence synchronization | PASS | PASS |
| Trace integrity | 13/13 | 13/13 |
| Live Agent E2E | 19/19 | NOT_RUN |
| HTTP Replay E2E | 19/19 | NOT_RUN |
| Decision benchmark | 12/12 | NOT_RUN |

The historical live benchmark results are preserved
separately from newly reproduced offline results.

Execution time differences are not presented as
performance optimization results.

## 11. Reproduction Commands

### Backend

~~~bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
python -m evaluations.run_benchmark
~~~

### Frontend

~~~bash
cd frontend
npm ci
cp .env.example .env.local
npm run sync:evidence
npm run lint
npx tsc --noEmit
npm run build
~~~

## 12. Preserved Verification Evidence

- evaluations/reproducibility/clean_checkout_results.json
- evaluations/reproducibility/clean_checkout_report.md
- evaluations/frontend_evidence/approval_flow.json
- evaluations/frontend_evidence/rejection_flow.json
- evaluations/submission_traces/manifest.json

Clean-checkout reports are stored separately from
the original benchmark reports.

## 13. Limitations

- Verification was performed on one macOS arm64 machine.
- Cross-platform compatibility was not established.
- Dependency installation requires package availability.
- Live benchmarks were not rerun in the clean checkout.
- Historical LLM outputs are not guaranteed to repeat.
- npm audit results apply to the observed audit run.
- SHA-256 matching verifies file integrity, not the
  semantic correctness of the recorded evidence.
- Pattern-based secret checks cannot guarantee the
  absence of all sensitive information.
- The verified revision predates final documentation
  and submission packaging changes.

## 14. Conclusion

The verified revision successfully reproduced the
offline backend test suite, frontend dependency
installation, evidence synchronization, production
build, and archived trace integrity checks.

This establishes clean-checkout reproducibility
within the documented verification environment.
