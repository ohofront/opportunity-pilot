'use client';

import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { ShieldCheck, CheckCircle2, Play, XCircle, Loader2, History } from 'lucide-react';

import { api } from '@/lib/api';
import { formatDateTime, statusClass } from '@/lib/format';
import type { ApprovalDetail, AuditEntry, ListResponse } from '@/types/api';

type Action = 'approve' | 'reject' | 'execute' | 'cancel';

interface ActionRequest {
  approval: ApprovalDetail;
  action: Action;
  reason?: string;
}

function ApprovalCard({
  approval,
  busy,
  onAction,
}: {
  approval: ApprovalDetail;
  busy: boolean;
  onAction: (request: ActionRequest) => void;
}) {
  const [reason, setReason] = useState('');
  const [reviewed, setReviewed] = useState(false);

  const audit = useQuery({
    queryKey: ['approval-audit', approval.approval_id],
    queryFn: () =>
      api.get<ListResponse<AuditEntry>>(`/api/v1/approvals/${encodeURIComponent(approval.approval_id)}/audit`),
  });

  const pending = approval.status === 'PENDING_APPROVAL';
  const approved = approval.status === 'APPROVED';

  return (
    <article className='space-y-5 rounded-2xl border bg-white p-6 shadow-sm'>
      <div className='flex flex-wrap items-center justify-between gap-3'>
        <div>
          <p className='mb-1 text-xs font-semibold text-indigo-600'>{approval.action_type}</p>
          <h2 className='text-xl font-bold'>{approval.title}</h2>
        </div>

        <span className={`rounded-full px-3 py-1.5 text-xs font-semibold ${statusClass(approval.status)}`}>
          {approval.status}
        </span>
      </div>

      <p className='text-sm leading-6 text-slate-600'>{approval.description}</p>

      <div className='grid grid-cols-2 gap-3 sm:grid-cols-3'>
        {[
          ['Tasks', approval.payload.scheduled_task_count],
          ['Hours', approval.payload.scheduled_hours],
          ['Calendar events', approval.payload.events.length],
        ].map(([label, value]) => (
          <div key={label} className='rounded-xl bg-slate-50 p-4'>
            <p className='text-xs text-slate-500'>{label}</p>
            <p className='mt-2 text-2xl font-bold'>{value}</p>
          </div>
        ))}
      </div>

      <div className='rounded-xl border p-4'>
        <h3 className='mb-3 font-semibold'>Proposed calendar events</h3>

        <div className='divide-y'>
          {approval.payload.events.map((event, index) => (
            <div key={index} className='py-3'>
              <p className='text-sm font-medium'>{event.title}</p>
              <p className='mt-1 text-xs text-slate-500'>
                {formatDateTime(event.start)}
                {' → '}
                {formatDateTime(event.end)}
              </p>
            </div>
          ))}
        </div>
      </div>

      <details className='rounded-lg bg-slate-50 p-3'>
        <summary className='cursor-pointer text-xs font-medium'>Approval payload integrity</summary>
        <p className='mt-2 break-all font-mono text-xs text-slate-500'>{approval.payload_hash}</p>
        <p className='mt-2 text-xs text-slate-500'>Expires: {formatDateTime(approval.expires_at)}</p>
      </details>

      {pending && (
        <div className='space-y-4 rounded-xl border border-indigo-100 bg-indigo-50 p-4'>
          <label className='flex items-start gap-3 text-sm'>
            <input
              type='checkbox'
              checked={reviewed}
              onChange={(event) => setReviewed(event.target.checked)}
              className='mt-1 accent-indigo-600'
            />
            <span>
              I reviewed the proposed schedule and understand that approval permits simulated calendar execution.
            </span>
          </label>

          <button
            disabled={busy || !reviewed}
            onClick={() => onAction({ approval, action: 'approve' })}
            className='flex w-full items-center justify-center gap-2 rounded-lg bg-indigo-950 px-4 py-3 text-sm font-medium text-white disabled:opacity-50'
          >
            <ShieldCheck size={17} />
            Approve action
          </button>

          <textarea
            aria-label='Rejection reason'
            placeholder='Optional rejection reason'
            value={reason}
            maxLength={500}
            onChange={(event) => setReason(event.target.value)}
            className='w-full rounded-lg border bg-white p-3 text-sm'
            rows={2}
          />

          <button
            disabled={busy}
            onClick={() =>
              onAction({
                approval,
                action: 'reject',
                reason: reason.trim() || 'User rejected the action.',
              })
            }
            className='flex w-full items-center justify-center gap-2 rounded-lg border border-red-200 bg-white px-4 py-3 text-sm font-medium text-red-700 disabled:opacity-50'
          >
            <XCircle size={17} />
            Reject action
          </button>
        </div>
      )}

      {approved && (
        <div className='space-y-3 rounded-xl bg-emerald-50 p-4'>
          <p className='text-sm text-emerald-800'>Approved. No calendar events have been created by approval alone.</p>

          <button
            disabled={busy}
            onClick={() => {
              if (window.confirm('Execute the approved simulated calendar action?')) {
                onAction({ approval, action: 'execute' });
              }
            }}
            className='flex w-full items-center justify-center gap-2 rounded-lg bg-emerald-700 px-4 py-3 text-sm font-medium text-white disabled:opacity-50'
          >
            <Play size={16} />
            Execute simulated action
          </button>

          <button
            disabled={busy}
            onClick={() =>
              onAction({
                approval,
                action: 'cancel',
                reason: 'User cancelled the approved action.',
              })
            }
            className='w-full rounded-lg border bg-white px-4 py-2 text-sm'
          >
            Cancel approved action
          </button>
        </div>
      )}

      {approval.status === 'EXECUTED' && (
        <div className='flex items-start gap-3 rounded-xl bg-emerald-50 p-4 text-sm text-emerald-700'>
          <CheckCircle2 size={20} />
          <div>
            <p className='font-semibold'>Simulation completed</p>
            <p className='mt-1'>{approval.execution_result?.created_event_count ?? '—'} calendar events created.</p>
            <p className='mt-1'>
              Real external action:{' '}
              {approval.execution_result?.external_action_executed === false ? 'No' : 'Unknown — inspect result'}
            </p>
          </div>
        </div>
      )}

      {approval.status === 'REJECTED' && (
        <div className='rounded-xl bg-red-50 p-4 text-sm text-red-700'>
          Rejected by user. Execution is not permitted.
          <p className='mt-2'>{approval.decision_reason}</p>
        </div>
      )}

      <section className='border-t pt-5'>
        <div className='mb-4 flex items-center gap-2'>
          <History size={18} className='text-indigo-600' />
          <h3 className='font-semibold'>Execution audit</h3>
        </div>

        {audit.isPending && <p className='text-sm text-slate-500'>Loading audit...</p>}

        {audit.isError && <p className='text-sm text-red-600'>{audit.error.message}</p>}

        <div className='space-y-4 border-l-2 border-slate-200 pl-4'>
          {audit.data?.items.map((item, index) => (
            <div key={index}>
              <p className='text-xs font-semibold text-indigo-700'>{item.event_type}</p>
              <p className='mt-1 text-xs text-slate-500'>
                {item.actor} · {formatDateTime(item.created_at)}
              </p>
            </div>
          ))}
        </div>
      </section>
    </article>
  );
}

