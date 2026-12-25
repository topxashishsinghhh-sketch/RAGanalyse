/** Student dashboard with tabs for notices */
import { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { noticesApi } from '../../services/api';
import { cn, formatDate, formatDateTime, getNoticeStatusLabel, getNoticeTypeLabel, truncate } from '../../utils/helpers';
import { NoticeListItem, NoticeType, NoticeStatus } from '../../types';
import {
  Filter,
  ChevronDown,
  ChevronUp,
  Calendar,
  Clock,
  AlertCircle,
  CheckCircle,
  XCircle,
  Bookmark,
  FolderOpen,
  Tag,
  Download,
  Eye,
  MoreVertical,
} from 'lucide-react';

const TABS = [
  { id: 'active', label: 'Active', icon: CheckCircle },
  { id: 'upcoming', label: 'Upcoming', icon: Calendar },
  { id: 'deadlines', label: 'Deadlines', icon: Clock },
  { id: 'archive', label: 'Archive', icon: FolderOpen },
] as const;

type TabId = typeof TABS[number]['id'];

export function StudentDashboard() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [activeTab, setActiveTab] = useState<TabId>(
    (searchParams.get('tab') as TabId) || 'active'
  );
  const [typeFilter, setTypeFilter] = useState<NoticeType | 'all'>('all');
  const [audienceFilter, setAudienceFilter] = useState<'all' | 'mine'>('all');
  const [keyword, setKeyword] = useState('');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [showFilters, setShowFilters] = useState(false);

  // Sync tab with URL
  useEffect(() => {
    setSearchParams({ tab: activeTab }, { replace: true });
  }, [activeTab, setSearchParams]);

  const getStatusFilter = (tab: TabId) => {
    switch (tab) {
      case 'active': return 'active';
      case 'upcoming': return 'scheduled';
      case 'deadlines': return 'active'; // Will filter by action_deadline
      case 'archive': return 'expired';
      default: return 'active';
    }
  };

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['notices', activeTab, typeFilter, audienceFilter, keyword, dateFrom, dateTo],
    queryFn: async () => {
      const params = {
        page: 1,
        page_size: 50,
        status: getStatusFilter(activeTab),
        type: typeFilter !== 'all' ? typeFilter : undefined,
        search: keyword || undefined,
        date_from: dateFrom || undefined,
        date_to: dateTo || undefined,
      };
      const response = await noticesApi.list(params);
      return response.data;
    },
  });

  const notices = data?.items || [];
  const total = data?.total || 0;

  // Filter deadlines client-side for now
  const filteredNotices = activeTab === 'deadlines'
    ? notices.filter(n => n.action_deadline && new Date(n.action_deadline) > new Date())
    : notices;

  const handleFilterChange = () => {
    refetch();
  };

  const getStatusBadge = (status: NoticeStatus) => {
    const { label, class: cls } = getNoticeStatusLabel(status);
    return <span className={cn('badge', cls)}>{label}</span>;
  };

  const getTypeBadge = (type: NoticeType) => {
    const { label, class: cls } = getNoticeTypeLabel(type);
    return <span className={cn('badge', cls)}>{label}</span>;
  };

  const isNew = (postedAt: string) => {
    const posted = new Date(postedAt);
    const now = new Date();
    const diffDays = (now.getTime() - posted.getTime()) / (1000 * 60 * 60 * 24);
    return diffDays <= 3;
  };

  const isEndingSoon = (validUntil: string | null) => {
    if (!validUntil) return false;
    const until = new Date(validUntil);
    const now = new Date();
    const diffDays = (until.getTime() - now.getTime()) / (1000 * 60 * 60 * 24);
    return diffDays <= 7 && diffDays >= 0;
  };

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
        <button onClick={() => refetch()} className="btn-primary">Retry</button>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Notices</h1>
          <p className="text-gray-500">View and manage notices for your academic group</p>
        </div>
        <div className="flex items-center gap-2">
          <button className={cn('btn-secondary', showFilters && 'bg-primary-50 text-primary-700')} onClick={() => setShowFilters(!showFilters)}>
            <Filter className="h-4 w-4 mr-2" />
            Filters
          </button>
        </div>
      </div>

      {/* Filters */}
      {showFilters && (
        <div className="card p-4 space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
            <div>
              <label className="label">Type</label>
              <select
                value={typeFilter}
                onChange={(e) => { setTypeFilter(e.target.value as NoticeType | 'all'); handleFilterChange(); }}
                className="input"
              >
                <option value="all">All Types</option>
                <option value="policy">Policy</option>
                <option value="rule">Rule</option>
                <option value="circular">Circular</option>
                <option value="exam">Exam</option>
                <option value="event">Event</option>
                <option value="update">Update</option>
              </select>
            </div>
            <div>
              <label className="label">Audience</label>
              <select
                value={audienceFilter}
                onChange={(e) => { setAudienceFilter(e.target.value as 'all' | 'mine'); handleFilterChange(); }}
                className="input"
              >
                <option value="all">All Notices</option>
                <option value="mine">For My Group</option>
              </select>
            </div>
            <div>
              <label className="label">Keyword</label>
              <input
                type="text"
                value={keyword}
                onChange={(e) => setKeyword(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && handleFilterChange()}
                className="input"
                placeholder="Search..."
              />
            </div>
            <div>
              <label className="label">From Date</label>
              <input
                type="date"
                value={dateFrom}
                onChange={(e) => { setDateFrom(e.target.value); handleFilterChange(); }}
                className="input"
              />
            </div>
            <div>
              <label className="label">To Date</label>
              <input
                type="date"
                value={dateTo}
                onChange={(e) => { setDateTo(e.target.value); handleFilterChange(); }}
                className="input"
              />
            </div>
          </div>
          <div className="flex justify-end">
            <button onClick={() => { setTypeFilter('all'); setAudienceFilter('all'); setKeyword(''); setDateFrom(''); setDateTo(''); handleFilterChange(); }} className="btn-secondary text-sm">
              Clear Filters
            </button>
          </div>
        </div>
      )}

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
                <tab.icon className="h-4 w-4 inline mr-1" />
                {tab.label}
                {tab.id !== 'deadlines' && total > 0 && (
                  <span className="ml-2 px-2 py-0.5 text-xs bg-gray-100 text-gray-600 rounded-full">
                    {tab.id === 'active' ? data?.items.filter(n => getNoticeStatusLabel(n.status).label === 'Active').length : total}
                  </span>
                )}
              </button>
            ))}
          </nav>
        </div>

        {/* Notice List */}
        <div className="divide-y divide-gray-100">
          {filteredNotices.length === 0 ? (
            <div className="p-12 text-center">
              <FolderOpen className="h-12 w-12 text-gray-300 mx-auto mb-4" />
              <h3 className="text-lg font-medium text-gray-900 mb-1">No notices found</h3>
              <p className="text-gray-500">Try adjusting your filters or check back later</p>
            </div>
          ) : (
            filteredNotices.map((notice) => (
              <NoticeRow
                key={notice.id}
                notice={notice}
                isNew={isNew(notice.posted_at)}
                isEndingSoon={isEndingSoon(notice.valid_until)}
              />
            ))
          )}
        </div>

        {/* Pagination placeholder */}
        {data && data.total_pages > 1 && (
          <div className="p-4 border-t border-gray-200 flex items-center justify-between">
            <p className="text-sm text-gray-500">
              Showing {((data.page - 1) * data.page_size) + 1} to {Math.min(data.page * data.page_size, data.total)} of {data.total} notices
            </p>
            <div className="flex gap-2">
              <button disabled={data.page === 1} className="btn-secondary text-sm">Previous</button>
              <button disabled={data.page === data.total_pages} className="btn-secondary text-sm">Next</button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

function NoticeRow({ notice, isNew, isEndingSoon }: { notice: NoticeListItem; isNew: boolean; isEndingSoon: boolean }) {
  const statusBadge = getNoticeStatusLabel(notice.status);
  const typeBadge = getNoticeTypeLabel(notice.type);

  return (
    <div className="p-4 hover:bg-gray-50 transition-colors">
      <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4">
        <div className="flex-1 min-w-0">
          <div className="flex items-start gap-3">
            <h3 className="font-medium text-gray-900 truncate">{notice.title}</h3>
            <div className="flex items-center gap-1.5 flex-wrap">
              {typeBadge}
              {statusBadge}
              {notice.is_for_all_students && (
                <span className="badge badge-gray">For All</span>
              )}
              {isNew && (
                <span className="badge badge-primary">New</span>
              )}
              {isEndingSoon && (
                <span className="badge badge-warning">Ending Soon</span>
              )}
            </div>
          </div>
          {notice.summary && (
            <p className="mt-1 text-sm text-gray-500 line-clamp-2">{truncate(notice.summary, 200)}</p>
          )}
          <div className="mt-2 flex flex-wrap items-center gap-4 text-xs text-gray-500">
            <span className="flex items-center gap-1">
              <Calendar className="h-3.5 w-3.5" />
              Valid: {formatDate(notice.valid_from)} {notice.valid_until ? `→ ${formatDate(notice.valid_until)}` : 'until replaced'}
            </span>
            {notice.action_deadline && (
              <span className="flex items-center gap-1 text-orange-600">
                <Clock className="h-3.5 w-3.5" />
                Deadline: {formatDateTime(notice.action_deadline)}
              </span>
            )}
            <span className="flex items-center gap-1">
              <Clock className="h-3.5 w-3.5" />
              Posted: {formatDateTime(notice.posted_at)}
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

// Need to import the helpers used in NoticeRow
function getNoticeStatusLabel(status: NoticeStatus) {
  const labels: Record<NoticeStatus, { label: string; class: string }> = {
    scheduled: { label: 'Upcoming', class: 'badge-primary' },
    active: { label: 'Active', class: 'badge-success' },
    expired: { label: 'Expired', class: 'badge-gray' },
    replaced: { label: 'Replaced', class: 'badge-warning' },
    cancelled: { label: 'Cancelled', class: 'badge-danger' },
  };
  return labels[status] || { label: status, class: 'badge-gray' };
}

function getNoticeTypeLabel(type: NoticeType) {
  const labels: Record<NoticeType, { label: string; class: string }> = {
    policy: { label: 'Policy', class: 'badge-primary' },
    rule: { label: 'Rule', class: 'badge-success' },
    circular: { label: 'Circular', class: 'badge-warning' },
    exam: { label: 'Exam', class: 'badge-danger' },
    event: { label: 'Event', class: 'badge-primary' },
    update: { label: 'Update', class: 'badge-gray' },
  };
  return labels[type] || { label: type, class: 'badge-gray' };
}