'use client';

import { useQuery } from '@tanstack/react-query';
import { CalendarDays, Clock3, ShieldCheck } from 'lucide-react';

import { api } from '@/lib/api';
import { formatTime } from '@/lib/format';
import type { CalendarEvent, CalendarResponse } from '@/types/api';

function dateKey(value: string) {
  return new Intl.DateTimeFormat('sv-SE', {
    timeZone: 'Asia/Seoul',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  }).format(new Date(value));
}

function durationHours(event: CalendarEvent) {
  return (new Date(event.end_at).getTime() - new Date(event.start_at).getTime()) / 3_600_000;
}

export default function CalendarPage() {
  const calendar = useQuery({
    queryKey: ['calendar'],
    queryFn: () => api.get<CalendarResponse>('/api/v1/calendar/events'),
  });

  const events = [...(calendar.data?.items ?? [])].sort(
    (a, b) => new Date(a.start_at).getTime() - new Date(b.start_at).getTime()
  );

  const days: Record<string, CalendarEvent[]> = {};

  for (const event of events) {
    const day = dateKey(event.start_at);
    (days[day] ??= []).push(event);
  }

  const totalHours = events.reduce((total, event) => total + durationHours(event), 0);

  return (
    <main className='space-y-6 p-6 lg:p-8'>
      <section>
        <p className='mb-2 text-xs font-semibold tracking-widest text-indigo-600'>PERSONALIZED PREPARATION</p>
        <h1 className='text-3xl font-bold'>Calendar</h1>
        <p className='mt-2 text-sm text-slate-500'>Your approved simulated preparation schedule.</p>
      </section>

      <div className='flex items-center gap-2 rounded-xl border border-indigo-100 bg-indigo-50 p-4 text-sm text-indigo-700'>
        <ShieldCheck size={18} />
        {calendar.data?.simulation === true ? 'Simulation only · Asia/Seoul (KST)' : 'Calendar mode not verified'}
      </div>

      <div className='grid gap-4 sm:grid-cols-3'>
        {[
          ['Registered events', calendar.data?.count ?? '—'],
          ['Scheduled hours', calendar.data ? `${totalHours.toFixed(1)}h` : '—'],
          ['Scheduled days', calendar.data ? Object.keys(days).length : '—'],
        ].map(([label, value]) => (
          <div key={label} className='rounded-2xl border bg-white p-5 shadow-sm'>
            <p className='text-sm text-slate-500'>{label}</p>
            <p className='mt-3 text-3xl font-bold text-indigo-950'>{value}</p>
          </div>
        ))}
      </div>

      {calendar.isPending && <p className='text-sm text-slate-500'>Loading calendar...</p>}

      {calendar.isError && (
        <p role='alert' className='text-sm text-red-600'>
          {calendar.error.message}
        </p>
      )}

      {calendar.isSuccess && events.length === 0 && (
        <div className='rounded-2xl border bg-white p-10 text-center'>
          <CalendarDays size={36} className='mx-auto mb-3 text-slate-400' />
          <p className='font-medium'>No calendar events yet</p>
          <p className='mt-2 text-sm text-slate-500'>Approve and execute a schedule to see it here.</p>
        </div>
      )}

      <div className='grid gap-5 xl:grid-cols-2'>
        {Object.entries(days).map(([day, dayEvents]) => (
          <article key={day} className='rounded-2xl border bg-white p-5 shadow-sm'>
            <div className='mb-5 flex items-center justify-between'>
              <div className='flex items-center gap-2'>
                <CalendarDays size={18} className='text-indigo-600' />
                <h2 className='font-semibold'>{day}</h2>
              </div>
              <span className='text-xs text-slate-500'>
                {dayEvents.reduce((sum, event) => sum + durationHours(event), 0).toFixed(1)}h
              </span>
            </div>

            <div className='space-y-3'>
              {dayEvents.map((event, index) => (
                <div
                  key={`${event.approval_id}-${index}`}
                  className='rounded-lg border-l-4 border-indigo-500 bg-indigo-50 p-4'
                >
                  <div className='mb-2 flex items-center gap-2 text-xs text-indigo-600'>
                    <Clock3 size={14} />
                    {formatTime(event.start_at)}
                    {' – '}
                    {formatTime(event.end_at)}
                  </div>
                  <p className='text-sm font-medium text-indigo-950'>{event.title}</p>
                  <p className='mt-2 text-xs text-indigo-600'>{durationHours(event).toFixed(1)} hours</p>
                </div>
              ))}
            </div>
          </article>
        ))}
      </div>
    </main>
  );
}
