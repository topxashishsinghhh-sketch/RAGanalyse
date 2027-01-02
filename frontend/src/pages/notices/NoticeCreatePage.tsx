/** Notice creation page with PDF upload support */
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { noticesApi, staffAssignmentsApi, academicGroupsApi } from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import { cn } from '../../utils/helpers';
import { NoticeType } from '../../types';
import { Upload, FileText, ChevronLeft, X, Save, Loader2 } from 'lucide-react';

const NOTICE_TYPES: { value: NoticeType; label: string }[] = [
  { value: 'policy', label: 'Policy' },
  { value: 'rule', label: 'Rule' },
  { value: 'circular', label: 'Circular' },
  { value: 'exam', label: 'Exam' },
  { value: 'event', label: 'Event' },
  { value: 'update', label: 'Update' },
];

type FormData = {
  title: string;
  type: NoticeType;
  content: string;
  summary: string;
  is_for_all_students: boolean;
  valid_from: string;
  valid_until?: string;
  action_deadline?: string;
  is_until_replaced: boolean;
  academic_group_ids: string[];
};

const initialFormData: FormData = {
  title: '',
  type: 'circular',
  content: '',
  summary: '',
  is_for_all_students: false,
  valid_from: new Date().toISOString().slice(0, 16),
  valid_until: undefined,
  action_deadline: undefined,
  is_until_replaced: false,
  academic_group_ids: [],
};

