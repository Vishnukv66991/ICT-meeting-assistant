'use client';

import React, { useState, useEffect } from 'react';
import AppLayout from '@/components/layout/AppLayout';
import { usersApi } from '@/lib/api';
import { useAuth, UserRole } from '@/context/AuthContext';
import { Users, Shield, UserCheck, AlertCircle, Check, Edit2 } from 'lucide-react';

export default function TeamMembersPage() {
  const { user } = useAuth();
  const [team, setTeam] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedUser, setSelectedUser] = useState<any>(null);
  const [newRole, setNewRole] = useState<UserRole>('participant');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  const loadTeam = async () => {
    try {
      const res = await usersApi.list();
      setTeam(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadTeam();
  }, []);

  const handleUpdateRole = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedUser) return;
    setError('');
    setSubmitting(true);
    try {
      await usersApi.update(selectedUser.id, { role: newRole });
      setSelectedUser(null);
      await loadTeam();
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to update user role');
    } finally {
      setSubmitting(false);
    }
  };

  const roleBadgeColors: Record<string, string> = {
    admin: 'bg-purple-100 text-purple-700',
    organizer: 'bg-blue-100 text-blue-700',
    reviewer: 'bg-amber-100 text-amber-700',
    participant: 'bg-emerald-100 text-emerald-700',
  };

  const isAdmin = user?.role === 'admin';

  return (
    <AppLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-xl font-extrabold tracking-tight text-slate-900">Workspace Team Members</h1>
          <p className="mt-1 text-xs text-slate-500">
            View workspace members and configure role-based access permissions
          </p>
        </div>

        {error && (
          <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-xs text-red-700">
            {error}
          </div>
        )}

        <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-2xs">
          <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
            <thead className="bg-slate-50 font-semibold text-slate-600">
              <tr>
                <th className="px-4 py-3">Member Name</th>
                <th className="px-4 py-3">Email</th>
                <th className="px-4 py-3">Role</th>
                <th className="px-4 py-3">Department</th>
                <th className="px-4 py-3">Job Title</th>
                {isAdmin && <th className="px-4 py-3 text-right">Actions</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-slate-700">
              {loading ? (
                <tr>
                  <td colSpan={6} className="px-4 py-8 text-center text-xs text-slate-400">
                    Loading team members...
                  </td>
                </tr>
              ) : (
                team.map((m) => (
                  <tr key={m.id} className="hover:bg-slate-50/60">
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2.5">
                        <div className="flex h-8 w-8 items-center justify-center rounded-full bg-slate-200 font-bold text-slate-700">
                          {m.full_name?.charAt(0)}
                        </div>
                        <span className="font-bold text-slate-900">{m.full_name}</span>
                      </div>
                    </td>
                    <td className="px-4 py-3">{m.email}</td>
                    <td className="px-4 py-3">
                      <span
                        className={`rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase ${
                          roleBadgeColors[m.role] || 'bg-slate-100 text-slate-700'
                        }`}
                      >
                        {m.role}
                      </span>
                    </td>
                    <td className="px-4 py-3">{m.department || 'General'}</td>
                    <td className="px-4 py-3">{m.job_title || 'Team Member'}</td>
                    {isAdmin && (
                      <td className="px-4 py-3 text-right">
                        <button
                          onClick={() => {
                            setSelectedUser(m);
                            setNewRole(m.role);
                          }}
                          className="rounded border border-slate-200 bg-white px-2 py-1 text-[11px] font-semibold text-slate-700 hover:bg-slate-100"
                        >
                          Change Role
                        </button>
                      </td>
                    )}
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Modal: Change Role */}
        {selectedUser && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-xs">
            <div className="w-full max-w-sm rounded-xl bg-white p-6 shadow-xl">
              <h3 className="text-sm font-bold text-slate-900">Change Member Role</h3>
              <p className="mt-1 text-xs text-slate-500">
                Updating permissions for <b>{selectedUser.full_name}</b>
              </p>

              <form onSubmit={handleUpdateRole} className="mt-4 space-y-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700">Select Role</label>
                  <select
                    value={newRole}
                    onChange={(e) => setNewRole(e.target.value as UserRole)}
                    className="mt-1 block w-full rounded-lg border border-slate-300 p-2 text-xs text-slate-900 focus:outline-none"
                  >
                    <option value="admin">Workspace Administrator</option>
                    <option value="organizer">Meeting Organizer</option>
                    <option value="reviewer">Reviewer / Editor</option>
                    <option value="participant">Meeting Participant</option>
                  </select>
                </div>

                <div className="mt-5 flex justify-end gap-2 border-t border-slate-100 pt-3">
                  <button
                    type="button"
                    onClick={() => setSelectedUser(null)}
                    className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={submitting}
                    className="rounded-lg bg-indigo-600 px-4 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
                  >
                    {submitting ? 'Saving...' : 'Update Role'}
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}
      </div>
    </AppLayout>
  );
}
