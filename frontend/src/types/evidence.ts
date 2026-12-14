import type { DecisionType } from "./api";

export interface DecisionTrace {
  schema_version: number;
  trace_type: string;
  case_id: string;
  case_name: string;
  event_id: string;
  agent_run_id: string | null;
  timestamp: string;
  simulation: boolean;

  event: {
    opportunity_id: string;
    event_type: string;
    version: number;
    received_at: string;
    opportunity_changed?: boolean;
    user_context_changed?: boolean;
  };

  decision: {
    expected: DecisionType;
    actual: DecisionType;
    llm_called: boolean;
    eligible: boolean | null;
    relevance_score: number | null;
    reason: string;
    change_summary: string | null;
    requires_approval: boolean | null;
    next_steps_count: number;

    schedule_summary: {
      total_available_hours: number;
      total_estimated_hours: number;
      required_hours: number;
      scheduled_hours: number;
      remaining_hours: number;
      required_tasks_feasible: boolean;
      all_tasks_feasible: boolean;
    } | null;
  };

  tool_calls: string[];

  evidence_validation: {
    valid: boolean | null;
    verified_sources: string[] | null;
    missing_sources: string[] | null;
    enriched_sources: string[] | null;
    decision_policy: string | null;
    decision_before_cosmetic_policy: string | null;
    errors: string[] | null;
    skipped: boolean | null;
  };

  evaluation: {
    status: string;
    duration_seconds: number;
    fault_injection_count: number;
    external_action_executed: boolean;
  };
}

export interface TraceDataset {
  project: string;
  execution_mode: string;
  trace_count: number;
  traces: DecisionTrace[];
  approval_trace: unknown;
  limitations: string[];
}

export interface ComparisonMetric {
  before: number;
  after: number;
  improvement_percentage_points: number;
}

export interface BenchmarkCase {
  id: string;
  name: string;
  expected_decision: string;
  before_decision: string;
  after_decision: string;
  before_status: string;
  after_status: string;
  resolved: boolean;
  regression: boolean;
}

export interface BenchmarkComparison {
  schema_version: number;
  project: string;
  generated_at: string;

  comparison: {
    before_commit: string;
    after_commit: string;
    before_git_dirty: boolean;
    after_git_dirty: boolean;
    replay_time: string;
    configured_model: string;
    scenario_count: number;
    resolved_cases: string[];
    regression_cases: string[];
  };

  metrics: Record<string, ComparisonMetric>;
  cases: BenchmarkCase[];
  limitations: string[];
}
