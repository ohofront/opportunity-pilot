'use client';

import Link from 'next/link';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Sparkles, Clock, CheckCircle2, Loader2, ShieldCheck, AlertCircle, ArrowRight } from 'lucide-react';

import { api } from '@/lib/api';
import { formatDateTime, statusClass } from '@/lib/format';
import type { Opportunity, ListResponse, EvaluationResponse } from '@/types/api';

export default function OpportunitiesPage() {
  const queryClient = useQueryClient();

  const opportunities = useQuery({
    queryKey: ['opportunities'],
    queryFn: () => api.get<ListResponse<Opportunity>>('/api/v1/opportunities'),
  });

  const evaluation = useMutation({
    mutationFn: (id: string) =>
      api.post<EvaluationResponse>(`/api/v1/opportunities/${encodeURIComponent(id)}/evaluate`),
    onSuccess: async () => {
      await Promise.all([
        queryClient.invalidateQueries({
          queryKey: ['approvals'],
        }),
        queryClient.invalidateQueries({
          queryKey: ['opportunities'],
        }),
      ]);
    },
  });

  const result = evaluation.data?.result;
  const schedule = result?.schedule;
  const approval = evaluation.data?.approval_request;
  const validation = result?.evidence_validation;

  return (
    <main className='space-y-6 p-6 lg:p-8'>
      <section>
        <p className='mb-2 text-xs font-semibold tracking-widest text-indigo-600'>OPPORTUNITY INTELLIGENCE</p>
        <h1 className='text-3xl font-bold tracking-tight'>Opportunities</h1>
        <p className='mt-2 text-sm text-slate-500'>
          Evaluate opportunities against your goals, preferences, and available preparation time.
        </p>
      </section>

      <div className='rounded-xl border border-indigo-100 bg-indigo-50 p-4 text-sm text-indigo-700'>
        <ShieldCheck className='mr-2 inline' size={18} />
        Local replay environment. Opportunity information is synthetic and external actions are disabled.
      </div>

      {opportunities.isPending && <p className='text-sm text-slate-500'>Loading opportunities...</p>}

      {opportunities.isError && (
        <p role='alert' className='text-sm text-red-600'>
          {opportunities.error.message}
        </p>
      )}

      {opportunities.data?.items.map((item) => (
        <article key={item.opportunity_id} className='space-y-5 rounded-2xl border bg-white p-6 shadow-sm'>
          <div className='flex flex-wrap items-center gap-2'>
            <span className='rounded-full bg-indigo-50 px-3 py-1 text-xs font-semibold uppercase text-indigo-700'>
              {item.type}
            </span>
            <span className='rounded-full bg-slate-100 px-3 py-1 text-xs uppercase text-slate-600'>
              {item.participation_mode}
            </span>
            {item.is_demo_fixture && <span className='text-xs text-slate-400'>Demo fixture · v{item.version}</span>}
          </div>

          <div>
            <h2 className='text-2xl font-bold'>{item.title}</h2>
            <p className='mt-2 text-sm text-slate-500'>{item.description}</p>
          </div>

          <div className='grid gap-4 rounded-xl bg-slate-50 p-4 text-sm sm:grid-cols-2'>
            <div>
              <p className='text-xs text-slate-500'>Organizer</p>
              <p className='mt-1 font-medium'>{item.organizer}</p>
            </div>

            <div>
              <p className='text-xs text-slate-500'>Replay deadline</p>
              <p className='mt-1 font-medium'>{formatDateTime(item.deadline)}</p>
            </div>

            <div>
              <p className='text-xs text-slate-500'>Company approval</p>
              <p className='mt-1 font-medium'>
                {item.eligibility.company_approval_required ? 'Required' : 'Not required'}
              </p>
            </div>

            <div>
              <p className='text-xs text-slate-500'>Eligibility</p>
              <p className='mt-1 font-medium'>
                {item.eligibility.student_only ? 'Students only' : 'Not restricted to students'}
              </p>
            </div>
          </div>

          <div className='flex flex-wrap gap-2'>
            {item.topics.map((topic) => (
              <span key={topic} className='rounded-md border px-3 py-1 text-xs text-slate-600'>
                {topic}
              </span>
            ))}
          </div>

          <div>
            <h3 className='mb-3 text-sm font-semibold'>Submission requirements</h3>
            <ul className='space-y-2'>
              {item.deliverables.map((deliverable) => (
                <li key={deliverable} className='flex items-center gap-2 text-sm text-slate-600'>
                  <CheckCircle2 size={15} className='shrink-0 text-indigo-500' />
                  {deliverable}
                </li>
              ))}
            </ul>
          </div>

          <button
            disabled={evaluation.isPending}
            onClick={() => evaluation.mutate(item.opportunity_id)}
            className='flex w-full items-center justify-center gap-2 rounded-xl bg-indigo-950 px-5 py-3 text-sm font-medium text-white hover:bg-indigo-800 disabled:opacity-50'
          >
            {evaluation.isPending ? <Loader2 size={18} className='animate-spin' /> : <Sparkles size={18} />}
            {evaluation.isPending ? 'Deep Agents is evaluating...' : 'Evaluate with Deep Agents'}
          </button>
        </article>
      ))}

      {evaluation.isPending && (
        <div role='status' className='flex items-center gap-3 rounded-xl border bg-white p-5'>
          <Loader2 size={20} className='animate-spin text-indigo-600' />
          <p className='text-sm text-slate-600'>
            Evaluating your opportunity using the event processor and personalized context...
          </p>
        </div>
      )}

      {evaluation.isError && (
        <div role='alert' className='rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700'>
          {evaluation.error.message}
        </div>
      )}

      {evaluation.isSuccess && !result && (
        <p role='alert' className='rounded-xl border bg-white p-4 text-sm text-red-600'>
          Unexpected evaluation response. Check the API response in the browser Network panel.
        </p>
      )}

      {result && (
        <article className='space-y-6 rounded-2xl border bg-white p-6 shadow-sm'>
          <div className='flex items-center justify-between'>
            <h2 className='text-xl font-bold'>Agent decision</h2>
            <span className={`rounded-full px-4 py-2 text-sm font-semibold ${statusClass(result.decision)}`}>
              {result.decision}
            </span>
          </div>

          <div className='flex flex-wrap gap-4 text-xs text-slate-500'>
            <span>Event: {evaluation.data?.event?.event_type}</span>
            <span>LLM invoked: {result.llm_called === undefined ? 'Unknown' : result.llm_called ? 'Yes' : 'No'}</span>
          </div>

          <p className='whitespace-pre-line text-sm leading-7 text-slate-700'>{result.reason}</p>

          {result.decision === 'SILENT' && (
            <p className='rounded-lg bg-slate-100 p-4 text-sm text-slate-600'>
              No intervention is needed for this event.
            </p>
          )}

          {result.decision === 'HOLD' && (
            <p className='rounded-lg bg-amber-50 p-4 text-sm text-amber-700'>
              The agent withheld intervention pending sufficient information or validation.
            </p>
          )}

          {result.relevance_score !== undefined && (
            <div className='rounded-xl bg-slate-50 p-4'>
              <div className='mb-2 flex justify-between text-sm'>
                <span>Personal relevance</span>
                <strong>{result.relevance_score}/100</strong>
              </div>
              <progress className='h-3 w-full accent-indigo-600' value={result.relevance_score} max={100} />
            </div>
          )}

          {validation && !validation.skipped && (
            <div className='border-t pt-5'>
              <h3 className='mb-3 font-semibold'>Evidence provenance</h3>

              <p className={`mb-3 text-sm ${validation.valid ? 'text-emerald-700' : 'text-amber-700'}`}>
                {validation.valid ? 'Provenance validation passed' : 'Provenance not verified'}
              </p>

              <div className='flex flex-wrap gap-2'>
                {validation.verified_sources?.map((source) => (
                  <span key={source} className='rounded-full bg-emerald-50 px-3 py-1 text-xs text-emerald-700'>
                    {source}
                  </span>
                ))}
              </div>
            </div>
          )}

          {!!result.evidence?.length && (
            <div className='space-y-3'>
              <h3 className='font-semibold'>Decision evidence</h3>
              {result.evidence.map((item, index) => (
                <div key={`${item.source_id}-${index}`} className='rounded-xl border p-4'>
                  <p className='mb-2 text-xs font-semibold text-indigo-600'>{item.source_id}</p>
                  <p className='break-words text-sm leading-6 text-slate-600'>{item.fact}</p>
                </div>
              ))}
            </div>
          )}

          {result.change_summary && (
            <div className='rounded-xl border p-4'>
              <h3 className='mb-2 font-semibold'>Detected change</h3>
              <p className='text-sm text-slate-600'>{result.change_summary}</p>
            </div>
          )}

          {!!result.next_steps?.length && (
            <div>
              <h3 className='mb-3 font-semibold'>Recommended next steps</h3>
              <ol className='list-decimal space-y-2 pl-5 text-sm text-slate-600'>
                {result.next_steps.map((step, index) => (
                  <li key={index}>{step}</li>
                ))}
              </ol>
            </div>
          )}

          {schedule?.available && (
            <div className='space-y-4 border-t pt-5'>
              <div className='flex items-center gap-2'>
                <Clock size={20} className='text-indigo-600' />
                <h3 className='font-semibold'>Personalized preparation</h3>
              </div>

              <div className='grid grid-cols-2 gap-3 sm:grid-cols-3'>
                {[
                  ['Available', schedule.total_available_hours],
                  ['Scheduled', schedule.scheduled_hours],
                  ['Remaining', schedule.remaining_hours],
                ].map(([label, hours]) => (
                  <div key={label} className='rounded-xl bg-slate-50 p-4'>
                    <p className='text-xs text-slate-500'>{label}</p>
                    <p className='mt-2 text-2xl font-bold'>{hours}h</p>
                  </div>
                ))}
              </div>

              <progress
                className='h-3 w-full accent-indigo-600'
                max={schedule.total_available_hours || 1}
                value={schedule.scheduled_hours}
              />

              <p className={`text-sm ${schedule.required_tasks_feasible ? 'text-emerald-700' : 'text-amber-700'}`}>
                {schedule.required_tasks_feasible
                  ? 'All estimated required tasks are feasible.'
                  : 'Some required tasks cannot be scheduled.'}
              </p>

              {schedule.scheduled_tasks?.map((task) => (
                <div key={task.task_id} className='flex items-center gap-2 rounded-lg bg-slate-50 p-3 text-sm'>
                  <CheckCircle2 size={16} className='text-emerald-600' />
                  {task.title}
                </div>
              ))}

              {schedule.unscheduled_tasks?.map((task) => (
                <div key={task.task_id} className='rounded-lg bg-amber-50 p-3 text-sm text-amber-800'>
                  <p className='font-medium'>Deferred: {task.title}</p>
                  <p className='mt-1 text-xs'>{task.reason}</p>
                </div>
              ))}
            </div>
          )}

          {evaluation.data?.approval_error && (
            <div className='flex gap-2 rounded-xl bg-amber-50 p-4 text-sm text-amber-700'>
              <AlertCircle size={18} />
              {evaluation.data.approval_error}
            </div>
          )}

          {approval && (
            <div className='space-y-3 rounded-xl border border-indigo-100 bg-indigo-50 p-5'>
              <h3 className='font-semibold text-indigo-950'>Proposed calendar action</h3>
              <p className='text-sm text-indigo-700'>
                {approval.payload.events.length} proposed events. Explicit approval is required before execution.
              </p>
              <Link
                href='/approvals'
                className='inline-flex items-center gap-2 rounded-lg bg-indigo-950 px-4 py-3 text-sm font-medium text-white'
              >
                Review proposed action
                <ArrowRight size={16} />
              </Link>
            </div>
          )}
        </article>
      )}
    </main>
  );
}
