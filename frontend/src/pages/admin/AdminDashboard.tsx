/** Admin dashboard */
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import toast from 'react-hot-toast';
import { usersApi, noticesApi, studentProfilesApi } from '../../services/api';
import { cn, formatDateTime, getNoticeStatusLabel, getNoticeTypeLabel } from '../../utils/helpers';
import { Users, FileText, UserCheck, TrendingUp } from 'lucide-react';

const STAT_CARDS = [
  { name: 'Total Users', key: 'totalUsers', icon: Users, color: 'text-blue-600 bg-blue-100' },
  { name: 'Total Notices', key: 'totalNotices', icon: FileText, color: 'text-green-600 bg-green-100' },
  { name: 'Pending Approvals', key: 'pendingApprovals', icon: UserCheck, color: 'text-yellow-600 bg-yellow-100' },
  { name: 'Active Notices', key: 'activeNotices', icon: TrendingUp, color: 'text-purple-600 bg-purple-100' },
];

export function AdminDashboard() {
  const { data: usersData } = useQuery({ queryKey: ['admin-users'], queryFn: () => usersApi.list({ page_size: 1 }) });
  const { data: noticesData } = useQuery({ queryKey: ['admin-notices'], queryFn: () => noticesApi.list({ page_size: 1 }) });
  const { data: profilesData } = useQuery({ queryKey: ['admin-profiles'], queryFn: () => studentProfilesApi.list({ page_size: 1, status: 'pending' }) });

  const queryClient = useQueryClient();
  const { data: allUsers } = useQuery({ queryKey: ['admin-all-users'], queryFn: () => usersApi.list({ page_size: 100 }) });
  const userLabel = (id: string) => {
    const u = (allUsers as { items: { id: string; full_name: string; email: string }[] } | undefined)?.items.find(x => x.id === id);
    return u ? `${u.full_name} (${u.email})` : id;
  };
  const decide = useMutation({
    mutationFn: ({ id, action, reason }: { id: string; action: 'approve' | 'reject'; reason?: string }) =>
      studentProfilesApi.approve(id, { action, rejection_reason: reason }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['pending-profiles'] });
      queryClient.invalidateQueries({ queryKey: ['admin-profiles'] });
      toast.success('Saved');
    },
    onError: () => toast.error('Could not save the decision'),
  });

  const stats = {
    totalUsers: usersData?.total || 0,
    totalNotices: noticesData?.total || 0,
    pendingApprovals: profilesData?.total || 0,
    activeNotices: noticesData?.items.filter((n: any) => n.status === 'active').length || 0,
  };

  const { data: recentNotices } = useQuery({
    queryKey: ['recent-notices'],
    queryFn: () => noticesApi.list({ page: 1, page_size: 10 }),
  });

  const { data: pendingProfiles } = useQuery({
    queryKey: ['pending-profiles'],
    queryFn: () => studentProfilesApi.list({ page: 1, page_size: 5, status: 'pending' }),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Admin Dashboard</h1>
        <p className="text-gray-500">System overview and quick actions</p>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {STAT_CARDS.map((stat) => (
          <div key={stat.key} className="card p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-500">{stat.name}</p>
                <p className="text-3xl font-bold text-gray-900 mt-1">{stats[stat.key as keyof typeof stats]}</p>
              </div>
              <div className={cn('p-3 rounded-xl', stat.color)}>
                <stat.icon className="h-6 w-6" />
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Recent Notices & Pending Approvals */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Recent Notices */}
        <div className="card">
          <div className="p-4 border-b border-gray-200 flex items-center justify-between">
            <h2 className="text-lg font-semibold">Recent Notices</h2>
            <a href="/admin/notices" className="text-sm text-primary-600 hover:text-primary-500">View all</a>
          </div>
          <div className="divide-y divide-gray-100">
            {recentNotices?.items.slice(0, 5).map((notice: any) => (
              <div key={notice.id} className="p-4 flex items-center justify-between">
                <div className="flex-1 min-w-0">
                  <p className="font-medium text-gray-900 truncate">{notice.title}</p>
                  <p className="text-sm text-gray-500">{getNoticeTypeLabel(notice.type).label} • {formatDateTime(notice.posted_at)}</p>
                </div>
                <span className={cn('badge', getNoticeStatusLabel(notice.status).class)}>{getNoticeStatusLabel(notice.status).label}</span>
              </div>
            ))}
            {recentNotices?.items.length === 0 && (
              <div className="p-8 text-center text-gray-500">No notices yet</div>
            )}
          </div>
        </div>

        {/* Pending Approvals */}
        <div className="card">
          <div className="p-4 border-b border-gray-200 flex items-center justify-between">
            <h2 className="text-lg font-semibold">Pending Student Approvals</h2>
            <a href="/admin/users" className="text-sm text-primary-600 hover:text-primary-500">View all</a>
          </div>
          <div className="divide-y divide-gray-100">
            {pendingProfiles?.items.slice(0, 5).map((profile: any) => (
              <div key={profile.id} className="p-4 flex items-center justify-between">
                <div className="flex-1 min-w-0">
                  <p className="font-medium text-gray-900">{userLabel(profile.user_id)}</p>
                  <p className="text-sm text-gray-500">{profile.academic_group?.name} • {profile.roll_number || 'No roll number'}</p>
                </div>
                <div className="flex gap-2">
                  <button className="btn-primary text-sm" disabled={decide.isPending} onClick={() => decide.mutate({ id: profile.id, action: 'approve' })}>Approve</button>
                  <button className="btn-secondary text-sm" disabled={decide.isPending} onClick={() => {
                    const reason = window.prompt('Reason for rejection');
                    if (reason !== null) decide.mutate({ id: profile.id, action: 'reject', reason });
                  }}>Reject</button>
                </div>
              </div>
            ))}
            {pendingProfiles?.items.length === 0 && (
              <div className="p-8 text-center text-gray-500">No pending approvals</div>
            )}
          </div>
        </div>
      </div>

      {/* Quick Actions */}
      <div className="card">
        <div className="p-4 border-b border-gray-200">
          <h2 className="text-lg font-semibold">Quick Actions</h2>
        </div>
        <div className="p-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <a href="/admin/users" className="btn-secondary w-full justify-center">Manage Users</a>
          <a href="/admin/structure" className="btn-secondary w-full justify-center">College Structure</a>
          <a href="/notices/create" className="btn-primary w-full justify-center">Publish Notice</a>
          <a href="/search" className="btn-secondary w-full justify-center">Test Search</a>
        </div>
      </div>
    </div>
  );
}