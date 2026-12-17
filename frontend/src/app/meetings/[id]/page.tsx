'use client';

import React, { useState, useEffect, useRef } from 'react';
import { useParams, useRouter } from 'next/navigation';
import AppLayout from '@/components/layout/AppLayout';
import { meetingsApi, transcriptsApi, aiApi, actionItemsApi, summariesApi, exportApi } from '@/lib/api';
import { useAuth } from '@/context/AuthContext';
import {
  Calendar,
  Clock,
  MapPin,
  Users,
  Sparkles,
  UploadCloud,
  FileText,
  CheckCircle2,
  AlertTriangle,
  History,
  Download,
  Share2,
  Edit3,
  Trash2,
  Check,
  X,
  FileCheck,
  Search,
  ChevronRight,
  ShieldAlert,
  HelpCircle,
  Copy,
  PlusCircle,
} from 'lucide-react';

export default function MeetingDetailsPage() {
  const { id } = useParams() as { id: string };
  const { user } = useAuth();
  const router = useRouter();

  const [meeting, setMeeting] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<'summary' | 'actions' | 'review' | 'transcript' | 'versions' | 'export'>('summary');

  // AI Generation state
  const [generatingAI, setGeneratingAI] = useState(false);
  const [aiError, setAiError] = useState('');

  // Transcript Upload state
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState('');
  const [dragActive, setDragActive] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  // Transcript Viewer search
  const [transcriptSearch, setTranscriptSearch] = useState('');

  // Human Review state
  const [reviewComments, setReviewComments] = useState('');
  const [reviewSubmitting, setReviewSubmitting] = useState(false);
  const [reviewMessage, setReviewMessage] = useState('');

  // Edit Summary Modal
  const [editModalOpen, setEditModalOpen] = useState(false);
  const [editOverview, setEditOverview] = useState('');
  const [editPurpose, setEditPurpose] = useState('');

  // Evidence inspector modal
  const [evidenceModalItem, setEvidenceModalItem] = useState<any>(null);

  // Manual Action Item Modal
  const [manualTaskModalOpen, setManualTaskModalOpen] = useState(false);
  const [manualTask, setManualTask] = useState('');
  const [manualAssignee, setManualAssignee] = useState('');
  const [manualDueDate, setManualDueDate] = useState('');
  const [manualPriority, setManualPriority] = useState('medium');

  // Copy toast state
  const [copied, setCopied] = useState(false);

  const loadMeetingDetails = async () => {
    try {
      const res = await meetingsApi.get(id);
      setMeeting(res.data);
      if (res.data.current_summary) {
        setEditOverview(res.data.current_summary.overview);
        setEditPurpose(res.data.current_summary.main_purpose || '');
      }
    } catch (err: any) {
      console.error('Failed to load meeting details', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadMeetingDetails();
  }, [id]);

  // Handle Transcript File Upload
  const handleFileUpload = async (file: File) => {
    setUploadError('');
    const ext = '.' + file.name.split('.').pop()?.toLowerCase();
    const allowed = ['.txt', '.docx', '.vtt', '.srt'];
    if (!allowed.includes(ext)) {
      setUploadError(`Unsupported format '${ext}'. Please upload .txt, .docx, .vtt, or .srt`);
      return;
    }
    if (file.size > 15 * 1024 * 1024) {
      setUploadError('File size exceeds 15 MB limit.');
      return;
    }

    setUploading(true);
    const formData = new FormData();
    formData.append('file', file);

    try {
      await transcriptsApi.upload(id, formData);
      await loadMeetingDetails();
      setActiveTab('transcript');
    } catch (err: any) {
      setUploadError(err?.response?.data?.detail || 'Failed to upload transcript file.');
    } finally {
      setUploading(false);
    }
  };

  // Trigger AI Summary Generation
  const handleGenerateSummary = async () => {
    setGeneratingAI(true);
    setAiError('');
    try {
      await aiApi.generateSummary(id);
      await loadMeetingDetails();
      setActiveTab('summary');
    } catch (err: any) {
      setAiError(err?.response?.data?.detail || 'AI Summary generation failed.');
    } finally {
      setGeneratingAI(false);
    }
  };

  // Approve Summary
  const handleApproveSummary = async () => {
    if (!meeting?.current_summary) return;
    setReviewSubmitting(true);
    setReviewMessage('');
    try {
      await summariesApi.approve(meeting.current_summary.id, { comments: reviewComments });
      setReviewMessage('Summary officially approved! Available for export and all participants.');
      setReviewComments('');
      await loadMeetingDetails();
    } catch (err: any) {
      setReviewMessage(err?.response?.data?.detail || 'Failed to approve summary');
    } finally {
      setReviewSubmitting(false);
    }
  };

  // Reject Summary
  const handleRejectSummary = async () => {
    if (!meeting?.current_summary) return;
    setReviewSubmitting(true);
    setReviewMessage('');
    try {
      await summariesApi.reject(meeting.current_summary.id, { comments: reviewComments });
      setReviewMessage('Summary rejected. Feedback recorded.');
      setReviewComments('');
      await loadMeetingDetails();
    } catch (err: any) {
      setReviewMessage(err?.response?.data?.detail || 'Failed to reject summary');
    } finally {
      setReviewSubmitting(false);
    }
  };

  // Update Action Item Status
  const handleActionStatusChange = async (actionId: string, status: string) => {
    try {
      await actionItemsApi.update(actionId, { status });
      await loadMeetingDetails();
    } catch (err) {
      console.error(err);
    }
  };

  // Save Edited Summary
  const handleSaveSummaryEdit = async () => {
    if (!meeting?.current_summary) return;
    try {
      await summariesApi.edit(meeting.current_summary.id, {
        overview: editOverview,
        main_purpose: editPurpose,
      });
      setEditModalOpen(false);
      await loadMeetingDetails();
    } catch (err) {
      console.error(err);
    }
  };

  // Create Manual Action Item
  const handleCreateManualAction = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!manualTask.trim()) return;
    try {
      await actionItemsApi.create(id, {
        task: manualTask,
        assigned_to_name: manualAssignee || null,
        due_date: manualDueDate || null,
        priority: manualPriority,
        status: 'pending',
      });
      setManualTaskModalOpen(false);
      setManualTask('');
      setManualAssignee('');
      setManualDueDate('');
      await loadMeetingDetails();
    } catch (err) {
      console.error(err);
    }
  };

  // Copy Markdown to clipboard
  const handleCopySummary = async () => {
    try {
      const res = await exportApi.getText(id);
      await navigator.clipboard.writeText(res.data.markdown);
      setCopied(true);
      setTimeout(() => setCopied(false), 2500);
    } catch (err) {
      console.error(err);
    }
  };

  if (loading) {
    return (
      <AppLayout>
        <div className="py-20 text-center text-xs text-slate-500">Loading meeting hub...</div>
      </AppLayout>
    );
  }

  if (!meeting) {
    return (
      <AppLayout>
        <div className="py-20 text-center text-xs text-red-600">Meeting not found or access denied.</div>
      </AppLayout>
    );
  }

  const currentSummary = meeting.current_summary;
  const isApproved = currentSummary?.status === 'approved';
  const canReview = user?.role === 'admin' || user?.role === 'reviewer';
  const canUploadOrGenerate = user?.role === 'admin' || user?.role === 'organizer' || user?.role === 'reviewer';

  return (
    <AppLayout>
      <div className="space-y-6">
        {/* Top Header Card */}
        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-2xs">
          <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-center">
            <div>
              <div className="flex items-center gap-2">
                <span
                  className={`rounded-full px-2.5 py-0.5 text-[10px] font-bold uppercase ${
                    meeting.status === 'completed'
                      ? 'bg-emerald-100 text-emerald-700'
                      : 'bg-blue-100 text-blue-700'
                  }`}
                >
                  {meeting.status}
                </span>
                {currentSummary && (
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-[10px] font-bold uppercase ${
                      currentSummary.status === 'approved'
                        ? 'bg-emerald-100 text-emerald-700'
                        : currentSummary.status === 'under_review'
                        ? 'bg-amber-100 text-amber-700'
                        : 'bg-slate-100 text-slate-700'
                    }`}
                  >
                    Summary v{currentSummary.version_number} &bull; {currentSummary.status.replace('_', ' ')}
                  </span>
                )}
              </div>

              <h1 className="mt-2 text-xl font-extrabold tracking-tight text-slate-900">
                {meeting.title}
              </h1>

              <div className="mt-2 flex flex-wrap items-center gap-4 text-xs text-slate-500">
                <div className="flex items-center gap-1.5">
                  <Calendar className="h-3.5 w-3.5 text-slate-400" />
                  <span>{meeting.scheduled_date}</span>
                </div>
                <div className="flex items-center gap-1.5">
                  <Clock className="h-3.5 w-3.5 text-slate-400" />
                  <span>{meeting.scheduled_time} ({meeting.duration_minutes} min)</span>
                </div>
                <div className="flex items-center gap-1.5">
                  <MapPin className="h-3.5 w-3.5 text-slate-400" />
                  <span>{meeting.location || 'Virtual'}</span>
                </div>
                <div className="flex items-center gap-1.5">
                  <Users className="h-3.5 w-3.5 text-slate-400" />
                  <span>{meeting.participants?.length || 0} Participants</span>
                </div>
              </div>
            </div>

            {/* Quick Action Buttons */}
            <div className="flex flex-wrap items-center gap-2">
              {canUploadOrGenerate && (
                <button
                  onClick={handleGenerateSummary}
                  disabled={generatingAI}
                  className="flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3.5 py-2 text-xs font-semibold text-white shadow-sm transition hover:bg-indigo-700 active:scale-[0.98] disabled:opacity-50"
                >
                  <Sparkles className="h-4 w-4" />
                  <span>{generatingAI ? 'Synthesizing with AI...' : 'Generate AI Summary'}</span>
                </button>
              )}

              {isApproved && (
                <button
                  onClick={() => setActiveTab('export')}
                  className="flex items-center gap-1.5 rounded-lg border border-emerald-300 bg-emerald-50 px-3 py-2 text-xs font-semibold text-emerald-800 transition hover:bg-emerald-100"
                >
                  <Download className="h-4 w-4 text-emerald-600" />
                  <span>Export Report</span>
                </button>
              )}
            </div>
          </div>

          {/* AI Generation Error Banner */}
          {aiError && (
            <div className="mt-4 flex items-center gap-2 rounded-lg border border-red-200 bg-red-50 p-3 text-xs text-red-700">
              <AlertTriangle className="h-4 w-4 text-red-500 shrink-0" />
              <span>{aiError}</span>
            </div>
          )}
        </div>

        {/* Navigation Tabs */}
        <div className="flex flex-wrap border-b border-slate-200 text-xs font-semibold">
          {[
            { id: 'summary', label: 'AI Summary & Insights', icon: Sparkles },
            { id: 'actions', label: `Action Items (${meeting.action_items?.length || 0})`, icon: CheckCircle2 },
            { id: 'review', label: 'Human Review & Approval', icon: FileCheck },
            { id: 'transcript', label: 'Transcript & Upload', icon: UploadCloud },
            { id: 'versions', label: `Version History (${meeting.summary_versions?.length || 0})`, icon: History },
            { id: 'export', label: 'Export & Share', icon: Download },
          ].map((tab) => {
            const Icon = tab.icon;
            const active = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id as any)}
                className={`flex items-center gap-2 border-b-2 px-4 py-3 transition ${
                  active
                    ? 'border-indigo-600 font-bold text-indigo-600'
                    : 'border-transparent text-slate-500 hover:border-slate-300 hover:text-slate-800'
                }`}
              >
                <Icon className={`h-4 w-4 ${active ? 'text-indigo-600' : 'text-slate-400'}`} />
                <span>{tab.label}</span>
              </button>
            );
          })}
        </div>

        {/* ----------------- TAB 1: SUMMARY & INSIGHTS ----------------- */}
        {activeTab === 'summary' && (
          <div className="space-y-6">
            {!currentSummary ? (
              <div className="rounded-xl border border-dashed border-slate-300 bg-white p-12 text-center">
                <Sparkles className="mx-auto h-8 w-8 text-indigo-400" />
                <h3 className="mt-3 text-sm font-bold text-slate-800">No AI Summary Generated Yet</h3>
                <p className="mt-1 text-xs text-slate-500">
                  Upload a meeting transcript and click Generate AI Summary to automatically extract discussion points, decisions, and action items.
                </p>
                <div className="mt-4 flex justify-center gap-3">
                  <button
                    onClick={() => setActiveTab('transcript')}
                    className="rounded-lg border border-slate-300 px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                  >
                    Upload Transcript
                  </button>
                  {canUploadOrGenerate && (
                    <button
                      onClick={handleGenerateSummary}
                      disabled={generatingAI}
                      className="rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-700"
                    >
                      {generatingAI ? 'Synthesizing...' : 'Generate AI Summary'}
                    </button>
                  )}
                </div>
              </div>
            ) : (
              <>
                {/* Approval Banner */}
                <div
                  className={`flex flex-col sm:flex-row items-start sm:items-center justify-between rounded-xl border p-4 text-xs ${
                    currentSummary.status === 'approved'
                      ? 'border-emerald-200 bg-emerald-50 text-emerald-900'
                      : currentSummary.status === 'under_review'
                      ? 'border-amber-200 bg-amber-50 text-amber-900'
                      : 'border-blue-200 bg-blue-50 text-blue-900'
                  }`}
                >
                  <div className="flex items-center gap-2">
                    {currentSummary.status === 'approved' ? (
                      <CheckCircle2 className="h-5 w-5 text-emerald-600 shrink-0" />
                    ) : (
                      <Clock className="h-5 w-5 text-amber-600 shrink-0" />
                    )}
                    <div>
                      <span className="font-bold uppercase tracking-wide">
                        Status: {currentSummary.status.replace('_', ' ')} (Version {currentSummary.version_number})
                      </span>
                      {currentSummary.approved_at && (
                        <div className="text-[11px] text-emerald-700">
                          Officially verified &amp; approved on {new Date(currentSummary.approved_at).toLocaleDateString()}
                        </div>
                      )}
                    </div>
                  </div>

                  <div className="mt-2 sm:mt-0 flex items-center gap-2">
                    {canReview && (
                      <button
                        onClick={() => setActiveTab('review')}
                        className="rounded-lg bg-white px-3 py-1.5 text-xs font-semibold shadow-2xs hover:bg-slate-50"
                      >
                        Review / Sign-off
                      </button>
                    )}
                    <button
                      onClick={() => setEditModalOpen(true)}
                      className="rounded-lg bg-white px-3 py-1.5 text-xs font-semibold shadow-2xs hover:bg-slate-50"
                    >
                      <Edit3 className="inline h-3.5 w-3.5 mr-1" />
                      Edit Content
                    </button>
                  </div>
                </div>

                {/* 1. Overview Card */}
                <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-2xs">
                  <h2 className="text-sm font-bold text-slate-900">1. Executive Overview</h2>
                  <p className="mt-2 text-xs leading-relaxed text-slate-700">
                    {currentSummary.overview}
                  </p>
                  {currentSummary.main_purpose && (
                    <div className="mt-3 rounded-lg bg-slate-50 p-3 text-xs text-slate-700">
                      <span className="font-bold text-indigo-700">Primary Objective: </span>
                      {currentSummary.main_purpose}
                    </div>
                  )}
                </div>

                {/* 2. Key Discussion Points */}
                {currentSummary.discussion_points?.length > 0 && (
                  <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-2xs">
                    <h2 className="text-sm font-bold text-slate-900">2. Key Discussion Points</h2>
                    <div className="mt-3 divide-y divide-slate-100">
                      {currentSummary.discussion_points.map((dp: any, idx: number) => (
                        <div key={idx} className="py-2.5 text-xs">
                          <div className="font-semibold text-slate-900">
                            &bull; {dp.topic}
                            {dp.speaker && (
                              <span className="ml-1 text-[11px] font-normal text-indigo-600">
                                ({dp.speaker})
                              </span>
                            )}
                          </div>
                          <div className="mt-1 text-slate-600">{dp.details}</div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* 3. Decisions Made (Ground Truth Evidence) */}
                {currentSummary.decisions?.length > 0 && (
                  <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-2xs">
                    <div className="flex items-center justify-between border-b border-slate-100 pb-3">
                      <h2 className="text-sm font-bold text-slate-900">3. Confirmed Decisions</h2>
                      <span className="text-[11px] text-slate-400">Grounded in verbatim transcript</span>
                    </div>

                    <div className="mt-3 space-y-3">
                      {currentSummary.decisions.map((d: any, idx: number) => (
                        <div key={idx} className="rounded-lg border border-slate-100 bg-slate-50/70 p-3.5 text-xs">
                          <div className="flex items-start justify-between">
                            <div className="font-bold text-slate-900">{d.decision_text}</div>
                            {d.timestamp_str && (
                              <span className="rounded bg-slate-200 px-2 py-0.5 text-[10px] font-mono font-semibold text-slate-700">
                                {d.timestamp_str}
                              </span>
                            )}
                          </div>
                          {d.made_by && (
                            <div className="mt-1 text-[11px] text-indigo-600 font-medium">
                              Proposed / Agreed by: {d.made_by}
                            </div>
                          )}
                          {d.transcript_evidence && (
                            <div className="mt-2 rounded border border-indigo-100 bg-white p-2.5 text-[11px] italic text-slate-700">
                              &ldquo;{d.transcript_evidence}&rdquo;
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* 4. Questions & Risks Grid */}
                <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
                  {/* Unresolved Questions */}
                  <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-2xs">
                    <div className="flex items-center gap-2 border-b border-slate-100 pb-3">
                      <HelpCircle className="h-4 w-4 text-amber-500" />
                      <h2 className="text-sm font-bold text-slate-900">Unresolved Inquiries</h2>
                    </div>
                    <div className="mt-3 space-y-2">
                      {currentSummary.unresolved_questions?.length === 0 ? (
                        <p className="text-xs text-slate-400">No unresolved questions.</p>
                      ) : (
                        currentSummary.unresolved_questions?.map((q: any, idx: number) => (
                          <div key={idx} className="rounded-lg bg-amber-50/50 p-2.5 text-xs text-amber-900">
                            <div className="font-semibold">{q.question}</div>
                            {q.context && <div className="mt-1 text-[11px] text-amber-700">{q.context}</div>}
                          </div>
                        ))
                      )}
                    </div>
                  </div>

                  {/* Identified Risks */}
                  <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-2xs">
                    <div className="flex items-center gap-2 border-b border-slate-100 pb-3">
                      <AlertTriangle className="h-4 w-4 text-red-500" />
                      <h2 className="text-sm font-bold text-slate-900">Identified Risks &amp; Blockers</h2>
                    </div>
                    <div className="mt-3 space-y-2">
                      {currentSummary.risks?.length === 0 ? (
                        <p className="text-xs text-slate-400">No major risks recorded.</p>
                      ) : (
                        currentSummary.risks?.map((r: any, idx: number) => (
                          <div key={idx} className="rounded-lg bg-red-50/50 p-2.5 text-xs text-red-900">
                            <div className="flex items-center justify-between font-semibold">
                              <span>{r.risk}</span>
                              <span className="rounded bg-red-100 px-1.5 py-0.5 text-[9px] font-bold uppercase text-red-700">
                                {r.severity || 'high'}
                              </span>
                            </div>
                            {r.mitigation && (
                              <div className="mt-1 text-[11px] text-red-700">
                                Mitigation: {r.mitigation}
                              </div>
                            )}
                          </div>
                        ))
                      )}
                    </div>
                  </div>
                </div>
              </>
            )}
          </div>
        )}

        {/* ----------------- TAB 2: ACTION ITEMS ----------------- */}
        {activeTab === 'actions' && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-sm font-bold text-slate-900">Action Items &amp; Task Deliverables</h2>
                <p className="text-xs text-slate-500">Track and update execution status of assigned deliverables</p>
              </div>
              <button
                onClick={() => setManualTaskModalOpen(true)}
                className="flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white shadow-sm hover:bg-indigo-700"
              >
                <PlusCircle className="h-3.5 w-3.5" />
                <span>Add Task Manually</span>
              </button>
            </div>

            <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-2xs">
              <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
                <thead className="bg-slate-50 font-semibold text-slate-600">
                  <tr>
                    <th className="px-4 py-3">Task Deliverable</th>
                    <th className="px-4 py-3">Assigned To</th>
                    <th className="px-4 py-3">Due Date</th>
                    <th className="px-4 py-3">Priority</th>
                    <th className="px-4 py-3">Task Status</th>
                    <th className="px-4 py-3">Review Status</th>
                    <th className="px-4 py-3">Source Evidence</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 text-slate-700">
                  {meeting.action_items?.length === 0 ? (
                    <tr>
                      <td colSpan={7} className="px-4 py-8 text-center text-xs text-slate-400">
                        No action items recorded for this meeting.
                      </td>
                    </tr>
                  ) : (
                    meeting.action_items?.map((item: any) => (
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
                            onChange={(e) => handleActionStatusChange(item.id, e.target.value)}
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
                              className="text-indigo-600 hover:underline font-mono text-[11px]"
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
          </div>
        )}

        {/* ----------------- TAB 3: HUMAN REVIEW & APPROVAL ----------------- */}
        {activeTab === 'review' && (
          <div className="space-y-6">
            <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-2xs">
              <h2 className="text-sm font-bold text-slate-900">Reviewer Verification &amp; Sign-Off</h2>
              <p className="mt-1 text-xs text-slate-500">
                Authorized Reviewers and Administrators verify AI-extracted items against transcript evidence before approving official reports.
              </p>

              {reviewMessage && (
                <div className="mt-3 rounded-lg border border-indigo-200 bg-indigo-50 p-3 text-xs text-indigo-800">
                  {reviewMessage}
                </div>
              )}

              {canReview ? (
                <div className="mt-4 space-y-4">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700">
                      Reviewer Sign-off Notes / Comments
                    </label>
                    <textarea
                      rows={2}
                      value={reviewComments}
                      onChange={(e) => setReviewComments(e.target.value)}
                      placeholder="e.g. Verified action item assignments against audio transcript timestamps. Approved for executive sharing."
                      className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 text-xs text-slate-900 focus:border-indigo-500 focus:outline-none"
                    />
                  </div>

                  <div className="flex gap-3">
                    <button
                      onClick={handleApproveSummary}
                      disabled={reviewSubmitting || !currentSummary}
                      className="flex items-center gap-1.5 rounded-lg bg-emerald-600 px-4 py-2 text-xs font-semibold text-white shadow-sm hover:bg-emerald-700 disabled:opacity-50"
                    >
                      <CheckCircle2 className="h-4 w-4" />
                      <span>{reviewSubmitting ? 'Approving...' : 'Approve Final Summary'}</span>
                    </button>
                    <button
                      onClick={handleRejectSummary}
                      disabled={reviewSubmitting || !currentSummary}
                      className="flex items-center gap-1.5 rounded-lg border border-red-300 bg-red-50 px-4 py-2 text-xs font-semibold text-red-700 hover:bg-red-100 disabled:opacity-50"
                    >
                      <X className="h-4 w-4" />
                      <span>Reject / Request Changes</span>
                    </button>
                  </div>
                </div>
              ) : (
                <div className="mt-4 rounded-lg bg-slate-50 p-3 text-xs text-slate-600">
                  Your current role (<b>{user?.role}</b>) can view summaries. Only Reviewers and Workspace Administrators can approve or reject summaries.
                </div>
              )}
            </div>

            {/* Evidence Verification Audit Table */}
            <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-2xs">
              <h3 className="text-xs font-bold text-slate-900 uppercase tracking-wide">
                Evidence Audit Trail: Ground Truth vs AI Outputs
              </h3>
              <div className="mt-3 divide-y divide-slate-100">
                {meeting.action_items?.map((item: any, idx: number) => (
                  <div key={idx} className="py-3 text-xs">
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-slate-900">Task: {item.task}</span>
                      <span className="text-[11px] font-mono font-semibold text-slate-500">
                        {item.timestamp_str ? `Timestamp: ${item.timestamp_str}` : 'No timestamp'}
                      </span>
                    </div>
                    <div className="mt-1 text-slate-600">
                      Assigned to: <b>{item.assigned_to_name || 'Unassigned'}</b> &bull; Due: {item.due_date || 'No deadline'}
                    </div>
                    {item.source_evidence && (
                      <div className="mt-2 rounded-lg bg-slate-50 p-2.5 font-mono text-[11px] text-slate-700 border border-slate-200">
                        Evidence Quote: &ldquo;{item.source_evidence}&rdquo;
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* ----------------- TAB 4: TRANSCRIPT & UPLOAD ----------------- */}
        {activeTab === 'transcript' && (
          <div className="space-y-6">
            {/* Drag & Drop Upload Card */}
            {canUploadOrGenerate && (
              <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-2xs">
                <h2 className="text-sm font-bold text-slate-900">Upload Meeting Transcript</h2>
                <p className="mt-1 text-xs text-slate-500">
                  Supported formats: <b>.TXT, .DOCX, .VTT, .SRT</b> (Max 15 MB)
                </p>

                {uploadError && (
                  <div className="mt-3 rounded-lg border border-red-200 bg-red-50 p-3 text-xs text-red-700">
                    {uploadError}
                  </div>
                )}

                <div
                  onDragOver={(e) => {
                    e.preventDefault();
                    setDragActive(true);
                  }}
                  onDragLeave={() => setDragActive(false)}
                  onDrop={(e) => {
                    e.preventDefault();
                    setDragActive(false);
                    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
                      handleFileUpload(e.dataTransfer.files[0]);
                    }
                  }}
                  onClick={() => fileInputRef.current?.click()}
                  className={`mt-4 flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed p-8 transition ${
                    dragActive
                      ? 'border-indigo-500 bg-indigo-50/50'
                      : 'border-slate-300 hover:border-indigo-400 hover:bg-slate-50/50'
                  }`}
                >
                  <UploadCloud className="h-10 w-10 text-indigo-500" />
                  <div className="mt-2 text-xs font-semibold text-slate-800">
                    {uploading ? 'Processing & parsing transcript...' : 'Drag and drop your transcript here, or click to browse'}
                  </div>
                  <div className="mt-1 text-[11px] text-slate-400">
                    Preserves speaker tags, timestamps, and segment order
                  </div>
                  <input
                    ref={fileInputRef}
                    type="file"
                    accept=".txt,.docx,.vtt,.srt"
                    onChange={(e) => {
                      if (e.target.files && e.target.files[0]) {
                        handleFileUpload(e.target.files[0]);
                      }
                    }}
                    className="hidden"
                  />
                </div>
              </div>
            )}

            {/* Transcript Segments Viewer */}
            <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-2xs">
              <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 border-b border-slate-100 pb-4">
                <div>
                  <h3 className="text-sm font-bold text-slate-900">Transcript Segments Viewer</h3>
                  <p className="text-xs text-slate-500">
                    {meeting.transcript_files?.length || 0} transcript file(s) uploaded
                  </p>
                </div>
                <div className="relative w-full sm:w-64">
                  <input
                    type="text"
                    placeholder="Search words or speakers..."
                    value={transcriptSearch}
                    onChange={(e) => setTranscriptSearch(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 bg-slate-50 px-3 py-1.5 pl-8 text-xs text-slate-800 focus:outline-none"
                  />
                  <Search className="absolute left-2.5 top-2 h-3.5 w-3.5 text-slate-400" />
                </div>
              </div>

              <div className="mt-4 max-h-[500px] overflow-y-auto space-y-2 pr-2">
                {meeting.transcript_files?.length === 0 ? (
                  <div className="py-8 text-center text-xs text-slate-400">
                    No transcript uploaded yet. Upload a transcript to view segments.
                  </div>
                ) : (
                  meeting.transcript_files?.map((tf: any) => (
                    <div key={tf.id} className="text-xs">
                      <div className="mb-2 font-bold text-indigo-700">
                        File: {tf.file_name} ({tf.file_format.toUpperCase()})
                      </div>
                      <div className="rounded-lg bg-slate-50 p-4 font-mono text-[11px] leading-relaxed text-slate-800 whitespace-pre-wrap">
                        {tf.raw_text}
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>
          </div>
        )}

        {/* ----------------- TAB 5: VERSION HISTORY ----------------- */}
        {activeTab === 'versions' && (
          <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-2xs">
            <h2 className="text-sm font-bold text-slate-900">Summary Version History</h2>
            <p className="mt-1 text-xs text-slate-500">
              Every re-generation creates a new immutable version to preserve historical audit records.
            </p>

            <div className="mt-4 divide-y divide-slate-100">
              {meeting.summary_versions?.length === 0 ? (
                <div className="py-8 text-center text-xs text-slate-400">No versions generated yet.</div>
              ) : (
                meeting.summary_versions?.map((v: any) => (
                  <div key={v.id} className="flex items-center justify-between py-3.5 text-xs">
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-bold text-slate-900">Version {v.version_number}</span>
                        <span
                          className={`rounded px-1.5 py-0.5 text-[10px] font-semibold uppercase ${
                            v.status === 'approved'
                              ? 'bg-emerald-100 text-emerald-700'
                              : 'bg-slate-100 text-slate-700'
                          }`}
                        >
                          {v.status}
                        </span>
                      </div>
                      <div className="mt-1 text-[11px] text-slate-500">
                        Generated on {new Date(v.created_at).toLocaleString()}
                        {v.approval_notes && ` &bull; Notes: "${v.approval_notes}"`}
                      </div>
                    </div>
                    <button
                      onClick={() => setActiveTab('summary')}
                      className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100"
                    >
                      Inspect
                    </button>
                  </div>
                ))
              )}
            </div>
          </div>
        )}

        {/* ----------------- TAB 6: EXPORT & SHARE ----------------- */}
        {activeTab === 'export' && (
          <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-2xs">
            <h2 className="text-sm font-bold text-slate-900">Executive Reports &amp; Exports</h2>
            <p className="mt-1 text-xs text-slate-500">
              Download officially approved meeting summaries in corporate PDF or Word format
            </p>

            {!isApproved ? (
              <div className="mt-4 rounded-lg border border-amber-200 bg-amber-50 p-4 text-xs text-amber-900">
                <div className="flex items-center gap-2 font-bold">
                  <ShieldAlert className="h-4 w-4 text-amber-600" />
                  <span>Approval Required for Executive Export</span>
                </div>
                <p className="mt-1 text-[11px] text-amber-700">
                  In compliance with Infiniti Code Tech governance policies, only officially approved meeting summaries can be exported as formal PDF or DOCX reports. Please have an authorized Reviewer sign off first.
                </p>
                {canReview && (
                  <button
                    onClick={() => setActiveTab('review')}
                    className="mt-3 rounded-lg bg-amber-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-amber-700"
                  >
                    Go to Review &amp; Sign-Off
                  </button>
                )}
              </div>
            ) : (
              <div className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-3">
                {/* PDF Download */}
                <div className="rounded-xl border border-slate-200 p-5 text-center">
                  <FileText className="mx-auto h-8 w-8 text-red-500" />
                  <div className="mt-2 text-xs font-bold text-slate-800">Corporate PDF Report</div>
                  <p className="mt-1 text-[11px] text-slate-500">
                    Branded layout with headers, footers, pagination &amp; decision tables.
                  </p>
                  <a
                    href={exportApi.getPdfUrl(id)}
                    download
                    className="mt-4 inline-flex items-center gap-1.5 rounded-lg bg-red-600 px-4 py-2 text-xs font-semibold text-white hover:bg-red-700"
                  >
                    <Download className="h-3.5 w-3.5" />
                    <span>Download PDF</span>
                  </a>
                </div>

                {/* DOCX Download */}
                <div className="rounded-xl border border-slate-200 p-5 text-center">
                  <FileText className="mx-auto h-8 w-8 text-blue-600" />
                  <div className="mt-2 text-xs font-bold text-slate-800">Microsoft Word (.DOCX)</div>
                  <p className="mt-1 text-[11px] text-slate-500">
                    Fully editable document for executive distribution.
                  </p>
                  <a
                    href={exportApi.getDocxUrl(id)}
                    download
                    className="mt-4 inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700"
                  >
                    <Download className="h-3.5 w-3.5" />
                    <span>Download DOCX</span>
                  </a>
                </div>

                {/* Copy Markdown */}
                <div className="rounded-xl border border-slate-200 p-5 text-center">
                  <Copy className="mx-auto h-8 w-8 text-indigo-600" />
                  <div className="mt-2 text-xs font-bold text-slate-800">Copy Summary Markdown</div>
                  <p className="mt-1 text-[11px] text-slate-500">
                    Quickly paste into Slack, Jira, Confluence, or email.
                  </p>
                  <button
                    onClick={handleCopySummary}
                    className="mt-4 inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-700"
                  >
                    <Copy className="h-3.5 w-3.5" />
                    <span>{copied ? 'Copied to Clipboard!' : 'Copy to Clipboard'}</span>
                  </button>
                </div>
              </div>
            )}
          </div>
        )}

        {/* ----------------- MODAL: EDIT SUMMARY ----------------- */}
        {editModalOpen && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-xs">
            <div className="w-full max-w-xl rounded-xl bg-white p-6 shadow-xl">
              <h3 className="text-sm font-bold text-slate-900">Edit Meeting Summary Content</h3>
              <p className="mt-1 text-xs text-slate-500">
                Adjust overview and meeting purpose before requesting final review sign-off.
              </p>

              <div className="mt-4 space-y-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700">Executive Overview</label>
                  <textarea
                    rows={4}
                    value={editOverview}
                    onChange={(e) => setEditOverview(e.target.value)}
                    className="mt-1 block w-full rounded-lg border border-slate-300 p-2.5 text-xs text-slate-900 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700">Primary Objective</label>
                  <input
                    type="text"
                    value={editPurpose}
                    onChange={(e) => setEditPurpose(e.target.value)}
                    className="mt-1 block w-full rounded-lg border border-slate-300 p-2 text-xs text-slate-900 focus:outline-none"
                  />
                </div>
              </div>

              <div className="mt-5 flex justify-end gap-2 border-t border-slate-100 pt-3">
                <button
                  onClick={() => setEditModalOpen(false)}
                  className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                >
                  Cancel
                </button>
                <button
                  onClick={handleSaveSummaryEdit}
                  className="rounded-lg bg-indigo-600 px-4 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700"
                >
                  Save Changes
                </button>
              </div>
            </div>
          </div>
        )}

        {/* ----------------- MODAL: SOURCE EVIDENCE INSPECTOR ----------------- */}
        {evidenceModalItem && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-xs">
            <div className="w-full max-w-lg rounded-xl bg-white p-6 shadow-xl">
              <div className="flex items-center justify-between border-b border-slate-100 pb-3">
                <div className="text-xs font-bold text-slate-900 uppercase tracking-wide">
                  Transcript Ground Truth Evidence
                </div>
                <button onClick={() => setEvidenceModalItem(null)} className="text-slate-400 hover:text-slate-600">
                  <X className="h-4 w-4" />
                </button>
              </div>

              <div className="mt-4 space-y-2 text-xs">
                <div className="font-bold text-slate-800">Task: {evidenceModalItem.task}</div>
                <div className="text-slate-500">
                  Assigned To: <b>{evidenceModalItem.assigned_to_name || 'Unassigned'}</b> &bull; Due:{' '}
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

        {/* ----------------- MODAL: MANUAL ACTION ITEM ----------------- */}
        {manualTaskModalOpen && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-xs">
            <div className="w-full max-w-md rounded-xl bg-white p-6 shadow-xl">
              <h3 className="text-sm font-bold text-slate-900">Add Manual Action Item</h3>
              <form onSubmit={handleCreateManualAction} className="mt-4 space-y-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700">Task Deliverable</label>
                  <input
                    type="text"
                    required
                    value={manualTask}
                    onChange={(e) => setManualTask(e.target.value)}
                    placeholder="e.g. Prepare staging environment checklist"
                    className="mt-1 block w-full rounded-lg border border-slate-300 p-2 text-xs text-slate-900 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700">Assignee Name</label>
                  <input
                    type="text"
                    value={manualAssignee}
                    onChange={(e) => setManualAssignee(e.target.value)}
                    placeholder="Rahul Sharma"
                    className="mt-1 block w-full rounded-lg border border-slate-300 p-2 text-xs text-slate-900 focus:outline-none"
                  />
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700">Due Date</label>
                    <input
                      type="date"
                      value={manualDueDate}
                      onChange={(e) => setManualDueDate(e.target.value)}
                      className="mt-1 block w-full rounded-lg border border-slate-300 p-2 text-xs text-slate-900 focus:outline-none"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700">Priority</label>
                    <select
                      value={manualPriority}
                      onChange={(e) => setManualPriority(e.target.value)}
                      className="mt-1 block w-full rounded-lg border border-slate-300 p-2 text-xs text-slate-900 focus:outline-none"
                    >
                      <option value="low">Low</option>
                      <option value="medium">Medium</option>
                      <option value="high">High</option>
                      <option value="urgent">Urgent</option>
                    </select>
                  </div>
                </div>

                <div className="mt-5 flex justify-end gap-2 border-t border-slate-100 pt-3">
                  <button
                    type="button"
                    onClick={() => setManualTaskModalOpen(false)}
                    className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    className="rounded-lg bg-indigo-600 px-4 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700"
                  >
                    Add Task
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
