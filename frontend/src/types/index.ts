/** Type definitions for PolicyTime frontend */

export type Role = 'admin' | 'teacher' | 'student';

export type NoticeType = 'policy' | 'rule' | 'circular' | 'exam' | 'event' | 'update';

export type NoticeStatus = 'scheduled' | 'active' | 'expired' | 'replaced' | 'cancelled';

export type ProfileStatus = 'pending' | 'approved' | 'rejected' | 'change_requested';

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: Role;
  is_active: boolean;
  is_verified: boolean;
  created_at: string;
  updated_at: string;
  last_login_at: string | null;
}

export interface Program {
  id: string;
  code: string;
  name: string;
  description: string | null;
  has_branches: boolean;
  has_sub_branches: boolean;
  is_active: boolean;
  display_order: number;
  created_at: string;
  updated_at: string;
}

export interface Branch {
  id: string;
  program_id: string;
  code: string;
  name: string;
  description: string | null;
  has_sub_branches: boolean;
  is_active: boolean;
  display_order: number;
  created_at: string;
  updated_at: string;
}

export interface SubBranch {
  id: string;
  branch_id: string;
  code: string;
  name: string;
  description: string | null;
  is_active: boolean;
  display_order: number;
  created_at: string;
  updated_at: string;
}

export interface AdmissionYear {
  id: string;
  program_id: string;
  branch_id: string | null;
  sub_branch_id: string | null;
  year: number;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface Semester {
  id: string;
  admission_year_id: string;
  number: number;
  name: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface Section {
  id: string;
  semester_id: string;
  name: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface AcademicGroup {
  id: string;
  program_id: string;
  branch_id: string | null;
  sub_branch_id: string | null;
  admission_year_id: string;
  semester_id: string;
  section_id: string | null;
  name: string;
  description: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface AcademicGroupTree {
  program_id: string;
  program_code: string;
  program_name: string;
  program_has_branches: boolean;
  program_has_sub_branches: boolean;
  branch_id: string | null;
  branch_code: string | null;
  branch_name: string | null;
  branch_has_sub_branches: boolean | null;
  sub_branch_id: string | null;
  sub_branch_code: string | null;
  sub_branch_name: string | null;
  admission_year_id: string;
  admission_year: number;
  semester_id: string;
  semester_number: number;
  semester_name: string | null;
  section_id: string | null;
  section_name: string | null;
  academic_group_id: string;
  academic_group_name: string;
  student_count: number;
  staff_count: number;
}

export interface Notice {
  id: string;
  title: string;
  type: NoticeType;
  content: string;
  summary: string | null;
  source_file_path: string | null;
  source_file_name: string | null;
  page_count: number | null;
  is_for_all_students: boolean;
  posted_at: string;
  valid_from: string;
  valid_until: string | null;
  action_deadline: string | null;
  is_until_replaced: boolean;
  status: NoticeStatus;
  replaces_notice_id: string | null;
  replaced_by_notice_id: string | null;
  cancelled_at: string | null;
  cancellation_reason: string | null;
  created_by: string;
  updated_by: string | null;
  created_at: string;
  updated_at: string;
  published_at: string | null;
  audiences: NoticeAudience[];
}

export interface NoticeListItem {
  id: string;
  title: string;
  type: NoticeType;
  summary: string | null;
  is_for_all_students: boolean;
  posted_at: string;
  valid_from: string;
  valid_until: string | null;
  action_deadline: string | null;
  status: NoticeStatus;
  created_at: string;
  published_at: string | null;
}

export interface NoticeAudience {
  id: string;
  notice_id: string;
  academic_group_id: string;
  created_at: string;
  academic_group?: AcademicGroup;
}

export interface NoticeHistory {
  id: string;
  notice_id: string;
  changed_by: string;
  field_name: string;
  old_value: string | null;
  new_value: string | null;
  change_type: string;
  description: string | null;
  created_at: string;
}

export interface StudentProfile {
  id: string;
  user_id: string;
  academic_group_id: string;
  status: ProfileStatus;
  roll_number: string | null;
  registration_number: string | null;
  approved_by: string | null;
  approved_at: string | null;
  rejection_reason: string | null;
  created_at: string;
  updated_at: string;
  academic_group?: AcademicGroup;
}

export interface StaffAssignment {
  id: string;
  staff_id: string;
  academic_group_id: string;
  assigned_by: string;
  can_publish: boolean;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface Bookmark {
  id: string;
  user_id: string;
  notice_id: string;
  note: string | null;
  created_at: string;
  notice?: NoticeListItem;
}

export interface Folder {
  id: string;
  user_id: string;
  name: string;
  description: string | null;
  color: string;
  parent_folder_id: string | null;
  created_at: string;
  updated_at: string;
  sub_folders: Folder[];
  notices: NoticeListItem[];
  notice_count: number;
}

export interface Tag {
  id: string;
  user_id: string;
  name: string;
  color: string;
  created_at: string;
  notice_count: number;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  has_next: boolean;
  has_prev: boolean;
}

export interface NoticeSearchResult {
  notice: NoticeListItem;
  relevance_score: number;
  matched_chunks: string[];
}

export interface NoticeCitation {
  notice_id: string;
  notice_title: string;
  notice_type: NoticeType;
  clause: string;
  page_number: number | null;
  chunk_index: number;
  valid_from: string;
  valid_until: string | null;
  relevance_score: number;
  source_number: number;
  file_name: string | null;
  similarity: number;
}

export interface NoticeCitedAnswer {
  pipeline: { searchable_notices?: number; chunks_retrieved?: number; passages_used?: number; model?: string | null; error?: string | null; answered?: boolean };
  answer: string;
  citations: NoticeCitation[];
  confidence: number;
  query_date: string;
  filters_applied: Record<string, unknown>;
  not_found: boolean;
}

export interface ApplicabilityCheck {
  applies: boolean;
  reason: string;
  notice: {
    id: string;
    title: string;
    type: NoticeType;
    valid_from: string;
    valid_until: string | null;
    is_until_replaced: boolean;
    status: NoticeStatus;
  };
}