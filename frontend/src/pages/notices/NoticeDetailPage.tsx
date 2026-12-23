/** Notice detail: read, download, publish, withdraw and create a new version. */
import { useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import toast from 'react-hot-toast';
import { api, noticesApi } from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import { cn, formatDate, formatDateTime, getNoticeStatusLabel, getNoticeTypeLabel } from '../../utils/helpers';
import { NoticeUpdateInput } from '../../types';
import {
  ArrowLeft,
  Download,
  Edit,
  Trash2,
  Eye,
  FileText,
  AlertCircle,
} from 'lucide-react';

const EMPTY_EDIT: NoticeUpdateInput = {
  title: '',
  type: 'circular',
  content: '',
  summary: '',
  audience: 'students',
  target_level: 'college',
  target_id: null,
  start_at: null,
  end_at: null,
  deadline: null,
};

export function NoticeDetailPage() {
  const { id } = useParams<{ id: string }>();
  const queryClient = useQueryClient();
  const { user } = useAuth();
  const noticeId = Number(id);
  const [editing, setEditing] = useState(false);
  const [editForm, setEditForm] = useState<NoticeUpdateInput>(EMPTY_EDIT);

  const { data: notice, isLoading, error } = useQuery({
    queryKey: ['notice', noticeId],
    queryFn: () => noticesApi.get(noticeId).then((response) => response.data),
    enabled: Number.isFinite(noticeId) && noticeId > 0,
  });

  const updateMutation = useMutation({
    mutationFn: (payload: NoticeUpdateInput) => noticesApi.update(noticeId, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['notice', noticeId] });
      setEditing(false);
      toast.success('New version published');
    },
    onError: (err: unknown) => toast.error(err instanceof Error ? err.message : 'Failed to update'),
  });

  const publishMutation = useMutation({
    mutationFn: () => noticesApi.publish(noticeId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['notice', noticeId] });
      toast.success('Notice published');
    },
    onError: (err: unknown) => toast.error(err instanceof Error ? err.message : 'Failed to publish'),
  });

  const withdrawMutation = useMutation({
    mutationFn: () => noticesApi.withdraw(noticeId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['notice', noticeId] });
      toast.success('Notice withdrawn');
    },
    onError: (err: unknown) => toast.error(err instanceof Error ? err.message : 'Failed to withdraw'),
  });

  const canManage = user?.role === 'admin' || notice?.created_by === user?.id;

  const handleDownload = async () => {
    if (!notice?.pdf_file) return;
    try {
      const token = localStorage.getItem('access_token');
      const response = await api.get(`/notices/${noticeId}/file`, {
        responseType: 'blob',
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      const url = URL.createObjectURL(new Blob([response.data]));
      const anchor = document.createElement('a');
      anchor.href = url;
      anchor.download = notice.pdf_file;
      anchor.click();
      URL.revokeObjectURL(url);
      toast.success('PDF downloaded');
    } catch {
      toast.error('Failed to download PDF');
    }
  };

  const startEdit = () => {
    if (!notice) return;
    setEditForm({
      title: notice.title,
      type: notice.type,
      content: notice.content,
      summary: notice.summary ?? '',
      audience: notice.audience,
      target_level: notice.target_level,
      target_id: notice.target_id,
      start_at: notice.start_at,
      end_at: notice.end_at,
      deadline: notice.deadline,
    });
    setEditing(true);
  };

  const handleUpdate = (e: React.FormEvent) => {
    e.preventDefault();
    if (!editForm.title?.trim() || !editForm.content?.trim()) {
      toast.error('Title and content are required');
      return;
    }
    updateMutation.mutate({
      ...editForm,
      summary: editForm.summary || null,
      target_id: editForm.target_id ? Number(editForm.target_id) : null,
      start_at: editForm.start_at || null,
      end_at: editForm.end_at || null,
      deadline: editForm.deadline || null,
    });
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-10 w-10 border-4 border-primary-500 border-t-transparent" />
      </div>
    );
  }

  if (error || !notice) {
    return (
      <div className="card p-8 text-center">
        <AlertCircle className="h-12 w-12 text-red-500 mx-auto mb-4" />
        <h3 className="text-lg font-medium text-gray-900 mb-2">Notice not found</h3>
        <p className="text-gray-500 mb-4">It may have been withdrawn or you may not have access.</p>
        <Link to="/staff/dashboard" className="btn-primary">
          Back to notices
        </Link>
      </div>
    );
  }

  const status = getNoticeStatusLabel(notice.status);
  const type = getNoticeTypeLabel(notice.type);

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <div className="flex items-start justify-between gap-4">
        <Link to="/staff/dashboard" className="inline-flex items-center gap-1 text-sm text-primary-600 hover:text-primary-500">
          <ArrowLeft className="h-4 w-4" />
          Back
        </Link>
        <div className="flex items-center gap-2">
          {canManage && notice.status === 'draft' && (
            <button
              onClick={() => publishMutation.mutate()}
              disabled={publishMutation.isPending}
              className="btn-secondary text-sm"
            >
              <Eye className="h-4 w-4 mr-1" />
              {publishMutation.isPending ? 'Publishing...' : 'Publish'}
            </button>
          )}
          {canManage && (
            <button onClick={startEdit} className="btn-secondary text-sm">
              <Edit className="h-4 w-4 mr-1" />
              New version
            </button>
          )}
          {canManage && notice.status !== 'cancelled' && (
            <button
              onClick={() => {
                if (window.confirm('Withdraw this notice? It will no longer be visible.')) {
                  withdrawMutation.mutate();
                }
              }}
              disabled={withdrawMutation.isPending}
              className="btn-ghost text-sm text-red-600 disabled:opacity-50"
            >
              <Trash2 className="h-4 w-4 mr-1" />
              Withdraw
            </button>
          )}
        </div>
      </div>

      <div>
        <div className="flex items-center gap-2 flex-wrap mb-2">
          <span className={cn('badge', type.class)}>{type.label}</span>
          <span className={cn('badge', status.class)}>{status.label}</span>
          <span className="badge badge-gray">Version {notice.version}</span>
          <span className="badge badge-gray">{notice.change_kind}</span>
        </div>
        <h1 className="text-2xl font-bold text-gray-900">{notice.title}</h1>
        {notice.summary && <p className="mt-2 text-gray-600">{notice.summary}</p>}
      </div>

      <div className="card p-4 bg-gray-50">
        <dl className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 text-sm">
          <div>
            <dt className="text-gray-500">Posted</dt>
            <dd className="font-medium">{formatDateTime(notice.posted_at)}</dd>
          </div>
          <div>
            <dt className="text-gray-500">Valid from</dt>
            <dd className="font-medium">{notice.start_at ? formatDate(notice.start_at) : 'Immediately'}</dd>
          </div>
          <div>
            <dt className="text-gray-500">Valid until</dt>
            <dd className="font-medium">{notice.end_at ? formatDate(notice.end_at) : 'Ongoing'}</dd>
          </div>
          <div>
            <dt className="text-gray-500">Action deadline</dt>
            <dd className="font-medium">{notice.deadline ? formatDateTime(notice.deadline) : 'None'}</dd>
          </div>
        </dl>
        <div className="mt-3 flex flex-wrap gap-4 text-sm text-gray-600">
          <span>
            Audience: <span className="font-medium">{notice.audience}</span>
          </span>
          <span>
            Target:{' '}
            <span className="font-medium">
              {notice.target_level ?? 'college'}
              {notice.target_id ? ` (#${notice.target_id})` : ''}
            </span>
          </span>
        </div>
      </div>

      <div className="card p-6 prose prose-gray max-w-none">
        <div className="whitespace-pre-wrap">{notice.content}</div>
      </div>

      <div className="card p-4 flex flex-wrap items-center gap-4">
        <FileText className="h-6 w-6 text-primary-600" />
        <div className="flex-1">
          <p className="font-medium text-gray-900">
            {notice.pdf_file ? 'Attached PDF' : 'Text notice'}
          </p>
          <p className="text-sm text-gray-500">
            {notice.pdf_file ? 'Download the original PDF' : 'Content is stored as text'}
          </p>
        </div>
        {notice.pdf_file ? (
          <button onClick={handleDownload} className="btn-secondary text-sm">
            <Download className="h-4 w-4 mr-1" />
            Download PDF
          </button>
        ) : (
          <span className="text-sm text-gray-500">No PDF</span>
        )}
      </div>

      {editing && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="bg-white rounded-xl shadow-xl max-w-3xl w-full max-h-[90vh] overflow-y-auto">
            <div className="p-6 border-b border-gray-200 flex items-center justify-between">
              <h2 className="text-xl font-bold">New Version</h2>
              <button onClick={() => setEditing(false)} className="text-gray-500 hover:text-gray-700">
                ✕
              </button>
            </div>
            <form onSubmit={handleUpdate} className="p-6 space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="label">Title *</label>
                  <input
                    value={editForm.title ?? ''}
                    onChange={(e) => setEditForm({ ...editForm, title: e.target.value })}
                    className="input"
                    required
                  />
                </div>
                <div>
                  <label className="label">Type</label>
                  <select
                    value={editForm.type ?? 'circular'}
                    onChange={(e) => setEditForm({ ...editForm, type: e.target.value })}
                    className="input"
                  >
                    <option value="policy">Policy</option>
                    <option value="rule">Rule</option>
                    <option value="circular">Circular</option>
                    <option value="exam">Exam</option>
                    <option value="event">Event</option>
                    <option value="update">Update</option>
                    <option value="news">News</option>
                  </select>
                </div>
              </div>
              <div>
                <label className="label">Content *</label>
                <textarea
                  value={editForm.content ?? ''}
                  onChange={(e) => setEditForm({ ...editForm, content: e.target.value })}
                  className="input min-h-[200px]"
                  required
                />
              </div>
              <div>
                <label className="label">Summary</label>
                <textarea
                  value={editForm.summary ?? ''}
                  onChange={(e) => setEditForm({ ...editForm, summary: e.target.value })}
                  className="input"
                  rows={2}
                />
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                <div>
                  <label className="label">Audience</label>
                  <input
                    value={editForm.audience ?? ''}
                    onChange={(e) => setEditForm({ ...editForm, audience: e.target.value })}
                    className="input"
                  />
                </div>
                <div>
                  <label className="label">Target level</label>
                  <select
                    value={editForm.target_level ?? 'college'}
                    onChange={(e) => setEditForm({ ...editForm, target_level: e.target.value })}
                    className="input"
                  >
                    <option value="college">Whole college</option>
                    <option value="course">Course</option>
                    <option value="specialization">Specialization</option>
                    <option value="sub_specialization">Sub-specialization</option>
                    <option value="admission_batch">Admission batch</option>
                    <option value="year">Year</option>
                    <option value="semester">Semester</option>
                    <option value="section">Section</option>
                    <option value="subject">Subject</option>
                  </select>
                </div>
                <div>
                  <label className="label">Target ID</label>
                  <input
                    type="number"
                    min={1}
                    value={editForm.target_id ?? ''}
                    onChange={(e) =>
                      setEditForm({ ...editForm, target_id: e.target.value ? Number(e.target.value) : null })
                    }
                    className="input"
                  />
                </div>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                <div>
                  <label className="label">Valid from</label>
                  <input
                    type="datetime-local"
                    value={toLocalInput(editForm.start_at)}
                    onChange={(e) => setEditForm({ ...editForm, start_at: e.target.value || null })}
                    className="input"
                  />
                </div>
                <div>
                  <label className="label">Valid until</label>
                  <input
                    type="datetime-local"
                    value={toLocalInput(editForm.end_at)}
                    onChange={(e) => setEditForm({ ...editForm, end_at: e.target.value || null })}
                    className="input"
                  />
                </div>
                <div>
                  <label className="label">Deadline</label>
                  <input
                    type="datetime-local"
                    value={toLocalInput(editForm.deadline)}
                    onChange={(e) => setEditForm({ ...editForm, deadline: e.target.value || null })}
                    className="input"
                  />
                </div>
              </div>
              <div className="flex justify-end gap-3 pt-4 border-t border-gray-200">
                <button type="button" onClick={() => setEditing(false)} className="btn-secondary">
                  Cancel
                </button>
                <button type="submit" className="btn-primary" disabled={updateMutation.isPending}>
                  {updateMutation.isPending ? 'Saving...' : 'Publish new version'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

function toLocalInput(value: string | null | undefined): string {
  if (!value) return '';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return '';
  const offset = date.getTimezoneOffset();
  date.setMinutes(date.getMinutes() - offset);
  return date.toISOString().slice(0, 16);
}