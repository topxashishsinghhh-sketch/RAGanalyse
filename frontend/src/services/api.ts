/** API client with authentication */
import axios, { AxiosError, AxiosResponse, InternalAxiosRequestConfig } from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || '/api/v1';

export const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Helper to unwrap Axios response data
const unwrap = <T>(response: AxiosResponse<T>) => response.data;

// Request interceptor for auth token
api.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    const token = localStorage.getItem('access_token');
    if (token && config.headers) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Response interceptor for error handling
api.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => {
    const body = error.response?.data as { detail?: unknown } | undefined;
    if (body && Array.isArray(body.detail)) {
      body.detail = body.detail.map((d: { msg?: string }) => d.msg).join(', ');
    }
    if (error.response?.status === 401) {
      localStorage.removeItem('access_token');
      localStorage.removeItem('user');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// Auth API
export const authApi = {
  login: (email: string, password: string) =>
    api.post('/auth/login', { email, password }).then(unwrap),
  register: (data: { email: string; password: string; full_name: string }) =>
    api.post('/auth/register', data).then(unwrap),
  me: () => api.get('/auth/me').then(unwrap),
  logout: () => api.post('/auth/logout').then(unwrap),
};

// Users API
export const usersApi = {
  list: (params?: { page?: number; page_size?: number; role?: string; is_active?: boolean; search?: string }) =>
    api.get('/users', { params }).then(unwrap),
  create: (data: { email: string; password: string; full_name: string; role: string }) =>
    api.post('/users', data).then(unwrap),
  get: (id: string) => api.get(`/users/${id}`).then(unwrap),
  update: (id: string, data: Partial<{ email: string; full_name: string; role: string; is_active: boolean; is_verified: boolean }>) =>
    api.patch(`/users/${id}`, data).then(unwrap),
  delete: (id: string) => api.delete(`/users/${id}`).then(unwrap),
};

// Programs API
export const programsApi = {
  list: (params?: { page?: number; page_size?: number; is_active?: boolean; search?: string }) =>
    api.get('/programs', { params }).then(unwrap),
  create: (data: { code: string; name: string; description?: string; has_branches?: boolean; has_sub_branches?: boolean; display_order?: number }) =>
    api.post('/programs', data).then(unwrap),
  get: (id: string) => api.get(`/programs/${id}`).then(unwrap),
  update: (id: string, data: Partial<{ code: string; name: string; description: string; has_branches: boolean; has_sub_branches: boolean; is_active: boolean; display_order: number }>) =>
    api.patch(`/programs/${id}`, data).then(unwrap),
  delete: (id: string) => api.delete(`/programs/${id}`).then(unwrap),
};

// Branches API
export const branchesApi = {
  list: (params?: { page?: number; page_size?: number; program_id?: string; is_active?: boolean; search?: string }) =>
    api.get('/branches', { params }).then(unwrap),
  create: (data: { program_id: string; code: string; name: string; description?: string; has_sub_branches?: boolean; display_order?: number }) =>
    api.post('/branches', data).then(unwrap),
  get: (id: string) => api.get(`/branches/${id}`).then(unwrap),
  update: (id: string, data: Partial<{ code: string; name: string; description: string; has_sub_branches: boolean; is_active: boolean; display_order: number }>) =>
    api.patch(`/branches/${id}`, data).then(unwrap),
  delete: (id: string) => api.delete(`/branches/${id}`).then(unwrap),
};

// Sub-branches API
export const subBranchesApi = {
  list: (params?: { page?: number; page_size?: number; branch_id?: string; is_active?: boolean; search?: string }) =>
    api.get('/sub-branches', { params }).then(unwrap),
  create: (data: { branch_id: string; code: string; name: string; description?: string; display_order?: number }) =>
    api.post('/sub-branches', data).then(unwrap),
  get: (id: string) => api.get(`/sub-branches/${id}`).then(unwrap),
  update: (id: string, data: Partial<{ code: string; name: string; description: string; is_active: boolean; display_order: number }>) =>
    api.patch(`/sub-branches/${id}`, data).then(unwrap),
  delete: (id: string) => api.delete(`/sub-branches/${id}`).then(unwrap),
};

// Admission Years API
export const admissionYearsApi = {
  list: (params?: { page?: number; page_size?: number; program_id?: string; branch_id?: string; sub_branch_id?: string; is_active?: boolean; year?: number }) =>
    api.get('/admission-years', { params }).then(unwrap),
  create: (data: { program_id: string; branch_id?: string; sub_branch_id?: string; year: number }) =>
    api.post('/admission-years', data).then(unwrap),
  get: (id: string) => api.get(`/admission-years/${id}`).then(unwrap),
  update: (id: string, data: Partial<{ year: number; is_active: boolean }>) =>
    api.patch(`/admission-years/${id}`, data).then(unwrap),
  delete: (id: string) => api.delete(`/admission-years/${id}`).then(unwrap),
};

// Semesters API
export const semestersApi = {
  list: (params?: { page?: number; page_size?: number; admission_year_id?: string; is_active?: boolean }) =>
    api.get('/semesters', { params }).then(unwrap),
  create: (data: { admission_year_id: string; number: number; name?: string }) =>
    api.post('/semesters', data).then(unwrap),
  get: (id: string) => api.get(`/semesters/${id}`).then(unwrap),
  update: (id: string, data: Partial<{ number: number; name: string; is_active: boolean }>) =>
    api.patch(`/semesters/${id}`, data).then(unwrap),
  delete: (id: string) => api.delete(`/semesters/${id}`).then(unwrap),
};

// Sections API
export const sectionsApi = {
  list: (params?: { page?: number; page_size?: number; semester_id?: string; is_active?: boolean }) =>
    api.get('/sections', { params }).then(unwrap),
  create: (data: { semester_id: string; name: string }) =>
    api.post('/sections', data).then(unwrap),
  get: (id: string) => api.get(`/sections/${id}`).then(unwrap),
  update: (id: string, data: Partial<{ name: string; is_active: boolean }>) =>
    api.patch(`/sections/${id}`, data).then(unwrap),
  delete: (id: string) => api.delete(`/sections/${id}`).then(unwrap),
};

// Academic Groups API
export const academicGroupsApi = {
  list: (params?: { page?: number; page_size?: number; program_id?: string; branch_id?: string; sub_branch_id?: string; admission_year_id?: string; semester_id?: string; section_id?: string; is_active?: boolean; search?: string }) =>
    api.get('/academic-groups', { params }).then(unwrap),
  tree: (params?: { program_id?: string; branch_id?: string; sub_branch_id?: string; admission_year_id?: string; semester_id?: string }) =>
    api.get('/academic-groups/tree', { params }).then(unwrap),
  create: (data: { program_id: string; branch_id?: string; sub_branch_id?: string; admission_year_id: string; semester_id: string; section_id?: string; name: string; description?: string }) =>
    api.post('/academic-groups', data).then(unwrap),
  get: (id: string) => api.get(`/academic-groups/${id}`).then(unwrap),
  update: (id: string, data: Partial<{ name: string; description: string; is_active: boolean }>) =>
    api.patch(`/academic-groups/${id}`, data).then(unwrap),
  delete: (id: string) => api.delete(`/academic-groups/${id}`).then(unwrap),
};

// Notices API
export const noticesApi = {
  list: (params?: { page?: number; page_size?: number; type?: string; status?: string; is_for_all_students?: boolean; academic_group_id?: string; created_by?: string; date_from?: string; date_to?: string; search?: string }) =>
    api.get('/notices', { params }).then(unwrap),
  create: (data: { title: string; type: string; content: string; summary?: string; is_for_all_students: boolean; valid_from: string; valid_until?: string; action_deadline?: string; is_until_replaced?: boolean; academic_group_ids?: string[]; replaces_notice_id?: string }) =>
    api.post('/notices', data).then(unwrap),
  upload: (file: File, onProgress?: (progress: number) => void, extra: Record<string, string> = {}) => {
    const formData = new FormData();
    formData.append('file', file);
    Object.entries(extra).forEach(([k, v]) => formData.append(k, v));
    return api.post('/notices/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: onProgress ? (progressEvent) => {
        if (progressEvent.total) {
          onProgress(Math.round((progressEvent.loaded * 100) / progressEvent.total));
        }
      } : undefined,
    }).then(unwrap);
  },
  get: (id: string) => api.get(`/notices/${id}`).then(unwrap),
  file: (id: string) => api.get(`/notices/${id}/file`, { responseType: 'blob' }).then(r => r.data as Blob),
  update: (id: string, data: Partial<{ title: string; type: string; content: string; summary: string; is_for_all_students: boolean; valid_from: string; valid_until: string; action_deadline: string; is_until_replaced: boolean; academic_group_ids: string[] }>) =>
    api.patch(`/notices/${id}`, data).then(unwrap),
  publish: (id: string, data: { confirmed_type: string; confirmed_audience: string[]; confirmed_valid_from: string; confirmed_valid_until?: string; confirmed_action_deadline?: string; confirmed_is_until_replaced: boolean }) =>
    api.post(`/notices/${id}/publish`, { ...data, notice_id: id }).then(unwrap),
  extend: (id: string, data: { new_valid_until: string; reason: string }) =>
    api.post(`/notices/${id}/extend`, { ...data, notice_id: id }).then(unwrap),
  replace: (data: { original_notice_id: string; new_notice: { title: string; type: string; content: string; summary?: string; is_for_all_students: boolean; valid_from: string; valid_until?: string; action_deadline?: string; is_until_replaced?: boolean; academic_group_ids?: string[]; replaces_notice_id?: string }; replacement_reason: string }) =>
    api.post('/notices/replace', data).then(unwrap),
  cancel: (id: string, data: { reason: string }) =>
    api.post(`/notices/${id}/cancel`, { ...data, notice_id: id }).then(unwrap),
  history: (id: string) => api.get(`/notices/${id}/history`).then(unwrap),
  audiences: (id: string) => api.get(`/notices/${id}/audiences`).then(unwrap),
  delete: (id: string) => api.delete(`/notices/${id}`).then(unwrap),
  trackOpen: (id: string) => api.post(`/notices/${id}/open`).then(unwrap),
  acknowledge: (id: string) => api.post(`/notices/${id}/acknowledge`).then(unwrap),
  getDeliveryReport: (id: string, status?: string, date_from?: string, date_to?: string, page?: number, page_size?: number) =>
    api.get(`/notices/${id}/delivery-report`, { params: { status, date_from: date_from, date_to: date_to, page, page_size } }).then(unwrap),
  getMyDeliveries: (status?: string, page?: number, page_size?: number) =>
    api.get('/notices/my/deliveries', { params: { status, page, page_size } }).then(unwrap),
  forward: (id: string, data: { original_notice_id: string; note: string; academic_group_ids: string[]; task_due_date?: string }) =>
    api.post(`/notices/${id}/forward`, data).then(unwrap),
};

