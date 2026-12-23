/** Staff/admin dashboard: list notices and manage the ones they own. */
import { useMemo, useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import toast from 'react-hot-toast';
import { noticesApi } from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import { cn, formatDate, formatDateTime, getNoticeStatusLabel, getNoticeTypeLabel, truncate } from '../../utils/helpers';
import { Notice } from '../../types';
import { Calendar, Clock, AlertCircle, FileText, Eye, Plus, Trash2 } from 'lucide-react';

type TabId = 'all' | 'active' | 'upcoming';

const TABS: { id: TabId; label: string }[] = [
  { id: 'all', label: 'All' },
  { id: 'active', label: 'Active' },
  { id: 'upcoming', label: 'Upcoming' },
];

export function StaffDashboard() {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const [tab, setTab] = useState<TabId>('all');
  const [onlyMine, setOnlyMine] = useState(false);

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['staff-notices', tab],
    queryFn: async () => (await noticesApi.list(true)).data,
  });

  const notices = useMemo<Notice[]>(() => data ?? [], [data]);

  const filtered = useMemo(() => {
    return notices.filter((notice) => {
      if (tab === 'active' && notice.status !== 'active') return false;
      if (tab === 'upcoming' && notice.status !== 'scheduled') return false;
      if (onlyMine && notice.created_by !== user?.id) return false;
      return true;
    });
  }, [notices, tab, onlyMine, user?.id]);

  const withdrawMutation = useMutation({
    mutationFn: (id: number) => noticesApi.withdraw(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['staff-notices'] });
      toast.success('Notice withdrawn');
    },
    onError: (err: unknown) => {
      toast.error(err instanceof Error ? err.message : 'Failed to withdraw notice');
    },
  });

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
          <h1 className="text-2xl font-bold text-gray-900">My Notices</h1>
          <p className="text-gray-500">Create and manage notices for your assigned classes</p>
        </div>
        <Link to="/notices/create" className="btn-primary">
          <Plus className="h-4 w-4 mr-2" />
          Create Notice
        </Link>
      </div>

      <div className="card p-4">
        <div className="flex flex-col sm:flex-row sm:items-end gap-4">
          <div className="sm:w-56">
            <label className="label">Show</label>
            <select
              value={tab}
              onChange={(e) => setTab(e.target.value as TabId)}
              className="input"
            >
              {TABS.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.label}
                </option>
              ))}
            </select>
          </div>
          <label className="flex items-center gap-2 pb-2 text-sm text-gray-700">
            <input
              type="checkbox"
              checked={onlyMine}
              onChange={(e) => setOnlyMine(e.target.checked)}
              className="rounded border-gray-300"
            />
            Only my notices
          </label>
          <div className="text-sm text-gray-500 sm:ml-auto">
            {filtered.length} notice{filtered.length === 1 ? '' : 's'}
          </div>
        </div>
      </div>

      <div className="card overflow-hidden">
        <div className="divide-y divide-gray-100">
          {filtered.length === 0 ? (
            <div className="p-12 text-center">
              <FileText className="h-12 w-12 text-gray-300 mx-auto mb-4" />
              <h3 className="text-lg font-medium text-gray-900 mb-1">No notices yet</h3>
              <p className="text-gray-500">Create your first notice to get started</p>
            </div>
          ) : (
            filtered.map((notice) => (
              <StaffNoticeRow
                key={notice.id}
                notice={notice}
                canManage={user?.role === 'admin' || notice.created_by === user?.id}
                onWithdraw={() => {
                  if (window.confirm('Withdraw this notice? Students will no longer see it.')) {
                    withdrawMutation.mutate(notice.id);
                  }
                }}
                withdrawing={withdrawMutation.isPending}
              />
            ))
          )}
        </div>
      </div>
    </div>
  );
}

function StaffNoticeRow({
  notice,
  canManage,
  onWithdraw,
  withdrawing,
}: {
  notice: Notice;
  canManage: boolean;
  onWithdraw: () => void;
  withdrawing: boolean;
}) {
  const status = getNoticeStatusLabel(notice.status);
  const type = getNoticeTypeLabel(notice.type);

  return (
    <div className="p-4 hover:bg-gray-50">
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
              {notice.target_level ? ` • ${notice.target_level}` : ''} • v{notice.version}
            </span>
          </div>
        </div>
        <div className="flex items-center gap-2 sm:ml-4">
          <Link to={`/notices/${notice.id}`} className="btn-secondary text-sm">
            <Eye className="h-4 w-4 mr-1" />
            View
          </Link>
          {canManage && notice.status === 'active' && (
            <button
              onClick={onWithdraw}
              disabled={withdrawing}
              className="btn-ghost text-sm text-red-600 disabled:opacity-50"
            >
              <Trash2 className="h-4 w-4 mr-1" />
              {withdrawing ? 'Withdrawing...' : 'Withdraw'}
            </button>
          )}
        </div>
      </div>
    </div>
  );
}