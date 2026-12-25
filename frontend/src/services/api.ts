/** API client with authentication */
import axios, { AxiosError, InternalAxiosRequestConfig } from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || '/api/v1';

export const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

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
    api.post('/auth/login', { email, password }),
  register: (data: { email: string; password: string; full_name: string }) =>
    api.post('/auth/register', data),
  me: () => api.get('/auth/me'),
  logout: () => api.post('/auth/logout'),
};

// Users API
export const usersApi = {
  list: (params?: { page?: number; page_size?: number; role?: string; is_active?: boolean; search?: string }) =>
    api.get('/users', { params }),
  create: (data: { email: string; password: string; full_name: string; role: string }) =>
    api.post('/users', data),
  get: (id: string) => api.get(`/users/${id}`),
  update: (id: string, data: Partial<{ email: string; full_name: string; role: string; is_active: boolean; is_verified: boolean }>) =>
    api.patch(`/users/${id}`, data),
  delete: (id: string) => api.delete(`/users/${id}`),
};

// Programs API
export const programsApi = {
  list: (params?: { page?: number; page_size?: number; is_active?: boolean; search?: string }) =>
    api.get('/programs', { params }),
  create: (data: { code: string; name: string; description?: string; has_branches?: boolean; has_sub_branches?: boolean; display_order?: number }) =>
    api.post('/programs', data),
  get: (id: string) => api.get(`/programs/${id}`),
  update: (id: string, data: Partial<{ code: string; name: string; description: string; has_branches: boolean; has_sub_branches: boolean; is_active: boolean; display_order: number }>) =>
    api.patch(`/programs/${id}`, data),
  delete: (id: string) => api.delete(`/programs/${id}`),
};

// Branches API
export const branchesApi = {
  list: (params?: { page?: number; page_size?: number; program_id?: string; is_active?: boolean; search?: string }) =>
    api.get('/branches', { params }),
  create: (data: { program_id: string; code: string; name: string; description?: string; has_sub_branches?: boolean; display_order?: number }) =>
    api.post('/branches', data),
  get: (id: string) => api.get(`/branches/${id}`),
  update: (id: string, data: Partial<{ code: string; name: string; description: string; has_sub_branches: boolean; is_active: boolean; display_order: number }>) =>
    api.patch(`/branches/${id}`, data),
  delete: (id: string) => api.delete(`/branches/${id}`),
};

// Sub-branches API
export const subBranchesApi = {
  list: (params?: { page?: number; page_size?: number; branch_id?: string; is_active?: boolean; search?: string }) =>
    api.get('/sub-branches', { params }),
  create: (data: { branch_id: string; code: string; name: string; description?: string; display_order?: number }) =>
    api.post('/sub-branches', data),
  get: (id: string) => api.get(`/sub-branches/${id}`),
  update: (id: string, data: Partial<{ code: string; name: string; description: string; is_active: boolean; display_order: number }>) =>
    api.patch(`/sub-branches/${id}`, data),
  delete: (id: string) => api.delete(`/sub-branches/${id}`),
};

// Admission Years API
export const admissionYearsApi = {
  list: (params?: { page?: number; page_size?: number; program_id?: string; branch_id?: string; sub_branch_id?: string; is_active?: boolean; year?: number }) =>
    api.get('/admission-years', { params }),
  create: (data: { program_id: string; branch_id?: string; sub_branch_id?: string; year: number }) =>
    api.post('/admission-years', data),
  get: (id: string) => api.get(`/admission-years/${id}`),
  update: (id: string, data: Partial<{ year: number; is_active: boolean }>) =>
    api.patch(`/admission-years/${id}`, data),
  delete: (id: string) => api.delete(`/admission-years/${id}`),
};

// Semesters API
export const semestersApi = {
  list: (params?: { page?: number; page_size?: number; admission_year_id?: string; is_active?: boolean }) =>
    api.get('/semesters', { params }),
  create: (data: { admission_year_id: string; number: number; name?: string }) =>
    api.post('/semesters', data),
  get: (id: string) => api.get(`/semesters/${id}`),
  update: (id: string, data: Partial<{ number: number; name: string; is_active: boolean }>) =>
    api.patch(`/semesters/${id}`, data),
  delete: (id: string) => api.delete(`/semesters/${id}`),
};

