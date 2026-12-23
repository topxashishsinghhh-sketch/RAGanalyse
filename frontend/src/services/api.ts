/** API client for the PolicyTime backend (Phase 3 surface). */
import axios, { AxiosError, InternalAxiosRequestConfig } from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || '/api/v1';

export const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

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

api.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => {
    if (error.response?.status === 401) {
      const requestUrl = error.config?.url ?? '';
      const isLoginRequest = requestUrl.includes('/auth/login');
      if (!isLoginRequest) {
        localStorage.removeItem('access_token');
        localStorage.removeItem('user');
        if (window.location.pathname !== '/login') {
          window.location.href = '/login';
        }
      }
    }
    return Promise.reject(error);
  }
);

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: Role;
  is_active: boolean;
  is_verified: boolean;
  created_at: string;
}

export type Role = 'admin' | 'teacher' | 'student' | 'parent';

export interface UserCreate {
  email: string;
  password: string;
  full_name: string;
  role: Role;
}

export interface UserUpdate {
  email?: string;
  full_name?: string;
  role?: Role;
  is_active?: boolean;
}

export const authApi = {
  login: (email: string, password: string) => {
    const form = new URLSearchParams();
    form.append('username', email);
    form.append('password', password);
    return api.post<TokenResponse>('/auth/login', form, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    });
  },
  me: () => api.get<User>('/auth/me'),
  changePassword: (old_password: string, new_password: string) =>
    api.post('/auth/change-password', { old_password, new_password }),
};

export const usersApi = {
  list: () => api.get<User[]>('/users'),
  create: (data: UserCreate) => api.post<User>('/users', data),
  get: (id: number) => api.get<User>(`/users/${id}`),
  update: (id: number, data: UserUpdate) => api.patch<User>(`/users/${id}`, data),
  remove: (id: number) => api.delete<void>(`/users/${id}`),
  resetPassword: (id: number, new_password: string) =>
    api.post(`/users/${id}/reset-password`, { new_password }),
};

/* ------------------------------------------------------------------ */
/* College structure (flat CRUD resources)                              */
/* ------------------------------------------------------------------ */

export interface Course {
  id: number;
  name: string;
  code: string;
  description: string | null;
  is_active: boolean;
}
export interface CourseCreate {
  name: string;
  code: string;
  description?: string | null;
  is_active?: boolean;
}
export interface CourseUpdate extends Partial<Omit<CourseCreate, 'is_active'>> {
  is_active?: boolean;
}

export interface Specialization {
  id: number;
  course_id: number;
  name: string;
  code: string;
  is_active: boolean;
}
export interface SpecializationCreate {
  course_id: number;
  name: string;
  code: string;
  is_active?: boolean;
}
export interface SpecializationUpdate extends Partial<Omit<SpecializationCreate, 'course_id'>> {
  course_id?: number;
}

export interface SubSpecialization {
  id: number;
  specialization_id: number;
  name: string;
  code: string;
  is_active: boolean;
}
export interface SubSpecializationCreate {
  specialization_id: number;
  name: string;
  code: string;
  is_active?: boolean;
}
export interface SubSpecializationUpdate
  extends Partial<Omit<SubSpecializationCreate, 'specialization_id'>> {
  specialization_id?: number;
}

export interface AdmissionBatch {
  id: number;
  sub_specialization_id: number;
  name: string;
  year: number;
  is_active: boolean;
}
export interface AdmissionBatchCreate {
  sub_specialization_id: number;
  name: string;
  year: number;
  is_active?: boolean;
}
export interface AdmissionBatchUpdate
  extends Partial<Omit<AdmissionBatchCreate, 'sub_specialization_id'>> {
  sub_specialization_id?: number;
}

export interface Year {
  id: number;
  admission_batch_id: number;
  name: string;
  is_active: boolean;
}
export interface YearCreate {
  admission_batch_id: number;
  name: string;
  is_active?: boolean;
}
export interface YearUpdate extends Partial<Omit<YearCreate, 'admission_batch_id'>> {
  admission_batch_id?: number;
}

export interface Semester {
  id: number;
  year_id: number;
  name: string;
  is_active: boolean;
}
export interface SemesterCreate {
  year_id: number;
  name: string;
  is_active?: boolean;
}
export interface SemesterUpdate extends Partial<Omit<SemesterCreate, 'year_id'>> {
  year_id?: number;
}

export interface Section {
  id: number;
  semester_id: number;
  name: string;
  is_active: boolean;
}
export interface SectionCreate {
  semester_id: number;
  name: string;
  is_active?: boolean;
}
export interface SectionUpdate extends Partial<Omit<SectionCreate, 'semester_id'>> {
  semester_id?: number;
}

