'use client';

import { useQuery } from '@tanstack/react-query';
import {

  ShieldCheck,
  CalendarDays,
  Activity,
  Server,
  CheckCircle2,
  AlertCircle,
  RefreshCw,
  Clock,
} from 'lucide-react';

import { api } from '@/lib/api';

import type { HealthResponse, ReplayInfo, ListResponse, ApprovalSummary, CalendarResponse } from '@/types/api';

export default function Home() {
  const health = useQuery({
    queryKey: ['health'],
    queryFn: () => api.get<HealthResponse>('/health'),
  });

  const replay = useQuery({
    queryKey: ['replay'],
    queryFn: () => api.get<ReplayInfo>('/api/v1/replay/info'),
  });

  const approvals = useQuery({
    queryKey: ['approvals'],
    queryFn: () => api.get<ListResponse<ApprovalSummary>>('/api/v1/approvals'),
  });

  const calendar = useQuery({
    queryKey: ['calendar'],
    queryFn: () => api.get<CalendarResponse>('/api/v1/calendar/events'),
  });

  const pending = approvals.data?.items.filter((item) => item.status === 'PENDING_APPROVAL').length;

  const executed = approvals.data?.items.filter((item) => item.status === 'EXECUTED').length;

  const metrics = [
    {
      title: 'Pending approvals',
      value: pending ?? '—',
      icon: ShieldCheck,
      description: 'Waiting for your decision',
    },
    {
      title: 'Executed actions',
      value: executed ?? '—',
      icon: CheckCircle2,
      description: 'Approved simulated actions',
    },
    {
      title: 'Calendar events',
      value: calendar.data?.count ?? '—',
      icon: CalendarDays,
      description: 'Personalized preparation',
    },
    {
      title: 'Execution mode',
      value: replay.data?.simulation ? 'Simulation' : '—',
      icon: Activity,
      description: 'No real external changes',
    },
  ];

  function refresh() {
    void health.refetch();
    void replay.refetch();
    void approvals.refetch();
    void calendar.refetch();
  }

  return (
    <div className='min-h-screen bg-slate-50 text-slate-900'>
      

      <main className='mx-auto max-w-7xl space-y-8 px-6 py-10'>
        <section className='flex flex-wrap items-center justify-between gap-4'>
          <div>
            <p className='mb-2 text-sm font-medium text-indigo-600'>PERSONAL AI WORKSPACE</p>

            <h2 className='text-3xl font-bold tracking-tight'>Opportunity overview</h2>

            <p className='mt-2 text-slate-500'>Discover opportunities. Make informed decisions. Stay in control.</p>
          </div>

          <button
            onClick={refresh}
            className='flex items-center gap-2 rounded-lg border bg-white px-4 py-2 text-sm font-medium hover:bg-slate-100'
          >
            <RefreshCw size={16} />
            Refresh
          </button>
        </section>

        {health.isError && (
          <div
            role='alert'
            className='flex items-center gap-3 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700'
          >
            <AlertCircle size={20} />
            Cannot connect to the FastAPI server. Check port 8001.
          </div>
        )}

        <section className='grid gap-4 sm:grid-cols-2 xl:grid-cols-4'>
          {metrics.map((metric) => (
            <article key={metric.title} className='rounded-2xl border bg-white p-5 shadow-sm'>
              <div className='mb-5 flex items-center justify-between'>
                <p className='text-sm font-medium text-slate-500'>{metric.title}</p>
                <metric.icon size={20} className='text-indigo-600' />
              </div>

              <p className='text-3xl font-bold'>{metric.value}</p>

              <p className='mt-2 text-xs text-slate-500'>{metric.description}</p>
            </article>
          ))}
        </section>

        <section className='grid gap-6 lg:grid-cols-2'>
          <article className='rounded-2xl border bg-white p-6 shadow-sm'>
            <div className='mb-5 flex items-center gap-2'>
              <Server size={20} className='text-indigo-600' />
              <h3 className='text-lg font-semibold'>Replay environment</h3>
            </div>

            <dl className='space-y-4 text-sm'>
              {[
                ['Backend', health.data?.service],
                ['Mode', replay.data?.mode],
                ['Model', replay.data?.model_mode],
                [
                  'External actions',
                  replay.data ? (replay.data.external_actions_enabled ? 'Enabled' : 'Disabled') : undefined,
                ],
                ['Isolated database', replay.data ? (replay.data.isolated_database ? 'Yes' : 'No') : undefined],
              ].map(([label, value]) => (
                <div key={label} className='flex justify-between border-b pb-3'>
                  <dt className='text-slate-500'>{label}</dt>
                  <dd className='font-medium'>{value ?? '—'}</dd>
                </div>
              ))}
            </dl>

            <div className='mt-5 flex items-center gap-2 rounded-lg bg-indigo-50 p-3 text-sm text-indigo-800'>
              <Clock size={16} />
              {replay.data?.replay_time ?? 'Replay time unavailable'}
            </div>
          </article>

          <article className='rounded-2xl border bg-white p-6 shadow-sm'>
            <h3 className='text-lg font-semibold'>Verified evaluation</h3>

            <p className='mt-1 text-xs text-slate-500'>Historical benchmark results</p>

            <div className='mt-5 grid grid-cols-2 gap-3'>
              {[
                ['Automated tests', '92/92'],
                ['Decision benchmark', '12/12'],
                ['Live agent E2E', '19/19'],
                ['HTTP replay E2E', '19/19'],
              ].map(([label, value]) => (
                <div key={label} className='rounded-xl bg-slate-50 p-4'>
                  <p className='text-xs text-slate-500'>{label}</p>
                  <p className='mt-2 text-2xl font-bold text-indigo-950'>{value}</p>
                </div>
              ))}
            </div>

            <div className='mt-6'>
              <div className='mb-3 flex justify-between text-sm'>
                <span>Decision scenario pass rate</span>
                <span className='font-semibold text-emerald-600'>+25 pp</span>
              </div>

              <div className='space-y-3'>
                {[
                  ['Before', 75],
                  ['After', 100],
                ].map(([label, value]) => (
                  <div key={label}>
                    <div className='mb-1 flex justify-between text-xs text-slate-500'>
                      <span>{label}</span>
                      <span>{value}%</span>
                    </div>
                    <div className='h-3 rounded-full bg-slate-100'>
                      <div
                        className={`h-full rounded-full ${label === 'After' ? 'bg-indigo-600' : 'bg-slate-400'}`}
                        style={{ width: `${value}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </article>
        </section>

        <section className='rounded-2xl border bg-white p-6 shadow-sm'>
          <h3 className='text-lg font-semibold'>Recent approvals</h3>

          {approvals.isPending ? (
            <p className='mt-4 text-sm text-slate-500'>Loading approvals...</p>
          ) : approvals.isError ? (
            <p className='mt-4 text-sm text-red-600'>Unable to load approvals.</p>
          ) : !approvals.data?.items.length ? (
            <p className='mt-4 text-sm text-slate-500'>No approval requests yet.</p>
          ) : (
            <div className='mt-4 divide-y'>
              {approvals.data.items.map((item) => (
                <div key={item.approval_id} className='flex flex-wrap items-center justify-between gap-3 py-4'>
                  <div>
                    <p className='font-medium'>{item.title}</p>
                    <p className='text-xs text-slate-500'>{item.opportunity_id}</p>
                  </div>

                  <span className='rounded-full bg-indigo-50 px-3 py-1 text-xs font-medium text-indigo-700'>
                    {item.status}
                  </span>
                </div>
              ))}
            </div>
          )}
        </section>

        <footer className='text-center text-xs text-slate-400'>
          OpportunityPilot · LangChain Personal Agent Hackathon · Local simulation
        </footer>
      </main>
    </div>
  );
}