// Sections API
export const sectionsApi = {
  list: (params?: { page?: number; page_size?: number; semester_id?: string; is_active?: boolean }) =>
    api.get('/sections', { params }),
  create: (data: { semester_id: string; name: string }) =>
    api.post('/sections', data),
  get: (id: string) => api.get(`/sections/${id}`),
  update: (id: string, data: Partial<{ name: string; is_active: boolean }>) =>
    api.patch(`/sections/${id}`, data),
  delete: (id: string) => api.delete(`/sections/${id}`),
};

// Academic Groups API
export const academicGroupsApi = {
  list: (params?: { page?: number; page_size?: number; program_id?: string; branch_id?: string; sub_branch_id?: string; admission_year_id?: string; semester_id?: string; section_id?: string; is_active?: boolean; search?: string }) =>
    api.get('/academic-groups', { params }),
  tree: (params?: { program_id?: string; branch_id?: string; sub_branch_id?: string; admission_year_id?: string; semester_id?: string }) =>
    api.get('/academic-groups/tree', { params }),
  create: (data: { program_id: string; branch_id?: string; sub_branch_id?: string; admission_year_id: string; semester_id: string; section_id?: string; name: string; description?: string }) =>
    api.post('/academic-groups', data),
  get: (id: string) => api.get(`/academic-groups/${id}`),
  update: (id: string, data: Partial<{ name: string; description: string; is_active: boolean }>) =>
    api.patch(`/academic-groups/${id}`, data),
  delete: (id: string) => api.delete(`/academic-groups/${id}`),
};

// Notices API
export const noticesApi = {
  list: (params?: { page?: number; page_size?: number; type?: string; status?: string; is_for_all_students?: boolean; academic_group_id?: string; created_by?: string; date_from?: string; date_to?: string; search?: string }) =>
    api.get('/notices', { params }),
  create: (data: { title: string; type: string; content: string; summary?: string; is_for_all_students: boolean; valid_from: string; valid_until?: string; action_deadline?: string; is_until_replaced?: boolean; academic_group_ids?: string[]; replaces_notice_id?: string }) =>
    api.post('/notices', data),
  upload: (file: File, onProgress?: (progress: number) => void) => {
    const formData = new FormData();
    formData.append('file', file);
    return api.post('/notices/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: onProgress ? (progressEvent) => {
        if (progressEvent.total) {
          onProgress(Math.round((progressEvent.loaded * 100) / progressEvent.total));
        }
      } : undefined,
    });
  },
  get: (id: string) => api.get(`/notices/${id}`),
  update: (id: string, data: Partial<{ title: string; type: string; content: string; summary: string; is_for_all_students: boolean; valid_from: string; valid_until: string; action_deadline: string; is_until_replaced: boolean; academic_group_ids: string[] }>) =>
    api.patch(`/notices/${id}`, data),
  publish: (id: string, data: { confirmed_type: string; confirmed_audience: string[]; confirmed_valid_from: string; confirmed_valid_until?: string; confirmed_action_deadline?: string; confirmed_is_until_replaced: boolean }) =>
    api.post(`/notices/${id}/publish`, data),
  extend: (id: string, data: { new_valid_until: string; reason: string }) =>
    api.post(`/notices/${id}/extend`, data),
  replace: (data: { original_notice_id: string; new_notice: { title: string; type: string; content: string; summary?: string; is_for_all_students: boolean; valid_from: string; valid_until?: string; action_deadline?: string; is_until_replaced?: boolean; academic_group_ids?: string[]; replaces_notice_id?: string }; replacement_reason: string }) =>
    api.post('/notices/replace', data),
  cancel: (id: string, data: { reason: string }) =>
    api.post(`/notices/${id}/cancel`, data),
  history: (id: string) => api.get(`/notices/${id}/history`),
  audiences: (id: string) => api.get(`/notices/${id}/audiences`),
  delete: (id: string) => api.delete(`/notices/${id}`),
};