export interface SubjectGroup {
  id: number;
  name: string;
  description: string | null;
}
export interface SubjectGroupCreate {
  name: string;
  description?: string | null;
}
export interface SubjectGroupUpdate extends Partial<SubjectGroupCreate> {}

export interface Subject {
  id: number;
  course_id: number;
  group_id: number | null;
  name: string;
  code: string;
  subject_type: string;
  is_active: boolean;
}
export interface SubjectCreate {
  course_id: number;
  name: string;
  code: string;
  subject_type: string;
  group_id?: number | null;
  is_active?: boolean;
}
export interface SubjectUpdate
  extends Partial<Omit<SubjectCreate, 'course_id'>> {
  course_id?: number;
}

function structureCrud<T extends { id: number }, C, U>(path: string) {
  return {
    list: () => api.get<T[]>(`/college-structure${path}`),
    create: (data: C) => api.post<T>(`/college-structure${path}`, data),
    update: (id: number, data: U) => api.patch<T>(`/college-structure${path}/${id}`, data),
    remove: (id: number) => api.delete<void>(`/college-structure${path}/${id}`),
  };
}

export const coursesApi = structureCrud<Course, CourseCreate, CourseUpdate>('/courses');
export const specializationsApi = structureCrud<
  Specialization,
  SpecializationCreate,
  SpecializationUpdate
>('/specializations');
export const subSpecializationsApi = structureCrud<
  SubSpecialization,
  SubSpecializationCreate,
  SubSpecializationUpdate
>('/sub-specializations');
export const admissionBatchesApi = structureCrud<
  AdmissionBatch,
  AdmissionBatchCreate,
  AdmissionBatchUpdate
>('/admission-batches');
export const yearsApi = structureCrud<Year, YearCreate, YearUpdate>('/years');
export const semestersApi = structureCrud<Semester, SemesterCreate, SemesterUpdate>('/semesters');
export const sectionsApi = structureCrud<Section, SectionCreate, SectionUpdate>('/sections');
export const subjectGroupsApi = structureCrud<
  SubjectGroup,
  SubjectGroupCreate,
  SubjectGroupUpdate
>('/subject-groups');
export const subjectsApi = structureCrud<Subject, SubjectCreate, SubjectUpdate>('/subjects');

/* ------------------------------------------------------------------ */
/* Notices                                                             */
/* ------------------------------------------------------------------ */

export type NoticeType =
  | 'policy'
  | 'rule'
  | 'circular'
  | 'exam'
  | 'event'
  | 'update'
  | 'news';

export interface Notice {
  id: number;
  title: string;
  type: string;
  content: string;
  summary: string | null;
  audience: string;
  target_level: string | null;
  target_id: number | null;
  posted_at: string;
  start_at: string | null;
  end_at: string | null;
  deadline: string | null;
  status: string;
  version: number;
  change_kind: string;
  pdf_file: string | null;
  created_by: number | null;
}

export interface NoticeInput {
  title: string;
  type: NoticeType | string;
  content: string;
  summary?: string | null;
  audience: string;
  target_level?: string | null;
  target_id?: number | null;
  start_at?: string | null;
  end_at?: string | null;
  deadline?: string | null;
  change_kind?: string;
}

export interface NoticeUpdateInput extends Partial<NoticeInput> {
  change_kind?: string;
}

export interface RecipientCounts {
  students: number;
  parents: number;
  teachers: number;
  admins: number;
}

export interface RecipientSamples {
  students: string[];
  parents: string[];
  teachers: string[];
}

export interface NoticePreview {
  recipients: {
    counts: RecipientCounts;
    samples: RecipientSamples;
  };
  computed_status: string;
  start_at: string | null;
  end_at: string | null;
  deadline: string | null;
}

export interface PreviewInput {
  title: string;
  type: string;
  audience: string;
  target_level?: string | null;
  target_id?: number | null;
  start_at?: string | null;
  end_at?: string | null;
  deadline?: string | null;
}

export const noticesApi = {
  list: (includeUpcoming = true) =>
    api.get<Notice[]>('/notices', { params: { include_upcoming: includeUpcoming } }),
  get: (id: number) => api.get<Notice>(`/notices/${id}`),
  create: (data: NoticeInput) => api.post<Notice>('/notices', data),
  update: (id: number, data: NoticeUpdateInput) => api.patch<Notice>(`/notices/${id}`, data),
  withdraw: (id: number) => api.post<Notice>(`/notices/${id}/withdraw`),
  publish: (id: number) => api.post<Notice>(`/notices/${id}/publish`),
  preview: (data: PreviewInput) => api.post<NoticePreview>('/notices/preview', data),
  upload: (formData: FormData) =>
    api.post<Notice>('/notices/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }),
  fileUrl: (id: number) => `${API_BASE_URL}/notices/${id}/file`,
};