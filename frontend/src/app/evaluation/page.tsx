'use client';

import {
  BarChart,
  Bar,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
} from 'recharts';

import { TrendingUp, CheckCircle2, ShieldCheck, Cpu } from 'lucide-react';

import Link from 'next/link';

import evaluationData from '@/data/evaluation.json';
import traceData from '@/data/traces.json';

import { statusClass, formatDateTime } from '@/lib/format';

import type { BenchmarkComparison, TraceDataset } from '@/types/evidence';

const report = evaluationData.comparison as BenchmarkComparison;

const traces = (traceData as TraceDataset).traces;

const metricNames = [
  ['scenario_pass_rate', 'Overall scenarios'],
  ['decision_match_rate', 'Decision match'],
  ['live_agent_case_pass_rate', 'Live agent cases'],
  ['deterministic_policy_pass_rate', 'Policy cases'],
  ['fault_injection_pass_rate', 'Fault injection'],
];

const chartData = metricNames.map(([key, name]) => ({
  name,
  Before: report.metrics[key].before,
  After: report.metrics[key].after,
}));

const decisions = ['ACT', 'SILENT', 'HOLD'].map((name) => ({
  name,
  value: traces.filter((trace) => trace.decision.actual === name).length,
}));

const colors = ['#16a34a', '#94a3b8', '#d97706'];

