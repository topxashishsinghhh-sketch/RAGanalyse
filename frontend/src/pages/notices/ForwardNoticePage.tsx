/** Forward notice page for teachers */
import { useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { noticesApi, academicGroupsApi } from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import { formatDate } from '../../utils/helpers';
import { ArrowLeft, Send, AlertCircle, Calendar, FileText } from 'lucide-react';
import toast from 'react-hot-toast';

interface FormData {
  note: string;
  academic_group_ids: string[];
  task_due_date: string;
}

const initialFormData: FormData = {
  note: '',
  academic_group_ids: [],
  task_due_date: '',
};

export function ForwardNoticePage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const [formData, setFormData] = useState<FormData>(initialFormData);
  const [error, setError] = useState<string | null>(null);

  const { data: notice, isLoading: noticeLoading } = useQuery({
    queryKey: ['notice', id],
    queryFn: () => noticesApi.get(id!),
    enabled: !!id,
  });

  const { data: allGroups } = useQuery({
    queryKey: ['all-academic-groups'],
    queryFn: () => academicGroupsApi.list({ page_size: 500, is_active: true }),
  });

  const { data: assignments } = useQuery({
    queryKey: ['staff-assignments'],
    queryFn: () => academicGroupsApi.list({ page_size: 500, is_active: true }),
  });

  const allowedGroups = user?.role === 'admin'
    ? []
    : (assignments?.items?.map((a: any) => a.academic_group_id) || []);

  const availableGroups = (allGroups?.items || []).filter((g: any) => {
    if (user?.role === 'admin') return true;
    return allowedGroups.includes(g.id);
  });

  const forwardMutation = useMutation({
    mutationFn: (data: { original_notice_id: string; note: string; academic_group_ids: string[]; task_due_date?: string }) =>
      noticesApi.forward(id!, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['notice', id] });
      toast.success('Notice forwarded successfully');
      setFormData(initialFormData);
      navigate(`/notices/${id}`);
    },
    onError: (err: any) => {
      setError(err.response?.data?.detail || 'Failed to forward notice');
    },
  });

  const handleInputChange = (field: keyof FormData, value: any) => {
    setFormData(prev => ({
      ...prev,
      [field]: value,
      academic_group_ids: field === 'academic_group_ids' ? value : prev.academic_group_ids,
    }));
    setError(null);
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (!formData.note.trim()) {
      setError('Note is required');
      return;
    }
    if (formData.academic_group_ids.length === 0) {
      setError('Please select at least one target group');
      return;
    }
    if (formData.task_due_date && !formData.task_due_date.match(/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/)) {
      setError('Invalid task due date format');
      return;
    }

    const submitData = {
      original_notice_id: notice.id,
      note: formData.note,
      academic_group_ids: formData.academic_group_ids,
      task_due_date: formData.task_due_date || undefined,
    };

    forwardMutation.mutate(submitData);
  };

  if (noticeLoading) {
    return <div className="flex items-center justify-center h-64"><div className="animate-spin rounded-full h-10 w-10 border-4 border-primary-500 border-t-transparent" /></div>;
  }

  if (error || !notice) {
    return (
      <div className="card p-8 text-center">
        <AlertCircle className="h-12 w-12 text-red-500 mx-auto mb-4" />
        <h3 className="text-lg font-medium text-gray-900 mb-2">Notice not found</h3>
        <button onClick={() => navigate(-1)} className="btn-primary">Go Back</button>
      </div>
    );
  }

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Forward Notice</h1>
          <p className="text-gray-500">Forward "{notice.title}" to your groups</p>
        </div>
        <button onClick={() => navigate(-1)} className="btn-secondary">
          <ArrowLeft className="h-4 w-4 mr-2" /> Back
        </button>
      </div>

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg flex items-center justify-between">
          <span>{error}</span>
          <button onClick={() => setError(null)} className="text-red-500 hover:text-red-700">X</button>
        </div>
      )}

      <form onSubmit={handleSubmit} className="space-y-6">
        <div className="card p-4">
          <h3 className="font-medium text-gray-900 mb-4">Original Notice</h3>
          <div className="bg-gray-50 p-4 rounded-lg border border-gray-200">
            <p className="font-medium text-gray-900">{notice.title}</p>
            <p className="text-sm text-gray-500 mt-1">{notice.content.slice(0, 200)}...</p>
            <div className="mt-2 flex flex-wrap gap-2 text-xs text-gray-500">
              <span className="flex items-center gap-1"><FileText className="h-3 w-3" /> {getNoticeTypeLabel(notice.type)}</span>
              <span className="flex items-center gap-1"><Calendar className="h-3 w-3" /> Valid: {formatDate(notice.valid_from)} {notice.valid_until ? '-> ' + formatDate(notice.valid_until) : 'until replaced'}</span>
            </div>
          </div>
        </div>

        <div>
          <label className="label">Forward Note *</label>
          <textarea
            value={formData.note}
            onChange={e => handleInputChange('note', e.target.value)}
            className="input"
            rows={4}
            placeholder="Add a note for the recipients (required)..."
            required
          />
        </div>

        <div>
          <label className="label">Target Groups *</label>
          <div className="max-h-60 overflow-y-auto border border-gray-200 rounded-lg p-3 space-y-2">
            {availableGroups.length === 0 ? (
              <p className="text-sm text-gray-500">No groups available to forward to</p>
            ) : (
              availableGroups.map((g: any) => (
                <label key={g.id} className="flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={formData.academic_group_ids.includes(g.id)}
                    onChange={() => {
                      setFormData(prev => ({
                        ...prev,
                        academic_group_ids: prev.academic_group_ids.includes(g.id)
                          ? prev.academic_group_ids.filter((id: string) => id !== g.id)
                          : [...prev.academic_group_ids, g.id],
                      }));
                    }}
                    className="h-4 w-4 rounded border-gray-300 text-primary-500 focus:ring-primary-500"
                  />
                  <span className="text-sm">{g.name}</span>
                  <span className="text-xs text-gray-500">({g.program_code} - {g.branch_name || '-'} - Sem {g.semester_number})</span>
                </label>
              ))
            )}
            {formData.academic_group_ids.length === 0 && (
              <p className="mt-1 text-sm text-red-500">Please select at least one group</p>
            )}
          </div>
        </div>

        <div>
          <label className="label">Task Due Date (optional)</label>
          <input
            type="datetime-local"
            value={formData.task_due_date}
            onChange={e => handleInputChange('task_due_date', e.target.value)}
            className="input"
          />
        </div>

        <div className="flex justify-end gap-3 pt-4 border-t border-gray-200">
          <button type="button" onClick={() => navigate(-1)} className="btn-secondary" disabled={forwardMutation.isPending}>
            Cancel
          </button>
          <button type="submit" className="btn-primary" disabled={forwardMutation.isPending}>
            <Send className="h-4 w-4 mr-2" />
            {forwardMutation.isPending ? 'Forwarding...' : 'Forward Notice'}
          </button>
        </div>
      </form>
    </div>
  );
}

function getNoticeTypeLabel(type: string) {
  const labels: Record<string, string> = {
    policy: 'Policy',
    rule: 'Rule',
    circular: 'Circular',
    exam: 'Exam',
    event: 'Event',
    update: 'Update',
  };
  return labels[type] || type;
}