export default function ApprovalsPage() {
  const queryClient = useQueryClient();

  const approvals = useQuery({
    queryKey: ['approvals'],
    queryFn: () => api.get<ListResponse<ApprovalDetail>>('/api/v1/approvals'),
    staleTime: 0,
  });

  const mutation = useMutation({
    mutationFn: ({ approval, action, reason }: ActionRequest) => {
      const path = `/api/v1/approvals/${encodeURIComponent(approval.approval_id)}/${action}`;

      if (action === 'approve') {
        return api.post(path, {
          expected_payload_hash: approval.payload_hash,
        });
      }

      if (action === 'reject' || action === 'cancel') {
        return api.post(path, {
          reason: reason || 'User decision.',
        });
      }

      return api.post(path);
    },

    onSettled: async () => {
      await Promise.all([
        queryClient.invalidateQueries({
          queryKey: ['approvals'],
        }),
        queryClient.invalidateQueries({
          queryKey: ['calendar'],
        }),
        queryClient.invalidateQueries({
          queryKey: ['approval-audit'],
        }),
      ]);
    },
  });

  return (
    <main className='space-y-6 p-6 lg:p-8'>
      <section>
        <p className='mb-2 text-xs font-semibold tracking-widest text-indigo-600'>HUMAN IN CONTROL</p>
        <h1 className='text-3xl font-bold'>Approval Center</h1>
        <p className='mt-2 text-sm text-slate-500'>Review, approve, reject, and execute agent proposals.</p>
      </section>

      <div className='rounded-xl border border-indigo-100 bg-indigo-50 p-4 text-sm text-indigo-700'>
        Approval and execution are separate operations. No real external calendar action is permitted.
      </div>

      {approvals.isPending && <p className='text-sm text-slate-500'>Loading approvals...</p>}

      {approvals.isError && (
        <p role='alert' className='text-sm text-red-600'>
          {approvals.error.message}
        </p>
      )}

      {mutation.isPending && (
        <div role='status' className='flex items-center gap-2 text-sm text-indigo-600'>
          <Loader2 size={18} className='animate-spin' />
          Processing your decision...
        </div>
      )}

      {mutation.isError && (
        <div role='alert' className='rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700'>
          {mutation.error.message}
        </div>
      )}

      {mutation.isSuccess && (
        <p role='status' className='rounded-xl bg-emerald-50 p-4 text-sm text-emerald-700'>
          Request processed. Approval state refreshed.
        </p>
      )}

      {approvals.data?.items.length === 0 && (
        <div className='rounded-2xl border bg-white p-10 text-center'>
          <ShieldCheck className='mx-auto mb-3 text-slate-400' size={36} />
          <p className='font-medium'>No approval requests</p>
          <p className='mt-2 text-sm text-slate-500'>Evaluate an opportunity to generate a proposal.</p>
        </div>
      )}

      {approvals.data?.items.map((approval) => (
        <ApprovalCard
          key={`${approval.approval_id}-${approval.payload_hash}`}
          approval={approval}
          busy={mutation.isPending || approvals.isFetching}
          onAction={(request) => mutation.mutate(request)}
        />
      ))}
    </main>
  );
}