// Student Profiles API
export const studentProfilesApi = {
  list: (params?: { page?: number; page_size?: number; status?: string; academic_group_id?: string; search?: string }) =>
    api.get('/student-profiles', { params }).then(unwrap),
  create: (data: { academic_group_id: string; roll_number?: string; registration_number?: string }) =>
    api.post('/student-profiles', data).then(unwrap),
  getMe: () => api.get('/student-profiles/me').then(unwrap),
  get: (id: string) => api.get(`/student-profiles/${id}`).then(unwrap),
  update: (id: string, data: Partial<{ academic_group_id: string; roll_number: string; registration_number: string }>) =>
    api.patch(`/student-profiles/${id}`, data).then(unwrap),
  approve: (id: string, data: { action: 'approve' | 'reject'; rejection_reason?: string }) =>
    api.post(`/student-profiles/${id}/approve`, { ...data, profile_id: id }).then(unwrap),
  delete: (id: string) => api.delete(`/student-profiles/${id}`).then(unwrap),
};

// Staff Assignments API
export const staffAssignmentsApi = {
  list: (params?: { page?: number; page_size?: number; staff_id?: string; academic_group_id?: string; is_active?: boolean }) =>
    api.get('/staff-assignments', { params }).then(unwrap),
  getMy: () => api.get('/staff-assignments/my').then(unwrap),
  create: (data: { staff_id: string; academic_group_id: string; can_publish?: boolean }) =>
    api.post('/staff-assignments', data).then(unwrap),
  get: (id: string) => api.get(`/staff-assignments/${id}`).then(unwrap),
  update: (id: string, data: Partial<{ can_publish: boolean; is_active: boolean }>) =>
    api.patch(`/staff-assignments/${id}`, data).then(unwrap),
  delete: (id: string) => api.delete(`/staff-assignments/${id}`).then(unwrap),
};

