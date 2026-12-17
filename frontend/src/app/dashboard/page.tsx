'use client';

import React, { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import AppLayout from '@/components/layout/AppLayout';
import { dashboardApi, actionItemsApi } from '@/lib/api';
import { useAuth } from '@/context/AuthContext';
import {
  Calendar,
  CheckCircle2,
  Clock,
  Sparkles,
  ArrowRight,
  PlusCircle,
  FileText,
  AlertCircle,
  TrendingUp,
} from 'lucide-react';

export default function DashboardPage() {
  const { user } = useAuth();
  const router = useRouter();
  const isAdmin = user?.role === 'admin';
  const roleTitle = {
    admin: 'Administrator Dashboard',
    organizer: 'Meeting Organizer Dashboard',
    reviewer: 'Reviewer / Editor Dashboard',
    participant: 'Meeting Participant Dashboard',
  }[user?.role || 'participant'];
  const [stats, setStats] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  const fetchStats = async () => {
    try {
      const res = await dashboardApi.getStats();
      setStats(res.data);
    } catch (err) {
      console.error('Failed to load dashboard stats', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchStats();
  }, []);

  const handleUpdateStatus = async (itemId: string, newStatus: string) => {
    try {
      await actionItemsApi.update(itemId, { status: newStatus });
      fetchStats();
    } catch (err) {
      console.error('Failed to update action item status', err);
    }
  };

  return (
    <AppLayout>
      <div className="space-y-6">
        {/* Welcome Banner */}
        <div className="flex flex-col justify-between gap-4 rounded-xl border border-indigo-100 bg-gradient-to-r from-indigo-50/80 via-white to-blue-50/50 p-6 shadow-2xs sm:flex-row sm:items-center">
          <div>
            <h1 className="text-xl font-extrabold tracking-tight text-slate-900">
              {roleTitle}
            </h1>
            <p className="mt-1 text-xs text-slate-600">
              Welcome back, {user?.full_name || 'Team Member'} &bull; Infiniti Code Tech
            </p>
          </div>
          {isAdmin && (
            <button
              onClick={() => router.push('/meetings/new')}
              className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2.5 text-xs font-semibold text-white shadow-sm transition hover:bg-indigo-700 active:scale-[0.98]"
            >
              <PlusCircle className="h-4 w-4" />
              <span>Create New Meeting</span>
            </button>
          )}
        </div>

        {/* 4 Core Stat Cards */}
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-2xs">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-slate-500 uppercase tracking-wide">
                Total Meetings
              </span>
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-blue-50 text-blue-600">
                <Calendar className="h-4 w-4" />
              </div>
            </div>
            <div className="mt-3 text-2xl font-bold text-slate-900">
              {loading ? '-' : stats?.total_meetings || 0}
            </div>
            <div className="mt-1 text-[11px] text-slate-500">Conducted &amp; Scheduled</div>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-2xs">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-slate-500 uppercase tracking-wide">
                Pending Tasks
              </span>
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-amber-50 text-amber-600">
                <Clock className="h-4 w-4" />
              </div>
            </div>
            <div className="mt-3 text-2xl font-bold text-slate-900">
              {loading ? '-' : stats?.pending_action_items || 0}
            </div>
            <div className="mt-1 text-[11px] text-amber-600 font-medium">Requiring completion</div>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-2xs">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-slate-500 uppercase tracking-wide">
                Completed Tasks
              </span>
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-emerald-50 text-emerald-600">
                <CheckCircle2 className="h-4 w-4" />
              </div>
            </div>
            <div className="mt-3 text-2xl font-bold text-slate-900">
              {loading ? '-' : stats?.completed_action_items || 0}
            </div>
            <div className="mt-1 text-[11px] text-emerald-600 font-medium">Successfully executed</div>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-2xs">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-slate-500 uppercase tracking-wide">
                AI Summaries
              </span>
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-purple-50 text-purple-600">
                <Sparkles className="h-4 w-4" />
              </div>
            </div>
            <div className="mt-3 text-2xl font-bold text-slate-900">
              {loading ? '-' : stats?.recently_generated_summaries?.length || 0}
            </div>
            <div className="mt-1 text-[11px] text-purple-600 font-medium">Synthesized &amp; tracked</div>
          </div>
        </div>

        {/* 2-Column Section: Recent Meetings & Pending Action Items */}
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
          {/* Recent Meetings (2 Cols) */}
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-2xs lg:col-span-2">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <h2 className="text-sm font-bold text-slate-900">Recent &amp; Upcoming Meetings</h2>
              <button
                onClick={() => router.push('/meetings')}
                className="flex items-center gap-1 text-xs font-semibold text-indigo-600 hover:text-indigo-700"
              >
                <span>View All</span>
                <ArrowRight className="h-3.5 w-3.5" />
              </button>
            </div>

            <div className="mt-3 divide-y divide-slate-100">
              {loading ? (
                <div className="py-8 text-center text-xs text-slate-400">Loading meetings...</div>
              ) : stats?.recent_meetings?.length === 0 ? (
                <div className="py-8 text-center text-xs text-slate-400">No meetings recorded yet.</div>
              ) : (
                stats?.recent_meetings?.map((m: any) => (
                  <div
                    key={m.id}
                    onClick={() => router.push(`/meetings/${m.id}`)}
                    className="group flex cursor-pointer items-center justify-between py-3 transition hover:bg-slate-50/80 px-2 rounded-lg"
                  >
                    <div className="min-w-0 pr-4">
                      <div className="truncate text-xs font-bold text-slate-900 group-hover:text-indigo-600">
                        {m.title}
                      </div>
                      <div className="mt-1 flex items-center gap-2 text-[11px] text-slate-500">
                        <span>{m.scheduled_date}</span>
                        <span>&bull;</span>
                        <span>{m.scheduled_time}</span>
                        <span>&bull;</span>
                        <span>{m.duration_minutes} min</span>
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      <span
                        className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                          m.status === 'completed'
                            ? 'bg-emerald-100 text-emerald-700'
                            : 'bg-blue-100 text-blue-700'
                        }`}
                      >
                        {m.status.toUpperCase()}
                      </span>
                      <ArrowRight className="h-4 w-4 text-slate-300 group-hover:text-indigo-600" />
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>

          {/* Pending Action Items (1 Col) */}
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-2xs">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <h2 className="text-sm font-bold text-slate-900">Action Items</h2>
              <button
                onClick={() => router.push('/action-items')}
                className="flex items-center gap-1 text-xs font-semibold text-indigo-600 hover:text-indigo-700"
              >
                <span>Track All</span>
                <ArrowRight className="h-3.5 w-3.5" />
              </button>
            </div>

            <div className="mt-3 space-y-3">
              {loading ? (
                <div className="py-8 text-center text-xs text-slate-400">Loading tasks...</div>
              ) : stats?.action_items_list?.length === 0 ? (
                <div className="py-8 text-center text-xs text-slate-400">No pending action items!</div>
              ) : (
                stats?.action_items_list?.slice(0, 5).map((item: any) => (
                  <div
                    key={item.id}
                    className="rounded-lg border border-slate-100 bg-slate-50/60 p-3 text-xs"
                  >
                    <div className="font-semibold text-slate-800">{item.task}</div>
                    <div className="mt-1.5 flex items-center justify-between text-[11px] text-slate-500">
                      <span>To: <b>{item.assigned_to_name || 'Unassigned'}</b></span>
                      <span>Due: {item.due_date || 'No deadline'}</span>
                    </div>
                    <div className="mt-2 flex items-center justify-between pt-2 border-t border-slate-200/60">
                      <span
                        className={`rounded px-1.5 py-0.5 text-[10px] font-bold uppercase ${
                          item.priority === 'high' || item.priority === 'urgent'
                            ? 'bg-red-100 text-red-700'
                            : 'bg-slate-200 text-slate-700'
                        }`}
                      >
                        {item.priority}
                      </span>
                      <select
                        value={item.status}
                        onChange={(e) => handleUpdateStatus(item.id, e.target.value)}
                        className="rounded border border-slate-300 bg-white px-2 py-0.5 text-[10px] font-semibold text-slate-700 focus:outline-none"
                      >
                        <option value="pending">Pending</option>
                        <option value="in_progress">In Progress</option>
                        <option value="completed">Completed</option>
                      </select>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>

        {/* Meeting Activity Overview (Audit Log Preview) */}
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-2xs">
          <h2 className="text-sm font-bold text-slate-900 border-b border-slate-100 pb-3">
            Recent Workspace Activity Overview
          </h2>
          <div className="mt-3 divide-y divide-slate-100">
            {stats?.activity_overview?.map((ev: any, idx: number) => (
              <div key={idx} className="flex items-center justify-between py-2.5 text-xs">
                <div className="flex items-center gap-2">
                  <span className="h-1.5 w-1.5 rounded-full bg-indigo-500" />
                  <span className="font-semibold text-slate-800 capitalize">
                    {ev.action.replace('_', ' ')}
                  </span>
                  <span className="text-slate-400">({ev.resource_type})</span>
                </div>
                <div className="text-[11px] text-slate-400">{ev.time}</div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </AppLayout>
  );
}
