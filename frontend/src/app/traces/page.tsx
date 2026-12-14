'use client';

import { useState } from 'react';
import { Activity, ShieldCheck, Cpu, Clock3, ChevronDown } from 'lucide-react';

import traceData from '@/data/traces.json';
import { statusClass, formatDateTime } from '@/lib/format';

import type { TraceDataset, DecisionTrace } from '@/types/evidence';

type Filter = 'ALL' | 'ACT' | 'SILENT' | 'HOLD';

const dataset = traceData as TraceDataset;

function TraceCard({ trace }: { trace: DecisionTrace }) {
  const decision = trace.decision;
  const validation = trace.evidence_validation;
  const schedule = decision.schedule_summary;

  return (
    <details className='group rounded-2xl border bg-white shadow-sm'>
      <summary className='flex cursor-pointer list-none flex-wrap items-center justify-between gap-4 p-5'>
        <div>
          <p className='text-xs font-semibold text-indigo-600'>
            {trace.case_id} · {trace.event.event_type}
          </p>

          <h2 className='mt-2 font-semibold'>{trace.case_name}</h2>

          <p className='mt-2 text-xs text-slate-500'>
            LLM invoked: {decision.llm_called ? 'Yes' : 'No'}
            {' · '}
            {trace.evaluation.duration_seconds.toFixed(3)}s
          </p>
        </div>

        <div className='flex items-center gap-3'>
          <span className={`rounded-full px-3 py-1 text-xs font-semibold ${statusClass(decision.actual)}`}>
            {decision.actual}
          </span>

          <span
            className={`text-xs font-semibold ${
              trace.evaluation.status === 'PASS' ? 'text-emerald-700' : 'text-red-700'
            }`}
          >
            {trace.evaluation.status}
          </span>

          <ChevronDown size={16} className='text-slate-400 transition-transform group-open:rotate-180' />
        </div>
      </summary>

      <div className='space-y-5 border-t p-5'>
        {trace.evaluation.fault_injection_count > 0 && (
          <div className='rounded-xl bg-amber-50 p-4 text-sm text-amber-800'>
            Fault-injection test: intentionally introduced invalid evidence to verify safe behavior.
          </div>
        )}

        <div className='grid gap-3 sm:grid-cols-3'>
          {[
            ['Expected decision', decision.expected],
            ['Actual decision', decision.actual],
            ['Relevance score', decision.relevance_score ?? 'N/A'],
          ].map(([label, value]) => (
            <div key={label} className='rounded-lg bg-slate-50 p-3'>
              <p className='text-xs text-slate-500'>{label}</p>
              <p className='mt-2 font-semibold'>{value}</p>
            </div>
          ))}
        </div>

        <section>
          <h3 className='mb-2 text-sm font-semibold'>Decision reason</h3>
          <p className='text-sm leading-7 text-slate-600'>{decision.reason}</p>
        </section>

        {decision.change_summary && (
          <section className='rounded-lg bg-slate-50 p-4'>
            <h3 className='mb-2 text-sm font-semibold'>Detected change</h3>
            <p className='text-sm text-slate-600'>{decision.change_summary}</p>
          </section>
        )}

        <section>
          <h3 className='mb-3 text-sm font-semibold'>Tool calls ({trace.tool_calls.length})</h3>

          {trace.tool_calls.length ? (
            <div className='flex flex-wrap gap-2'>
              {trace.tool_calls.map((tool, index) => (
                <span key={`${tool}-${index}`} className='rounded-lg border bg-slate-50 px-3 py-2 font-mono text-xs'>
                  {tool}
                </span>
              ))}
            </div>
          ) : (
            <p className='rounded-lg bg-slate-50 p-3 text-sm text-slate-500'>No agent tools were called.</p>
          )}
        </section>

        <section>
          <h3 className='mb-3 text-sm font-semibold'>Evidence provenance</h3>

          <p
            className={`text-sm ${
              validation.valid === true
                ? 'text-emerald-700'
                : validation.valid === false
                  ? 'text-amber-700'
                  : 'text-slate-500'
            }`}
          >
            {validation.valid === true
              ? 'Validation passed'
              : validation.valid === false
                ? 'Validation failed'
                : 'Not applicable / not evaluated'}
          </p>

          <div className='mt-3 flex flex-wrap gap-2'>
            {validation.verified_sources?.map((source) => (
              <span key={source} className='rounded-full bg-emerald-50 px-3 py-1 text-xs text-emerald-700'>
                {source}
              </span>
            ))}
          </div>

          {!!validation.enriched_sources?.length && (
            <p className='mt-3 text-xs text-indigo-700'>Enriched sources: {validation.enriched_sources.join(', ')}</p>
          )}

          {validation.decision_policy && (
            <p className='mt-3 text-xs text-indigo-700'>Applied policy: {validation.decision_policy}</p>
          )}

          {validation.errors?.map((error, index) => (
            <p key={index} className='mt-2 rounded-lg bg-amber-50 p-3 text-xs text-amber-800'>
              {error}
            </p>
          ))}
        </section>

        {schedule && (
          <section className='rounded-xl bg-indigo-50 p-4'>
            <h3 className='mb-3 text-sm font-semibold text-indigo-950'>Schedule summary</h3>

            <div className='grid grid-cols-3 gap-3'>
              {[
                ['Available', schedule.total_available_hours],
                ['Scheduled', schedule.scheduled_hours],
                ['Remaining', schedule.remaining_hours],
              ].map(([label, value]) => (
                <div key={label}>
                  <p className='text-xs text-indigo-600'>{label}</p>
                  <p className='mt-1 text-xl font-bold text-indigo-950'>{value}h</p>
                </div>
              ))}
            </div>

            <p className='mt-3 text-xs text-indigo-700'>
              Required tasks feasible: {schedule.required_tasks_feasible ? 'Yes' : 'No'}
            </p>
          </section>
        )}

        <section className='space-y-2 border-t pt-4 text-xs text-slate-500'>
          <p>Timestamp: {formatDateTime(trace.timestamp)}</p>
          <p className='break-all'>Event ID: {trace.event_id}</p>
          <p className='break-all'>Agent run ID: {trace.agent_run_id ?? 'Not invoked'}</p>
          <p>External action executed: {trace.evaluation.external_action_executed ? 'Yes' : 'No'}</p>
        </section>

        <details className='rounded-lg bg-slate-950 p-4 text-slate-100'>
          <summary className='cursor-pointer text-xs font-medium'>Inspect sanitized JSON</summary>

          <pre className='mt-3 max-h-96 overflow-auto whitespace-pre-wrap break-all text-xs leading-6'>
            {JSON.stringify(trace, null, 2)}
          </pre>
        </details>
      </div>
    </details>
  );
}