// Bookmarks API
export const bookmarksApi = {
  list: (params?: { page?: number; page_size?: number }) =>
    api.get('/bookmarks', { params }).then(unwrap),
  create: (data: { notice_id: string; note?: string }) =>
    api.post('/bookmarks', data).then(unwrap),
  delete: (noticeId: string) => api.delete(`/bookmarks/${noticeId}`).then(unwrap),
};

// Folders API
export const foldersApi = {
  list: (params?: { page?: number; page_size?: number; parent_folder_id?: string }) =>
    api.get('/folders', { params }).then(unwrap),
  tree: () => api.get('/folders/tree').then(unwrap),
  create: (data: { name: string; description?: string; color?: string; parent_folder_id?: string }) =>
    api.post('/folders', data).then(unwrap),
  get: (id: string) => api.get(`/folders/${id}`).then(unwrap),
  update: (id: string, data: Partial<{ name: string; description: string; color: string; parent_folder_id: string }>) =>
    api.patch(`/folders/${id}`, data).then(unwrap),
  addNotice: (folderId: string, data: { notice_id: string }) =>
    api.post(`/folders/${folderId}/notices`, data).then(unwrap),
  removeNotice: (folderId: string, noticeId: string) =>
    api.delete(`/folders/${folderId}/notices/${noticeId}`).then(unwrap),
  delete: (id: string) => api.delete(`/folders/${id}`).then(unwrap),
};

