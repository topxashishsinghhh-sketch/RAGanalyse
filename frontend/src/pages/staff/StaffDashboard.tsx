import { useAuth } from '../../context/AuthContext';
/** Staff dashboard for publishing notices */
import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { noticesApi, staffAssignmentsApi } from '../../services/api';
import { cn, formatDate, formatDateTime, getNoticeStatusLabel, getNoticeTypeLabel, truncate } from '../../utils/helpers';
import { NoticeListItem } from '../../types';
import { Plus, Eye, FileText, Calendar, Clock, Edit } from 'lucide-react';

const TABS = [
  { id: 'drafts', label: 'Drafts' },
  { id: 'published', label: 'Published' },
  { id: 'archived', label: 'Archived' },
] as const;

type TabId = typeof TABS[number]['id'];

export function StaffDashboard() {
  const [activeTab, setActiveTab] = useState<TabId>('drafts');
  const [showCreate, setShowCreate] = useState(false);
  const queryClient = useQueryClient();
  const { user } = useAuth();

  const { data: assignments } = useQuery({
    queryKey: ['staff-assignments'],
    queryFn: () => staffAssignmentsApi.getMy(),
  });

  const { data, isLoading } = useQuery({
    queryKey: ['staff-notices', activeTab, user?.id],
    queryFn: async () => {
      const statusMap: Record<TabId, string | undefined> = { drafts: undefined, published: 'active', archived: 'expired' };
      const response = await noticesApi.list({
        page: 1,
        page_size: 50,
        status: statusMap[activeTab],
        created_by: user?.id,
      });
      return response;
    },
  });

  const createMutation = useMutation({
    mutationFn: (data: any) => noticesApi.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['staff-notices'] });
      setShowCreate(false);
    },
  });

  if (isLoading) {
    return <div className="flex items-center justify-center h-64"><div className="animate-spin rounded-full h-10 w-10 border-4 border-primary-500 border-t-transparent" /></div>;
  }

  const notices = data?.items || [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">My Notices</h1>
          <p className="text-gray-500">Create and manage notices for your assigned groups</p>
        </div>
        <div className="flex gap-2">
          <button onClick={() => setShowCreate(true)} className="btn-primary">
            <Plus className="h-4 w-4 mr-2" />
            Create Notice
          </button>
        </div>
      </div>

      {/* Tabs */}
      <div className="card overflow-hidden">
        <div className="border-b border-gray-200">
          <nav className="flex -mb-px" aria-label="Notice tabs">
            {TABS.map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={cn(
                  'px-4 py-3 text-sm font-medium border-b-2 transition-colors',
                  activeTab === tab.id
                    ? 'border-primary-500 text-primary-600'
                    : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                )}
              >
                {tab.label}
              </button>
            ))}
          </nav>
        </div>

        <div className="divide-y divide-gray-100">
          {notices.length === 0 ? (
            <div className="p-12 text-center">
              <FileText className="h-12 w-12 text-gray-300 mx-auto mb-4" />
              <h3 className="text-lg font-medium text-gray-900 mb-1">No notices yet</h3>
              <p className="text-gray-500">Create your first notice to get started</p>
            </div>
          ) : (
            notices.map((notice: NoticeListItem) => (
              <StaffNoticeRow key={notice.id} notice={notice} />
            ))
          )}
        </div>
      </div>

      {/* Create Notice Modal */}
      {showCreate && (
        <CreateNoticeModal
          onClose={() => setShowCreate(false)}
          assignments={assignments || []}
          onSubmit={createMutation.mutate}
          isLoading={createMutation.isPending}
        />
      )}
    </div>
  );
}

function StaffNoticeRow({ notice }: { notice: NoticeListItem }) {
  const statusInfo = getNoticeStatusLabel(notice.status);
  const typeInfo = getNoticeTypeLabel(notice.type);

  return (
    <div className="p-4 hover:bg-gray-50">
      <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4">
        <div className="flex-1 min-w-0">
          <div className="flex items-start gap-3">
            <h3 className="font-medium text-gray-900 truncate">{notice.title}</h3>
            <div className="flex items-center gap-1.5 flex-wrap">
              <span className={cn('badge', typeInfo.class)}>{typeInfo.label}</span>
              <span className={cn('badge', statusInfo.class)}>{statusInfo.label}</span>
              {notice.is_for_all_students && <span className="badge badge-gray">For All</span>}
            </div>
          </div>
          {notice.summary && <p className="mt-1 text-sm text-gray-500 line-clamp-2">{truncate(notice.summary, 200)}</p>}
          <div className="mt-2 flex flex-wrap items-center gap-4 text-xs text-gray-500">
            <span className="flex items-center gap-1"><Calendar className="h-3.5 w-3.5" /> Valid: {formatDate(notice.valid_from)} {notice.valid_until ? `→ ${formatDate(notice.valid_until)}` : 'until replaced'}</span>
            {notice.action_deadline && <span className="flex items-center gap-1 text-orange-600"><Clock className="h-3.5 w-3.5" /> Deadline: {formatDateTime(notice.action_deadline)}</span>}
            <span className="flex items-center gap-1"><Clock className="h-3.5 w-3.5" /> Posted: {formatDateTime(notice.posted_at)}</span>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <a href={`/notices/${notice.id}`} className="btn-secondary text-sm"><Eye className="h-4 w-4 mr-1" /> View</a>
          <button className="btn-ghost text-sm"><Edit className="h-4 w-4" /></button>
        </div>
      </div>
    </div>
  );
}

