'use client';

import React, { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import AppLayout from '@/components/layout/AppLayout';
import { actionItemsApi } from '@/lib/api';
import { useAuth } from '@/context/AuthContext';
import { CheckSquare, Filter, Clock, CheckCircle2, User, AlertCircle, X } from 'lucide-react';

export default function ActionItemsPage() {
  const { user } = useAuth();
  const router = useRouter();
  const [items, setItems] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState('all');
  const [assignedToMe, setAssignedToMe] = useState(false);
  const [evidenceModalItem, setEvidenceModalItem] = useState<any>(null);

  const loadItems = async () => {
    setLoading(true);
    try {
      const params: any = {};
      if (statusFilter !== 'all') {
        params.status = statusFilter;
      }
      if (assignedToMe) {
        params.assigned_to_me = true;
      }
      const res = await actionItemsApi.list(params);
      setItems(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadItems();
  }, [statusFilter, assignedToMe]);

  const handleStatusChange = async (id: string, newStatus: string) => {
    try {
      await actionItemsApi.update(id, { status: newStatus });
      loadItems();
    } catch (err) {
      console.error(err);
    }
  };

  return (
    <AppLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-xl font-extrabold tracking-tight text-slate-900">Action Items</h1>
          <p className="mt-1 text-xs text-slate-500">
            Track, assign, and manage enterprise deliverables extracted from meeting conversations
          </p>
        </div>

        {/* Filter Toolbar */}
        <div className="flex flex-col gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-2xs sm:flex-row sm:items-center sm:justify-between">
          <div className="flex flex-wrap items-center gap-1.5">
            {['all', 'pending', 'in_progress', 'completed'].map((tab) => (
              <button
                key={tab}
                onClick={() => setStatusFilter(tab)}
                className={`rounded-lg px-3 py-1.5 text-xs font-semibold capitalize transition ${
                  statusFilter === tab
                    ? 'bg-indigo-600 text-white shadow-xs'
                    : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                }`}
              >
                {tab.replace('_', ' ')}
              </button>
            ))}
          </div>

          <label className="flex cursor-pointer items-center gap-2 text-xs font-medium text-slate-700">
            <input
              type="checkbox"
              checked={assignedToMe}
              onChange={(e) => setAssignedToMe(e.target.checked)}
              className="rounded text-indigo-600 focus:ring-indigo-500"
            />
            <span>Assigned to me only</span>
          </label>
        </div>

        {/* Action Items Table */}
        <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-2xs">
          <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
            <thead className="bg-slate-50 font-semibold text-slate-600">
              <tr>
                <th className="px-4 py-3">Task Deliverable</th>
                <th className="px-4 py-3">Assigned To</th>
                <th className="px-4 py-3">Due Date</th>
                <th className="px-4 py-3">Priority</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Review Status</th>
                <th className="px-4 py-3">Source Evidence</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-slate-700">
              {loading ? (
                <tr>
                  <td colSpan={7} className="px-4 py-8 text-center text-xs text-slate-400">
                    Loading action items...
                  </td>
                </tr>
              ) : items.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-4 py-8 text-center text-xs text-slate-400">
                    No action items found matching your filters.
                  </td>
                </tr>
              ) : (
                items.map((item) => (
                  <tr key={item.id} className="hover:bg-slate-50/60">
                    <td className="px-4 py-3 font-medium text-slate-900">
                      <div>{item.task}</div>
                      {item.is_human_edited && (
                        <span className="text-[10px] text-amber-600 font-semibold">(Human edited)</span>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      {item.assigned_to_name ? (
                        <span className="font-semibold text-slate-800">{item.assigned_to_name}</span>
                      ) : (
                        <span className="italic text-slate-400">Unassigned</span>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      {item.due_date ? item.due_date : <span className="italic text-slate-400">None</span>}
                    </td>
                    <td className="px-4 py-3">
                      <span
                        className={`rounded px-1.5 py-0.5 text-[10px] font-bold uppercase ${
                          item.priority === 'urgent' || item.priority === 'high'
                            ? 'bg-red-100 text-red-700'
                            : 'bg-slate-100 text-slate-700'
                        }`}
                      >
                        {item.priority}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <select
                        value={item.status}
                        onChange={(e) => handleStatusChange(item.id, e.target.value)}
                        className="rounded border border-slate-300 bg-white px-2 py-1 text-[11px] font-semibold text-slate-700 focus:outline-none"
                      >
                        <option value="pending">Pending</option>
                        <option value="in_progress">In Progress</option>
                        <option value="completed">Completed</option>
                      </select>
                    </td>
                    <td className="px-4 py-3">
                      <span
                        className={`rounded px-1.5 py-0.5 text-[10px] font-semibold capitalize ${
                          item.review_status === 'approved'
                            ? 'bg-emerald-100 text-emerald-700'
                            : item.review_status === 'rejected'
                            ? 'bg-red-100 text-red-700'
                            : 'bg-amber-100 text-amber-700'
                        }`}
                      >
                        {item.review_status}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      {item.source_evidence ? (
                        <button
                          onClick={() => setEvidenceModalItem(item)}
                          className="font-mono text-[11px] text-indigo-600 hover:underline"
                        >
                          View Quote ({item.timestamp_str || '00:00'})
                        </button>
                      ) : (
                        <span className="text-slate-400">N/A</span>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Evidence Inspector Modal */}
        {evidenceModalItem && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-xs">
            <div className="w-full max-w-lg rounded-xl bg-white p-6 shadow-xl">
              <div className="flex items-center justify-between border-b border-slate-100 pb-3">
                <div className="text-xs font-bold text-slate-900 uppercase tracking-wide">
                  Supporting Transcript Excerpt
                </div>
                <button onClick={() => setEvidenceModalItem(null)} className="text-slate-400 hover:text-slate-600">
                  <X className="h-4 w-4" />
                </button>
              </div>

              <div className="mt-4 space-y-2 text-xs">
                <div className="font-bold text-slate-800">Task: {evidenceModalItem.task}</div>
                <div className="text-slate-500">
                  Assigned To: <b>{evidenceModalItem.assigned_to_name || 'Unassigned'}</b> &bull; Due Date:{' '}
                  {evidenceModalItem.due_date || 'No deadline'}
                </div>
                <div className="mt-3 rounded-lg border border-indigo-100 bg-indigo-50/50 p-3 font-mono text-[11px] text-slate-800">
                  &ldquo;{evidenceModalItem.source_evidence}&rdquo;
                </div>
                <div className="text-right text-[10px] font-mono text-slate-400">
                  Recorded Segment Timestamp: {evidenceModalItem.timestamp_str || '00:00'}
                </div>
              </div>

              <div className="mt-5 flex justify-end">
                <button
                  onClick={() => setEvidenceModalItem(null)}
                  className="rounded-lg bg-slate-100 px-4 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-200"
                >
                  Close
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </AppLayout>
  );
}
