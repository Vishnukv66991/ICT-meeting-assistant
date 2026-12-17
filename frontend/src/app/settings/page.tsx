'use client';

import React, { useState, useEffect } from 'react';
import AppLayout from '@/components/layout/AppLayout';
import { usersApi } from '@/lib/api';
import { useAuth } from '@/context/AuthContext';
import { Settings, Shield, Activity, Server, FileText } from 'lucide-react';

export default function WorkspaceSettingsPage() {
  const { user } = useAuth();
  const [auditLogs, setAuditLogs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchAudit = async () => {
      try {
        if (user?.role === 'admin') {
          const res = await usersApi.getAuditLogs();
          setAuditLogs(res.data);
        }
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    };
    fetchAudit();
  }, [user]);

  return (
    <AppLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-xl font-extrabold tracking-tight text-slate-900">Workspace Settings &amp; Governance</h1>
          <p className="mt-1 text-xs text-slate-500">
            Configure enterprise security policies, retention thresholds, and view audit events
          </p>
        </div>

        {/* Configuration Cards */}
        <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
          {/* AI Settings */}
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-2xs">
            <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
              <Server className="h-4 w-4 text-indigo-600" />
              <span>AI Engine &amp; Prompt Parameters</span>
            </h2>
            <div className="mt-3 space-y-3 text-xs text-slate-600">
              <div className="flex justify-between border-b border-slate-100 pb-2">
                <span>Configured Model</span>
                <span className="font-semibold text-slate-800">Google Gemini 1.5 Flash</span>
              </div>
              <div className="flex justify-between border-b border-slate-100 pb-2">
                <span>Prompt Injection Defense</span>
                <span className="font-semibold text-emerald-600">Active (Untrusted Boundary)</span>
              </div>
              <div className="flex justify-between border-b border-slate-100 pb-2">
                <span>Output Schema Mode</span>
                <span className="font-semibold text-slate-800">Strict JSON Grounding</span>
              </div>
              <div className="flex justify-between">
                <span>Local Deterministic Fallback</span>
                <span className="font-semibold text-emerald-600">Enabled</span>
              </div>
            </div>
          </div>

          {/* Privacy & Governance */}
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-2xs">
            <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
              <Shield className="h-4 w-4 text-emerald-600" />
              <span>Data Privacy &amp; Retention</span>
            </h2>
            <div className="mt-3 space-y-3 text-xs text-slate-600">
              <div className="flex justify-between border-b border-slate-100 pb-2">
                <span>Transcript Data Encryption</span>
                <span className="font-semibold text-slate-800">AES-256 (At Rest &amp; Transit)</span>
              </div>
              <div className="flex justify-between border-b border-slate-100 pb-2">
                <span>Transcript Retention Period</span>
                <span className="font-semibold text-slate-800">90 Days</span>
              </div>
              <div className="flex justify-between border-b border-slate-100 pb-2">
                <span>Model Training Policy</span>
                <span className="font-semibold text-emerald-600">Never trained on user data</span>
              </div>
              <div className="flex justify-between">
                <span>Export Formatting</span>
                <span className="font-semibold text-slate-800">ReportLab (PDF) &amp; Python-docx</span>
              </div>
            </div>
          </div>
        </div>

        {/* Audit Log Table (Admin only) */}
        {user?.role === 'admin' ? (
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-2xs">
            <h2 className="text-sm font-bold text-slate-900 border-b border-slate-100 pb-3 flex items-center gap-2">
              <Activity className="h-4 w-4 text-purple-600" />
              <span>System Audit Log (Last 50 Events)</span>
            </h2>

            <div className="mt-3 overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
                <thead className="bg-slate-50 font-semibold text-slate-600">
                  <tr>
                    <th className="px-4 py-2.5">Action</th>
                    <th className="px-4 py-2.5">Resource</th>
                    <th className="px-4 py-2.5">Details</th>
                    <th className="px-4 py-2.5">Timestamp (UTC)</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 text-slate-700">
                  {loading ? (
                    <tr>
                      <td colSpan={4} className="px-4 py-6 text-center text-xs text-slate-400">
                        Loading audit trail...
                      </td>
                    </tr>
                  ) : auditLogs.length === 0 ? (
                    <tr>
                      <td colSpan={4} className="px-4 py-6 text-center text-xs text-slate-400">
                        No audit events recorded yet.
                      </td>
                    </tr>
                  ) : (
                    auditLogs.map((log) => (
                      <tr key={log.id} className="hover:bg-slate-50/60">
                        <td className="px-4 py-2.5 font-semibold text-indigo-700 capitalize">
                          {log.action.replace('_', ' ')}
                        </td>
                        <td className="px-4 py-2.5 text-slate-500">{log.resource_type}</td>
                        <td className="px-4 py-2.5 font-mono text-[11px] text-slate-600 truncate max-w-xs">
                          {JSON.stringify(log.details)}
                        </td>
                        <td className="px-4 py-2.5 text-slate-400">
                          {new Date(log.created_at).toLocaleString()}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        ) : (
          <div className="rounded-xl border border-slate-200 bg-white p-5 text-xs text-slate-500 shadow-2xs">
            Only Workspace Administrators have access to full system audit trails.
          </div>
        )}
      </div>
    </AppLayout>
  );
}