// Tags API
export const tagsApi = {
  list: (params?: { page?: number; page_size?: number }) =>
    api.get('/tags', { params }).then(unwrap),
  create: (data: { name: string; color?: string }) =>
    api.post('/tags', data).then(unwrap),
  get: (id: string) => api.get(`/tags/${id}`).then(unwrap),
  update: (id: string, data: Partial<{ name: string; color: string }>) =>
    api.patch(`/tags/${id}`, data).then(unwrap),
  addNotice: (tagId: string, data: { notice_id: string }) =>
    api.post(`/tags/${tagId}/notices`, data).then(unwrap),
  removeNotice: (tagId: string, noticeId: string) =>
    api.delete(`/tags/${tagId}/notices/${noticeId}`).then(unwrap),
  delete: (id: string) => api.delete(`/tags/${id}`).then(unwrap),
};

// Search & RAG API
export const searchApi = {
  search: (data: { query: string; type?: string; date?: string; include_expired?: boolean; page?: number; page_size?: number }) =>
    api.post('/search', data).then(unwrap),
  ask: (data: { query: string; type?: string; date?: string; include_expired?: boolean; page?: number; page_size?: number }) =>
    api.post('/search/ask', data).then(unwrap),
  evaluate: (cases: { question: string; expected_title: string; expected_page?: number }[]) =>
    api.post('/search/evaluate', { cases }).then(unwrap),
  checkApplicability: (noticeId: string) => api.get(`/search/check/${noticeId}`).then(unwrap),
};