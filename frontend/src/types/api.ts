export type DecisionType =
  | "ACT"
  | "SILENT"
  | "HOLD";

export type ApprovalStatus =
  | "PENDING_APPROVAL"
  | "APPROVED"
  | "REJECTED"
  | "EXPIRED"
  | "EXECUTING"
  | "EXECUTED"
  | "FAILED"
  | "CANCELLED";

export interface HealthResponse {
  status: string;
  service: string;
  version: string;
  execution_mode: string;
  external_actions_enabled: boolean;
}

export interface ReplayInfo {
  mode: string;
  replay_time: string;
  session_id: string;
  simulation: boolean;
  external_actions_enabled: boolean;
  model_mode: string;
  isolated_database: boolean;
}

export interface ListResponse<T> {
  count: number;
  items: T[];
}

export interface ApprovalSummary {
  approval_id: string;
  opportunity_id: string;
  status: ApprovalStatus;
  title: string;
  payload_hash: string;
  created_at: string;
  expires_at: string;
  simulation: boolean;
}

export interface CalendarEvent {
  approval_id: string;
  title: string;
  start_at: string;
  end_at: string;
}

export interface CalendarResponse
  extends ListResponse<CalendarEvent> {
  simulation: boolean;
}

export interface Opportunity {
  opportunity_id: string;
  version: number;
  title: string;
  type: string;
  organizer: string;
  description: string;
  eligibility: {
    student_only: boolean;
    employed_allowed: boolean;
    company_approval_required: boolean;
  };
  participation_mode: string;
  topics: string[];
  deadline: string;
  deliverables: string[];
  source_url: string;
  status: string;
  is_demo_fixture: boolean;
}

export interface Evidence {
  source_id: string;
  fact: string;
}

export interface EvidenceValidation {
  valid?: boolean;
  verified_sources?: string[];
  enriched_sources?: string[];
  missing_sources?: string[];
  errors?: string[];
  skipped?: boolean;
}

export interface PersonalizedSchedule {
  available: boolean;
  applicable?: boolean;
  total_available_hours: number;
  total_estimated_hours: number;
  required_hours: number;
  scheduled_hours: number;
  remaining_hours: number;
  required_tasks_feasible: boolean;
  all_tasks_feasible: boolean;
  scheduled_tasks: {
    task_id: string;
    title: string;
    estimated_hours?: number;
  }[];
  unscheduled_tasks: {
    task_id: string;
    title: string;
    reason: string;
  }[];
}

export interface ProposedCalendarEvent {
  title: string;
  start: string;
  end: string;
}

export interface ApprovalDetail extends ApprovalSummary {
  user_id: string;
  event_id: string;
  action_type: string;
  description: string;
  payload: {
    deadline: string;
    events: ProposedCalendarEvent[];
    opportunity_fingerprint: string;
    scheduled_hours: number;
    scheduled_task_count: number;
  };
  context_fingerprint: string;
  idempotency_key: string;
  decided_at: string | null;
  decision_reason: string | null;
  executed_at: string | null;
  execution_result: {
    success: boolean;
    simulation: boolean;
    external_action_executed: boolean;
    simulated_action_executed: boolean;
    created_event_count: number;
    created_event_ids: string[];
  } | null;
}

export interface AgentDecision {
  decision: DecisionType;
  opportunity_id?: string;
  eligible?: boolean | null;
  relevance_score?: number;
  reason: string;
  evidence?: Evidence[];
  next_steps?: string[];
  deliverable_checklist?: string[];
  requires_approval?: boolean;
  change_summary?: string;
  impact_analysis?: string[];
  revised_plan?: string[];
  schedule?: PersonalizedSchedule | null;
  evidence_validation?: EvidenceValidation;
  llm_called?: boolean;
}

export interface EvaluationResponse {
  event: {
    event_id: string;
    event_type: string;
    received_at: string;
  };
  result: AgentDecision;
  approval_request?: ApprovalDetail | null;
  approval_error?: string | null;
  external_action_executed: boolean;
}

export interface AuditEntry {
  event_type: string;
  actor: string;
  created_at: string;
}
