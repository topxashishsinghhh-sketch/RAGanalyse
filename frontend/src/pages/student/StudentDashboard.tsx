/** Student dashboard: notices visible to the signed-in student. */
import { useMemo, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { noticesApi } from '../../services/api';
import { cn, formatDate, formatDateTime, getNoticeStatusLabel, getNoticeTypeLabel, truncate } from '../../utils/helpers';
import { Notice, NoticeType } from '../../types';
import { Calendar, Clock, AlertCircle, FileText, Eye, CheckCircle } from 'lucide-react';

type TabId = 'all' | 'active' | 'upcoming';

const TABS: { id: TabId; label: string; icon: typeof CheckCircle }[] = [
  { id: 'all', label: 'All', icon: FileText },
  { id: 'active', label: 'Active', icon: CheckCircle },
  { id: 'upcoming', label: 'Upcoming', icon: Calendar },
];

const TYPE_OPTIONS: { value: 'all' | NoticeType; label: string }[] = [
  { value: 'all', label: 'All Types' },
  { value: 'policy', label: 'Policy' },
  { value: 'rule', label: 'Rule' },
  { value: 'circular', label: 'Circular' },
  { value: 'exam', label: 'Exam' },
  { value: 'event', label: 'Event' },
  { value: 'update', label: 'Update' },
  { value: 'news', label: 'News' },
];

export function StudentDashboard() {
  const [tab, setTab] = useState<TabId>('all');
  const [typeFilter, setTypeFilter] = useState<'all' | NoticeType>('all');
  const [keyword, setKeyword] = useState('');

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['notices'],
    queryFn: async () => (await noticesApi.list(true)).data,
  });

  const notices = useMemo<Notice[]>(() => data ?? [], [data]);

  const filtered = useMemo(() => {
    const term = keyword.trim().toLowerCase();
    return notices.filter((notice) => {
      if (tab === 'active' && notice.status !== 'active') return false;
      if (tab === 'upcoming' && notice.status !== 'scheduled') return false;
      if (typeFilter !== 'all' && notice.type !== typeFilter) return false;
      if (term) {
        const haystack = `${notice.title} ${notice.summary ?? ''} ${notice.content}`.toLowerCase();
        if (!haystack.includes(term)) return false;
      }
      return true;
    });
  }, [notices, tab, typeFilter, keyword]);

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-10 w-10 border-4 border-primary-500 border-t-transparent" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="card p-8 text-center">
        <AlertCircle className="h-12 w-12 text-red-500 mx-auto mb-4" />
        <h3 className="text-lg font-medium text-gray-900 mb-2">Failed to load notices</h3>
        <p className="text-gray-500 mb-4">{String(error)}</p>
        <button onClick={() => refetch()} className="btn-primary">
          Retry
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Notices</h1>
          <p className="text-gray-500">Notices for your course, section and semester</p>
        </div>
        <div className="text-sm text-gray-500">
          {filtered.length} notice{filtered.length === 1 ? '' : 's'}
        </div>
      </div>

      <div className="card p-4">
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <label className="label">Type</label>
            <select
              value={typeFilter}
              onChange={(e) => setTypeFilter(e.target.value as 'all' | NoticeType)}
              className="input"
            >
              {TYPE_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </div>
          <div className="sm:col-span-2">
            <label className="label">Search</label>
            <input
              type="text"
              value={keyword}
              onChange={(e) => setKeyword(e.target.value)}
              className="input"
              placeholder="Search title, summary or content..."
            />
          </div>
        </div>
      </div>

      <div className="card overflow-hidden">
        <div className="border-b border-gray-200">
          <nav className="flex -mb-px overflow-x-auto" aria-label="Notice tabs">
            {TABS.map((item) => (
              <button
                key={item.id}
                onClick={() => setTab(item.id)}
                className={cn(
                  'px-4 py-3 text-sm font-medium border-b-2 transition-colors whitespace-nowrap',
                  tab === item.id
                    ? 'border-primary-500 text-primary-600'
                    : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                )}
              >
                <item.icon className="h-4 w-4 inline mr-1" />
                {item.label}
              </button>
            ))}
          </nav>
        </div>

        <div className="divide-y divide-gray-100">
          {filtered.length === 0 ? (
            <div className="p-12 text-center">
              <FileText className="h-12 w-12 text-gray-300 mx-auto mb-4" />
              <h3 className="text-lg font-medium text-gray-900 mb-1">No notices found</h3>
              <p className="text-gray-500">Try adjusting your search or check back later</p>
            </div>
          ) : (
            filtered.map((notice) => <NoticeRow key={notice.id} notice={notice} />)
          )}
        </div>
      </div>
    </div>
  );
}

function NoticeRow({ notice }: { notice: Notice }) {
  const status = getNoticeStatusLabel(notice.status);
  const type = getNoticeTypeLabel(notice.type);

  return (
    <div className="p-4 hover:bg-gray-50 transition-colors">
      <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4">
        <div className="flex-1 min-w-0">
          <div className="flex items-start gap-3">
            <h3 className="font-medium text-gray-900 truncate">{notice.title}</h3>
            <div className="flex items-center gap-1.5 flex-wrap">
              <span className={cn('badge', type.class)}>{type.label}</span>
              <span className={cn('badge', status.class)}>{status.label}</span>
              {notice.pdf_file && <span className="badge badge-gray">PDF</span>}
            </div>
          </div>
          {notice.summary && (
            <p className="mt-1 text-sm text-gray-500 line-clamp-2">{truncate(notice.summary, 200)}</p>
          )}
          <div className="mt-2 flex flex-wrap items-center gap-4 text-xs text-gray-500">
            <span className="flex items-center gap-1">
              <Calendar className="h-3.5 w-3.5" />
              {notice.start_at ? `From ${formatDate(notice.start_at)}` : 'From now'}
              {notice.end_at ? ` → ${formatDate(notice.end_at)}` : ' → ongoing'}
            </span>
            {notice.deadline && (
              <span className="flex items-center gap-1 text-orange-600">
                <Clock className="h-3.5 w-3.5" />
                Deadline: {formatDateTime(notice.deadline)}
              </span>
            )}
            <span className="flex items-center gap-1">
              <Clock className="h-3.5 w-3.5" />
              Posted: {formatDateTime(notice.posted_at)}
            </span>
            <span className="text-gray-400">
              Audience: {notice.audience}
              {notice.target_level ? ` • ${notice.target_level}` : ''}
            </span>
          </div>
        </div>
        <div className="flex items-center gap-2 sm:ml-4">
          <a href={`/notices/${notice.id}`} className="btn-secondary text-sm">
            <Eye className="h-4 w-4 mr-1" />
            View
          </a>
        </div>
      </div>
    </div>
  );
}