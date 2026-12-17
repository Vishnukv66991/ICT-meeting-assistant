import axios from 'axios';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api';

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Attach JWT token to every request if available
apiClient.interceptors.request.use(
  (config) => {
    if (typeof window !== 'undefined') {
      const token = localStorage.getItem('ict_token');
      if (token) {
        config.headers.Authorization = `Bearer ${token}`;
      }
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Auth APIs
export const authApi = {
  login: (data: any) => apiClient.post('/auth/login', data),
  register: (data: any) => apiClient.post('/auth/register', data),
  getMe: () => apiClient.get('/auth/me'),
  forgotPassword: (data: any) => apiClient.post('/auth/forgot-password', data),
  resetPassword: (data: any) => apiClient.post('/auth/reset-password', data),
};

// Meetings APIs
export const meetingsApi = {
  list: (params?: any) => apiClient.get('/meetings', { params }),
  get: (id: string) => apiClient.get(`/meetings/${id}`),
  create: (data: any) => apiClient.post('/meetings', data),
  update: (id: string, data: any) => apiClient.patch(`/meetings/${id}`, data),
  delete: (id: string) => apiClient.delete(`/meetings/${id}`),
};

// Transcripts APIs
export const transcriptsApi = {
  upload: (meetingId: string, formData: FormData) =>
    apiClient.post(`/meetings/${meetingId}/transcripts`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }),
  getForMeeting: (meetingId: string) => apiClient.get(`/meetings/${meetingId}/transcripts`),
  getDetails: (fileId: string) => apiClient.get(`/transcripts/${fileId}`),
};

// AI Summary APIs
export const aiApi = {
  generateSummary: (meetingId: string, data?: any) =>
    apiClient.post(`/meetings/${meetingId}/generate`, data || {}),
  getSummary: (meetingId: string, version?: number) =>
    apiClient.get(`/meetings/${meetingId}/summary`, { params: { version } }),
};

// Action Items APIs
export const actionItemsApi = {
  list: (params?: any) => apiClient.get('/action-items', { params }),
  getForMeeting: (meetingId: string, params?: any) =>
    apiClient.get(`/meetings/${meetingId}/action-items`, { params }),
  create: (meetingId: string, data: any) =>
    apiClient.post(`/meetings/${meetingId}/action-items`, data),
  update: (id: string, data: any) => apiClient.patch(`/action-items/${id}`, data),
  delete: (id: string) => apiClient.delete(`/action-items/${id}`),
};

// Summaries & Approval APIs
export const summariesApi = {
  getById: (id: string) => apiClient.get(`/summaries/${id}`),
  edit: (id: string, data: any) => apiClient.patch(`/summaries/${id}`, data),
  approve: (id: string, data: any) => apiClient.post(`/summaries/${id}/approve`, data),
  reject: (id: string, data: any) => apiClient.post(`/summaries/${id}/reject`, data),
  getVersions: (meetingId: string) => apiClient.get(`/meetings/${meetingId}/versions`),
};

// Global Search
export const searchApi = {
  search: (q: string) => apiClient.get('/search', { params: { q } }),
};

// Export APIs
export const exportApi = {
  getPdfUrl: (meetingId: string) => `${API_BASE_URL}/meetings/${meetingId}/export/pdf`,
  getDocxUrl: (meetingId: string) => `${API_BASE_URL}/meetings/${meetingId}/export/docx`,
  getText: (meetingId: string) => apiClient.get(`/meetings/${meetingId}/export/text`),
};

// Users & Workspace
export const usersApi = {
  list: () => apiClient.get('/users'),
  update: (id: string, data: any) => apiClient.patch(`/users/${id}`, data),
  getAuditLogs: () => apiClient.get('/workspaces/audit-logs'),
};

// Dashboard
export const dashboardApi = {
  getStats: () => apiClient.get('/dashboard/stats'),
};

// Workspace Administrator APIs
export const adminApi = {
  getOverview: () => apiClient.get('/admin/overview'),
  getUsers: (params?: any) => apiClient.get('/admin/users', { params }),
  createUser: (data: any) => apiClient.post('/admin/users', data),
  inviteUser: (data: any) => apiClient.post('/admin/users/invite', data),
  editUser: (id: string, data: any) => apiClient.patch(`/admin/users/${id}`, data),
  toggleUserStatus: (id: string, active: boolean) => apiClient.patch(`/admin/users/${id}/status`, null, { params: { active } }),
  getMeetings: () => apiClient.get('/admin/meetings'),
  updateMeetingAccess: (id: string, data: any) => apiClient.patch(`/admin/meetings/${id}/access`, data),
  addParticipant: (meetingId: string, data: any) => apiClient.post(`/admin/meetings/${meetingId}/participants`, data),
  removeParticipant: (meetingId: string, participantId: string) => apiClient.delete(`/admin/meetings/${meetingId}/participants/${participantId}`),
  getPermissions: () => apiClient.get('/admin/permissions'),
  updatePermissions: (matrix: any) => apiClient.put('/admin/permissions', matrix),
  changeUserRole: (id: string, newRole: string) => apiClient.patch(`/admin/users/${id}/role`, null, { params: { new_role: newRole } }),
  getActivityLogs: (params?: any) => apiClient.get('/admin/activity-logs', { params }),
  exportActivityLogs: (format: string = 'csv') =>
    apiClient.get('/admin/activity-logs/export', { params: { format }, responseType: 'blob' }),
};
