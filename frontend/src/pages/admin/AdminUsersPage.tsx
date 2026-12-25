/** Admin users management page */
import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { usersApi } from '../../services/api';
import { cn, formatDate, formatDateTime } from '../../utils/helpers';
import { User, Role } from '../../types';
import { Plus, Search, Edit, Trash2, Shield, UserCheck, UserX, MoreVertical, Mail, User as UserIcon } from 'lucide-react';

const ROLES: Role[] = ['admin', 'teacher', 'student'];

export function AdminUsersPage() {
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const [roleFilter, setRoleFilter] = useState<Role | 'all'>('all');
  const [showCreate, setShowCreate] = useState(false);
  const queryClient = useQueryClient();

  const { data, isLoading } = useQuery({
    queryKey: ['admin-users', page, search, roleFilter],
    queryFn: () => usersApi.list({ page, page_size: 20, role: roleFilter !== 'all' ? roleFilter : undefined, search: search || undefined }),
  });

  const createMutation = useMutation({
    mutationFn: (data: any) => usersApi.create(data),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['admin-users'] }); setShowCreate(false); toast.success('User created'); },
    onError: () => toast.error('Failed to create user'),
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: string; data: any }) => usersApi.update(id, data),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['admin-users'] }); toast.success('User updated'); },
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => usersApi.delete(id),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['admin-users'] }); toast.success('User deactivated'); },
  });

  const users = data?.items || [];
  const totalPages = data?.total_pages || 1;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">User Management</h1>
          <p className="text-gray-500">Manage system users and their roles</p>
        </div>
        <button onClick={() => setShowCreate(true)} className="btn-primary"><Plus className="h-4 w-4 mr-2" /> Add User</button>
      </div>

      {/* Filters */}
      <div className="card p-4">
        <div className="flex flex-col sm:flex-row gap-4">
          <div className="flex-1">
            <label className="label">Search</label>
            <div className="relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-400" />
              <input value={search} onChange={e => setSearch(e.target.value)} onKeyDown={e => e.key === 'Enter' && setPage(1)} placeholder="Search by name or email..." className="input pl-10" />
            </div>
          </div>
          <div className="sm:w-48">
            <label className="label">Role</label>
            <select value={roleFilter} onChange={e => { setRoleFilter(e.target.value as Role | 'all'); setPage(1); }} className="input">
              <option value="all">All Roles</option>
              <option value="admin">Admin</option>
              <option value="teacher">Teacher</option>
              <option value="student">Student</option>
            </select>
          </div>
        </div>
      </div>

      {/* Users Table */}
      <div className="card overflow-hidden">
        {isLoading ? (
          <div className="p-8 text-center"><div className="animate-spin rounded-full h-8 w-8 border-4 border-primary-500 border-t-transparent mx-auto" /></div>
        ) : (
          <>
            <div className="table-container">
              <table className="table">
                <thead>
                  <tr>
                    <th>User</th>
                    <th>Role</th>
                    <th>Status</th>
                    <th>Last Login</th>
                    <th>Created</th>
                    <th className="text-right">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {users.length === 0 ? (
                    <tr><td colSpan={6} className="text-center py-8 text-gray-500">No users found</td></tr>
                  ) : (
                    users.map((user: User) => (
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
                          <span className={cn('badge', getRoleBadgeClass(user.role))}>{getRoleLabel(user.role)}</span>
                        </td>
                        <td>
                          <span className={cn('badge', user.is_active ? 'badge-success' : 'badge-danger')}>
                            {user.is_active ? 'Active' : 'Inactive'}
                          </span>
                        </td>
                        <td className="text-sm text-gray-500">{user.last_login_at ? formatDateTime(user.last_login_at) : 'Never'}</td>
                        <td className="text-sm text-gray-500">{formatDate(user.created_at)}</td>
                        <td className="text-right">
                          <div className="flex items-center justify-end gap-2">
                            <button onClick={() => handleRoleChange(user)} className="btn-ghost p-2" title="Change Role">
                              <Shield className="h-4 w-4" />
                            </button>
                            <button onClick={() => handleToggleActive(user)} className={cn('btn-ghost p-2', user.is_active ? '' : 'text-green-600')} title={user.is_active ? 'Deactivate' : 'Activate'}>
                              {user.is_active ? <UserX className="h-4 w-4" /> : <UserCheck className="h-4 w-4" />}
                            </button>
                            <button onClick={() => handleEdit(user)} className="btn-ghost p-2" title="Edit"><Edit className="h-4 w-4" /></button>
                          </div>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>

            {/* Pagination */}
            {totalPages > 1 && (
              <div className="p-4 border-t border-gray-200 flex items-center justify-between">
                <p className="text-sm text-gray-500">Page {page} of {totalPages}</p>
                <div className="flex gap-2">
                  <button onClick={() => setPage(p => Math.max(1, p - 1))} disabled={page === 1} className="btn-secondary text-sm">Previous</button>
                  <button onClick={() => setPage(p => Math.min(totalPages, p + 1))} disabled={page === totalPages} className="btn-secondary text-sm">Next</button>
                </div>
              </div>
            )}
          </>
        )}
      </div>

      {/* Create User Modal */}
      {showCreate && <CreateUserModal onClose={() => setShowCreate(false)} onSubmit={createMutation.mutate} isLoading={createMutation.isPending} />}

      {/* Edit User Modal */}
      {editingUser && <EditUserModal user={editingUser} onClose={() => setEditingUser(null)} onSubmit={updateMutation.mutate} isLoading={updateMutation.isPending} />}
    </div>
  );
}

const [editingUser, setEditingUser] = useState<User | null>(null);

const handleRoleChange = (user: User) => {
  // Simple role cycle for demo
  const roleOrder: Role[] = ['student', 'teacher', 'admin'];
  const currentIndex = roleOrder.indexOf(user.role);
  const nextRole = roleOrder[(currentIndex + 1) % roleOrder.length];
  if (confirm(`Change ${user.full_name} role to ${nextRole}?`)) {
    updateMutation.mutate({ id: user.id, data: { role: nextRole } });
  }
};

const handleToggleActive = (user: User) => {
  if (confirm(`${user.is_active ? 'Deactivate' : 'Activate'} ${user.full_name}?`)) {
    updateMutation.mutate({ id: user.id, data: { is_active: !user.is_active } });
  }
};

const handleEdit = (user: User) => {
  setEditingUser(user);
};

function getRoleLabel(role: Role): string {
  return role.charAt(0).toUpperCase() + role.slice(1);
}

function getRoleBadgeClass(role: Role): string {
  switch (role) {
    case 'admin': return 'badge-danger';
    case 'teacher': return 'badge-primary';
    case 'student': return 'badge-success';
    default: return 'badge-gray';
  }
}

import { useState } from 'react';
import { toast } from 'react-hot-toast';

function CreateUserModal({ onClose, onSubmit, isLoading }: any) {
  const [formData, setFormData] = useState({ email: '', password: '', full_name: '', role: 'student' });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSubmit(formData);
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
      <div className="bg-white rounded-xl shadow-xl max-w-md w-full">
        <div className="p-6 border-b border-gray-200 flex items-center justify-between">
          <h2 className="text-xl font-bold">Create User</h2>
          <button onClick={onClose} className="text-gray-500 hover:text-gray-700">✕</button>
        </div>
        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          <div><label className="label">Email *</label><input value={formData.email} onChange={e => setFormData({...formData, email: e.target.value})} type="email" className="input" required /></div>
          <div><label className="label">Password *</label><input value={formData.password} onChange={e => setFormData({...formData, password: e.target.value})} type="password" className="input" required minLength={8} /></div>
          <div><label className="label">Full Name *</label><input value={formData.full_name} onChange={e => setFormData({...formData, full_name: e.target.value})} className="input" required /></div>
          <div><label className="label">Role *</label><select value={formData.role} onChange={e => setFormData({...formData, role: e.target.value})} className="input" required><option value="student">Student</option><option value="teacher">Teacher</option><option value="admin">Admin</option></select></div>
          <div className="flex justify-end gap-3 pt-4 border-t border-gray-200">
            <button type="button" onClick={onClose} className="btn-secondary" disabled={isLoading}>Cancel</button>
            <button type="submit" className="btn-primary" disabled={isLoading}>{isLoading ? 'Creating...' : 'Create User'}</button>
          </div>
        </form>
      </div>
    </div>
  );
}

function EditUserModal({ user, onClose, onSubmit, isLoading }: any) {
  const [formData, setFormData] = useState({ full_name: user.full_name, email: user.email, role: user.role, is_active: user.is_active });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSubmit({ id: user.id, data: formData });
    onClose();
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
      <div className="bg-white rounded-xl shadow-xl max-w-md w-full">
        <div className="p-6 border-b border-gray-200 flex items-center justify-between">
          <h2 className="text-xl font-bold">Edit User</h2>
          <button onClick={onClose} className="text-gray-500 hover:text-gray-700">✕</button>
        </div>
        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          <div><label className="label">Full Name</label><input value={formData.full_name} onChange={e => setFormData({...formData, full_name: e.target.value})} className="input" /></div>
          <div><label className="label">Email</label><input value={formData.email} onChange={e => setFormData({...formData, email: e.target.value})} type="email" className="input" /></div>
          <div><label className="label">Role</label><select value={formData.role} onChange={e => setFormData({...formData, role: e.target.value})} className="input"><option value="student">Student</option><option value="teacher">Teacher</option><option value="admin">Admin</option></select></div>
          <div className="flex items-center gap-2"><input type="checkbox" id="active" checked={formData.is_active} onChange={e => setFormData({...formData, is_active: e.target.checked})} /><label htmlFor="active">Active</label></div>
          <div className="flex justify-end gap-3 pt-4 border-t border-gray-200">
            <button type="button" onClick={onClose} className="btn-secondary" disabled={isLoading}>Cancel</button>
            <button type="submit" className="btn-primary" disabled={isLoading}>{isLoading ? 'Saving...' : 'Save Changes'}</button>
          </div>
        </form>
      </div>
    </div>
  );
}