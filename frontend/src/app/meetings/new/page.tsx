'use client';

import React, { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import AppLayout from '@/components/layout/AppLayout';
import { meetingsApi, usersApi } from '@/lib/api';
import { useAuth } from '@/context/AuthContext';
import { Calendar, Clock, MapPin, Users, Plus, Trash2, ArrowLeft, Check } from 'lucide-react';

interface WorkspaceUser {
  id: string;
  full_name: string;
  email: string;
  department?: string;
  is_active: boolean;
}

function getApiErrorMessage(error: unknown): string {
  const response = (error as { response?: { data?: { detail?: unknown } } })?.response;
  const detail = response?.data?.detail;
  if (typeof detail === 'string') return detail;

  if (Array.isArray(detail)) {
    const messages = detail.map((item: unknown) => {
      if (!item || typeof item !== 'object') return '';
      const validationError = item as { loc?: unknown; msg?: unknown };
      if (typeof validationError.msg !== 'string') return '';
      const location = Array.isArray(validationError.loc)
        ? validationError.loc.slice(1).join('.')
        : '';
      return location ? `${location}: ${validationError.msg}` : validationError.msg;
    }).filter(Boolean);

    if (messages.length) return messages.join('; ');
  }

  return 'Failed to create meeting. Please check the meeting details and try again.';
}

export default function NewMeetingPage() {
  const router = useRouter();
  const { user: currentUser, loading: authLoading } = useAuth();
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [agenda, setAgenda] = useState('');
  const [scheduledDate, setScheduledDate] = useState(new Date().toISOString().split('T')[0]);
  const [scheduledTime, setScheduledTime] = useState('10:00 AM');
  const [durationMinutes, setDurationMinutes] = useState(60);
  const [location, setLocation] = useState('Virtual / Google Meet');

  const [workspaceUsers, setWorkspaceUsers] = useState<WorkspaceUser[]>([]);
  const [participants, setParticipants] = useState<WorkspaceUser[]>([]);
  const [selectedUserId, setSelectedUserId] = useState('');
  const [participantsLoading, setParticipantsLoading] = useState(true);
  const [participantsError, setParticipantsError] = useState('');

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    if (authLoading) return;
    if (!currentUser) {
      router.replace('/login');
    } else if (currentUser.role !== 'admin') {
      router.replace('/dashboard');
    }
  }, [authLoading, currentUser, router]);

  useEffect(() => {
    let active = true;
    usersApi.list()
      .then((response) => {
        if (active) {
          setWorkspaceUsers(response.data.filter((member: WorkspaceUser) => member.is_active));
        }
      })
      .catch((err) => {
        if (active) {
          setParticipantsError(
            err?.response?.data?.detail || 'Could not load active workspace members.'
          );
        }
      })
      .finally(() => {
        if (active) setParticipantsLoading(false);
      });

    return () => {
      active = false;
    };
  }, []);

  const handleAddParticipant = () => {
    const member = workspaceUsers.find((candidate) => candidate.id === selectedUserId);
    if (!member || participants.some((participant) => participant.id === member.id)) return;
    setParticipants((current) => [...current, member]);
    setSelectedUserId('');
  };

  const handleRemoveParticipant = (userId: string) => {
    setParticipants((current) => current.filter((participant) => participant.id !== userId));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim()) {
      setError('Meeting title is required.');
      return;
    }
    setError('');
    setSubmitting(true);

    try {
      const payload = {
        title,
        description,
        agenda,
        scheduled_date: scheduledDate,
        scheduled_time: scheduledTime,
        duration_minutes: durationMinutes,
        location,
        participants: participants.map((participant) => ({ user_id: participant.id })),
      };

      const res = await meetingsApi.create(payload);
      router.push(`/meetings/${res.data.id}`);
    } catch (err: unknown) {
      setError(getApiErrorMessage(err));
      setSubmitting(false);
    }
  };

  if (authLoading || currentUser?.role !== 'admin') {
    return (
      <AppLayout>
        <div className="py-12 text-center text-sm text-slate-500">
          Checking administrator access...
        </div>
      </AppLayout>
    );
  }

  return (
    <AppLayout>
      <div className="mx-auto max-w-3xl space-y-6">
        <button
          onClick={() => router.back()}
          className="flex items-center gap-1.5 text-xs font-semibold text-slate-500 hover:text-slate-800"
        >
          <ArrowLeft className="h-4 w-4" />
          <span>Back to Meetings</span>
        </button>

        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-2xs sm:p-8">
          <h1 className="text-xl font-extrabold tracking-tight text-slate-900">Create New Meeting</h1>
          <p className="mt-1 text-xs text-slate-500">
            Define meeting parameters, invite teammates, and outline the agenda
          </p>

          {error && (
            <div className="mt-4 rounded-lg border border-red-200 bg-red-50 p-3 text-xs text-red-700">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-6 space-y-5">
            {/* Title */}
            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Meeting Title <span className="text-red-500">*</span>
              </label>
              <input
                type="text"
                required
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g. Q4 Engineering Architecture & Security Review"
                className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 text-xs text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
              />
            </div>

            {/* Date, Time, Duration */}
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
              <div>
                <label className="block text-xs font-semibold text-slate-700">Scheduled Date</label>
                <input
                  type="date"
                  required
                  value={scheduledDate}
                  onChange={(e) => setScheduledDate(e.target.value)}
                  className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 text-xs text-slate-900 focus:border-indigo-500 focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700">Scheduled Time</label>
                <input
                  type="text"
                  required
                  value={scheduledTime}
                  onChange={(e) => setScheduledTime(e.target.value)}
                  placeholder="10:00 AM"
                  className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 text-xs text-slate-900 focus:border-indigo-500 focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700">Duration (Minutes)</label>
                <input
                  type="number"
                  min="15"
                  step="15"
                  value={durationMinutes}
                  onChange={(e) => setDurationMinutes(parseInt(e.target.value) || 60)}
                  className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 text-xs text-slate-900 focus:border-indigo-500 focus:outline-none"
                />
              </div>
            </div>

            {/* Location */}
            <div>
              <label className="block text-xs font-semibold text-slate-700">Location / Meeting URL</label>
              <input
                type="text"
                value={location}
                onChange={(e) => setLocation(e.target.value)}
                placeholder="Virtual / Room 4B / meet.google.com/xyz"
                className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 text-xs text-slate-900 focus:border-indigo-500 focus:outline-none"
              />
            </div>

            {/* Agenda */}
            <div>
              <label className="block text-xs font-semibold text-slate-700">Meeting Agenda</label>
              <textarea
                rows={3}
                value={agenda}
                onChange={(e) => setAgenda(e.target.value)}
                placeholder="1. Review quarterly OKRs&#10;2. Performance bottlenecks on mobile&#10;3. Assign deliverables and deadlines"
                className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 text-xs text-slate-900 focus:border-indigo-500 focus:outline-none"
              />
            </div>

            {/* Participants */}
            <div>
              <label className="block text-xs font-semibold text-slate-700">Participants</label>
              <p className="mt-1 text-[11px] text-slate-500">
                Choose from active workspace members. The meeting organizer is included automatically.
              </p>
              <div className="mt-2 flex gap-2">
                <select
                  value={selectedUserId}
                  onChange={(e) => setSelectedUserId(e.target.value)}
                  disabled={participantsLoading || !!participantsError}
                  className="min-w-0 flex-1 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-slate-900 focus:border-indigo-500 focus:outline-none disabled:bg-slate-100"
                >
                  <option value="">
                    {participantsLoading ? 'Loading workspace members...' : 'Select a workspace member'}
                  </option>
                  {workspaceUsers
                    .filter((member) => member.id !== currentUser?.id)
                    .filter((member) => !participants.some((participant) => participant.id === member.id))
                    .map((member) => (
                      <option key={member.id} value={member.id}>
                        {member.full_name} ({member.email})
                      </option>
                    ))}
                </select>
                <button
                  type="button"
                  onClick={handleAddParticipant}
                  disabled={!selectedUserId || participantsLoading || !!participantsError}
                  className="rounded-lg bg-slate-100 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-200 disabled:cursor-not-allowed disabled:opacity-50"
                  aria-label="Add selected participant"
                >
                  <Plus className="h-4 w-4" />
                </button>
              </div>
              {participantsError && (
                <p className="mt-2 text-xs text-red-600" role="alert">{participantsError}</p>
              )}
              {!participantsLoading && !participantsError && workspaceUsers.filter((member) => member.id !== currentUser?.id).length === 0 && (
                <p className="mt-2 text-xs text-slate-500">No other active workspace members are available.</p>
              )}

              {/* Participant chips */}
              <div className="mt-3 flex flex-wrap gap-2">
                {participants.map((participant) => (
                  <div
                    key={participant.id}
                    className="flex items-center gap-1.5 rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-xs text-slate-700"
                  >
                    <span>{participant.full_name}</span>
                    <span className="text-[10px] text-slate-400">({participant.email})</span>
                    <button
                      type="button"
                      onClick={() => handleRemoveParticipant(participant.id)}
                      className="ml-1 text-slate-400 hover:text-red-500"
                      aria-label={`Remove ${participant.full_name}`}
                    >
                      <Trash2 className="h-3 w-3" />
                    </button>
                  </div>
                ))}
              </div>
            </div>

            <div className="pt-4 border-t border-slate-100 flex items-center justify-end gap-3">
              <button
                type="button"
                onClick={() => router.back()}
                className="rounded-lg border border-slate-300 px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={submitting}
                className="flex items-center gap-1.5 rounded-lg bg-indigo-600 px-5 py-2 text-xs font-semibold text-white shadow-sm hover:bg-indigo-700 disabled:opacity-50"
              >
                {submitting ? 'Creating...' : 'Create Meeting'}
                <Check className="h-4 w-4" />
              </button>
            </div>
          </form>
        </div>
      </div>
    </AppLayout>
  );
}