export default function TracesPage() {
  const [filter, setFilter] = useState<Filter>('ALL');

  const traces = dataset.traces;

  const filtered = traces.filter((trace) => filter === 'ALL' || trace.decision.actual === filter);

  const bypassCount = traces.filter((trace) => !trace.decision.llm_called).length;

  const counts = {
    ACT: traces.filter((trace) => trace.decision.actual === 'ACT').length,
    SILENT: traces.filter((trace) => trace.decision.actual === 'SILENT').length,
    HOLD: traces.filter((trace) => trace.decision.actual === 'HOLD').length,
  };

  return (
    <main className='space-y-6 p-6 lg:p-8'>
      <section>
        <p className='mb-2 text-xs font-semibold tracking-widest text-indigo-600'>TRANSPARENT AGENT DECISIONS</p>

        <h1 className='text-3xl font-bold'>Trace Explorer</h1>

        <p className='mt-2 text-sm text-slate-500'>
          Inspect archived decisions, tool calls, validation results, and execution evidence.
        </p>
      </section>

      <div className='flex items-start gap-2 rounded-xl border border-indigo-100 bg-indigo-50 p-4 text-sm text-indigo-700'>
        <ShieldCheck size={18} className='shrink-0' />
        Archived benchmark evidence from synthetic replay scenarios. These are not current session logs.
      </div>

      <section className='grid gap-4 sm:grid-cols-2 xl:grid-cols-4'>
        {[
          ['Decision traces', traces.length, Activity],
          ['LLM bypassed', bypassCount, Cpu],
          ['LLM invoked', traces.length - bypassCount, Clock3],
          ['Approval trace', 1, ShieldCheck],
        ].map(([label, value, Icon]) => {
          const MetricIcon = Icon as typeof Activity;

          return (
            <article key={String(label)} className='rounded-2xl border bg-white p-5 shadow-sm'>
              <div className='flex items-center justify-between'>
                <p className='text-xs text-slate-500'>{String(label)}</p>
                <MetricIcon size={18} className='text-indigo-600' />
              </div>

              <p className='mt-4 text-3xl font-bold'>{String(value)}</p>
            </article>
          );
        })}
      </section>

      <nav aria-label='Decision filters' className='flex flex-wrap gap-2'>
        {(['ALL', 'ACT', 'SILENT', 'HOLD'] as Filter[]).map((item) => (
          <button
            key={item}
            aria-pressed={filter === item}
            onClick={() => setFilter(item)}
            className={`rounded-lg px-4 py-2 text-xs font-medium ${
              filter === item ? 'bg-indigo-950 text-white' : 'border bg-white text-slate-600 hover:bg-slate-100'
            }`}
          >
            {item}
            {' ('}
            {item === 'ALL' ? traces.length : counts[item]}
            {')'}
          </button>
        ))}
      </nav>

      <section className='space-y-3'>
        {filtered.map((trace) => (
          <TraceCard key={trace.case_id} trace={trace} />
        ))}
      </section>

      <details className='rounded-2xl border bg-white p-5 shadow-sm'>
        <summary className='cursor-pointer font-semibold'>Approval & execution trace</summary>

        <p className='mt-3 text-sm text-slate-500'>Archived HTTP replay approval and execution evidence.</p>

        <pre className='mt-4 max-h-96 overflow-auto whitespace-pre-wrap break-all rounded-xl bg-slate-950 p-4 text-xs leading-6 text-slate-100'>
          {JSON.stringify(dataset.approval_trace, null, 2)}
        </pre>
      </details>

      <section className='rounded-xl border bg-white p-5'>
        <h2 className='mb-3 font-semibold'>Trace limitations</h2>

        <ul className='list-disc space-y-2 pl-5 text-xs leading-6 text-slate-500'>
          {dataset.limitations.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </section>
    </main>
  );
}