export function NoticeCreatePage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const { data: assignments } = useQuery({
    queryKey: ['staff-assignments'],
    queryFn: () => staffAssignmentsApi.getMy(),
  });

  const { user } = useAuth();
  const { data: allGroups } = useQuery({
    queryKey: ['active-academic-groups'],
    queryFn: () => academicGroupsApi.list({ page_size: 100, is_active: true }),
  });
  const groups: { id: string; name: string }[] = user?.role === 'admin'
    ? (allGroups as { items: { id: string; name: string }[] } | undefined)?.items || []
    : ((assignments as { academic_group_id: string; academic_group?: { name: string } }[] | undefined) || [])
        .map(a => ({ id: a.academic_group_id, name: a.academic_group?.name || a.academic_group_id }));

  const [activeTab, setActiveTab] = useState<'manual' | 'upload'>('manual');
  const [formData, setFormData] = useState<FormData>(initialFormData);
  const [uploadProgress, setUploadProgress] = useState<number | null>(null);
  const [pdfPreview, setPdfPreview] = useState<{ title?: string; summary?: string; pageCount?: number } | null>(null);
  const [error, setError] = useState<string | null>(null);

  const createMutation = useMutation({
    mutationFn: (data: FormData) => noticesApi.create(data),
    onSuccess: (response: { id: string }) => {
      queryClient.invalidateQueries({ queryKey: ['staff-notices'] });
      navigate(`/notices/${response.id}`);
    },
    onError: (err: any) => {
      setError(err.response?.data?.detail || err.message || 'Failed to create notice');
    },
  });

  const uploadMutation = useMutation({
    mutationFn: (file: File) => noticesApi.upload(file, setUploadProgress, {
      title: formData.title,
      notice_type: formData.type,
      is_for_all_students: String(formData.is_for_all_students),
      academic_group_ids: formData.academic_group_ids.join(','),
      is_until_replaced: String(formData.is_until_replaced),
      ...(formData.valid_until && !formData.is_until_replaced ? { valid_until: new Date(`${(formData.valid_until || '').slice(0, 10)}T23:59:59`).toISOString() } : {}),
    }),
    onSuccess: (response: { id: string }) => {
      queryClient.invalidateQueries({ queryKey: ['staff-notices'] });
      setUploadProgress(null);
      setPdfPreview(null);
      setFormData(initialFormData);
      navigate(`/notices/${response.id}`);
    },
    onError: (err: any) => {
      setError(err.response?.data?.detail || err.message || 'Failed to upload PDF');
      setUploadProgress(null);
    },
  });

  const handleInputChange = (field: keyof FormData, value: any) => {
    setFormData(prev => ({
      ...prev,
      [field]: value,
      academic_group_ids: field === 'is_for_all_students' && value === true ? [] : prev.academic_group_ids,
    }));
    setError(null);
  };

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    if (file.type !== 'application/pdf') {
      setError('Please select a PDF file');
      return;
    }

    if (!formData.is_for_all_students && formData.academic_group_ids.length === 0) {
      setError('Choose who this is for before selecting the PDF');
      e.target.value = '';
      return;
    }

    setError(null);
    uploadMutation.mutate(file);
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (!formData.title.trim()) {
      setError('Title is required');
      return;
    }
    if (!formData.content.trim()) {
      setError('Content is required');
      return;
    }
    if (!formData.valid_from) {
      setError('Valid from date is required');
      return;
    }
    if (!formData.is_for_all_students && formData.academic_group_ids.length === 0) {
      setError('Please select at least one target group');
      return;
    }

    const submitData = {
      ...formData,
      valid_from: new Date(formData.valid_from).toISOString(),
      valid_until: formData.valid_until ? new Date(formData.valid_until).toISOString() : undefined,
      action_deadline: formData.action_deadline ? new Date(formData.action_deadline).toISOString() : undefined,
      academic_group_ids: formData.is_for_all_students ? [] : formData.academic_group_ids,
    };

    createMutation.mutate(submitData);
  };

  const audiencePicker = (
    <div className="space-y-2 text-left">
      <label className="flex items-center gap-2 text-sm font-medium text-gray-700">
        <input type="checkbox" checked={formData.is_for_all_students} onChange={e => handleInputChange('is_for_all_students', e.target.checked)} />
        For All Students
      </label>
      {!formData.is_for_all_students && (
        <div className="max-h-60 overflow-y-auto border border-gray-200 rounded-lg p-3 space-y-2">
          {groups.length === 0 && <p className="text-sm text-gray-500">No academic groups available</p>}
          {groups.map(g => (
            <label key={g.id} className="flex items-center gap-2 text-sm">
              <input
                type="checkbox"
                checked={formData.academic_group_ids.includes(g.id)}
                onChange={() => setFormData(prev => ({
                  ...prev,
                  academic_group_ids: prev.academic_group_ids.includes(g.id)
                    ? prev.academic_group_ids.filter(id => id !== g.id)
                    : [...prev.academic_group_ids, g.id],
                }))}
              />
              {g.name}
            </label>
          ))}
        </div>
      )}
    </div>
  );

  if (createMutation.isPending || uploadMutation.isPending) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <div className="flex flex-col items-center gap-4">
          <Loader2 className="h-12 w-12 animate-spin text-primary-500" />
          <p className="text-gray-600">Processing...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Create Notice</h1>
          <p className="text-gray-500">Draft a new notice or upload a PDF to extract content</p>
        </div>
        <button onClick={() => navigate(-1)} className="btn-secondary">
          <ChevronLeft className="h-4 w-4 mr-2" /> Back
        </button>
      </div>

      {/* Error Alert */}
      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg flex items-center justify-between">
          <span>{error}</span>
          <button onClick={() => setError(null)} className="text-red-500 hover:text-red-700">
            <X className="h-5 w-5" />
          </button>
        </div>
      )}

      {/* Tab Navigation */}
      <div className="card overflow-hidden">
        <div className="border-b border-gray-200">
          <nav className="flex -mb-px" aria-label="Creation mode">
            <button
              onClick={() => setActiveTab('manual')}
              className={cn(
                'px-6 py-3 text-sm font-medium border-b-2 transition-colors',
                activeTab === 'manual'
                  ? 'border-primary-500 text-primary-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
              )}
            >
              <FileText className="h-4 w-4 mr-2 inline-block" />
              Manual Entry
            </button>
            <button
              onClick={() => setActiveTab('upload')}
              className={cn(
                'px-6 py-3 text-sm font-medium border-b-2 transition-colors',
                activeTab === 'upload'
                  ? 'border-primary-500 text-primary-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
              )}
            >
              <Upload className="h-4 w-4 mr-2 inline-block" />
              Upload PDF
            </button>
          </nav>
        </div>

        <div className="p-6">
          {activeTab === 'manual' ? (
            <form onSubmit={handleSubmit} className="space-y-6">
              {/* Title */}
              <div>
                <label htmlFor="title" className="label">
                  Title <span className="text-red-500">*</span>
                </label>
                <input
                  id="title"
                  type="text"
                  value={formData.title}
                  onChange={e => handleInputChange('title', e.target.value)}
                  className="input"
                  placeholder="Enter notice title"
                  required
                />
              </div>

              {/* Type */}
              <div>
                <label htmlFor="type" className="label">
                  Type <span className="text-red-500">*</span>
                </label>
                <select
                  id="type"
                  value={formData.type}
                  onChange={e => handleInputChange('type', e.target.value as NoticeType)}
                  className="input"
                  required
                >
                  {NOTICE_TYPES.map(t => (
                    <option key={t.value} value={t.value}>{t.label}</option>
                  ))}
                </select>
              </div>

              {/* Content */}
              <div>
                <label htmlFor="content" className="label">
                  Content <span className="text-red-500">*</span>
                </label>
                <textarea
                  id="content"
                  value={formData.content}
                  onChange={e => handleInputChange('content', e.target.value)}
                  className="input min-h-[300px] font-mono text-sm"
                  placeholder="Enter the full notice content..."
                  required
                />
              </div>

              {/* Summary */}
              <div>
                <label htmlFor="summary" className="label">Summary</label>
                <textarea
                  id="summary"
                  value={formData.summary}
                  onChange={e => handleInputChange('summary', e.target.value)}
                  className="input"
                  rows={3}
                  placeholder="Brief summary (optional)"
                />
              </div>

              {/* Dates */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label htmlFor="valid_from" className="label">
                    Valid From <span className="text-red-500">*</span>
                  </label>
                  <input
                    id="valid_from"
                    type="datetime-local"
                    value={formData.valid_from}
                    onChange={e => handleInputChange('valid_from', e.target.value)}
                    className="input"
                    required
                  />
                </div>
                <div>
                  <label htmlFor="valid_until" className="label">Valid Until</label>
                  <input
                    id="valid_until"
                    type="datetime-local"
                    value={formData.valid_until || ''}
                    onChange={e => handleInputChange('valid_until', e.target.value)}
                    className="input"
                  />
                </div>
              </div>

              <div>
                <label htmlFor="action_deadline" className="label">Action Deadline</label>
                <input
                  id="action_deadline"
                  type="datetime-local"
                  value={formData.action_deadline || ''}
                  onChange={e => handleInputChange('action_deadline', e.target.value)}
                  className="input"
                />
              </div>

              {/* Until Replaced */}
              <div className="flex items-center gap-2">
                <input
                  id="is_until_replaced"
                  type="checkbox"
                  checked={formData.is_until_replaced}
                  onChange={e => handleInputChange('is_until_replaced', e.target.checked)}
                  className="h-4 w-4 rounded border-gray-300 text-primary-500 focus:ring-primary-500"
                />
                <label htmlFor="is_until_replaced" className="text-sm text-gray-700">
                  Valid until replaced (no expiry date)
                </label>
              </div>

              {audiencePicker}

              {/* Actions */}
              <div className="flex justify-end gap-3 pt-4 border-t border-gray-200">
                <button
                  type="button"
                  onClick={() => navigate(-1)}
                  className="btn-secondary"
                  disabled={createMutation.isPending}
                >
                  Cancel
                </button>
                <button type="submit" className="btn-primary" disabled={createMutation.isPending}>
                  <Save className="h-4 w-4 mr-2" />
                  Save as Draft
                </button>
              </div>
            </form>
          ) : (
            <div className="space-y-6">
              <input className="input" placeholder="Title (optional, taken from the PDF)" value={formData.title} onChange={e => handleInputChange('title', e.target.value)} />
              <select className="input" value={formData.type} onChange={e => handleInputChange('type', e.target.value as NoticeType)}>
                {NOTICE_TYPES.map(t => <option key={t.value} value={t.value}>{t.label}</option>)}
              </select>
              {audiencePicker}
              <div className="text-left space-y-2">
                <label className="label">Valid until (optional)</label>
                <input type="date" className="input" disabled={formData.is_until_replaced} value={(formData.valid_until || '').slice(0, 10)} onChange={e => handleInputChange('valid_until', e.target.value)} />
                <label className="flex items-center gap-2 text-sm">
                  <input type="checkbox" checked={formData.is_until_replaced} onChange={e => handleInputChange('is_until_replaced', e.target.checked)} />
                  Valid until replaced
                </label>
              </div>

              {/* PDF Upload */}
              <div className="border-2 border-dashed border-gray-300 rounded-xl p-12 text-center hover:border-primary-400 transition-colors">
                <input
                  type="file"
                  accept=".pdf"
                  onChange={handleFileSelect}
                  className="hidden"
                  id="pdf-upload"
                  disabled={uploadMutation.isPending}
                />
                <label htmlFor="pdf-upload" className="cursor-pointer">
                  <Upload className="h-16 w-16 text-gray-300 mx-auto mb-4" />
                  <p className="text-lg font-medium text-gray-900 mb-1">Drop PDF here or click to browse</p>
                  <p className="text-gray-500">Maximum file size: 10MB</p>
                </label>
              </div>

              {uploadProgress !== null && (
                <div className="space-y-2">
                  <div className="flex items-center justify-between text-sm">
                    <span>Uploading...</span>
                    <span>{uploadProgress}%</span>
                  </div>
                  <div className="h-2 bg-gray-200 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-primary-500 transition-all duration-300"
                      style={{ width: `${uploadProgress}%` }}
                    />
                  </div>
                </div>
              )}

              {pdfPreview && (
                <div className="bg-green-50 border border-green-200 rounded-lg p-4">
                  <h3 className="font-medium text-green-800 mb-2">PDF Analysis Preview</h3>
                  <dl className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-sm">
                    <dt className="text-gray-500">Title</dt>
                    <dd className="font-medium col-span-2">{pdfPreview.title}</dd>
                    <dt className="text-gray-500">Pages</dt>
                    <dd className="font-medium">{pdfPreview.pageCount}</dd>
                    <dt className="text-gray-500">Summary</dt>
                    <dd className="col-span-2 text-gray-700">{pdfPreview.summary || 'No summary available'}</dd>
                  </dl>
                </div>
              )}

              <div className="flex justify-end gap-3 pt-4 border-t border-gray-200">
                <button
                  type="button"
                  onClick={() => navigate(-1)}
                  className="btn-secondary"
                  disabled={uploadMutation.isPending}
                >
                  Cancel
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}