// Student Profiles API
export const studentProfilesApi = {
  list: (params?: { page?: number; page_size?: number; status?: string; academic_group_id?: string; search?: string }) =>
    api.get('/student-profiles', { params }),
  create: (data: { academic_group_id: string; roll_number?: string; registration_number?: string }) =>
    api.post('/student-profiles', data),
  getMe: () => api.get('/student-profiles/me'),
  get: (id: string) => api.get(`/student-profiles/${id}`),
  update: (id: string, data: Partial<{ academic_group_id: string; roll_number: string; registration_number: string }>) =>
    api.patch(`/student-profiles/${id}`, data),
  approve: (id: string, data: { action: 'approve' | 'reject'; rejection_reason?: string }) =>
    api.post(`/student-profiles/${id}/approve`, data),
  delete: (id: string) => api.delete(`/student-profiles/${id}`),
};

// Staff Assignments API
export const staffAssignmentsApi = {
  list: (params?: { page?: number; page_size?: number; staff_id?: string; academic_group_id?: string; is_active?: boolean }) =>
    api.get('/staff-assignments', { params }),
  getMy: () => api.get('/staff-assignments/my'),
  create: (data: { staff_id: string; academic_group_id: string; can_publish?: boolean }) =>
    api.post('/staff-assignments', data),
  get: (id: string) => api.get(`/staff-assignments/${id}`),
  update: (id: string, data: Partial<{ can_publish: boolean; is_active: boolean }>) =>
    api.patch(`/staff-assignments/${id}`, data),
  delete: (id: string) => api.delete(`/staff-assignments/${id}`),
};

// Bookmarks API
export const bookmarksApi = {
  list: (params?: { page?: number; page_size?: number }) =>
    api.get('/bookmarks', { params }),
  create: (data: { notice_id: string; note?: string }) =>
    api.post('/bookmarks', data),
  delete: (noticeId: string) => api.delete(`/bookmarks/${noticeId}`),
};

// Folders API
export const foldersApi = {
  list: (params?: { page?: number; page_size?: number; parent_folder_id?: string }) =>
    api.get('/folders', { params }),
  tree: () => api.get('/folders/tree'),
  create: (data: { name: string; description?: string; color?: string; parent_folder_id?: string }) =>
    api.post('/folders', data),
  get: (id: string) => api.get(`/folders/${id}`),
  update: (id: string, data: Partial<{ name: string; description: string; color: string; parent_folder_id: string }>) =>
    api.patch(`/folders/${id}`, data),
  addNotice: (folderId: string, data: { notice_id: string }) =>
    api.post(`/folders/${folderId}/notices`, data),
  removeNotice: (folderId: string, noticeId: string) =>
    api.delete(`/folders/${folderId}/notices/${noticeId}`),
  delete: (id: string) => api.delete(`/folders/${id}`),
};

// Tags API
export const tagsApi = {
  list: (params?: { page?: number; page_size?: number }) =>
    api.get('/tags', { params }),
  create: (data: { name: string; color?: string }) =>
    api.post('/tags', data),
  get: (id: string) => api.get(`/tags/${id}`),
  update: (id: string, data: Partial<{ name: string; color: string }>) =>
    api.patch(`/tags/${id}`, data),
  addNotice: (tagId: string, data: { notice_id: string }) =>
    api.post(`/tags/${tagId}/notices`, data),
  removeNotice: (tagId: string, noticeId: string) =>
    api.delete(`/tags/${tagId}/notices/${noticeId}`),
  delete: (id: string) => api.delete(`/tags/${id}`),
};

// Search & RAG API
export const searchApi = {
  search: (data: { query: string; type?: string; date?: string; include_expired?: boolean; page?: number; page_size?: number }) =>
    api.post('/search', data),
  ask: (data: { query: string; type?: string; date?: string; include_expired?: boolean; page?: number; page_size?: number }) =>
    api.post('/search/ask', data),
  checkApplicability: (noticeId: string) => api.get(`/search/check/${noticeId}`),
};