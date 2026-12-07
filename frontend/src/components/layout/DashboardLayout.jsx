import React from 'react';
import { Link, useLocation } from 'react-router-dom';
import {
  Activity,
  Bookmark,
  FileText,
  GitCompare,
  LayoutDashboard,
  Settings,
} from 'lucide-react';

const SIDEBAR_ITEMS = [
  { to: '/dashboard', label: 'Overview', icon: LayoutDashboard, exact: true },
  { to: '/monitoring', label: 'Monitoring', icon: Activity },
  { to: '/dashboard/saved', label: 'Saved Snapshots', icon: Bookmark },
  { to: '/compare', label: 'Comparisons', icon: GitCompare },
  { to: '/dashboard/reports', label: 'AI & Change Reports', icon: FileText },
  { to: '/dashboard/settings', label: 'Settings', icon: Settings },
];

export default function DashboardLayout({ children }) {
  const location = useLocation();

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 flex flex-col lg:flex-row gap-8">
      <aside className="lg:w-60 shrink-0">
        <div className="bg-[#121215] border border-[#242429] rounded-xl p-2.5 space-y-1 sticky top-24">
          {SIDEBAR_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = item.exact
              ? location.pathname === item.to
              : location.pathname.startsWith(item.to);
            return (
              <Link
                key={item.to}
                to={item.to}
                className={`flex items-center gap-2.5 px-3 py-2 rounded-[8px] text-sm font-medium transition-colors ${
                  active
                    ? 'bg-[rgba(255,85,0,0.12)] text-white border border-[rgba(255,85,0,0.3)]'
                    : 'text-[#A1A1AA] hover:text-white hover:bg-[#1A1A1E] border border-transparent'
                }`}
              >
                <Icon className={`w-4 h-4 ${active ? 'text-[#FF5500]' : ''}`} />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </div>
      </aside>
      <main className="flex-1 min-w-0">{children}</main>
    </div>
  );
}
