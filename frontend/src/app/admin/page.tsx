'use client';

import React, { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import AppLayout from '@/components/layout/AppLayout';
import { adminApi } from '@/lib/api';
import { useAuth, UserRole } from '@/context/AuthContext';
import {
  ShieldCheck,
  Users,
  Calendar,
  Lock,
  Activity,
  UserPlus,
  Mail,
  Search,
  Filter,
  CheckCircle2,
  XCircle,
  Edit2,
  Trash2,
  Download,
  AlertCircle,
  Eye,
  Settings,
  Plus,
  RefreshCw,
  FileText,
  Sparkles,
  Building,
} from 'lucide-react';

export default function WorkspaceAdminPage() {
  const { user } = useAuth();
  const router = useRouter();

  const [activeTab, setActiveTab] = useState<'overview' | 'users' | 'meetings' | 'permissions' | 'activity'>('overview');
  const [overview, setOverview] = useState<any>(null);

  // Users tab state
  const [usersList, setUsersList] = useState<any[]>([]);
  const [userSearch, setUserSearch] = useState('');
  const [userRoleFilter, setUserRoleFilter] = useState('all');
  const [userStatusFilter, setUserStatusFilter] = useState('all');
  const [usersLoading, setUsersLoading] = useState(false);

  // Modals
  const [addUserModalOpen, setAddUserModalOpen] = useState(false);
  const [inviteModalOpen, setInviteModalOpen] = useState(false);
  const [inviteResult, setInviteResult] = useState<{ email: string; temporaryPassword: string } | null>(null);
  const [editUserModal, setEditUserModal] = useState<any>(null);

  // Form states
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [role, setRole] = useState('participant');
  const [department, setDepartment] = useState('Engineering');
  const [jobTitle, setJobTitle] = useState('Software Engineer');
  const [phone, setPhone] = useState('');
  const [formError, setFormError] = useState('');
  const [formSuccess, setFormSuccess] = useState('');

  // Meeting Access tab state
  const [meetingsList, setMeetingsList] = useState<any[]>([]);
  const [meetingsLoading, setMeetingsLoading] = useState(false);
  const [selectedMeetingForParts, setSelectedMeetingForParts] = useState<any>(null);
  const [newPartName, setNewPartName] = useState('');
  const [newPartEmail, setNewPartEmail] = useState('');

  // Permissions matrix state
  const [permissionsMatrix, setPermissionsMatrix] = useState<any>(null);
  const [permissionsSaving, setPermissionsSaving] = useState(false);
  const [permissionsFeedback, setPermissionsFeedback] = useState('');

  // Activity Logs tab state
  const [logsList, setLogsList] = useState<any[]>([]);
  const [logsLoading, setLogsLoading] = useState(false);
  const [logCategory, setLogCategory] = useState('all');
  const [logSearch, setLogSearch] = useState('');

  // Access check
  useEffect(() => {
    if (user && user.role !== 'admin') {
      router.push('/dashboard');
    }
  }, [user, router]);

  const loadOverview = async () => {
    try {
      const res = await adminApi.getOverview();
      setOverview(res.data);
    } catch (err) {
      console.error(err);
    }
  };

  const loadUsers = async () => {
    setUsersLoading(true);
    try {
      const params: any = {};
      if (userSearch.trim()) params.search = userSearch.trim();
      if (userRoleFilter !== 'all') params.role = userRoleFilter;
      if (userStatusFilter !== 'all') params.status = userStatusFilter;
      const res = await adminApi.getUsers(params);
      setUsersList(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setUsersLoading(false);
    }
  };

  const loadMeetings = async () => {
    setMeetingsLoading(true);
    try {
      const res = await adminApi.getMeetings();
      setMeetingsList(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setMeetingsLoading(false);
    }
  };

  const loadPermissions = async () => {
    try {
      const res = await adminApi.getPermissions();
      setPermissionsMatrix(res.data);
    } catch (err) {
      console.error(err);
    }
  };

  const toggleRolePermission = (roleName: string, permissionName: string) => {
    setPermissionsMatrix((current: any) => ({
      ...current,
      [roleName]: {
        ...current[roleName],
        permissions: {
          ...current[roleName].permissions,
          [permissionName]: !current[roleName].permissions[permissionName],
        },
      },
    }));
    setPermissionsFeedback('');
  };

  const savePermissions = async () => {
    setPermissionsSaving(true);
    setPermissionsFeedback('');
    try {
      await adminApi.updatePermissions(permissionsMatrix);
      setPermissionsFeedback('Role permissions saved and are now enforced by the API.');
    } catch (err: any) {
      setPermissionsFeedback(err?.response?.data?.detail || 'Could not save role permissions.');
    } finally {
      setPermissionsSaving(false);
    }
  };

  const loadLogs = async () => {
    setLogsLoading(true);
    try {
      const params: any = {};
      if (logCategory !== 'all') params.category = logCategory;
      if (logSearch.trim()) params.search = logSearch.trim();
      const res = await adminApi.getActivityLogs(params);
      setLogsList(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLogsLoading(false);
    }
  };

  const handleExportLogs = async () => {
    try {
      const response = await adminApi.exportActivityLogs('csv');
      const downloadUrl = window.URL.createObjectURL(response.data);
      const downloadLink = document.createElement('a');
      downloadLink.href = downloadUrl;
      downloadLink.download = 'ICT_Workspace_Audit_Log.csv';
      downloadLink.click();
      window.setTimeout(() => window.URL.revokeObjectURL(downloadUrl), 1000);
    } catch (err: any) {
      alert(err?.response?.data?.detail || 'Failed to export the workspace activity log.');
    }
  };

  useEffect(() => {
    loadOverview();
    loadUsers();
    loadMeetings();
    loadPermissions();
    loadLogs();
  }, []);

  // Handle Add User
  const handleAddUser = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError('');
    setFormSuccess('');
    try {
      await adminApi.createUser({
        full_name: fullName,
        email,
        password,
        role,
        department,
        job_title: jobTitle,
        phone: phone || null,
      });
      setFormSuccess(`Employee account for ${fullName} created successfully.`);
      setFullName('');
      setEmail('');
      setPassword('');
      setAddUserModalOpen(false);
      loadUsers();
      loadOverview();
    } catch (err: any) {
      setFormError(err?.response?.data?.detail || 'Failed to create user account.');
    }
  };

  // Handle Invite User
  const handleInviteUser = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError('');
    try {
      const response = await adminApi.inviteUser({
        full_name: fullName,
        email,
        role,
        department,
      });
      setInviteResult({
        email,
        temporaryPassword: response.data.temporary_password,
      });
      setFullName('');
      setEmail('');
      setInviteModalOpen(false);
      loadUsers();
      loadOverview();
    } catch (err: any) {
      setFormError(err?.response?.data?.detail || 'Failed to send invite.');
    }
  };

  // Handle Edit User
  const handleEditUser = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editUserModal) return;
    try {
      await adminApi.editUser(editUserModal.id, {
        full_name: editUserModal.full_name,
        role: editUserModal.role,
        department: editUserModal.department,
        job_title: editUserModal.job_title,
        phone: editUserModal.phone,
      });
      setEditUserModal(null);
      loadUsers();
      loadOverview();
    } catch (err: any) {
      setFormError(err?.response?.data?.detail || 'Failed to update user.');
    }
  };

  // Toggle user active / inactive
  const handleToggleStatus = async (userId: string, currentActive: boolean) => {
    try {
      await adminApi.toggleUserStatus(userId, !currentActive);
      loadUsers();
      loadOverview();
    } catch (err: any) {
      alert(err?.response?.data?.detail || 'Failed to toggle user status');
    }
  };

  // Quick Role Change
  const handleChangeRole = async (userId: string, newRole: string) => {
    try {
      await adminApi.changeUserRole(userId, newRole);
      loadUsers();
      loadOverview();
    } catch (err: any) {
      alert(err?.response?.data?.detail || 'Failed to update role');
    }
  };

  // Update Meeting Access Settings
  const handleUpdateMeetingAccess = async (meetingId: string, updates: any) => {
    try {
      await adminApi.updateMeetingAccess(meetingId, updates);
      loadMeetings();
    } catch (err: any) {
      alert(err?.response?.data?.detail || 'Failed to update meeting access');
    }
  };

  // Add Participant to Meeting
  const handleAddParticipant = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedMeetingForParts || !newPartName.trim()) return;
    try {
      await adminApi.addParticipant(selectedMeetingForParts.id, {
        name: newPartName.trim(),
        email: newPartEmail.trim() || null,
        role: 'participant',
      });
      setNewPartName('');
      setNewPartEmail('');
      // Reload meetings and update modal view
      const res = await adminApi.getMeetings();
      setMeetingsList(res.data);
      const updated = res.data.find((m: any) => m.id === selectedMeetingForParts.id);
      setSelectedMeetingForParts(updated);
    } catch (err: any) {
      alert(err?.response?.data?.detail || 'Failed to add participant');
    }
  };

  // Remove Participant from Meeting
  const handleRemoveParticipant = async (participantId: string) => {
    if (!selectedMeetingForParts) return;
    try {
      await adminApi.removeParticipant(selectedMeetingForParts.id, participantId);
      const res = await adminApi.getMeetings();
      setMeetingsList(res.data);
      const updated = res.data.find((m: any) => m.id === selectedMeetingForParts.id);
      setSelectedMeetingForParts(updated);
    } catch (err: any) {
      alert(err?.response?.data?.detail || 'Failed to remove participant');
    }
  };

  const roleBadgeColors: Record<string, string> = {
    admin: 'bg-purple-100 text-purple-700 border-purple-200',
    organizer: 'bg-blue-100 text-blue-700 border-blue-200',
    reviewer: 'bg-amber-100 text-amber-700 border-amber-200',
    participant: 'bg-emerald-100 text-emerald-700 border-emerald-200',
  };

  const roleLabels: Record<string, string> = {
    admin: 'Administrator',
    organizer: 'Meeting Organizer',
    reviewer: 'Reviewer / Editor',
    participant: 'Meeting Participant',
  };

  return (
    <AppLayout>
      <div className="space-y-6">
        {formSuccess && (
          <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-xs font-medium text-emerald-800" role="status">
            {formSuccess}
          </div>
        )}
        {/* Administrator Module Header */}
        <div className="flex flex-col justify-between gap-4 rounded-xl border border-purple-200 bg-gradient-to-r from-purple-50/70 via-white to-indigo-50/50 p-6 shadow-2xs sm:flex-row sm:items-center">
          <div>
            <div className="flex items-center gap-2">
              <span className="rounded-full bg-purple-600 px-2.5 py-0.5 text-[10px] font-bold text-white uppercase tracking-wider">
                Workspace Administrator
              </span>
              <span className="text-xs text-slate-500 font-medium">&bull; Infiniti Code Tech</span>
            </div>
            <h1 className="mt-2 text-xl font-extrabold tracking-tight text-slate-900">
              Workspace Administration &amp; Governance
            </h1>
            <p className="mt-1 text-xs text-slate-600">
              Comprehensive employee directory, meeting access governance, role permissions, and full audit logs
            </p>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={() => setAddUserModalOpen(true)}
              className="flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3.5 py-2 text-xs font-semibold text-white shadow-sm hover:bg-indigo-700"
            >
              <UserPlus className="h-4 w-4" />
              <span>Add Employee</span>
            </button>
            <button
              onClick={() => setInviteModalOpen(true)}
              className="flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              <Mail className="h-4 w-4" />
              <span>Invite</span>
            </button>
          </div>
        </div>

        {/* Admin Navigation Tabs */}
        <div className="flex flex-wrap border-b border-slate-200 text-xs font-semibold">
          {[
            { id: 'overview', label: 'Overview & KPIs', icon: Activity },
            { id: 'users', label: `Manage Users (${usersList.length})`, icon: Users },
            { id: 'meetings', label: `Meeting Access (${meetingsList.length})`, icon: Calendar },
            { id: 'permissions', label: 'Permissions & Roles', icon: Lock },
            { id: 'activity', label: 'Workspace Activity Logs', icon: FileText },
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

        {/* ----------------- TAB 1: OVERVIEW & KPIS ----------------- */}
        {activeTab === 'overview' && (
          <div className="space-y-6">
            {/* KPI Cards */}
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-2xs">
                <div className="text-xs font-semibold text-slate-500 uppercase">Total Employees</div>
                <div className="mt-2 text-2xl font-bold text-slate-900">{overview?.total_users || 0}</div>
                <div className="mt-1 flex items-center gap-2 text-[11px]">
                  <span className="font-semibold text-emerald-600">{overview?.active_users || 0} Active</span>
                  <span>&bull;</span>
                  <span className="text-slate-400">{overview?.inactive_users || 0} Deactivated</span>
                </div>
              </div>

              <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-2xs">
                <div className="text-xs font-semibold text-slate-500 uppercase">Total Meetings</div>
                <div className="mt-2 text-2xl font-bold text-slate-900">{overview?.total_meetings || 0}</div>
                <div className="mt-1 text-[11px] text-slate-500">Conducted across workspace</div>
              </div>

              <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-2xs">
                <div className="text-xs font-semibold text-slate-500 uppercase">Transcripts Processed</div>
                <div className="mt-2 text-2xl font-bold text-slate-900">{overview?.total_transcripts || 0}</div>
                <div className="mt-1 text-[11px] text-slate-500">Parsed into grounded segments</div>
              </div>

              <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-2xs">
                <div className="text-xs font-semibold text-slate-500 uppercase">Approved Summaries</div>
                <div className="mt-2 text-2xl font-bold text-slate-900">{overview?.approved_summaries || 0}</div>
                <div className="mt-1 text-[11px] text-emerald-600 font-semibold">Officially signed off</div>
              </div>
            </div>

            {/* Role Distribution & Quick Actions */}
            <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
              <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-2xs lg:col-span-2">
                <h3 className="text-sm font-bold text-slate-900 border-b border-slate-100 pb-3">
                  Workspace Role Distribution
                </h3>
                <div className="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-4">
                  <div className="rounded-lg border border-purple-100 bg-purple-50/50 p-4 text-center">
                    <div className="text-xs font-bold text-purple-700">Administrators</div>
                    <div className="mt-2 text-2xl font-bold text-slate-900">
                      {overview?.role_breakdown?.admin || 0}
                    </div>
                    <div className="mt-1 text-[10px] text-slate-500">Full Governance</div>
                  </div>

                  <div className="rounded-lg border border-blue-100 bg-blue-50/50 p-4 text-center">
                    <div className="text-xs font-bold text-blue-700">Organizers</div>
                    <div className="mt-2 text-2xl font-bold text-slate-900">
                      {overview?.role_breakdown?.organizer || 0}
                    </div>
                    <div className="mt-1 text-[10px] text-slate-500">Meetings &amp; AI</div>
                  </div>

                  <div className="rounded-lg border border-amber-100 bg-amber-50/50 p-4 text-center">
                    <div className="text-xs font-bold text-amber-700">Reviewers / Editors</div>
                    <div className="mt-2 text-2xl font-bold text-slate-900">
                      {overview?.role_breakdown?.reviewer || 0}
                    </div>
                    <div className="mt-1 text-[10px] text-slate-500">Sign-Off &amp; Approvals</div>
                  </div>

                  <div className="rounded-lg border border-emerald-100 bg-emerald-50/50 p-4 text-center">
                    <div className="text-xs font-bold text-emerald-700">Participants</div>
                    <div className="mt-2 text-2xl font-bold text-slate-900">
                      {overview?.role_breakdown?.participant || 0}
                    </div>
                    <div className="mt-1 text-[10px] text-slate-500">Action Execution</div>
                  </div>
                </div>
              </div>

              {/* Security & Audit Summary */}
              <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-2xs">
                <h3 className="text-sm font-bold text-slate-900 border-b border-slate-100 pb-3">
                  Audit &amp; Security Compliance
                </h3>
                <div className="mt-3 space-y-2.5 text-xs text-slate-600">
                  <div className="flex justify-between">
                    <span>Audit Events Logged:</span>
                    <span className="font-bold text-slate-900">{overview?.total_audit_events || 0}</span>
                  </div>
                  <div className="flex justify-between">
                    <span>RBAC Server Enforcement:</span>
                    <span className="font-bold text-emerald-600">Active</span>
                  </div>
                  <div className="flex justify-between">
                    <span>Multi-Tenant Boundaries:</span>
                    <span className="font-bold text-emerald-600">Enabled</span>
                  </div>
                  <div className="flex justify-between">
                    <span>Transcript Privacy Guard:</span>
                    <span className="font-bold text-slate-800">Isolated</span>
                  </div>
                </div>
                <button
                  onClick={() => setActiveTab('activity')}
                  className="mt-5 w-full rounded-lg border border-slate-300 bg-slate-50 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-100"
                >
                  View Activity Logs &rarr;
                </button>
              </div>
            </div>
          </div>
        )}

        {/* ----------------- TAB 2: MANAGE USERS ----------------- */}
        {activeTab === 'users' && (
          <div className="space-y-4">
            {/* Filter & Search Bar */}
            <div className="flex flex-col gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-2xs sm:flex-row sm:items-center sm:justify-between">
              <div className="flex flex-1 flex-wrap items-center gap-2">
                {/* Search */}
                <div className="relative w-full sm:w-64">
                  <input
                    type="text"
                    placeholder="Search name, email, department..."
                    value={userSearch}
                    onChange={(e) => setUserSearch(e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && loadUsers()}
                    className="w-full rounded-lg border border-slate-300 bg-slate-50 px-3 py-1.5 pl-8 text-xs text-slate-900 focus:outline-none"
                  />
                  <Search className="absolute left-2.5 top-2 h-3.5 w-3.5 text-slate-400" />
                </div>

                {/* Role Filter */}
                <select
                  value={userRoleFilter}
                  onChange={(e) => {
                    setUserRoleFilter(e.target.value);
                  }}
                  className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-700 focus:outline-none"
                >
                  <option value="all">All Roles</option>
                  <option value="admin">Administrator</option>
                  <option value="organizer">Organizer</option>
                  <option value="reviewer">Reviewer</option>
                  <option value="participant">Participant</option>
                </select>

                {/* Status Filter */}
                <select
                  value={userStatusFilter}
                  onChange={(e) => {
                    setUserStatusFilter(e.target.value);
                  }}
                  className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-700 focus:outline-none"
                >
                  <option value="all">All Status</option>
                  <option value="active">Active Only</option>
                  <option value="inactive">Deactivated Only</option>
                </select>

                <button
                  onClick={loadUsers}
                  className="rounded-lg bg-slate-100 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-200"
                >
                  Apply Filters
                </button>
              </div>

              <div className="flex items-center gap-2">
                <button
                  onClick={() => setAddUserModalOpen(true)}
                  className="flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white shadow-sm hover:bg-indigo-700"
                >
                  <UserPlus className="h-3.5 w-3.5" />
                  <span>Add Employee</span>
                </button>
              </div>
            </div>

            {/* Users Table */}
            <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-2xs">
              <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
                <thead className="bg-slate-50 font-semibold text-slate-600">
                  <tr>
                    <th className="px-4 py-3">Employee</th>
                    <th className="px-4 py-3">Assigned Role</th>
                    <th className="px-4 py-3">Department</th>
                    <th className="px-4 py-3">Job Title</th>
                    <th className="px-4 py-3">Account Status</th>
                    <th className="px-4 py-3">Meetings</th>
                    <th className="px-4 py-3">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 text-slate-700">
                  {usersLoading ? (
                    <tr>
                      <td colSpan={7} className="px-4 py-8 text-center text-xs text-slate-400">
                        Loading directory...
                      </td>
                    </tr>
                  ) : usersList.length === 0 ? (
                    <tr>
                      <td colSpan={7} className="px-4 py-8 text-center text-xs text-slate-400">
                        No employees found matching the filters.
                      </td>
                    </tr>
                  ) : (
                    usersList.map((u) => (
                      <tr key={u.id} className="hover:bg-slate-50/60">
                        <td className="px-4 py-3">
                          <div className="flex items-center gap-2.5">
                            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-indigo-100 font-bold text-indigo-700">
                              {u.full_name?.charAt(0)}
                            </div>
                            <div>
                              <div className="font-bold text-slate-900">{u.full_name}</div>
                              <div className="text-[11px] text-slate-400">{u.email}</div>
                            </div>
                          </div>
                        </td>

                        <td className="px-4 py-3">
                          <select
                            value={u.role}
                            onChange={(e) => handleChangeRole(u.id, e.target.value)}
                            className={`rounded-full border px-2 py-0.5 text-[10px] font-bold uppercase ${
                              roleBadgeColors[u.role] || 'bg-slate-100'
                            }`}
                          >
                            <option value="admin">Administrator</option>
                            <option value="organizer">Organizer</option>
                            <option value="reviewer">Reviewer</option>
                            <option value="participant">Participant</option>
                          </select>
                        </td>

                        <td className="px-4 py-3 font-medium text-slate-800">{u.department}</td>
                        <td className="px-4 py-3 text-slate-500">{u.job_title}</td>

                        <td className="px-4 py-3">
                          <button
                            onClick={() => handleToggleStatus(u.id, u.is_active)}
                            className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-bold uppercase transition ${
                              u.is_active
                                ? 'bg-emerald-100 text-emerald-700 hover:bg-emerald-200'
                                : 'bg-red-100 text-red-700 hover:bg-red-200'
                            }`}
                          >
                            {u.is_active ? (
                              <>
                                <CheckCircle2 className="h-3 w-3" />
                                <span>Active</span>
                              </>
                            ) : (
                              <>
                                <XCircle className="h-3 w-3" />
                                <span>Deactivated</span>
                              </>
                            )}
                          </button>
                        </td>

                        <td className="px-4 py-3 text-slate-600">
                          <span>{u.organized_meetings_count} created</span>
                        </td>

                        <td className="px-4 py-3">
                          <button
                            onClick={() => setEditUserModal({ ...u })}
                            className="rounded p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
                            title="Edit Employee"
                          >
                            <Edit2 className="h-3.5 w-3.5" />
                          </button>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* ----------------- TAB 3: MANAGE MEETING ACCESS ----------------- */}
        {activeTab === 'meetings' && (
          <div className="space-y-4">
            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-2xs">
              <h2 className="text-sm font-bold text-slate-900">Meeting Access Governance &amp; Participant Control</h2>
              <p className="mt-1 text-xs text-slate-500">
                Administrators can control visibility boundaries, configure who accesses transcripts and AI summaries, and add or remove attendees.
              </p>
            </div>

            <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-2xs">
              <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
                <thead className="bg-slate-50 font-semibold text-slate-600">
                  <tr>
                    <th className="px-4 py-3">Meeting Title &amp; Organizer</th>
                    <th className="px-4 py-3">Date / Time</th>
                    <th className="px-4 py-3">Visibility Boundary</th>
                    <th className="px-4 py-3">Participant Transcripts</th>
                    <th className="px-4 py-3">Participant Summaries</th>
                    <th className="px-4 py-3">Participant Action Items</th>
                    <th className="px-4 py-3">Attendees</th>
                    <th className="px-4 py-3">Access Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 text-slate-700">
                  {meetingsLoading ? (
                    <tr>
                      <td colSpan={8} className="px-4 py-8 text-center text-xs text-slate-400">
                        Loading meetings...
                      </td>
                    </tr>
                  ) : meetingsList.length === 0 ? (
                    <tr>
                      <td colSpan={8} className="px-4 py-8 text-center text-xs text-slate-400">
                        No meetings recorded in workspace.
                      </td>
                    </tr>
                  ) : (
                    meetingsList.map((m) => (
                      <tr key={m.id} className="hover:bg-slate-50/60">
                        <td className="px-4 py-3">
                          <div className="font-bold text-slate-900">{m.title}</div>
                          <div className="text-[11px] text-slate-400">By: {m.organizer_name}</div>
                        </td>

                        <td className="px-4 py-3 text-slate-600">
                          <div>{m.scheduled_date}</div>
                          <div className="text-[11px] text-slate-400">{m.scheduled_time}</div>
                        </td>

                        {/* Visibility Boundary */}
                        <td className="px-4 py-3">
                          <button
                            onClick={() =>
                              handleUpdateMeetingAccess(m.id, {
                                visibility: m.visibility === 'restricted' ? 'workspace' : 'restricted',
                              })
                            }
                            className={`rounded-full px-2.5 py-0.5 text-[10px] font-bold uppercase transition ${
                              m.visibility === 'restricted'
                                ? 'bg-amber-100 text-amber-700 hover:bg-amber-200'
                                : 'bg-blue-100 text-blue-700 hover:bg-blue-200'
                            }`}
                          >
                            {m.visibility === 'restricted' ? 'Restricted (Invited Only)' : 'Workspace-Wide'}
                          </button>
                        </td>

                        {/* Transcript Access Switch */}
                        <td className="px-4 py-3">
                          <button
                            onClick={() =>
                              handleUpdateMeetingAccess(m.id, {
                                allow_participant_transcripts: !m.allow_participant_transcripts,
                              })
                            }
                            className={`rounded px-2 py-0.5 text-[10px] font-semibold ${
                              m.allow_participant_transcripts
                                ? 'bg-emerald-100 text-emerald-700'
                                : 'bg-slate-200 text-slate-600'
                            }`}
                          >
                            {m.allow_participant_transcripts ? 'Allowed' : 'Restricted'}
                          </button>
                        </td>

                        {/* Summary Access Switch */}
                        <td className="px-4 py-3">
                          <button
                            onClick={() =>
                              handleUpdateMeetingAccess(m.id, {
                                allow_participant_summaries: !m.allow_participant_summaries,
                              })
                            }
                            className={`rounded px-2 py-0.5 text-[10px] font-semibold ${
                              m.allow_participant_summaries
                                ? 'bg-emerald-100 text-emerald-700'
                                : 'bg-slate-200 text-slate-600'
                            }`}
                          >
                            {m.allow_participant_summaries ? 'Allowed' : 'Restricted'}
                          </button>
                        </td>

                        <td className="px-4 py-3">
                          <button
                            onClick={() =>
                              handleUpdateMeetingAccess(m.id, {
                                allow_participant_action_items: !m.allow_participant_action_items,
                              })
                            }
                            className={`rounded px-2 py-0.5 text-[10px] font-semibold ${
                              m.allow_participant_action_items
                                ? 'bg-emerald-100 text-emerald-700'
                                : 'bg-slate-200 text-slate-600'
                            }`}
                          >
                            {m.allow_participant_action_items ? 'Allowed' : 'Restricted'}
                          </button>
                        </td>

                        {/* Attendees Count */}
                        <td className="px-4 py-3 font-semibold text-slate-800">
                          {m.participants?.length || 0} Attendees
                        </td>

                        {/* Manage Attendees Button */}
                        <td className="px-4 py-3">
                          <button
                            onClick={() => setSelectedMeetingForParts(m)}
                            className="rounded-lg bg-indigo-50 px-2.5 py-1 text-xs font-semibold text-indigo-700 hover:bg-indigo-100"
                          >
                            Manage Attendees
                          </button>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* ----------------- TAB 4: PERMISSIONS & ROLES MATRIX ----------------- */}
        {activeTab === 'permissions' && (
          <div className="space-y-6">
            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-2xs">
              <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <h2 className="text-sm font-bold text-slate-900">Role-Based Access Control (RBAC) Permissions Matrix</h2>
                  <p className="mt-1 text-xs text-slate-500">
                    Configure the four workspace roles. Only administrators can create meetings; FastAPI enforces this rule.
                  </p>
                </div>
                <button
                  type="button"
                  onClick={savePermissions}
                  disabled={!permissionsMatrix || permissionsSaving}
                  className="rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  {permissionsSaving ? 'Saving…' : 'Save Permissions'}
                </button>
              </div>
              {permissionsFeedback && (
                <p className="mt-3 text-xs font-medium text-slate-600" role="status">
                  {permissionsFeedback}
                </p>
              )}
            </div>

            {permissionsMatrix && (
              <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-2xs">
                <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
                  <thead className="bg-slate-50 font-semibold text-slate-600">
                    <tr>
                      <th className="px-4 py-3">Capability / Operation</th>
                      <th className="px-4 py-3 text-purple-700">Administrator</th>
                      <th className="px-4 py-3 text-blue-700">Meeting Organizer</th>
                      <th className="px-4 py-3 text-amber-700">Reviewer / Editor</th>
                      <th className="px-4 py-3 text-emerald-700">Meeting Participant</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 text-slate-700">
                    {[
                      { key: 'create_meeting', label: 'Create & Schedule Meetings' },
                      { key: 'edit_meeting', label: 'Edit Meeting Agendas & Parameters' },
                      { key: 'delete_meeting', label: 'Delete Meetings' },
                      { key: 'upload_transcript', label: 'Upload Transcripts (TXT, DOCX, VTT, SRT)' },
                      { key: 'generate_ai_summary', label: 'Generate AI Summaries & Decisions' },
                      { key: 'edit_summary', label: 'Edit Summary Content' },
                      { key: 'approve_summary', label: 'Officially Approve / Sign-Off Summary' },
                      { key: 'manage_action_items', label: 'Manage & Reassign Action Items' },
                      { key: 'manage_meeting_access', label: 'Control Meeting Visibility & Attendees' },
                      { key: 'manage_users', label: 'Add, Invite, & Deactivate Users' },
                      { key: 'manage_permissions', label: 'Modify Roles & Permissions' },
                      { key: 'view_audit_logs', label: 'View System Audit Logs' },
                      { key: 'export_reports', label: 'Download Approved PDF / Word Reports' },
                    ].map((cap, idx) => (
                      <tr key={idx} className="hover:bg-slate-50/60">
                        <td className="px-4 py-2.5 font-medium text-slate-900">{cap.label}</td>
                        {['admin', 'organizer', 'reviewer', 'participant'].map((r) => {
                          const permitted = permissionsMatrix[r]?.permissions?.[cap.key] ?? false;
                          return (
                            <td key={r} className="px-4 py-2.5">
                              <label className="inline-flex cursor-pointer items-center gap-2">
                                <input
                                  type="checkbox"
                                  checked={permitted}
                                  onChange={() => toggleRolePermission(r, cap.key)}
                                  disabled={
                                    (r === 'admin' && cap.key === 'manage_permissions') ||
                                    cap.key === 'create_meeting'
                                  }
                                  aria-label={`${roleLabels[r]}: ${cap.label}`}
                                  className="h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500 disabled:cursor-not-allowed disabled:opacity-60"
                                />
                                <span className={permitted ? 'font-semibold text-emerald-700' : 'text-slate-500'}>
                                  {permitted ? 'Allowed' : 'Restricted'}
                                </span>
                              </label>
                            </td>
                          );
                        })}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}

        {/* ----------------- TAB 5: WORKSPACE ACTIVITY LOGS ----------------- */}
        {activeTab === 'activity' && (
          <div className="space-y-4">
            {/* Filter toolbar */}
            <div className="flex flex-col gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-2xs sm:flex-row sm:items-center sm:justify-between">
              <div className="flex flex-1 flex-wrap items-center gap-2">
                {/* Search */}
                <div className="relative w-full sm:w-64">
                  <input
                    type="text"
                    placeholder="Search action or resource..."
                    value={logSearch}
                    onChange={(e) => setLogSearch(e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && loadLogs()}
                    className="w-full rounded-lg border border-slate-300 bg-slate-50 px-3 py-1.5 pl-8 text-xs text-slate-900 focus:outline-none"
                  />
                  <Search className="absolute left-2.5 top-2 h-3.5 w-3.5 text-slate-400" />
                </div>

                {/* Category Filter */}
                <select
                  value={logCategory}
                  onChange={(e) => {
                    setLogCategory(e.target.value);
                  }}
                  className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-700 focus:outline-none"
                >
                  <option value="all">All Categories</option>
                  <option value="auth">Authentication</option>
                  <option value="meetings">Meetings</option>
                  <option value="transcripts">Transcripts</option>
                  <option value="ai_summary">AI Summaries</option>
                  <option value="approvals">Approvals &amp; Reviews</option>
                  <option value="user_management">User Management</option>
                  <option value="permissions">Permissions</option>
                  <option value="action_items">Action Items</option>
                </select>

                <button
                  onClick={loadLogs}
                  className="rounded-lg bg-slate-100 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-200"
                >
                  Apply Filter
                </button>
              </div>

              <button
                type="button"
                onClick={handleExportLogs}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
              >
                <Download className="h-3.5 w-3.5" />
                <span>Export Audit Log (CSV)</span>
              </button>
            </div>

            {/* Logs Table */}
            <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-2xs">
              <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
                <thead className="bg-slate-50 font-semibold text-slate-600">
                  <tr>
                    <th className="px-4 py-3">Timestamp (UTC)</th>
                    <th className="px-4 py-3">Actor / Employee</th>
                    <th className="px-4 py-3">Action Performed</th>
                    <th className="px-4 py-3">Category</th>
                    <th className="px-4 py-3">Target Resource</th>
                    <th className="px-4 py-3">Event Details</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 text-slate-700">
                  {logsLoading ? (
                    <tr>
                      <td colSpan={6} className="px-4 py-8 text-center text-xs text-slate-400">
                        Loading audit events...
                      </td>
                    </tr>
                  ) : logsList.length === 0 ? (
                    <tr>
                      <td colSpan={6} className="px-4 py-8 text-center text-xs text-slate-400">
                        No activity records found matching filters.
                      </td>
                    </tr>
                  ) : (
                    logsList.map((l) => (
                      <tr key={l.id} className="hover:bg-slate-50/60">
                        <td className="px-4 py-2.5 font-mono text-[11px] text-slate-500 whitespace-nowrap">
                          {l.created_at}
                        </td>

                        <td className="px-4 py-2.5">
                          <div className="font-semibold text-slate-900">{l.user_name}</div>
                          {l.user_email && (
                            <div className="text-[10px] text-slate-400">{l.user_email}</div>
                          )}
                        </td>

                        <td className="px-4 py-2.5">
                          <span className="font-bold text-indigo-700 capitalize">
                            {l.action.replace(/_/g, ' ')}
                          </span>
                        </td>

                        <td className="px-4 py-2.5">
                          <span className="rounded bg-slate-100 px-2 py-0.5 text-[10px] font-semibold text-slate-600 uppercase">
                            {l.category}
                          </span>
                        </td>

                        <td className="px-4 py-2.5 text-slate-500">{l.resource_type}</td>

                        <td className="px-4 py-2.5 font-mono text-[11px] text-slate-600 max-w-xs truncate">
                          {JSON.stringify(l.details)}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* ----------------- MODAL: ADD EMPLOYEE ----------------- */}
        {addUserModalOpen && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-xs">
            <div className="w-full max-w-lg rounded-xl bg-white p-6 shadow-xl">
              <h3 className="text-sm font-bold text-slate-900">Add New Employee Account</h3>
              <p className="mt-1 text-xs text-slate-500">
                Provision a new user account with assigned role and department
              </p>

              {formError && (
                <div className="mt-3 rounded-lg border border-red-200 bg-red-50 p-2.5 text-xs text-red-700">
                  {formError}
                </div>
              )}

              <form onSubmit={handleAddUser} className="mt-4 space-y-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700">Full Name *</label>
                  <input
                    type="text"
                    required
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="e.g. Alex Henderson"
                    className="mt-1 block w-full rounded-lg border border-slate-300 p-2 text-xs text-slate-900 focus:outline-none"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700">Work Email *</label>
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="alex@ict.com"
                    className="mt-1 block w-full rounded-lg border border-slate-300 p-2 text-xs text-slate-900 focus:outline-none"
                  />
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700">Initial Password</label>
                    <input
                      type="password"
                      required
                      minLength={8}
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      placeholder="At least 8 characters"
                      className="mt-1 block w-full rounded-lg border border-slate-300 p-2 text-xs text-slate-900 focus:outline-none"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-slate-700">Assigned Role</label>
                    <select
                      value={role}
                      onChange={(e) => setRole(e.target.value)}
                      className="mt-1 block w-full rounded-lg border border-slate-300 p-2 text-xs text-slate-900 focus:outline-none"
                    >
                      <option value="participant">Meeting Participant</option>
                      <option value="organizer">Meeting Organizer</option>
                      <option value="reviewer">Reviewer / Editor</option>
                      <option value="admin">Administrator</option>
                    </select>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700">Department</label>
                    <input
                      type="text"
                      value={department}
                      onChange={(e) => setDepartment(e.target.value)}
                      placeholder="Engineering"
                      className="mt-1 block w-full rounded-lg border border-slate-300 p-2 text-xs text-slate-900 focus:outline-none"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700">Job Title</label>
                    <input
                      type="text"
                      value={jobTitle}
                      onChange={(e) => setJobTitle(e.target.value)}
                      placeholder="Senior Engineer"
                      className="mt-1 block w-full rounded-lg border border-slate-300 p-2 text-xs text-slate-900 focus:outline-none"
                    />
                  </div>
                </div>

                <div className="mt-5 flex justify-end gap-2 border-t border-slate-100 pt-3">
                  <button
                    type="button"
                    onClick={() => setAddUserModalOpen(false)}
                    className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    className="rounded-lg bg-indigo-600 px-4 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700"
                  >
                    Create Account
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}

        {/* ----------------- MODAL: INVITE EMPLOYEE ----------------- */}
        {inviteModalOpen && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-xs">
            <div className="w-full max-w-md rounded-xl bg-white p-6 shadow-xl">
              <h3 className="text-sm font-bold text-slate-900">Invite Employee to Workspace</h3>
              <p className="mt-1 text-xs text-slate-500">
                Creates an invitation account. Email delivery is not configured; share the one-time password securely.
              </p>

              {formError && (
                <div className="mt-3 rounded-lg border border-red-200 bg-red-50 p-2.5 text-xs text-red-700">
                  {formError}
                </div>
              )}

              <form onSubmit={handleInviteUser} className="mt-4 space-y-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700">Employee Full Name *</label>
                  <input
                    type="text"
                    required
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="e.g. Elena Rostova"
                    className="mt-1 block w-full rounded-lg border border-slate-300 p-2 text-xs text-slate-900 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700">Work Email *</label>
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="elena@ict.com"
                    className="mt-1 block w-full rounded-lg border border-slate-300 p-2 text-xs text-slate-900 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700">Designated Role</label>
                  <select
                    value={role}
                    onChange={(e) => setRole(e.target.value)}
                    className="mt-1 block w-full rounded-lg border border-slate-300 p-2 text-xs text-slate-900 focus:outline-none"
                  >
                    <option value="participant">Meeting Participant</option>
                    <option value="organizer">Meeting Organizer</option>
                    <option value="reviewer">Reviewer / Editor</option>
                    <option value="admin">Administrator</option>
                  </select>
                </div>

                <div className="mt-5 flex justify-end gap-2 border-t border-slate-100 pt-3">
                  <button
                    type="button"
                    onClick={() => setInviteModalOpen(false)}
                    className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    className="rounded-lg bg-indigo-600 px-4 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700"
                  >
                    Create Invitation
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}

        {inviteResult && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-xs">
            <div className="w-full max-w-md rounded-xl bg-white p-6 shadow-xl">
              <h3 className="text-sm font-bold text-slate-900">Invitation Created</h3>
              <p className="mt-2 text-xs text-slate-600">
                Account created for <span className="font-semibold">{inviteResult.email}</span>. Share this temporary password through your approved secure channel.
              </p>
              <div className="mt-4 rounded-lg border border-slate-200 bg-slate-50 p-3 font-mono text-sm text-slate-900">
                {inviteResult.temporaryPassword}
              </div>
              <p className="mt-2 text-[11px] text-slate-500">
                Email delivery is not configured. This password is shown only once in this confirmation.
              </p>
              <div className="mt-5 flex justify-end">
                <button
                  type="button"
                  onClick={() => setInviteResult(null)}
                  className="rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-700"
                >
                  Done
                </button>
              </div>
            </div>
          </div>
        )}

        {/* ----------------- MODAL: EDIT USER ----------------- */}
        {editUserModal && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-xs">
            <div className="w-full max-w-md rounded-xl bg-white p-6 shadow-xl">
              <h3 className="text-sm font-bold text-slate-900">Edit Employee Profile</h3>
              <form onSubmit={handleEditUser} className="mt-4 space-y-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700">Full Name</label>
                  <input
                    type="text"
                    required
                    value={editUserModal.full_name}
                    onChange={(e) => setEditUserModal({ ...editUserModal, full_name: e.target.value })}
                    className="mt-1 block w-full rounded-lg border border-slate-300 p-2 text-xs text-slate-900 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700">Role</label>
                  <select
                    value={editUserModal.role}
                    onChange={(e) => setEditUserModal({ ...editUserModal, role: e.target.value })}
                    className="mt-1 block w-full rounded-lg border border-slate-300 p-2 text-xs text-slate-900 focus:outline-none"
                  >
                    <option value="participant">Participant</option>
                    <option value="organizer">Organizer</option>
                    <option value="reviewer">Reviewer</option>
                    <option value="admin">Administrator</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700">Department</label>
                  <input
                    type="text"
                    value={editUserModal.department || ''}
                    onChange={(e) => setEditUserModal({ ...editUserModal, department: e.target.value })}
                    className="mt-1 block w-full rounded-lg border border-slate-300 p-2 text-xs text-slate-900 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700">Job Title</label>
                  <input
                    type="text"
                    value={editUserModal.job_title || ''}
                    onChange={(e) => setEditUserModal({ ...editUserModal, job_title: e.target.value })}
                    className="mt-1 block w-full rounded-lg border border-slate-300 p-2 text-xs text-slate-900 focus:outline-none"
                  />
                </div>

                <div className="mt-5 flex justify-end gap-2 border-t border-slate-100 pt-3">
                  <button
                    type="button"
                    onClick={() => setEditUserModal(null)}
                    className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    className="rounded-lg bg-indigo-600 px-4 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700"
                  >
                    Save Changes
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}

        {/* ----------------- MODAL: MANAGE MEETING ATTENDEES ----------------- */}
        {selectedMeetingForParts && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-xs">
            <div className="w-full max-w-lg rounded-xl bg-white p-6 shadow-xl">
              <div className="border-b border-slate-100 pb-3">
                <h3 className="text-sm font-bold text-slate-900">Manage Meeting Attendees</h3>
                <p className="mt-1 text-xs text-slate-500">
                  Meeting: <b>{selectedMeetingForParts.title}</b>
                </p>
              </div>

              {/* Add Attendee Form */}
              <form onSubmit={handleAddParticipant} className="mt-4 flex gap-2">
                <input
                  type="text"
                  required
                  placeholder="Attendee Name"
                  value={newPartName}
                  onChange={(e) => setNewPartName(e.target.value)}
                  className="flex-1 rounded-lg border border-slate-300 p-2 text-xs text-slate-900 focus:outline-none"
                />
                <input
                  type="email"
                  placeholder="Email"
                  value={newPartEmail}
                  onChange={(e) => setNewPartEmail(e.target.value)}
                  className="flex-1 rounded-lg border border-slate-300 p-2 text-xs text-slate-900 focus:outline-none"
                />
                <button
                  type="submit"
                  className="rounded-lg bg-indigo-600 px-3 py-2 text-xs font-semibold text-white hover:bg-indigo-700"
                >
                  <Plus className="h-4 w-4" />
                </button>
              </form>

              {/* Attendee List */}
              <div className="mt-4 max-h-60 overflow-y-auto divide-y divide-slate-100 text-xs">
                {selectedMeetingForParts.participants?.length === 0 ? (
                  <div className="py-6 text-center text-slate-400">No participants registered yet.</div>
                ) : (
                  selectedMeetingForParts.participants?.map((p: any) => (
                    <div key={p.id} className="flex items-center justify-between py-2.5">
                      <div>
                        <span className="font-bold text-slate-800">{p.name}</span>
                        {p.email && <span className="ml-2 text-[11px] text-slate-400">({p.email})</span>}
                      </div>
                      <button
                        onClick={() => handleRemoveParticipant(p.id)}
                        className="rounded p-1 text-slate-400 hover:text-red-600"
                        title="Remove attendee"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  ))
                )}
              </div>

              <div className="mt-5 flex justify-end border-t border-slate-100 pt-3">
                <button
                  onClick={() => setSelectedMeetingForParts(null)}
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
