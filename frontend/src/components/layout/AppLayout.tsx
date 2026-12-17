'use client';

import React, { useState } from 'react';
import Link from 'next/link';
import { usePathname, useRouter } from 'next/navigation';
import { useAuth, UserRole } from '@/context/AuthContext';
import {
  LayoutDashboard,
  Calendar,
  CheckSquare,
  Search,
  Users,
  Settings,
  PlusCircle,
  LogOut,
  Sparkles,
  ShieldCheck,
  Menu,
  Building,
} from 'lucide-react';

interface AppLayoutProps {
  children: React.ReactNode;
}

export default function AppLayout({ children }: AppLayoutProps) {
  const { user, logout } = useAuth();
  const pathname = usePathname();
  const router = useRouter();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const isAdmin = user?.role === 'admin';

  const navItems = [
    { name: 'Dashboard', href: '/dashboard', icon: LayoutDashboard },
    { name: 'Meetings', href: '/meetings', icon: Calendar },
    { name: 'Action Items', href: '/action-items', icon: CheckSquare },
    { name: 'Global Search', href: '/search', icon: Search },
    { name: 'Team Members', href: '/team', icon: Users },
    ...(isAdmin
      ? [{ name: 'Administration', href: '/admin', icon: ShieldCheck, badge: 'Admin' }]
      : []),
    { name: 'Workspace Settings', href: '/settings', icon: Settings },
  ];

  const roleBadgeColors: Record<UserRole, string> = {
    admin: 'bg-purple-100 text-purple-700 border-purple-200',
    organizer: 'bg-blue-100 text-blue-700 border-blue-200',
    reviewer: 'bg-amber-100 text-amber-700 border-amber-200',
    participant: 'bg-emerald-100 text-emerald-700 border-emerald-200',
  };

  const roleLabels: Record<UserRole, string> = {
    admin: 'Administrator',
    organizer: 'Meeting Organizer',
    reviewer: 'Reviewer / Editor',
    participant: 'Meeting Participant',
  };

  return (
    <div className="flex min-h-screen bg-slate-50 font-sans text-slate-900">
      {/* Desktop Sidebar */}
      <aside className="hidden w-64 flex-col border-r border-slate-200 bg-white lg:flex">
        {/* Brand Header */}
        <div className="flex h-16 items-center gap-3 border-b border-slate-200 px-6">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-indigo-600 text-white shadow-sm">
            <Sparkles className="h-5 w-5" />
          </div>
          <div>
            <div className="text-sm font-bold tracking-tight text-slate-900">ICT AI Assistant</div>
            <div className="text-[10px] font-medium tracking-wide text-indigo-600 uppercase">
              Infiniti Code Tech
            </div>
          </div>
        </div>

        {/* Workspace Organization Banner */}
        <div className="border-b border-slate-100 px-4 py-3">
          <div className="flex items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs">
            <Building className="h-4 w-4 text-slate-400 shrink-0" />
            <div className="overflow-hidden">
              <div className="text-[10px] font-semibold text-slate-400 uppercase">Workspace</div>
              <div className="truncate font-bold text-slate-800">Infiniti Code Tech</div>
            </div>
          </div>
        </div>

        {isAdmin && (
          <div className="p-4 pb-2">
            <button
              onClick={() => router.push('/meetings/new')}
              className="flex w-full items-center justify-center gap-2 rounded-lg bg-indigo-600 px-4 py-2.5 text-xs font-semibold text-white shadow-sm transition hover:bg-indigo-700 active:scale-[0.98]"
            >
              <PlusCircle className="h-4 w-4" />
              <span>Create New Meeting</span>
            </button>
          </div>
        )}

        {/* Navigation Links */}
        <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-2">
          {navItems.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.href || (item.href !== '/dashboard' && pathname.startsWith(item.href));
            return (
              <button
                key={item.name}
                onClick={() => router.push(item.href)}
                className={`flex w-full items-center justify-between rounded-lg px-3 py-2.5 text-xs font-medium transition ${
                  active
                    ? 'bg-indigo-50 font-semibold text-indigo-700 shadow-sm'
                    : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
                }`}
              >
                <div className="flex items-center gap-3">
                  <Icon className={`h-4 w-4 ${active ? 'text-indigo-600' : 'text-slate-400'}`} />
                  <span>{item.name}</span>
                </div>
                {item.badge && (
                  <span className="rounded bg-purple-100 px-1.5 py-0.2 text-[9px] font-bold text-purple-700 uppercase">
                    {item.badge}
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        {/* Bottom User Card */}
        <div className="border-t border-slate-200 p-4">
          <div className="flex items-center justify-between">
            <button
              onClick={() => router.push('/profile')}
              className="flex items-center gap-2.5 text-left transition hover:opacity-80 overflow-hidden"
            >
              <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-indigo-100 font-bold text-indigo-700">
                {user?.full_name?.charAt(0) || 'U'}
              </div>
              <div className="overflow-hidden">
                <div className="truncate text-xs font-bold text-slate-900">{user?.full_name || 'User'}</div>
                <div className="truncate text-[10px] text-slate-500 font-medium">
                  {roleLabels[user?.role || 'participant']}
                </div>
              </div>
            </button>
            <button
              onClick={logout}
              title="Sign out"
              className="rounded p-1.5 text-slate-400 transition hover:bg-slate-100 hover:text-slate-600"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex flex-1 flex-col overflow-hidden">
        {/* Top Header Bar */}
        <header className="flex h-16 items-center justify-between border-b border-slate-200 bg-white px-6">
          <div className="flex items-center gap-4">
            <button
              onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
              className="rounded p-1.5 text-slate-500 lg:hidden hover:bg-slate-100"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="hidden items-center gap-2 text-xs font-medium text-slate-500 sm:flex">
              <span>Infiniti Code Tech</span>
              <span>/</span>
              <span className="font-semibold text-slate-800 capitalize">
                {pathname === '/' ? 'Dashboard' : pathname.replace('/', '').split('/')[0]}
              </span>
            </div>
          </div>

          <div className="flex items-center gap-3">
            {/* Quick Search */}
            <div className="relative hidden md:block">
              <input
                type="text"
                placeholder="Search meetings, tasks..."
                onKeyDown={(e) => {
                  if (e.key === 'Enter') {
                    router.push(`/search?q=${encodeURIComponent((e.target as HTMLInputElement).value)}`);
                  }
                }}
                className="w-56 rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 pl-8 text-xs text-slate-800 placeholder-slate-400 focus:border-indigo-500 focus:bg-white focus:outline-none"
              />
              <Search className="absolute left-2.5 top-2 h-3.5 w-3.5 text-slate-400" />
            </div>

            {/* Role indicator pill */}
            <div
              className={`rounded-full border px-2.5 py-1 text-[11px] font-semibold ${
                roleBadgeColors[user?.role || 'organizer']
              }`}
            >
              {roleLabels[user?.role || 'organizer']}
            </div>

            {isAdmin && (
              <button
                onClick={() => router.push('/meetings/new')}
                className="flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white shadow-sm transition hover:bg-indigo-700"
              >
                <PlusCircle className="h-3.5 w-3.5" />
                <span className="hidden sm:inline">New Meeting</span>
              </button>
            )}
          </div>
        </header>

        {/* Mobile menu dropdown */}
        {mobileMenuOpen && (
          <div className="border-b border-slate-200 bg-white p-4 lg:hidden">
            <div className="mb-3 space-y-1">
              {navItems.map((item) => (
                <button
                  key={item.name}
                  onClick={() => {
                    router.push(item.href);
                    setMobileMenuOpen(false);
                  }}
                  className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-100"
                >
                  <item.icon className="h-4 w-4 text-slate-500" />
                  <span>{item.name}</span>
                </button>
              ))}
            </div>
            <button
              onClick={logout}
              className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-xs font-medium text-red-600 hover:bg-red-50"
            >
              <LogOut className="h-4 w-4" />
              <span>Sign Out</span>
            </button>
          </div>
        )}

        {/* Viewport Content */}
        <main className="flex-1 overflow-y-auto p-6 md:p-8">{children}</main>
      </div>
    </div>
  );
}
