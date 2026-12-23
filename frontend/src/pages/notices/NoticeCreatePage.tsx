/** Create/publish a notice (text or PDF) with audience targeting and a preview. */
import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import toast from 'react-hot-toast';
import { noticesApi } from '../../services/api';
import { NoticePreview, Notice } from '../../types';
import { AlertCircle, Eye, FileText, Upload, X } from 'lucide-react';

const TARGET_LEVELS = [
  { value: 'college', label: 'Whole college' },
  { value: 'course', label: 'Course' },
  { value: 'specialization', label: 'Specialization' },
  { value: 'sub_specialization', label: 'Specialization (sub)' },
  { value: 'admission_batch', label: 'Admission batch' },
  { value: 'year', label: 'Year' },
  { value: 'semester', label: 'Semester' },
  { value: 'section', label: 'Section' },
  { value: 'subject', label: 'Subject' },
];

const TYPES = [
  { value: 'policy', label: 'Policy' },
  { value: 'rule', label: 'Rule' },
  { value: 'circular', label: 'Circular' },
  { value: 'exam', label: 'Exam' },
  { value: 'event', label: 'Event' },
  { value: 'update', label: 'Update' },
  { value: 'news', label: 'News' },
];

const emptyForm = () => ({
  title: '',
  type: 'circular',
  content: '',
  summary: '',
  audience: 'students',
  target_level: 'college',
  target_id: '',
  start_at: '',
  end_at: '',
  deadline: '',
});

