'use client';

import { useQuery } from '@tanstack/react-query';
import { Circle, Clock3, Compass, ShieldCheck } from 'lucide-react';

import { api } from '@/lib/api';
import type { HealthResponse, ReplayInfo } from '@/types/api';

export function Header() {
  const health = useQuery({
    queryKey: ['health'],
    queryFn: () => api.get<HealthResponse>('/health'),
  });

  const replay = useQuery({
    queryKey: ['replay'],
    queryFn: () => api.get<ReplayInfo>('/api/v1/replay/info'),
  });

  const connected = !health.isError && health.data?.status === 'ok';

  return (
    <header className='sticky top-0 z-30 flex min-h-16 flex-wrap items-center justify-between gap-3 border-b border-slate-200 bg-white px-6 py-3'>
      <div className='flex items-center gap-2 lg:hidden'>
        <Compass className='text-indigo-700' />
        <span className='font-bold'>OpportunityPilot</span>
      </div>

      <div className='hidden items-center gap-2 lg:flex'>
        <span className='text-sm text-slate-500'>Personal workspace</span>
        <span className='text-slate-300'>/</span>
        <span className='text-sm font-medium'>Demo Developer</span>
      </div>

      <div className='flex flex-wrap items-center gap-3'>
        {replay.data?.simulation && (
          <div className='flex items-center gap-1.5 rounded-full bg-indigo-50 px-3 py-1.5 text-xs font-medium text-indigo-700'>
            <ShieldCheck size={14} />
            Simulation
          </div>
        )}

        {replay.data && (
          <div className='hidden items-center gap-1.5 text-xs text-slate-500 xl:flex'>
            <Clock3 size={14} />
            {new Intl.DateTimeFormat('en-GB', {
              dateStyle: 'medium',
              timeStyle: 'short',
              timeZone: 'Asia/Seoul',
            }).format(new Date(replay.data.replay_time))}{' '}
            KST
          </div>
        )}

        <div
          className={`flex items-center gap-1.5 rounded-full px-3 py-1.5 text-xs font-medium ${
            connected ? 'bg-emerald-50 text-emerald-700' : 'bg-amber-50 text-amber-700'
          }`}
        >
          <Circle size={8} fill='currentColor' />
          {connected ? 'Agent connected' : health.isPending ? 'Connecting' : 'Disconnected'}
        </div>
      </div>
    </header>
  );
}
