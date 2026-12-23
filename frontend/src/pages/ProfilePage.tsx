/** Account page: current profile and password change. */
import { useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import toast from 'react-hot-toast';
import { authApi } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { cn, formatDate } from '../utils/helpers';
import { Key, User, Mail, Shield, LogOut } from 'lucide-react';

export function ProfilePage() {
  const { user, logout } = useAuth();
  const [oldPassword, setOldPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');

  const changeMutation = useMutation({
    mutationFn: () => authApi.changePassword(oldPassword, newPassword),
    onSuccess: () => {
      setOldPassword('');
      setNewPassword('');
      toast.success('Password changed');
    },
    onError: (err: unknown) =>
      toast.error(err instanceof Error ? err.message : 'Failed to change password'),
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (newPassword.length < 8) {
      toast.error('New password must be at least 8 characters');
      return;
    }
    changeMutation.mutate();
  };

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Profile</h1>
        <p className="text-gray-500">Your account details and password</p>
      </div>

      <div className="card p-6">
        <div className="flex items-center gap-4">
          <div className="w-14 h-14 rounded-full bg-primary-100 flex items-center justify-center">
            <User className="h-7 w-7 text-primary-600" />
          </div>
          <div>
            <h2 className="text-lg font-semibold text-gray-900">{user?.full_name}</h2>
            <p className="text-sm text-gray-500">{user?.email}</p>
          </div>
        </div>
        <div className="mt-4 grid grid-cols-1 sm:grid-cols-3 gap-4 text-sm">
          <div className="flex items-center gap-2">
            <Shield className="h-4 w-4 text-gray-400" />
            <span className="text-gray-500">Role</span>
            <span className="font-medium capitalize">{user?.role}</span>
          </div>
          <div className="flex items-center gap-2">
            <Mail className="h-4 w-4 text-gray-400" />
            <span className="text-gray-500">Verified</span>
            <span className="font-medium">{user?.is_verified ? 'Yes' : 'No'}</span>
          </div>
          <div className="flex items-center gap-2">
            <User className="h-4 w-4 text-gray-400" />
            <span className="text-gray-500">Member since</span>
            <span className="font-medium">{user ? formatDate(user.created_at) : '—'}</span>
          </div>
        </div>
      </div>

      <div className="card p-6">
        <h2 className="text-lg font-semibold text-gray-900 mb-4">Change Password</h2>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="label">Current Password *</label>
            <input
              type="password"
              value={oldPassword}
              onChange={(e) => setOldPassword(e.target.value)}
              className="input"
              required
              autoComplete="current-password"
            />
          </div>
          <div>
            <label className="label">New Password *</label>
            <input
              type="password"
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              className="input"
              required
              minLength={8}
              autoComplete="new-password"
            />
            <p className="mt-1 text-xs text-gray-500">At least 8 characters.</p>
          </div>
          <div className="flex items-center gap-3">
            <button type="submit" className="btn-primary" disabled={changeMutation.isPending}>
              <Key className="h-4 w-4 mr-2" />
              {changeMutation.isPending ? 'Updating...' : 'Update Password'}
            </button>
            <button type="button" onClick={() => { logout(); window.location.href = '/login'; }} className="btn-ghost text-sm">
              <LogOut className="h-4 w-4 mr-1" />
              Logout
            </button>
          </div>
        </form>
      </div>

      <div className="card p-4 text-sm text-gray-500">
        <span className={cn('badge', user?.is_active ? 'badge-success' : 'badge-danger')}>
          {user?.is_active ? 'Active account' : 'Inactive account'}
        </span>
      </div>
    </div>
  );
}