export function NoticeCreatePage() {
  const navigate = useNavigate();
  const [form, setForm] = useState(emptyForm);
  const [pdf, setPdf] = useState<File | null>(null);
  const [preview, setPreview] = useState<NoticePreview | null>(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const set = <K extends keyof typeof form,>(key: K, value: (typeof form)[K]) =>
    setForm((current) => ({ ...current, [key]: value }));

  const payload = () => ({
    title: form.title,
    type: form.type,
    content: form.content,
    summary: form.summary || null,
    audience: form.audience,
    target_level: form.target_level,
    target_id: form.target_id ? Number(form.target_id) : null,
    start_at: form.start_at || null,
    end_at: form.end_at || null,
    deadline: form.deadline || null,
  });

  const handlePreview = async () => {
    setError('');
    setLoading(true);
    try {
      const response = await noticesApi.preview({
        title: form.title,
        type: form.type,
        audience: form.audience,
        target_level: form.target_level,
        target_id: form.target_id ? Number(form.target_id) : null,
        start_at: form.start_at || null,
        end_at: form.end_at || null,
        deadline: form.deadline || null,
      });
      setPreview(response.data);
      toast.success('Preview computed');
    } catch (err: unknown) {
      setPreview(null);
      setError(err instanceof Error ? err.message : 'Failed to compute preview');
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (uploadPdf: boolean) => {
    setError('');
    if (!form.title.trim() || !form.content.trim()) {
      setError('Title and content are required.');
      return;
    }
    setLoading(true);
    try {
      let created: Notice;
      if (uploadPdf && pdf) {
        const data = new FormData();
        data.append('title', form.title);
        data.append('type', form.type);
        data.append('audience', form.audience);
        data.append('content', form.content);
        data.append('summary', form.summary);
        data.append('target_level', form.target_level);
        if (form.target_id) data.append('target_id', form.target_id);
        if (form.start_at) data.append('start_at', form.start_at);
        if (form.end_at) data.append('end_at', form.end_at);
        if (form.deadline) data.append('deadline', form.deadline);
        data.append('change_kind', 'new');
        data.append('pdf', pdf);
        created = (await noticesApi.upload(data)).data;
      } else {
        created = (await noticesApi.create(payload())).data;
      }
      toast.success('Notice published');
      navigate(`/notices/${created.id}`);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to publish notice');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <Link to="/staff/dashboard" className="text-sm text-primary-600 hover:text-primary-500">
            ← Back to notices
          </Link>
          <h1 className="text-2xl font-bold text-gray-900 mt-1">Create Notice</h1>
          <p className="text-gray-500">Publish a notice to students, parents and/or teachers</p>
        </div>
        <FileText className="h-10 w-10 text-primary-200" />
      </div>

      {error && (
        <div className="flex items-start gap-2 p-3 bg-red-50 border border-red-200 rounded-lg text-red-700 text-sm">
          <AlertCircle className="h-5 w-5 flex-shrink-0" />
          {error}
        </div>
      )}

      <div className="card p-6 space-y-5">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="label">Title *</label>
            <input
              value={form.title}
              onChange={(e) => set('title', e.target.value)}
              className="input"
              placeholder="Notice title"
            />
          </div>
          <div>
            <label className="label">Type *</label>
            <select
              value={form.type}
              onChange={(e) => set('type', e.target.value)}
              className="input"
            >
              {TYPES.map((type) => (
                <option key={type.value} value={type.value}>
                  {type.label}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div>
          <label className="label">Content *</label>
          <textarea
            value={form.content}
            onChange={(e) => set('content', e.target.value)}
            className="input min-h-[220px]"
            placeholder="Write the notice content..."
          />
        </div>

        <div>
          <label className="label">Summary</label>
          <textarea
            value={form.summary}
            onChange={(e) => set('summary', e.target.value)}
            className="input"
            rows={2}
            placeholder="Short summary (optional)"
          />
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="label">Audience *</label>
            <input
              value={form.audience}
              onChange={(e) => set('audience', e.target.value)}
              className="input"
              placeholder="students, parents, teachers or all"
            />
            <p className="mt-1 text-xs text-gray-500">
              Comma-separate any mix, e.g. <code>students,parents</code> or <code>all</code>.
            </p>
          </div>
          <div>
            <label className="label">Target level</label>
            <select
              value={form.target_level}
              onChange={(e) => set('target_level', e.target.value)}
              className="input"
            >
              {TARGET_LEVELS.map((level) => (
                <option key={level.value} value={level.value}>
                  {level.label}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <label className="label">Target ID</label>
            <input
              type="number"
              min={1}
              value={form.target_id}
              onChange={(e) => set('target_id', e.target.value)}
              className="input"
              placeholder="Required for course/semester/etc."
            />
            <p className="mt-1 text-xs text-gray-500">Leave blank for whole-college targeting.</p>
          </div>
          <div>
            <label className="label">Valid from</label>
            <input
              type="datetime-local"
              value={form.start_at}
              onChange={(e) => set('start_at', e.target.value)}
              className="input"
            />
          </div>
          <div>
            <label className="label">Valid until</label>
            <input
              type="datetime-local"
              value={form.end_at}
              onChange={(e) => set('end_at', e.target.value)}
              className="input"
            />
          </div>
        </div>

        <div>
          <label className="label">Action deadline</label>
          <input
            type="datetime-local"
            value={form.deadline}
            onChange={(e) => set('deadline', e.target.value)}
            className="input"
          />
        </div>

        <div>
          <label className="label">PDF (optional)</label>
          <input
            type="file"
            accept="application/pdf"
            onChange={(e) => setPdf(e.target.files?.[0] ?? null)}
            className="input"
          />
          {pdf && (
            <div className="mt-2 flex items-center gap-2 text-sm text-gray-700">
              <FileText className="h-4 w-4 text-primary-600" />
              <span className="truncate">{pdf.name}</span>
              <button
                type="button"
                onClick={() => setPdf(null)}
                className="ml-auto text-gray-500 hover:text-gray-700"
                aria-label="Remove PDF"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
          )}
          <p className="mt-1 text-xs text-gray-500">
            If a PDF is attached, its text is extracted and used as the notice content.
          </p>
        </div>

        <div className="flex flex-col sm:flex-row gap-3 pt-4 border-t border-gray-200">
          <button
            type="button"
            onClick={handlePreview}
            disabled={loading}
            className="btn-secondary justify-center"
          >
            <Eye className="h-4 w-4 mr-2" />
            {loading ? 'Working...' : 'Preview recipients'}
          </button>
          <button
            type="button"
            onClick={() => handleSubmit(false)}
            disabled={loading}
            className="btn-primary justify-center"
          >
            Publish notice
          </button>
          <button
            type="button"
            onClick={() => handleSubmit(true)}
            disabled={!pdf || loading}
            className="btn-secondary justify-center"
          >
            <Upload className="h-4 w-4 mr-2" />
            Publish with PDF
          </button>
        </div>
      </div>

      {preview && (
        <div className="card p-6">
          <h2 className="text-lg font-semibold text-gray-900 mb-3">Recipient preview</h2>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            {(
              [
                ['Students', preview.recipients.counts.students],
                ['Parents', preview.recipients.counts.parents],
                ['Teachers', preview.recipients.counts.teachers],
                ['Admins', preview.recipients.counts.admins],
              ] as const
            ).map(([label, count]) => (
              <div key={label} className="rounded-lg bg-gray-50 border border-gray-200 p-3">
                <p className="text-xs text-gray-500">{label}</p>
                <p className="text-xl font-bold text-gray-900">{count}</p>
              </div>
            ))}
          </div>
          <p className="mt-3 text-sm text-gray-600">
            Computed status: <span className="font-medium">{preview.computed_status}</span>
          </p>
          {(preview.recipients.samples.students.length ||
            preview.recipients.samples.parents.length ||
            preview.recipients.samples.teachers.length) && (
            <div className="mt-3 text-sm text-gray-600 space-y-1">
              {preview.recipients.samples.students.length > 0 && (
                <p>Students: {preview.recipients.samples.students.join(', ')}</p>
              )}
              {preview.recipients.samples.parents.length > 0 && (
                <p>Parents: {preview.recipients.samples.parents.join(', ')}</p>
              )}
              {preview.recipients.samples.teachers.length > 0 && (
                <p>Teachers: {preview.recipients.samples.teachers.join(', ')}</p>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}