/** Admin/Teacher delivery report page */
import { useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { noticesApi } from '../../services/api';
import { cn, formatDateTime, formatDate } from '../../utils/helpers';
import { getNoticeStatusLabel, getNoticeTypeLabel } from '../../utils/helpers';
import { AlertCircle, Download, Eye, Users, Filter } from 'lucide-react';

export function DeliveryReportPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [page, setPage] = useState(1);
  const [statusFilter, setStatusFilter] = useState<string>('');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [showFilters, setShowFilters] = useState(false);

  const { data: notice, isLoading: noticeLoading } = useQuery({
    queryKey: ['notice', id],
    queryFn: () => noticesApi.get(id!),
    enabled: !!id,
  });

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['delivery-report', id, page, statusFilter, dateFrom, dateTo],
    queryFn: () => noticesApi.getDeliveryReport(id!, statusFilter, dateFrom, dateTo, page, 20),
    enabled: !!id,
  });

  const exportCSV = () => {
    if (!data) return;
    const headers = ['Name', 'Email', 'Group', 'Status', 'First Opened', 'Last Opened', 'Acknowledged', 'Done', 'Task Due'];
    const rows = data.items.map((item: any) => [
      item.user.full_name,
      item.user.email,
      item.academic_group || '—',
      item.status,
      item.first_opened_at ? formatDateTime(item.first_opened_at) : '—',
      item.last_opened_at ? formatDateTime(item.last_opened_at) : '—',
      item.acknowledged_at ? formatDateTime(item.acknowledged_at) : '—',
      item.done_at ? formatDateTime(item.done_at) : '—',
      item.task_due_date ? formatDate(item.task_due_date) : '—',
    ]);
    const csv = [headers, ...rows].map((r: string[]) => r.map((v: string) => `"${v}"`).join(',')).join('\n');
    const blob = new Blob([csv], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `delivery-report-${notice?.title || 'report'}-${new Date().toISOString().slice(0, 10)}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleFilterChange = () => {
    setPage(1);
    refetch();
  };

  const clearFilters = () => {
    setStatusFilter('');
    setDateFrom('');
    setDateTo('');
    setPage(1);
    refetch();
  };

  const getStatusBadge = (status: string) => {
    const labels: Record<string, { label: string; class: string }> = {
      delivered: { label: 'Delivered', class: 'badge-gray' },
      opened: { label: 'Opened', class: 'badge-primary' },
      acknowledged: { label: 'Acknowledged', class: 'badge-warning' },
      done: { label: 'Done', class: 'badge-success' },
    };
    return labels[status] || { label: status, class: 'badge-gray' };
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

  const statusInfo = getNoticeStatusLabel(notice.status);
  const typeInfo = getNoticeTypeLabel(notice.type);

  return (
    <div className="max-w-7xl mx-auto space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">{notice.title}</h1>
          <div className="flex items-center gap-2 mt-1">
            <span className={cn('badge', typeInfo.class)}>{typeInfo.label}</span>
            <span className={cn('badge', statusInfo.class)}>{statusInfo.label}</span>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <button onClick={exportCSV} className="btn-secondary">
            <Download className="h-4 w-4 mr-2" /> Export CSV
          </button>
          <button onClick={() => navigate(-1)} className="btn-ghost p-2"><Eye className="h-4 w-4" /></button>
        </div>
      </div>

      <div className="card">
        <div className="p-4 border-b border-gray-200 flex flex-wrap items-center gap-4">
          <div className="flex items-center gap-4 text-sm text-gray-500">
            <span className="flex items-center gap-1">Total: <span className="font-medium">{data?.total || 0}</span></span>
            <span className="flex items-center gap-1">Delivered: <span className="font-medium text-gray-600">{data?.stats?.delivered || 0}</span></span>
            <span className="flex items-center gap-1">Opened: <span className="font-medium text-primary-600">{data?.stats?.opened || 0}</span></span>
            <span className="flex items-center gap-1">Acknowledged: <span className="font-medium text-yellow-600">{data?.stats?.acknowledged || 0}</span></span>
            <span className="flex items-center gap-1">Done: <span className="font-medium text-green-600">{data?.stats?.done || 0}</span></span>
          </div>
        </div>

        {/* Filters */}
        <button onClick={() => setShowFilters(!showFilters)} className="m-4 btn-secondary text-sm">
          <Filter className="h-4 w-4 mr-1" /> {showFilters ? 'Hide' : 'Show'} Filters
        </button>

        {showFilters && (
          <div className="mx-4 mb-4 p-4 bg-gray-50 rounded-lg space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
              <div>
                <label className="label">Status</label>
                <select value={statusFilter} onChange={e => { setStatusFilter(e.target.value); handleFilterChange(); }} className="input">
                  <option value="">All Statuses</option>
                  <option value="delivered">Delivered</option>
                  <option value="opened">Opened</option>
                  <option value="acknowledged">Acknowledged</option>
                  <option value="done">Done</option>
                </select>
              </div>
              <div>
                <label className="label">Opened From</label>
                <input type="date" value={dateFrom} onChange={e => { setDateFrom(e.target.value); handleFilterChange(); }} className="input" />
              </div>
              <div>
                <label className="label">Opened To</label>
                <input type="date" value={dateTo} onChange={e => { setDateTo(e.target.value); handleFilterChange(); }} className="input" />
              </div>
              <div className="flex items-end">
                <button onClick={clearFilters} className="btn-secondary text-sm">Clear Filters</button>
              </div>
            </div>
          </div>
        )}

        {/* Delivery Table */}
        <div className="overflow-hidden">
          {isLoading ? (
            <div className="p-8 text-center"><div className="animate-spin rounded-full h-8 w-8 border-4 border-primary-500 border-t-transparent mx-auto" /></div>
          ) : data?.items.length === 0 ? (
            <div className="p-12 text-center">
              <Users className="h-12 w-12 text-gray-300 mx-auto mb-4" />
              <h3 className="text-lg font-medium text-gray-900 mb-1">No recipients found</h3>
              <p className="text-gray-500">No delivery records match your filters</p>
            </div>
          ) : (
            <>
              <div className="table-container">
                <table className="table">
                  <thead>
                    <tr>
                      <th>Recipient</th>
                      <th>Group</th>
                      <th>Status</th>
                      <th>First Opened</th>
                      <th>Last Opened</th>
                      <th>Acknowledged</th>
                      <th>Done</th>
                      <th>Task Due</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data?.items.map((item: any) => {
                      const statusBadge = getStatusBadge(item.status);
                      return (
                        <tr key={item.id}>
                          <td>
                            <div>
                              <p className="font-medium text-gray-900">{item.user.full_name}</p>
                              <p className="text-sm text-gray-500">{item.user.email}</p>
                            </div>
                          </td>
                          <td>{item.academic_group || '—'}</td>
                          <td><span className={cn('badge', statusBadge.class)}>{statusBadge.label}</span></td>
                          <td className="text-sm text-gray-500">{item.first_opened_at ? formatDateTime(item.first_opened_at) : '—'}</td>
                          <td className="text-sm text-gray-500">{item.last_opened_at ? formatDateTime(item.last_opened_at) : '—'}</td>
                          <td className="text-sm text-gray-500">{item.acknowledged_at ? formatDateTime(item.acknowledged_at) : '—'}</td>
                          <td className="text-sm text-gray-500">{item.done_at ? formatDateTime(item.done_at) : '—'}</td>
                          <td className="text-sm text-gray-500">{item.task_due_date ? formatDate(item.task_due_date) : '—'}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>

              {/* Pagination */}
              {data && data.total_pages > 1 && (
                <div className="p-4 border-t border-gray-200 flex items-center justify-between">
                  <p className="text-sm text-gray-500">
                    Showing {((data.page - 1) * data.page_size) + 1} to {Math.min(data.page * data.page_size, data.total)} of {data.total} recipients
                  </p>
                  <div className="flex gap-2">
                    <button onClick={() => setPage(p => Math.max(1, p - 1))} disabled={page === 1} className="btn-secondary text-sm">Previous</button>
                    <button onClick={() => setPage(p => Math.min(data.total_pages, p + 1))} disabled={page === data.total_pages} className="btn-secondary text-sm">Next</button>
                  </div>
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}