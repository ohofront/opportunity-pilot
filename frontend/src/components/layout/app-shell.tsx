import type { ReactNode } from 'react';

import Link from 'next/link';

import { Sidebar } from './sidebar';
import { Header } from './header';

const mobileNavigation = [
  ['Overview', '/'],
  ['Opportunities', '/opportunities'],
  ['Approvals', '/approvals'],
  ['Calendar', '/calendar'],
  ['Traces', '/traces'],
  ['Evaluation', '/evaluation'],
];

export function AppShell({ children }: { children: ReactNode }) {
  return (
    <div className='min-h-screen bg-slate-50 text-slate-900'>
      <Sidebar />

      <div className='min-h-screen lg:pl-64'>
        <Header />

        <nav
          aria-label='Mobile navigation'
          className='flex gap-4 overflow-x-auto border-b bg-white px-6 py-3 text-xs font-medium lg:hidden'
        >
          {mobileNavigation.map(([title, href]) => (
            <Link key={href} href={href} className='whitespace-nowrap text-slate-600 hover:text-indigo-700'>
              {title}
            </Link>
          ))}
        </nav>

        <div className='mx-auto max-w-[1600px]'>{children}</div>
      </div>
    </div>
  );
}
