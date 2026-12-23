/** Shared type definitions for the PolicyTime frontend. */

export type Role = 'admin' | 'teacher' | 'student' | 'parent';

export type NoticeType =
  | 'policy'
  | 'rule'
  | 'circular'
  | 'exam'
  | 'event'
  | 'update'
  | 'news';

export type NoticeStatus =
  | 'draft'
  | 'scheduled'
  | 'active'
  | 'expired'
  | 'archived'
  | 'replaced'
  | 'cancelled';

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: Role;
  is_active: boolean;
  is_verified: boolean;
  created_at: string;
}

export interface UserUpdate {
  email?: string;
  full_name?: string;
  role?: Role;
  is_active?: boolean;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: User;
}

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

export interface NoticeUpdateInput extends Partial<Omit<Notice, 'id' | 'posted_at' | 'version' | 'change_kind' | 'pdf_file' | 'created_by'>> {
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

export interface Course {
  id: number;
  name: string;
  code: string;
  description: string | null;
  is_active: boolean;
}

export interface Specialization {
  id: number;
  course_id: number;
  name: string;
  code: string;
  is_active: boolean;
}

export interface SubSpecialization {
  id: number;
  specialization_id: number;
  name: string;
  code: string;
  is_active: boolean;
}

export interface AdmissionBatch {
  id: number;
  sub_specialization_id: number;
  name: string;
  year: number;
  is_active: boolean;
}

export interface Year {
  id: number;
  admission_batch_id: number;
  name: string;
  is_active: boolean;
}

export interface Semester {
  id: number;
  year_id: number;
  name: string;
  is_active: boolean;
}

export interface Section {
  id: number;
  semester_id: number;
  name: string;
  is_active: boolean;
}

export interface SubjectGroup {
  id: number;
  name: string;
  description: string | null;
}

export interface Subject {
  id: number;
  course_id: number;
  group_id: number | null;
  name: string;
  code: string;
  subject_type: string;
  is_active: boolean;
}