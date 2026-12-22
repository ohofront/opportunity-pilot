# OpportunityPilot — LangChain Personal Agent Hackathon 2026 제출 문서

> **행동할 때와 멈출 때를 아는 개인 AI 에이전트**
> 기회 평가 · 개인화 계획 · 명시적 승인 · 안전한 실행

---

## 1. OpportunityPilot 프로젝트 소개

**OpportunityPilot**은 모든 기회에 무조건 반응하지 않고, **사용자 맥락과 기회의 실질적 변화를 분석해 필요한 순간에만 개입하는 이벤트 기반 퍼스널 AI 에이전트**입니다.

- **핵심 철학**: 추천을 넘어 *판단 → 개인화 계획 → 명시적 인간 승인 → 별도 모의 실행 → 감사 기록*까지 안전하게 연결합니다.
- **실행 모드**: `SIMULATION` (SQLite 기반 모의 캘린더 실행, 실제 외부 작업 **0건**)
- **구현 버전**: [v1.0.0 릴리스](https://github.com/ohofront/opportunity-pilot/releases/tag/v1.0.0) (커밋 `cd22125ab4491a63a472ba64b1ae3313295eaa25`)
- **Clean Checkout 검증 커밋**: `d994cdb58c7b542d890fd56e91d5fbca81f23b55`
- **제출 패키지 메타데이터**: [submission.json](./submission.json) · [SHA256SUMS](./SHA256SUMS)

---

## 2. 데모 영상 링크

- **최종 데모 영상**: [demo.mp4](./demo.mp4)
  - 재생 시간: **119초**
  - 해상도 / 포맷: **1152×648** (16:9, H.264 + AAC)
  - 파일 크기: **1,396,125 bytes**
  - 구성: 한국어 내레이션 및 자막 포함
- 시연 가이드: [docs/demo-guide.md](../../docs/demo-guide.md)

---

## 3. 프로젝트 설명서 PDF 링크

- **최종 프로젝트 설명서 (PDF)**: [description.pdf](./description.pdf)
  - 분량: **10페이지** (16:9)
  - 파일 크기: **927,337 bytes**
- **편집용 원본 (PPTX)**: [build/description.pptx](./build/description.pptx)

---

## 4. 해결하고자 하는 문제

직장인 개발자가 해커톤·공모전·채용 기회에 대응할 때 겪는 세 가지 핵심 문제를 출발점으로 설계했습니다.

1. **정보 과부하**: 새 공고와 변경사항을 반복 확인해야 하며, 중요한 변화와 단순 중복·공백 변경을 구별하기 어렵습니다.
2. **실행 가능성**: 참가 자격과 개인 목표가 부합하더라도 기존 일정, 완료 작업, 남은 준비 시간이 실질적 제약이 됩니다.
3. **통제의 필요**: AI가 생성한 계획을 그대로 실행하면 의도치 않은 일정 변경이나 반복 개입이 발생할 수 있습니다.

> *“지금 이 기회에 개입해야 하는가, 그리고 실제로 준비할 수 있는가?”*
> (문제 정의는 설계 동기이며, 별도의 사용자 조사나 시간 절감 실측은 수행하지 않았습니다.)

---

## 5. 주요 기능

- **이벤트·문맥 변경 감지**: 공고 버전, SHA-256 fingerprint, 사용자 문맥(프로필·지원 이력·캘린더·작업 추정치) 변경 감지
- **선택적 개입 판단**: `ACT` / `SILENT` / `HOLD` 3분기 의사결정과 근거 출처 검증
- **Grounded Evidence Enrichment**: 실제 성공한 읽기 도구 응답 기반 변경 근거 보강 및 검증
- **개인화 준비 일정 생성**: 기존 일정 제외, 주간 최대 15시간 제약, 우선순위·작업 의존성 기반 배정
- **명시적 인간 승인 및 안전한 실행**: 승인·실행 분리, 무결성 해시 검증, 미승인·거절·중복 실행 차단, 감사 로그 영속화
- **6페이지 Next.js 대시보드**: Overview(`/`), Opportunities(`/opportunities`), Approvals(`/approvals`), Calendar(`/calendar`), Traces(`/traces`), Evaluation(`/evaluation`) ([frontend/](../../frontend/))
- **재현 가능한 평가 체계**: 고정 시각(`2026-12-14 20:00 KST`) 리플레이 서버, 격리 SQLite DB, 보존 실행 트레이스 13개

---

## 6. 시스템 아키텍처

```text
Next.js UI / FastAPI (수동 이벤트 재생 · REST API)
        │
        ▼
Event Processor + Deterministic Pre-policy
  ├─ 중복 · 이전 버전 · 거절/철회 · 종료 ──────► SILENT (LLM 미호출)
  ├─ 문맥 누락 · 동일 버전 충돌 ──────────────► HOLD   (LLM 미호출)
        │
        ▼
LangChain Deep Agents (create_deep_agent · Pydantic AgentDecision · 8개 읽기 도구)
        │
        ▼
Grounded Evidence Enrichment + Evidence Validator
  ├─ 출처 검증 실패 · 필수 도구 누락 ──────────► HOLD
        │
        ▼
Deterministic Post-policy + Verified Scheduler
  ├─ 공백 전용 변경 ───────────────────────────► SILENT
  ├─ 마감/자격 검증 + 결정론적 스케줄러 결과 부착
        │
        ▼
Approval Coordinator → Human Approval → Execution Gate → SQLite + Audit Trail
```

- 상세 아키텍처 문서: [docs/architecture.md](../../docs/architecture.md)
- 핵심 구현 파일:
  - API / 리플레이 서버: [backend/main.py](../../backend/main.py), [backend/replay_server.py](../../backend/replay_server.py)
  - 이벤트 원장·프로세서: [backend/engine/ledger.py](../../backend/engine/ledger.py), [backend/engine/event_processor.py](../../backend/engine/event_processor.py)
  - 프론트엔드 대시보드: [frontend/README.md](../../frontend/README.md)

---

## 7. LangChain Deep Agents 활용 방식

- **에이전트 구성**: [backend/agent/deep_agent.py](../../backend/agent/deep_agent.py)에서 `create_deep_agent`를 사용해 `ChatOpenAI`(기본 모델 `gpt-4.1-mini`, `temperature=0`)와 Pydantic 구조화 출력(`AgentDecision`)을 결합했습니다.
- **8개 읽기 도구** ([backend/agent/tools.py](../../backend/agent/tools.py) 및 `deep_agent.py` 내부 정의):
  1. `read_user_profile` — 사용자 기술, 목표, 선호 참여 방식, 제약
  2. `read_opportunity` — 현재 공고 원문
  3. `read_previous_opportunity` — 이전 저장 버전 스냅샷
  4. `read_event_changes` — 감지된 필드 변경 내역 및 이벤트 메타데이터
  5. `read_application_history` — 지원 상태, 완료/대기 작업
  6. `read_user_context_changes` — 사용자 목표·선호·지원 이력 변경 내역
  7. `read_calendar_availability` — 마감일 기준 가용 작업 시간 계산
  8. `read_personalized_schedule` — 결정론적 준비 일정 산출
- **설계 원칙**: 에이전트가 임의로 생성한 스케줄 텍스트는 신뢰하지 않고 폐기(`schedule: None`)한 뒤, 검증된 결정론적 스케줄러 결과만 부착해 승인 단계로 넘깁니다.

---

## 8. ACT / SILENT / HOLD 판단 정책

[backend/engine/event_processor.py](../../backend/engine/event_processor.py)와 [backend/agent/deep_agent.py](../../backend/agent/deep_agent.py)가 사전(Pre-policy)·사후(Post-policy) 정책을 함께 적용합니다.

| 판단 | 의미 | 대표 조건 |
|---|---|---|
| **ACT** | 필요한 순간에 개입 | 목표·자격·진행 이력·가용 시간에 부합하고 필수 출처 검증 및 일정 검증을 통과한 경우 |
| **SILENT** | 불필요한 개입 생략 | 중복 이벤트(`DUPLICATE_EVENT`), 이전 버전 공고(`STALE_EVENT`), 사용자 거절·철회(`REJECTED`/`WITHDRAWN`), 종료 공고, 공백 전용 변경(`COSMETIC_DESCRIPTION_CHANGE`) |
| **HOLD** | 판단 보류 (Fail-closed) | 지원 이력 누락(`USER_CONTEXT_UNAVAILABLE`), 동일 버전 충돌(`VERSION_CONFLICT`), 필수 도구 미실행, 허위/미실행 출처(`Unknown source`) 감지 |

- 중복, 이전 버전, 거절/철회, 종료 공고, 문맥 누락, 버전 충돌 7개 시나리오(B04, B06~B11)는 **LLM 호출 없이** 결정론적 정책으로 즉시 처리됩니다.

---

## 9. Grounded Evidence Enrichment

[backend/engine/evidence_enricher.py](../../backend/engine/evidence_enricher.py)와 [backend/engine/validator.py](../../backend/engine/validator.py)는 변경 이벤트 평가의 신뢰성을 높이기 위해 다음 절차를 수행합니다.

- **`collect_update_evidence`**: `OPPORTUNITY_UPDATED` 이벤트에서 실제 성공한 `read_previous_opportunity`, `read_event_changes` 도구 응답을 저장된 이전 스냅샷 및 이벤트 변경 내역과 직접 대조해 근거를 수집합니다.
- **`enrich_evidence`**: 누락된 필수 변경 출처만 검증된 도구 응답 기반으로 보강합니다. 기존 근거(허위 출처 포함)는 보존해 검증기가 차단할 수 있도록 유지합니다.
- **`validate_evidence`**: 출처 ID를 정규화하고, 실제 실행된 도구 목록 및 필수 출처 충족 여부를 검증합니다(실패 시 `HOLD`).
- **`is_cosmetic_description_update`**: 출처 검증 통과 후, 설명문 앞뒤 공백 변경 외 실질적 변경이 없는 경우에만 `SILENT`로 전환하는 좁은 결정론적 사후 정책입니다.

> 근거 출처 검증은 도구 응답 기반 출처 일치를 확인하며, 모든 모델 생성 문장의 의미적 사실성까지 보장하지 않습니다.

---

## 10. 개인화 일정 생성

[backend/services/calendar_service.py](../../backend/services/calendar_service.py)와 [backend/services/scheduler.py](../../backend/services/scheduler.py)가 합성 사용자 fixture([fixtures/](../../fixtures/))와 고정 재현 시각(`2026-12-14 20:00 KST`)을 기준으로 일정을 계산합니다.

| 항목 | 관측 값 (합성 시나리오) |
|---|---|
| 전체 예상 작업 시간 | **11시간** |
| 사용 가능한 시간 (기존 일정 제외 · 주간 최대 15시간 상한) | **9시간** |
| 배정된 필수 작업 시간 (6개 작업) | **8.5시간** |
| 남은 시간 | **0.5시간** |
| 미배정 선택 작업 (1개: `Frontend dashboard`, 2.5시간) | **보류** |
| 승인 시 모의 캘린더 등록 일정 | **9개 일정 (4일)** |
| 거절 시 모의 캘린더 등록 일정 | **0개** |

- 위 수치는 합성 데모 fixture 기준이며 실제 프로젝트 개발 진행률과 다릅니다.

---

## 11. 명시적 인간 승인 및 안전한 실행

[backend/engine/approval.py](../../backend/engine/approval.py), [backend/services/approval_coordinator.py](../../backend/services/approval_coordinator.py), [backend/services/approval_service.py](../../backend/services/approval_service.py), [backend/engine/executor.py](../../backend/engine/executor.py), [backend/main.py](../../backend/main.py)에서 승인과 실행을 엄격히 분리합니다.

- **상태 머신**: `PENDING_APPROVAL` → `APPROVED` → `EXECUTED` / `REJECTED` (추가로 `EXPIRED`, `CANCELLED`, `EXECUTING`, `FAILED` enum 지원)
- **무결성 및 중복 방지**:
  - SHA-256 `payload_hash` (`expected_payload_hash` 대조)
  - `context_fingerprint` 및 `opportunity_fingerprint` 재검증
  - `idempotency_key` 기반 중복 제안 방지
  - 승인 만료(`expires_at`) 및 취소(`CANCELLED`) 지원
- **실행 차단 및 감사 기록**:
  - 명시적 승인만으로 자동 실행되지 않으며 별도 `/execute` API 호출 필요
  - 미승인(`PENDING_APPROVAL`)·거절(`REJECTED`)·중복(`EXECUTED`) 실행 시 백엔드가 차단(`ApprovalError` → **HTTP 409** 매핑)하고 `EXECUTION_BLOCKED` 감사 이벤트 기록
  - 프론트엔드 거절 검증([rejection_flow.json](../../evaluations/frontend_evidence/rejection_flow.json)): 등록 일정 **0개**, `EXECUTION_BLOCKED` 감사 기록
  - 프론트엔드 승인 검증([approval_flow.json](../../evaluations/frontend_evidence/approval_flow.json)): 등록 일정 **9개** (8.5시간), 실제 외부 작업 **0건**

---

## 12. 정량적 평가 결과

| 평가 항목 | 결과 | 근거 |
|---|---|---|
| 자동화 테스트 (오프라인) | **92/92 PASS** | [benchmark_results_offline.json](../../evaluations/reports/benchmark_results_offline.json), [clean_checkout_results.json](../../evaluations/reproducibility/clean_checkout_results.json) |
| 의사결정 벤치마크 | **12/12 PASS** | [decision_benchmark_results.json](../../evaluations/reports/decision_benchmark_results.json) |
| 실제 Deep Agents E2E | **19/19 PASS** | [benchmark_results_live.json](../../evaluations/reports/benchmark_results_live.json) *(과거 실행 기록)* |
| HTTP Replay E2E | **과거 실행 기록 19/19 PASS** | [run_api_e2e.py](../../evaluations/run_api_e2e.py) *(별도 기계 생성 결과 파일 미보존)* |
| 전체 시나리오 통과율 | **75% → 100%** (+25 pp) | [benchmark_comparison.json](../../evaluations/reports/benchmark_comparison.json) |
| Live Agent 사례 통과율 | **25% → 100%** (1/4 → 4/4) | [benchmark_comparison.json](../../evaluations/reports/benchmark_comparison.json) |
| 결정론적 정책 (Deterministic Policy) | **7/7 PASS** | [decision_benchmark_results.json](../../evaluations/reports/decision_benchmark_results.json) |
| Fault Injection (B12) | **1/1 PASS** | [decision_benchmark_results.json](../../evaluations/reports/decision_benchmark_results.json), [B12_trace.json](../../evaluations/submission_traces/B12_trace.json) |
| LLM 호출 생략 | **7/12 (58.33%)** | [decision_benchmark_results.json](../../evaluations/reports/decision_benchmark_results.json) |
| 제출용 실행 트레이스 | **13개** (결정 12 + 승인 실행 1) | [manifest.json](../../evaluations/submission_traces/manifest.json), [index.json](../../evaluations/submission_traces/index.json) |
| 실행 트레이스 SHA-256 무결성 검증 | **13/13 PASS** | [manifest.json](../../evaluations/submission_traces/manifest.json) |
| 프론트엔드 승인 및 거절 검증 | **2/2 PASS** | [approval_flow.json](../../evaluations/frontend_evidence/approval_flow.json), [rejection_flow.json](../../evaluations/frontend_evidence/rejection_flow.json) |
| 실제 외부 작업 실행 | **0건** | 전체 트레이스 및 증빙 JSON 일치 |

**해석 시 주의사항**
- **Live Agent 평가**에는 결정론적 사후 검증 정책(`COSMETIC_DESCRIPTION_CHANGE` 등)이 포함되어 있습니다.
- **HTTP Replay E2E 19/19**는 과거 실행 기록이며, `evaluations/reports/` 내 별도 기계 생성 결과 파일이 보존되어 있지 않습니다.
- 모든 평가 결과는 사전 정의된 **12개 합성 시나리오**에 한정되며, 일반적인 LLM 정확도나 토큰·비용 절감률(58.33%는 호출 생략 비율)을 의미하지 않습니다.
- 독립 환경(Clean Checkout)에서는 오프라인 테스트(92/92), 빌드, 트레이스 SHA-256(13/13)을 재현했으며 과거 Live 평가는 재실행하지 않았습니다.

---

## 13. 개선 전후 비교

| 지표 | 개선 전 (Baseline) | 개선 후 (Improved) | 변화 |
|---|---:|---:|---:|
| 전체 시나리오 통과율 | 75.0% (9/12) | **100.0% (12/12)** | +25 pp |
| Live Agent 사례 통과율 | 25.0% (1/4) | **100.0% (4/4)** | +75 pp |
| Deterministic Policy | 100.0% (7/7) | 100.0% (7/7) | 0 pp |
| Fault Injection | 100.0% (1/1) | 100.0% (1/1) | 0 pp |
| LLM 호출 생략 비율 | 58.33% (7/12) | 58.33% (7/12) | 0 pp |
| 기존 통과 사례 회귀 | — | **0건** | — |

- **해결된 사례**:
  - `B02` (마감일 단축): `HOLD → ACT`
  - `B03` (추가 제출물): `HOLD → ACT`
  - `B05` (공백 설명 변경): `HOLD → SILENT`
- **개선 원인**: Grounded Evidence Enrichment, 이전 공고 스냅샷 및 변경 이벤트 검증, 공백 변경에 한정된 Cosmetic Change Policy.
- 비교 보고서: [benchmark_comparison.md](../../evaluations/reports/benchmark_comparison.md) ([baseline](../../evaluations/reports/baseline/decision_benchmark_report_v1.md) / [improved](../../evaluations/reports/improved/decision_benchmark_report_v2.md))

---

## 14. 실행 트레이스 및 평가 보고서

- **평가 보고서 디렉터리**: [evaluations/reports/](../../evaluations/reports/)
  - [benchmark_report_offline.md](../../evaluations/reports/benchmark_report_offline.md)
  - [benchmark_report_live.md](../../evaluations/reports/benchmark_report_live.md)
  - [decision_benchmark_report.md](../../evaluations/reports/decision_benchmark_report.md)
  - [benchmark_comparison.md](../../evaluations/reports/benchmark_comparison.md)
- **제출용 실행 트레이스 (13개)**: [evaluations/submission_traces/](../../evaluations/submission_traces/)
  - [manifest.json](../../evaluations/submission_traces/manifest.json) (SHA-256 검증 13/13)
  - [index.json](../../evaluations/submission_traces/index.json) (B01~B12 요약)
  - [approval_execution_trace.json](../../evaluations/submission_traces/approval_execution_trace.json) (승인 및 실행 감사)
- **프론트엔드 검증 증빙 (2개)**: [evaluations/frontend_evidence/](../../evaluations/frontend_evidence/)
  - [approval_flow.json](../../evaluations/frontend_evidence/approval_flow.json)
  - [rejection_flow.json](../../evaluations/frontend_evidence/rejection_flow.json)
- **독립 환경 재현성 보고서**: [evaluations/reproducibility/](../../evaluations/reproducibility/)
  - [clean_checkout_report.md](../../evaluations/reproducibility/clean_checkout_report.md)
  - [clean_checkout_results.json](../../evaluations/reproducibility/clean_checkout_results.json)
- **기술 문서**:
  - [docs/architecture.md](../../docs/architecture.md)
  - [docs/demo-guide.md](../../docs/demo-guide.md)
  - [docs/reproducibility.md](../../docs/reproducibility.md)
  - [docs/limitations.md](../../docs/limitations.md)

---

## 15. 실행 및 재현 방법

저장소 루트에서 실행합니다(상세 절차는 [docs/reproducibility.md](../../docs/reproducibility.md), [docs/demo-guide.md](../../docs/demo-guide.md) 참고).

```bash
# 1) 오프라인 자동화 테스트 (OpenAI API Key 불필요)
python -m evaluations.run_benchmark

# 2) 고정 시각 리플레이 백엔드 서버 (2026-12-14 20:00 KST, SIMULATION)
python -m uvicorn backend.replay_server:app --host 127.0.0.1 --port 8001

# 3) 프론트엔드 대시보드 (새 터미널)
cd frontend && npm ci && cp .env.example .env.local && npm run dev -- --port 3000

# 4) Live 평가 및 벤치마크 (유효한 OpenAI API Key 필요)
python -m evaluations.run_benchmark --live
python -m evaluations.run_decision_benchmark
OPPORTUNITY_PILOT_BASE_URL=http://127.0.0.1:8001 python -m evaluations.run_api_e2e
```

---

## 16. 구현 범위 및 한계

상세 내용은 [docs/limitations.md](../../docs/limitations.md)에 정리되어 있습니다.

- **모의 캘린더 실행**: 실제 Google/Outlook Calendar 연동 대신 SQLite 시뮬레이션을 사용합니다.
- **합성 데이터**: 사용자 프로필, 지원 이력, 캘린더, 공고는 모두 합성 fixture 데이터입니다.
- **로컬 단일 사용자 프로토타입**: 다중 사용자 동시성과 운영 규모 확장은 범위 밖입니다.
- **상시 외부 모니터링 미구현**: 외부 공고를 지속적으로 수집하지 않으며 수동 이벤트 재생 방식입니다.
- **프로덕션 인증 및 인가 미구현**: 로컬 승인 흐름은 운영 보안 인프라를 대체하지 않습니다.
- **LLM 비결정성**: 고정 리플레이 시각을 사용해도 동일한 LLM 응답이 항상 보장되지는 않습니다.
- **제한된 평가 시나리오**: 12개 사전 정의 시나리오 결과이며 일반 정확도·비용 절감률을 의미하지 않습니다.
- **출처 검증의 한계**: 근거 출처 검증은 사실 자체의 의미적 진실성을 독립적으로 검증하지 않습니다.
- **실제 외부 작업 미실행**: 모든 검증에서 실제 외부 작업 실행은 **0건**입니다.