function CreateNoticeModal({ onClose, assignments, onSubmit, isLoading }: { onClose: () => void; assignments: any[]; onSubmit: (data: any) => void; isLoading: boolean }) {
  const [formData, setFormData] = useState<{
    title: string;
    type: 'policy' | 'rule' | 'circular' | 'exam' | 'event' | 'update';
    content: string;
    summary: string;
    is_for_all_students: boolean;
    valid_from: string;
    valid_until: string;
    action_deadline: string;
    is_until_replaced: boolean;
    academic_group_ids: string[];
  }>({
    title: '',
    type: 'circular',
    content: '',
    summary: '',
    is_for_all_students: false,
    valid_from: new Date().toISOString().slice(0, 16),
    valid_until: '',
    action_deadline: '',
    is_until_replaced: false,
    academic_group_ids: [] as string[],
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSubmit(formData);
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
      <div className="bg-white rounded-xl shadow-xl max-w-3xl w-full max-h-[90vh] overflow-y-auto">
        <div className="p-6 border-b border-gray-200 flex items-center justify-between">
          <h2 className="text-xl font-bold">Create Notice</h2>
          <button onClick={onClose} className="text-gray-500 hover:text-gray-700">✕</button>
        </div>
        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          <div>
            <label className="label">Title *</label>
            <input value={formData.title} onChange={e => setFormData({...formData, title: e.target.value})} className="input" required />
          </div>
          <div>
            <label className="label">Type *</label>
            <select value={formData.type} onChange={e => setFormData({...formData, type: e.target.value as 'policy' | 'rule' | 'circular' | 'exam' | 'event' | 'update'})} className="input" required>
              <option value="policy">Policy</option>
              <option value="rule">Rule</option>
              <option value="circular">Circular</option>
              <option value="exam">Exam</option>
              <option value="event">Event</option>
              <option value="update">Update</option>
            </select>
          </div>
          <div>
            <label className="label">Content *</label>
            <textarea value={formData.content} onChange={e => setFormData({...formData, content: e.target.value})} className="input min-h-[200px]" required />
          </div>
          <div>
            <label className="label">Summary</label>
            <textarea value={formData.summary} onChange={e => setFormData({...formData, summary: e.target.value})} className="input" rows={3} />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="label">Valid From *</label>
              <input type="datetime-local" value={formData.valid_from} onChange={e => setFormData({...formData, valid_from: e.target.value})} className="input" required />
            </div>
            <div>
              <label className="label">Valid Until</label>
              <input type="datetime-local" value={formData.valid_until} onChange={e => setFormData({...formData, valid_until: e.target.value})} className="input" />
            </div>
          </div>
          <div>
            <label className="label">Action Deadline</label>
            <input type="datetime-local" value={formData.action_deadline} onChange={e => setFormData({...formData, action_deadline: e.target.value})} className="input" />
          </div>
          <div className="flex items-center gap-2">
            <input type="checkbox" id="allStudents" checked={formData.is_for_all_students} onChange={e => setFormData({...formData, is_for_all_students: e.target.checked, academic_group_ids: e.target.checked ? [] : formData.academic_group_ids})} />
            <label htmlFor="allStudents">For All Students</label>
          </div>
          {!formData.is_for_all_students && assignments.length > 0 && (
            <div>
              <label className="label">Target Groups</label>
              <div className="space-y-2 max-h-60 overflow-y-auto border border-gray-200 rounded-lg p-2">
                {assignments.map((a: any) => (
                  <label key={a.academic_group_id} className="flex items-center gap-2 cursor-pointer">
                    <input type="checkbox" checked={formData.academic_group_ids.includes(a.academic_group_id)} onChange={e => setFormData({...formData, academic_group_ids: e.target.checked ? [...formData.academic_group_ids, a.academic_group_id] : formData.academic_group_ids.filter((id: string) => id !== a.academic_group_id)})} />
                    <span className="text-sm">{a.academic_group?.name || a.academic_group_id}</span>
                  </label>
                ))}
              </div>
            </div>
          )}
          <div className="flex justify-end gap-3 pt-4 border-t border-gray-200">
            <button type="button" onClick={onClose} className="btn-secondary" disabled={isLoading}>Cancel</button>
            <button type="submit" className="btn-primary" disabled={isLoading}>{isLoading ? 'Creating...' : 'Save as Draft'}</button>
          </div>
        </form>
      </div>
    </div>
  );
}