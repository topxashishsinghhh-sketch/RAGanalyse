/** Admin dashboard: counts and recent notices. */
import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { usersApi, noticesApi } from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import { cn, formatDateTime, getNoticeStatusLabel, getNoticeTypeLabel } from '../../utils/helpers';
import { Users, FileText, CheckCircle, Plus } from 'lucide-react';

export function AdminDashboard() {
  const { user } = useAuth();

  const usersQuery = useQuery({
    queryKey: ['admin-users'],
    queryFn: async () => (await usersApi.list()).data,
  });

  const noticesQuery = useQuery({
    queryKey: ['admin-notices'],
    queryFn: async () => (await noticesApi.list(true)).data,
  });

  const users = usersQuery.data ?? [];
  const notices = noticesQuery.data ?? [];

  const activeCount = notices.filter((notice) => notice.status === 'active').length;
  const myCount = notices.filter((notice) => notice.created_by === user?.id).length;

  const stats = [
    { name: 'Total Users', value: users.length, icon: Users, color: 'text-blue-600 bg-blue-100' },
    { name: 'Total Notices', value: notices.length, icon: FileText, color: 'text-green-600 bg-green-100' },
    { name: 'Active Notices', value: activeCount, icon: CheckCircle, color: 'text-purple-600 bg-purple-100' },
    { name: 'My Notices', value: myCount, icon: FileText, color: 'text-yellow-600 bg-yellow-100' },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Admin Dashboard</h1>
        <p className="text-gray-500">System overview and quick actions</p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {stats.map((stat) => (
          <div key={stat.name} className="card p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-500">{stat.name}</p>
                <p className="text-3xl font-bold text-gray-900 mt-1">{stat.value}</p>
              </div>
              <div className={cn('p-3 rounded-xl', stat.color)}>
                <stat.icon className="h-6 w-6" />
              </div>
            </div>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card">
          <div className="p-4 border-b border-gray-200 flex items-center justify-between">
            <h2 className="text-lg font-semibold">Recent Notices</h2>
            <Link to="/staff/dashboard" className="text-sm text-primary-600 hover:text-primary-500">
              View all
            </Link>
          </div>
          <div className="divide-y divide-gray-100">
            {notices.slice(0, 5).map((notice) => (
              <Link
                key={notice.id}
                to={`/notices/${notice.id}`}
                className="p-4 flex items-center justify-between hover:bg-gray-50"
              >
                <div className="flex-1 min-w-0">
                  <p className="font-medium text-gray-900 truncate">{notice.title}</p>
                  <p className="text-sm text-gray-500">
                    {getNoticeTypeLabel(notice.type).label} • {formatDateTime(notice.posted_at)}
                  </p>
                </div>
                <span className={cn('badge', getNoticeStatusLabel(notice.status).class)}>
                  {getNoticeStatusLabel(notice.status).label}
                </span>
              </Link>
            ))}
            {notices.length === 0 && (
              <div className="p-8 text-center text-gray-500">No notices yet</div>
            )}
          </div>
        </div>

        <div className="card">
          <div className="p-4 border-b border-gray-200">
            <h2 className="text-lg font-semibold">Quick Actions</h2>
          </div>
          <div className="p-4 grid grid-cols-1 sm:grid-cols-2 gap-4">
            <Link to="/admin/users" className="btn-secondary w-full justify-center">
              Manage Users
            </Link>
            <Link to="/admin/structure" className="btn-secondary w-full justify-center">
              College Structure
            </Link>
            <Link to="/notices/create" className="btn-primary w-full justify-center">
              <Plus className="h-4 w-4 mr-2" />
              Publish Notice
            </Link>
            <Link to="/staff/dashboard" className="btn-secondary w-full justify-center">
              My Notices
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}