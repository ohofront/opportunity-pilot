'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import {
  Compass,
  LayoutDashboard,
  Radar,
  ShieldCheck,
  CalendarDays,
  Activity,
  ChartNoAxesCombined,
} from 'lucide-react';

import { cn } from '@/lib/utils';

const navigation = [
  {
    title: 'Overview',
    href: '/',
    icon: LayoutDashboard,
  },
  {
    title: 'Opportunities',
    href: '/opportunities',
    icon: Radar,
  },
  {
    title: 'Approvals',
    href: '/approvals',
    icon: ShieldCheck,
  },
  {
    title: 'Calendar',
    href: '/calendar',
    icon: CalendarDays,
  },
  {
    title: 'Traces',
    href: '/traces',
    icon: Activity,
  },
  {
    title: 'Evaluation',
    href: '/evaluation',
    icon: ChartNoAxesCombined,
  },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className='fixed inset-y-0 left-0 z-40 hidden w-64 flex-col border-r border-slate-200 bg-white lg:flex'>
      <Link href='/' className='flex items-center gap-3 px-5 py-6'>
        <div className='rounded-xl bg-indigo-950 p-3 text-white'>
          <Compass size={24} />
        </div>

        <div>
          <p className='font-bold text-slate-900'>OpportunityPilot</p>
          <p className='text-[10px] text-slate-500'>Your proactive personal AI agent</p>
        </div>
      </Link>

      <div className='px-4 py-4'>
        <p className='mb-3 px-3 text-[10px] font-semibold tracking-widest text-slate-400'>WORKSPACE</p>

        <nav aria-label='Main navigation' className='space-y-1'>
          {navigation.map((item) => {
            const active =
              item.href === '/' ? pathname === '/' : pathname === item.href || pathname.startsWith(item.href + '/');

            return (
              <Link
                key={item.href}
                href={item.href}
                aria-current={active ? 'page' : undefined}
                className={cn(
                  'flex items-center gap-3 rounded-lg px-3 py-3 text-sm font-medium transition-colors',
                  active ? 'bg-indigo-50 text-indigo-700' : 'text-slate-600 hover:bg-slate-100'
                )}
              >
                <item.icon size={19} />
                {item.title}
              </Link>
            );
          })}
        </nav>
      </div>

      <div className='mt-auto p-4'>
        <div className='rounded-xl border border-indigo-100 bg-indigo-50 p-4'>
          <div className='mb-2 flex items-center gap-2 text-indigo-800'>
            <ShieldCheck size={16} />
            <p className='text-xs font-semibold'>Human in control</p>
          </div>

          <p className='text-xs leading-relaxed text-indigo-600'>
            Actions require explicit approval. Calendar execution is simulated.
          </p>
        </div>

        <p className='mt-4 text-center text-[10px] text-slate-400'>LangChain Personal Agent Hackathon</p>
      </div>
    </aside>
  );
}
