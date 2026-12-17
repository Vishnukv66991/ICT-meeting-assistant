'use client';

import React, { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import AppLayout from '@/components/layout/AppLayout';
import { meetingsApi } from '@/lib/api';
import { useAuth } from '@/context/AuthContext';
import {
  Calendar,
  Clock,
  MapPin,
  Users,
  Search,
  PlusCircle,
  ArrowRight,
  FileText,
  CheckCircle2,
} from 'lucide-react';

export default function MeetingsListPage() {
  const router = useRouter();
  const { user } = useAuth();
  const isAdmin = user?.role === 'admin';
  const [meetings, setMeetings] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [searchQuery, setSearchQuery] = useState('');

  const loadMeetings = async () => {
    setLoading(true);
    try {
      const params: any = {};
      if (statusFilter !== 'all') {
        params.status = statusFilter;
      }
      if (searchQuery.trim()) {
        params.search = searchQuery.trim();
      }
      const res = await meetingsApi.list(params);
      setMeetings(res.data);
    } catch (err) {
      console.error('Failed to load meetings', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadMeetings();
  }, [statusFilter]);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    loadMeetings();
  };

  return (
    <AppLayout>
      <div className="space-y-6">
        {/* Header */}
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <h1 className="text-xl font-extrabold tracking-tight text-slate-900">Meetings</h1>
            <p className="mt-1 text-xs text-slate-500">
              Manage your company meetings, transcripts, and AI-generated documentation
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

        {/* Filter Bar */}
        <div className="flex flex-col gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-2xs sm:flex-row sm:items-center sm:justify-between">
          {/* Status Tabs */}
          <div className="flex items-center gap-1.5">
            {['all', 'scheduled', 'completed'].map((tab) => (
              <button
                key={tab}
                onClick={() => setStatusFilter(tab)}
                className={`rounded-lg px-3 py-1.5 text-xs font-semibold capitalize transition ${
                  statusFilter === tab
                    ? 'bg-indigo-600 text-white shadow-xs'
                    : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                }`}
              >
                {tab}
              </button>
            ))}
          </div>

          {/* Search Box */}
          <form onSubmit={handleSearchSubmit} className="relative w-full sm:w-72">
            <input
              type="text"
              placeholder="Search meeting titles..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-slate-50 px-3 py-1.5 pl-8 text-xs text-slate-800 placeholder-slate-400 focus:border-indigo-500 focus:bg-white focus:outline-none"
            />
            <Search className="absolute left-2.5 top-2 h-3.5 w-3.5 text-slate-400" />
          </form>
        </div>

        {/* Meetings Grid */}
        {loading ? (
          <div className="py-12 text-center text-xs text-slate-400">Loading meetings list...</div>
        ) : meetings.length === 0 ? (
          <div className="rounded-xl border border-dashed border-slate-300 bg-white p-12 text-center">
            <Calendar className="mx-auto h-8 w-8 text-slate-300" />
            <div className="mt-3 text-sm font-bold text-slate-800">No Meetings Found</div>
            <p className="mt-1 text-xs text-slate-500">
              {isAdmin
                ? 'Create a meeting to invite workspace members and prepare the agenda.'
                : 'No meetings are currently available to your account.'}
            </p>
            {isAdmin && (
              <button
                onClick={() => router.push('/meetings/new')}
                className="mt-4 inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-2 text-xs font-semibold text-white hover:bg-indigo-700"
              >
                <PlusCircle className="h-4 w-4" />
                <span>Create Meeting</span>
              </button>
            )}
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
            {meetings.map((m) => (
              <div
                key={m.id}
                onClick={() => router.push(`/meetings/${m.id}`)}
                className="group flex flex-col justify-between cursor-pointer rounded-xl border border-slate-200 bg-white p-5 shadow-2xs transition hover:border-indigo-200 hover:shadow-md"
              >
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <span
                      className={`rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase ${
                        m.status === 'completed'
                          ? 'bg-emerald-100 text-emerald-700'
                          : 'bg-blue-100 text-blue-700'
                      }`}
                    >
                      {m.status}
                    </span>
                    <span className="text-[11px] font-medium text-slate-400">
                      {m.scheduled_date}
                    </span>
                  </div>

                  <h3 className="mt-2.5 text-sm font-bold text-slate-900 group-hover:text-indigo-600">
                    {m.title}
                  </h3>

                  <p className="mt-1 line-clamp-2 text-xs text-slate-500">
                    {m.agenda || m.description || 'No agenda specified.'}
                  </p>
                </div>

                <div className="mt-4 border-t border-slate-100 pt-3">
                  <div className="flex items-center justify-between text-[11px] text-slate-500">
                    <div className="flex items-center gap-1">
                      <Clock className="h-3.5 w-3.5 text-slate-400" />
                      <span>{m.scheduled_time} ({m.duration_minutes}m)</span>
                    </div>
                    <div className="flex items-center gap-1 font-semibold text-indigo-600 group-hover:translate-x-0.5 transition">
                      <span>View Hub</span>
                      <ArrowRight className="h-3.5 w-3.5" />
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </AppLayout>
  );
}
