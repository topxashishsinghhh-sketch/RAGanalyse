/** Admin users management page. */
import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import axios from 'axios';
import toast from 'react-hot-toast';
import { usersApi } from '../../services/api';
import { cn, formatDate } from '../../utils/helpers';
import { Role, User, UserUpdate } from '../../types';
import { Plus, Search, Edit, Trash2, Key, User as UserIcon } from 'lucide-react';

function errorMessage(err: unknown): string {
  if (axios.isAxiosError<{ detail?: string }>(err)) {
    const detail = err.response?.data?.detail;
    if (typeof detail === 'string') return detail;
  }
  return err instanceof Error ? err.message : 'Something went wrong';
}

export function AdminUsersPage() {
  const [search, setSearch] = useState('');
  const [roleFilter, setRoleFilter] = useState<Role | 'all'>('all');
  const [showCreate, setShowCreate] = useState(false);
  const [editing, setEditing] = useState<User | null>(null);
  const [resetting, setResetting] = useState<User | null>(null);
  const [newPassword, setNewPassword] = useState('');
  const queryClient = useQueryClient();

  const { data: users = [], isLoading, error } = useQuery({
    queryKey: ['admin-users'],
    queryFn: async () => (await usersApi.list()).data,
  });

  const createMutation = useMutation({
    mutationFn: (data: { email: string; password: string; full_name: string; role: Role }) =>
      usersApi.create(data).then((response) => response.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-users'] });
      setShowCreate(false);
      toast.success('User created');
    },
    onError: (err: unknown) => toast.error(errorMessage(err)),
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: number; data: UserUpdate }) =>
      usersApi.update(id, data).then((response) => response.data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-users'] });
      setEditing(null);
      toast.success('User updated');
    },
    onError: (err: unknown) => toast.error(errorMessage(err)),
  });

  const deleteMutation = useMutation({
    mutationFn: (id: number) => usersApi.remove(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-users'] });
      toast.success('User deleted');
    },
    onError: (err: unknown) => toast.error(errorMessage(err)),
  });

  const resetMutation = useMutation({
    mutationFn: (data: { id: number; new_password: string }) =>
      usersApi.resetPassword(data.id, data.new_password),
    onSuccess: () => {
      setResetting(null);
      setNewPassword('');
      toast.success('Password reset');
    },
    onError: (err: unknown) => toast.error(errorMessage(err)),
  });

  const filtered = users.filter((user) => {
    if (roleFilter !== 'all' && user.role !== roleFilter) return false;
    if (search.trim()) {
      const term = search.trim().toLowerCase();
      return (
        user.full_name.toLowerCase().includes(term) || user.email.toLowerCase().includes(term)
      );
    }
    return true;
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">User Management</h1>
          <p className="text-gray-500">Manage system users and their roles</p>
        </div>
        <button onClick={() => setShowCreate(true)} className="btn-primary">
          <Plus className="h-4 w-4 mr-2" />
          Add User
        </button>
      </div>

      <div className="card p-4">
        <div className="flex flex-col sm:flex-row gap-4">
          <div className="flex-1">
            <label className="label">Search</label>
            <div className="relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-400" />
              <input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search by name or email..."
                className="input pl-10"
              />
            </div>
          </div>
          <div className="sm:w-48">
            <label className="label">Role</label>
            <select
              value={roleFilter}
              onChange={(e) => setRoleFilter(e.target.value as Role | 'all')}
              className="input"
            >
              <option value="all">All Roles</option>
              <option value="admin">Admin</option>
              <option value="teacher">Teacher</option>
              <option value="student">Student</option>
              <option value="parent">Parent</option>
            </select>
          </div>
        </div>
      </div>

      <div className="card overflow-hidden">
        {isLoading ? (
          <div className="p-8 text-center">
            <div className="animate-spin rounded-full h-8 w-8 border-4 border-primary-500 border-t-transparent mx-auto" />
          </div>
        ) : error ? (
          <div className="p-8 text-center text-red-600">{errorMessage(error)}</div>
        ) : (
          <div className="table-container">
            <table className="table">
              <thead>
                <tr>
                  <th>User</th>
                  <th>Role</th>
                  <th>Status</th>
                  <th>Verified</th>
                  <th>Created</th>
                  <th className="text-right">Actions</th>
                </tr>
              </thead>
              <tbody>
                {filtered.length === 0 ? (
                  <tr>
                    <td colSpan={6} className="text-center py-8 text-gray-500">
                      No users found
                    </td>
                  </tr>
                ) : (
                  filtered.map((user) => (
                    <tr key={user.id}>
                      <td>
                        <div className="flex items-center gap-3">
                          <div className="w-8 h-8 rounded-full bg-primary-100 flex items-center justify-center">
                            <UserIcon className="h-4 w-4 text-primary-600" />
                          </div>
                          <div>
                            <p className="font-medium text-gray-900">{user.full_name}</p>
                            <p className="text-sm text-gray-500">{user.email}</p>
                          </div>
                        </div>
                      </td>
                      <td>
                        <span className={cn('badge', roleBadgeClass(user.role))}>
                          {roleLabel(user.role)}
                        </span>
                      </td>
                      <td>
                        <span className={cn('badge', user.is_active ? 'badge-success' : 'badge-danger')}>
                          {user.is_active ? 'Active' : 'Inactive'}
                        </span>
                      </td>
                      <td>
                        <span className={cn('badge', user.is_verified ? 'badge-success' : 'badge-gray')}>
                          {user.is_verified ? 'Verified' : 'Unverified'}
                        </span>
                      </td>
                      <td className="text-sm text-gray-500">{formatDate(user.created_at)}</td>
                      <td className="text-right">
                        <div className="flex items-center justify-end gap-2">
                          <button
                            onClick={() => setEditing(user)}
                            className="btn-ghost p-2"
                            title="Edit"
                          >
                            <Edit className="h-4 w-4" />
                          </button>
                          <button
                            onClick={() => {
                              setResetting(user);
                              setNewPassword('');
                            }}
                            className="btn-ghost p-2"
                            title="Reset password"
                          >
                            <Key className="h-4 w-4" />
                          </button>
                          <button
                            onClick={() => {
                              if (window.confirm(`Delete ${user.full_name}?`)) {
                                deleteMutation.mutate(user.id);
                              }
                            }}
                            className="btn-ghost p-2 text-red-600"
                            title="Delete"
                          >
                            <Trash2 className="h-4 w-4" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {showCreate && (
        <CreateUserModal
          onClose={() => setShowCreate(false)}
          onSubmit={(data: { email: string; password: string; full_name: string; role: Role }) =>
            createMutation.mutate(data)
          }
          isLoading={createMutation.isPending}
        />
      )}

      {editing && (
        <EditUserModal
          user={editing}
          onClose={() => setEditing(null)}
          onSubmit={(data: UserUpdate) => updateMutation.mutate({ id: editing.id, data })}
          isLoading={updateMutation.isPending}
        />
      )}

      {resetting && (
        <ResetPasswordModal
          user={resetting}
          onClose={() => setResetting(null)}
          onSubmit={(e: React.FormEvent) => {
            e.preventDefault();
            if (newPassword.length < 8) {
              toast.error('Password must be at least 8 characters');
              return;
            }
            resetMutation.mutate({ id: resetting.id, new_password: newPassword });
          }}
          value={newPassword}
          onChange={setNewPassword}
          isLoading={resetMutation.isPending}
        />
      )}
    </div>
  );
}

function roleLabel(role: Role): string {
  return role.charAt(0).toUpperCase() + role.slice(1);
}

function roleBadgeClass(role: Role): string {
  switch (role) {
    case 'admin':
      return 'badge-danger';
    case 'teacher':
      return 'badge-primary';
    case 'student':
      return 'badge-success';
    default:
      return 'badge-gray';
  }
}

function CreateUserModal({
  onClose,
  onSubmit,
  isLoading,
}: {
  onClose: () => void;
  onSubmit: (data: { email: string; password: string; full_name: string; role: Role }) => void;
  isLoading: boolean;
}) {
  const [formData, setFormData] = useState({
    email: '',
    password: '',
    full_name: '',
    role: 'student' as Role,
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSubmit(formData);
  };

  return (
    <Modal title="Create User" onClose={onClose}>
      <form onSubmit={handleSubmit} className="space-y-4">
        <div>
          <label className="label">Email *</label>
          <input
            type="email"
            value={formData.email}
            onChange={(e) => setFormData({ ...formData, email: e.target.value })}
            className="input"
            required
          />
        </div>
        <div>
          <label className="label">Password *</label>
          <input
            type="password"
            value={formData.password}
            onChange={(e) => setFormData({ ...formData, password: e.target.value })}
            className="input"
            required
            minLength={8}
          />
        </div>
        <div>
          <label className="label">Full Name *</label>
          <input
            value={formData.full_name}
            onChange={(e) => setFormData({ ...formData, full_name: e.target.value })}
            className="input"
            required
          />
        </div>
        <div>
          <label className="label">Role *</label>
          <select
            value={formData.role}
            onChange={(e) => setFormData({ ...formData, role: e.target.value as Role })}
            className="input"
            required
          >
            <option value="student">Student</option>
            <option value="teacher">Teacher</option>
            <option value="admin">Admin</option>
            <option value="parent">Parent</option>
          </select>
        </div>
        <ModalActions onClose={onClose} isLoading={isLoading} label="Create User" />
      </form>
    </Modal>
  );
}

function EditUserModal({
  user,
  onClose,
  onSubmit,
  isLoading,
}: {
  user: User;
  onClose: () => void;
  onSubmit: (data: Partial<User>) => void;
  isLoading: boolean;
}) {
  const [formData, setFormData] = useState({
    full_name: user.full_name,
    email: user.email,
    role: user.role,
    is_active: user.is_active,
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSubmit(formData);
  };

  return (
    <Modal title="Edit User" onClose={onClose}>
      <form onSubmit={handleSubmit} className="space-y-4">
        <div>
          <label className="label">Full Name</label>
          <input
            value={formData.full_name}
            onChange={(e) => setFormData({ ...formData, full_name: e.target.value })}
            className="input"
          />
        </div>
        <div>
          <label className="label">Email</label>
          <input
            type="email"
            value={formData.email}
            onChange={(e) => setFormData({ ...formData, email: e.target.value })}
            className="input"
          />
        </div>
        <div>
          <label className="label">Role</label>
          <select
            value={formData.role}
            onChange={(e) => setFormData({ ...formData, role: e.target.value as Role })}
            className="input"
          >
            <option value="student">Student</option>
            <option value="teacher">Teacher</option>
            <option value="admin">Admin</option>
            <option value="parent">Parent</option>
          </select>
        </div>
        <label className="flex items-center gap-2 text-sm text-gray-700">
          <input
            type="checkbox"
            checked={formData.is_active}
            onChange={(e) => setFormData({ ...formData, is_active: e.target.checked })}
            className="rounded border-gray-300"
          />
          Active
        </label>
        <ModalActions onClose={onClose} isLoading={isLoading} label="Save Changes" />
      </form>
    </Modal>
  );
}

function ResetPasswordModal({
  user,
  onClose,
  onSubmit,
  value,
  onChange,
  isLoading,
}: {
  user: User;
  onClose: () => void;
  onSubmit: (e: React.FormEvent) => void;
  value: string;
  onChange: (value: string) => void;
  isLoading: boolean;
}) {
  return (
    <Modal title={`Reset Password — ${user.full_name}`} onClose={onClose}>
      <form onSubmit={onSubmit} className="space-y-4">
        <div>
          <label className="label">New Password *</label>
          <input
            type="password"
            value={value}
            onChange={(e) => onChange(e.target.value)}
            className="input"
            required
            minLength={8}
            autoFocus
          />
        </div>
        <ModalActions onClose={onClose} isLoading={isLoading} label="Reset Password" />
      </form>
    </Modal>
  );
}

function Modal({ title, onClose, children }: { title: string; onClose: () => void; children: React.ReactNode }) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
      <div className="bg-white rounded-xl shadow-xl max-w-md w-full">
        <div className="p-6 border-b border-gray-200 flex items-center justify-between">
          <h2 className="text-xl font-bold">{title}</h2>
          <button onClick={onClose} className="text-gray-500 hover:text-gray-700" aria-label="Close">
            ✕
          </button>
        </div>
        <div className="p-6">{children}</div>
      </div>
    </div>
  );
}

function ModalActions({
  onClose,
  isLoading,
  label,
}: {
  onClose: () => void;
  isLoading: boolean;
  label: string;
}) {
  return (
    <div className="flex justify-end gap-3 pt-4 border-t border-gray-200">
      <button type="button" onClick={onClose} className="btn-secondary" disabled={isLoading}>
        Cancel
      </button>
      <button type="submit" className="btn-primary" disabled={isLoading}>
        {isLoading ? 'Saving...' : label}
      </button>
    </div>
  );
}