export default function EvaluationPage() {
  const metrics = report.metrics;
  const comparison = report.comparison;

  const afterPassed = report.cases.filter((item) => item.after_status === 'PASS').length;

  const beforePassed = report.cases.filter((item) => item.before_status === 'PASS').length;

  const cards = [
    {
      label: 'Scenario pass rate',
      value: `${metrics.scenario_pass_rate.after}%`,
      detail: `+${metrics.scenario_pass_rate.improvement_percentage_points} percentage points`,
      icon: TrendingUp,
    },
    {
      label: 'Scenarios passed',
      value: `${afterPassed}/${comparison.scenario_count}`,
      detail: `Baseline: ${beforePassed}/${comparison.scenario_count}`,
      icon: CheckCircle2,
    },
    {
      label: 'No-agent event rate',
      value: `${metrics.no_agent_event_rate.after}%`,
      detail: 'Predefined replay scenarios',
      icon: Cpu,
    },
    {
      label: 'Regression cases',
      value: comparison.regression_cases.length,
      detail: 'Across compared scenarios',
      icon: ShieldCheck,
    },
  ];

  return (
    <main className='space-y-6 p-6 lg:p-8'>
      <section>
        <p className='mb-2 text-xs font-semibold tracking-widest text-indigo-600'>REPRODUCIBLE EVALUATION</p>

        <h1 className='text-3xl font-bold'>Evaluation</h1>

        <p className='mt-2 text-sm text-slate-500'>
          Inspect baseline and improved agent performance using archived benchmark artifacts.
        </p>
      </section>

      <div className='rounded-xl border border-indigo-100 bg-indigo-50 p-4 text-sm text-indigo-700'>
        Historical evaluation results · {comparison.configured_model}
        {' · '}
        {comparison.scenario_count} synthetic scenarios
      </div>

      <section className='grid gap-4 sm:grid-cols-2 xl:grid-cols-4'>
        {cards.map((item) => (
          <article key={item.label} className='rounded-2xl border bg-white p-5 shadow-sm'>
            <div className='flex items-center justify-between'>
              <p className='text-xs text-slate-500'>{item.label}</p>

              <item.icon size={19} className='text-indigo-600' />
            </div>

            <p className='mt-4 text-3xl font-bold text-indigo-950'>{item.value}</p>

            <p className='mt-2 text-xs text-slate-500'>{item.detail}</p>
          </article>
        ))}
      </section>

      <section className='grid gap-5 xl:grid-cols-3'>
        <article className='min-w-0 rounded-2xl border bg-white p-5 shadow-sm xl:col-span-2'>
          <h2 className='font-semibold'>Baseline vs improved</h2>

          <p className='mt-1 text-xs text-slate-500'>Pass rate by scenario group (%)</p>

          <div className='mt-6 h-80 w-full'>
            <ResponsiveContainer width='100%' height='100%'>
              <BarChart
                data={chartData}
                margin={{
                  top: 10,
                  right: 10,
                  bottom: 45,
                  left: 0,
                }}
              >
                <CartesianGrid strokeDasharray='3 3' vertical={false} />

                <XAxis dataKey='name' angle={-20} textAnchor='end' interval={0} tick={{ fontSize: 10 }} />

                <YAxis domain={[0, 100]} tickFormatter={(value) => `${value}%`} tick={{ fontSize: 11 }} />

                <Tooltip />

                <Legend />

                <Bar dataKey='Before' fill='#94a3b8' radius={[4, 4, 0, 0]} />

                <Bar dataKey='After' fill='#4f46e5' radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </article>

        <article className='min-w-0 rounded-2xl border bg-white p-5 shadow-sm'>
          <h2 className='font-semibold'>Decision distribution</h2>

          <div className='mt-4 h-56 w-full'>
            <ResponsiveContainer width='100%' height='100%'>
              <PieChart>
                <Pie
                  data={decisions}
                  dataKey='value'
                  nameKey='name'
                  innerRadius='50%'
                  outerRadius='78%'
                  paddingAngle={3}
                >
                  {decisions.map((item, index) => (
                    <Cell key={item.name} fill={colors[index]} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>

          <div className='space-y-3'>
            {decisions.map((item, index) => (
              <div key={item.name} className='flex items-center justify-between text-sm'>
                <div className='flex items-center gap-2'>
                  <span className='h-3 w-3 rounded-sm' style={{ backgroundColor: colors[index] }} />
                  {item.name}
                </div>

                <span className='font-semibold'>{item.value}</span>
              </div>
            ))}
          </div>
        </article>
      </section>

      <section className='rounded-2xl border bg-white p-6 shadow-sm'>
        <h2 className='font-semibold'>Resolved benchmark cases</h2>

        <p className='mt-2 text-sm text-slate-500'>
          Previously failing scenarios that passed after the evidence and judgment improvements.
        </p>

        <div className='mt-5 grid gap-3 lg:grid-cols-3'>
          {report.cases
            .filter((item) => item.resolved)
            .map((item) => (
              <div key={item.id} className='rounded-xl border p-4'>
                <p className='text-xs font-semibold text-indigo-600'>{item.id}</p>

                <p className='mt-2 text-sm font-medium'>{item.name}</p>

                <div className='mt-4 flex flex-wrap items-center gap-2 text-xs'>
                  <span className='rounded-full bg-red-50 px-3 py-1 text-red-700'>{item.before_decision} / FAIL</span>

                  <span>→</span>

                  <span className='rounded-full bg-emerald-50 px-3 py-1 text-emerald-700'>
                    {item.after_decision} / PASS
                  </span>
                </div>
              </div>
            ))}
        </div>
      </section>

      <section className='rounded-2xl border bg-white p-5 shadow-sm'>
        <div className='flex flex-wrap items-center justify-between gap-3'>
          <h2 className='font-semibold'>Scenario-level results</h2>

          <Link href='/traces' className='text-sm font-medium text-indigo-600 hover:underline'>
            Explore execution traces
          </Link>
        </div>

        <div className='mt-5 overflow-x-auto'>
          <table className='w-full text-left text-sm'>
            <thead className='border-b bg-slate-50 text-xs text-slate-500'>
              <tr>
                {['Case', 'Scenario', 'Expected', 'Before', 'After', 'Result'].map((heading) => (
                  <th key={heading} className='whitespace-nowrap p-3 font-medium'>
                    {heading}
                  </th>
                ))}
              </tr>
            </thead>

            <tbody className='divide-y'>
              {report.cases.map((item) => (
                <tr key={item.id}>
                  <td className='p-3 font-mono text-xs text-indigo-600'>{item.id}</td>

                  <td className='min-w-44 p-3 text-xs'>{item.name}</td>

                  {[item.expected_decision, item.before_decision, item.after_decision].map((decision, index) => (
                    <td key={index} className='p-3'>
                      <span className={`rounded-full px-2 py-1 text-xs ${statusClass(decision)}`}>{decision}</span>
                    </td>
                  ))}

                  <td className='p-3'>
                    <span
                      className={`text-xs font-semibold ${
                        item.after_status === 'PASS' ? 'text-emerald-700' : 'text-red-700'
                      }`}
                    >
                      {item.after_status}
                    </span>

                    {item.resolved && <p className='mt-1 text-[10px] text-slate-500'>Resolved</p>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className='rounded-2xl border bg-white p-5 shadow-sm'>
        <h2 className='font-semibold'>Evaluation provenance</h2>

        <dl className='mt-4 space-y-3 text-xs text-slate-600'>
          <div>
            <dt className='font-medium'>Generated at</dt>
            <dd>{formatDateTime(report.generated_at)}</dd>
          </div>

          <div>
            <dt className='font-medium'>Replay time</dt>
            <dd>{formatDateTime(comparison.replay_time)}</dd>
          </div>

          <div>
            <dt className='font-medium'>Baseline commit</dt>
            <dd className='break-all font-mono'>{comparison.before_commit}</dd>
          </div>

          <div>
            <dt className='font-medium'>Improved commit</dt>
            <dd className='break-all font-mono'>{comparison.after_commit}</dd>
          </div>

          <div>
            <dt className='font-medium'>Dirty working tree</dt>
            <dd>
              Before: {String(comparison.before_git_dirty)}
              {' · '}
              After: {String(comparison.after_git_dirty)}
            </dd>
          </div>
        </dl>

        <div className='mt-5 rounded-xl bg-amber-50 p-4'>
          <h3 className='text-sm font-semibold text-amber-900'>Evaluation limitations</h3>

          <ul className='mt-3 list-disc space-y-2 pl-5 text-xs leading-6 text-amber-800'>
            {report.limitations.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </div>
      </section>

      <details className='rounded-2xl border bg-white p-5'>
        <summary className='cursor-pointer font-semibold'>Offline automated test report</summary>

        <pre className='mt-4 max-h-96 overflow-auto whitespace-pre-wrap break-all rounded-xl bg-slate-950 p-4 text-xs text-slate-100'>
          {JSON.stringify(evaluationData.offline, null, 2)}
        </pre>
      </details>

      <details className='rounded-2xl border bg-white p-5'>
        <summary className='cursor-pointer font-semibold'>Live integration test report</summary>

        <pre className='mt-4 max-h-96 overflow-auto whitespace-pre-wrap break-all rounded-xl bg-slate-950 p-4 text-xs text-slate-100'>
          {JSON.stringify(evaluationData.live, null, 2)}
        </pre>
      </details>
    </main>
  );
}
