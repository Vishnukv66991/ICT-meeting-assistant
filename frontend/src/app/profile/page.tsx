'use client';

import React from 'react';
import AppLayout from '@/components/layout/AppLayout';
import { useAuth, UserRole } from '@/context/AuthContext';
import { User, Mail, Shield, Briefcase, Building } from 'lucide-react';

export default function ProfilePage() {
  const { user } = useAuth();

  const roleLabels: Record<UserRole, string> = {
    admin: 'Workspace Administrator',
    organizer: 'Meeting Organizer',
    reviewer: 'Reviewer / Editor',
    participant: 'Meeting Participant',
  };

  return (
    <AppLayout>
      <div className="mx-auto max-w-2xl space-y-6">
        <div>
          <h1 className="text-xl font-extrabold tracking-tight text-slate-900">User Profile</h1>
          <p className="mt-1 text-xs text-slate-500">
            View your enterprise profile, team role, and permissions
          </p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-2xs">
          <div className="flex items-center gap-4 border-b border-slate-100 pb-6">
            <div className="flex h-16 w-16 items-center justify-center rounded-full bg-indigo-100 text-2xl font-bold text-indigo-700">
              {user?.full_name?.charAt(0) || 'U'}
            </div>
            <div>
              <h2 className="text-base font-bold text-slate-900">{user?.full_name}</h2>
              <p className="text-xs text-slate-500">{user?.job_title || 'Engineering Team'}</p>
              <div className="mt-1 inline-block rounded-full bg-indigo-50 px-2.5 py-0.5 text-[11px] font-semibold text-indigo-700">
                {roleLabels[user?.role || 'participant']}
              </div>
            </div>
          </div>

          <div className="mt-6 space-y-4 text-xs">
            <div className="flex items-center gap-3">
              <Mail className="h-4 w-4 text-slate-400" />
              <div>
                <div className="text-[10px] text-slate-400 uppercase font-semibold">Email Address</div>
                <div className="font-semibold text-slate-800">{user?.email}</div>
              </div>
            </div>

            <div className="flex items-center gap-3">
              <Shield className="h-4 w-4 text-slate-400" />
              <div>
                <div className="text-[10px] text-slate-400 uppercase font-semibold">Authorized Role</div>
                <div className="font-semibold text-slate-800">{roleLabels[user?.role || 'participant']}</div>
              </div>
            </div>

            <div className="flex items-center gap-3">
              <Building className="h-4 w-4 text-slate-400" />
              <div>
                <div className="text-[10px] text-slate-400 uppercase font-semibold">Department</div>
                <div className="font-semibold text-slate-800">{user?.department || 'Infiniti Code Tech'}</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </AppLayout>
  );
}
