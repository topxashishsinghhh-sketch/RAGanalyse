/** Admin teacher assignments management page */
import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { usersApi, staffAssignmentsApi, academicGroupsApi } from '../../services/api';
import { cn } from '../../utils/helpers';
import { Plus, Search, Edit, Trash2, User as UserIcon } from 'lucide-react';
import { toast } from 'react-hot-toast';

export function StaffAssignmentsPage() {
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const [teacherFilter, setTeacherFilter] = useState<string>('');
  const [groupFilter, setGroupFilter] = useState<string>('');
  const [showCreate, setShowCreate] = useState(false);
  const [editingAssignment, setEditingAssignment] = useState<any>(null);
  const queryClient = useQueryClient();

  const { data: assignmentsData } = useQuery({
    queryKey: ['staff-assignments', page, search, teacherFilter, groupFilter],
    queryFn: () => staffAssignmentsApi.list({ page, page_size: 20, staff_id: teacherFilter || undefined, academic_group_id: groupFilter || undefined }),
  });

  const { data: teachersData } = useQuery({
    queryKey: ['teachers'],
    queryFn: () => usersApi.list({ role: 'teacher', page_size: 100 }),
  });

  const { data: groupsData } = useQuery({
    queryKey: ['academic-groups-all'],
    queryFn: () => academicGroupsApi.list({ page_size: 100, is_active: true }),
  });

  const createMutation = useMutation({
    mutationFn: (data: any) => staffAssignmentsApi.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['staff-assignments'] });
      toast.success('Assignment created');
      setShowCreate(false);
    },
    onError: () => toast.error('Failed to create assignment'),
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: string; data: any }) => staffAssignmentsApi.update(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['staff-assignments'] });
      toast.success('Assignment updated');
      setEditingAssignment(null);
    },
    onError: () => toast.error('Failed to update assignment'),
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => staffAssignmentsApi.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['staff-assignments'] });
      toast.success('Assignment deleted');
    },
    onError: () => toast.error('Failed to delete assignment'),
  });

  const teachers = teachersData?.items || [];
  const groups = groupsData?.items || [];
  const assignments = assignmentsData?.items || [];
  const totalPages = assignmentsData?.total_pages || 1;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Teacher Assignments</h1>
          <p className="text-gray-500">Assign teachers to academic groups for publishing notices</p>
        </div>
        <button onClick={() => setShowCreate(true)} className="btn-primary">
          <Plus className="h-4 w-4 mr-2" /> Assign Teacher
        </button>
      </div>

      {/* Filters */}
      <div className="card p-4">
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <label className="label">Search Teacher</label>
            <div className="relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-400" />
              <input
                value={search}
                onChange={e => { setSearch(e.target.value); setPage(1); }}
                placeholder="Search by teacher name or email..."
                className="input pl-10"
              />
            </div>
          </div>
          <div className="sm:w-64">
            <label className="label">Teacher</label>
            <select
              value={teacherFilter}
              onChange={e => { setTeacherFilter(e.target.value); setPage(1); }}
              className="input"
            >
              <option value="">All Teachers</option>
              {teachers.map((t: any) => (
                <option key={t.id} value={t.id}>{t.full_name} ({t.email})</option>
              ))}
            </select>
          </div>
          <div className="sm:w-64">
            <label className="label">Academic Group</label>
            <select
              value={groupFilter}
              onChange={e => { setGroupFilter(e.target.value); setPage(1); }}
              className="input"
            >
              <option value="">All Groups</option>
              {groups.map((g: any) => (
                <option key={g.id} value={g.id}>{g.name}</option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {/* Assignments Table */}
      <div className="card overflow-hidden">
        {assignments.length === 0 ? (
          <div className="p-12 text-center">
            <UserIcon className="h-12 w-12 text-gray-300 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-gray-900 mb-1">No assignments found</h3>
            <p className="text-gray-500">Create your first teacher assignment</p>
          </div>
        ) : (
          <>
            <div className="table-container">
              <table className="table">
                <thead>
                  <tr>
                    <th>Teacher</th>
                    <th>Academic Group</th>
                    <th>Can Publish</th>
                    <th>Status</th>
                    <th>Assigned By</th>
                    <th>Created</th>
                    <th className="text-right">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {assignments.map((assignment: any) => (
                    <tr key={assignment.id}>
                      <td>
                        <div className="flex items-center gap-3">
                          <div className="w-8 h-8 rounded-full bg-primary-100 flex items-center justify-center">
                            <UserIcon className="h-4 w-4 text-primary-600" />
                          </div>
                          <div>
                            <p className="font-medium text-gray-900">{assignment.staff?.full_name || 'Unknown'}</p>
                            <p className="text-sm text-gray-500">{assignment.staff?.email}</p>
                          </div>
                        </div>
                      </td>
                      <td>
                        <div>
                          <p className="font-medium text-gray-900">{assignment.academic_group?.name || 'Unknown'}</p>
                          <p className="text-sm text-gray-500">
                            {assignment.academic_group?.program_code} - {assignment.academic_group?.branch_name || '—'} - Sem {assignment.academic_group?.semester_number}
                          </p>
                        </div>
                      </td>
                      <td>
                        <span className={cn('badge', assignment.can_publish ? 'badge-success' : 'badge-gray')}>
                          {assignment.can_publish ? 'Yes' : 'No'}
                        </span>
                      </td>
                      <td>
                        <span className={cn('badge', assignment.is_active ? 'badge-success' : 'badge-gray')}>
                          {assignment.is_active ? 'Active' : 'Inactive'}
                        </span>
                      </td>
                      <td className="text-sm text-gray-500">{assignment.assigned_by_user?.full_name || 'Unknown'}</td>
                      <td className="text-sm text-gray-500">{new Date(assignment.created_at).toLocaleDateString()}</td>
                      <td className="text-right">
                        <div className="flex items-center justify-end gap-2">
                          <button
                            onClick={() => setEditingAssignment(assignment)}
                            className="btn-ghost p-1"
                            title="Edit"
                          >
                            <Edit className="h-4 w-4" />
                          </button>
                          <button
                            onClick={() => {
                              if (confirm('Deactivate this assignment?')) {
                                deleteMutation.mutate(assignment.id);
                              }
                            }}
                            className="btn-ghost p-1 text-red-600"
                            title="Deactivate"
                          >
                            <Trash2 className="h-4 w-4" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Pagination */}
            {totalPages > 1 && (
              <div className="p-4 border-t border-gray-200 flex items-center justify-between">
                <p className="text-sm text-gray-500">Page {page} of {totalPages}</p>
                <div className="flex gap-2">
                  <button
                    onClick={() => setPage(p => Math.max(1, p - 1))}
                    disabled={page === 1}
                    className="btn-secondary text-sm"
                  >
                    Previous
                  </button>
                  <button
                    onClick={() => setPage(p => Math.min(totalPages, p + 1))}
                    disabled={page === totalPages}
                    className="btn-secondary text-sm"
                  >
                    Next
                  </button>
                </div>
              </div>
            )}
          </>
        )}
      </div>

      {/* Create Assignment Modal */}
      {showCreate && (
        <CreateAssignmentModal
          onClose={() => setShowCreate(false)}
          teachers={teachers}
          groups={groups}
          onSubmit={createMutation.mutate}
          isLoading={createMutation.isPending}
        />
      )}

      {/* Edit Assignment Modal */}
      {editingAssignment && (
        <EditAssignmentModal
          assignment={editingAssignment}
          onClose={() => setEditingAssignment(null)}
          onSubmit={({ id, data }) => updateMutation.mutate({ id, data })}
          isLoading={updateMutation.isPending}
        />
      )}
    </div>
  );
}

function CreateAssignmentModal({
  onClose,
  teachers,
  groups,
  onSubmit,
  isLoading,
}: {
  onClose: () => void;
  teachers: any[];
  groups: any[];
  onSubmit: (data: any) => void;
  isLoading: boolean;
}) {
  const [formData, setFormData] = useState({
    staff_id: '',
    academic_group_id: '',
    can_publish: true,
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSubmit(formData);
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
      <div className="bg-white rounded-xl shadow-xl max-w-md w-full">
        <div className="p-6 border-b border-gray-200 flex items-center justify-between">
          <h2 className="text-xl font-bold">Assign Teacher</h2>
          <button onClick={onClose} className="text-gray-500 hover:text-gray-700">✕</button>
        </div>
        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          <div>
            <label className="label">Teacher *</label>
            <select
              value={formData.staff_id}
              onChange={e => setFormData({ ...formData, staff_id: e.target.value })}
              className="input"
              required
            >
              <option value="">Select Teacher</option>
              {teachers.map((t: any) => (
                <option key={t.id} value={t.id}>{t.full_name} ({t.email})</option>
              ))}
            </select>
          </div>
          <div>
            <label className="label">Academic Group *</label>
            <select
              value={formData.academic_group_id}
              onChange={e => setFormData({ ...formData, academic_group_id: e.target.value })}
              className="input"
              required
            >
              <option value="">Select Group</option>
              {groups.map((g: any) => (
                <option key={g.id} value={g.id}>{g.name}</option>
              ))}
            </select>
          </div>
          <div className="flex items-center gap-2">
            <input
              type="checkbox"
              id="can_publish"
              checked={formData.can_publish}
              onChange={e => setFormData({ ...formData, can_publish: e.target.checked })}
              className="h-4 w-4 rounded border-gray-300 text-primary-500 focus:ring-primary-500"
            />
            <label htmlFor="can_publish" className="text-sm text-gray-700">Can Publish Notices</label>
          </div>
          <div className="flex justify-end gap-3 pt-4 border-t border-gray-200">
            <button type="button" onClick={onClose} className="btn-secondary" disabled={isLoading}>Cancel</button>
            <button type="submit" className="btn-primary" disabled={isLoading}>
              {isLoading ? 'Creating...' : 'Create Assignment'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

function EditAssignmentModal({
  assignment,
  onClose,
  onSubmit,
  isLoading,
}: {
  assignment: any;
  onClose: () => void;
  onSubmit: (data: { id: string; data: any }) => void;
  isLoading: boolean;
}) {
  const [formData, setFormData] = useState({
    can_publish: assignment.can_publish,
    is_active: assignment.is_active,
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSubmit({ id: assignment.id, data: formData });
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
      <div className="bg-white rounded-xl shadow-xl max-w-md w-full">
        <div className="p-6 border-b border-gray-200 flex items-center justify-between">
          <h2 className="text-xl font-bold">Edit Assignment</h2>
          <button onClick={onClose} className="text-gray-500 hover:text-gray-700">✕</button>
        </div>
        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          <div>
            <label className="label">Teacher</label>
            <p className="input bg-gray-50 text-gray-700 font-medium cursor-not-allowed">
              {assignment.staff?.full_name} ({assignment.staff?.email})
            </p>
          </div>
          <div>
            <label className="label">Academic Group</label>
            <p className="input bg-gray-50 text-gray-700 font-medium cursor-not-allowed">
              {assignment.academic_group?.name}
            </p>
          </div>
          <div className="flex items-center gap-2">
            <input
              type="checkbox"
              id="can_publish"
              checked={formData.can_publish}
              onChange={e => setFormData({ ...formData, can_publish: e.target.checked })}
              className="h-4 w-4 rounded border-gray-300 text-primary-500 focus:ring-primary-500"
            />
            <label htmlFor="can_publish" className="text-sm text-gray-700">Can Publish Notices</label>
          </div>
          <div className="flex items-center gap-2">
            <input
              type="checkbox"
              id="is_active"
              checked={formData.is_active}
              onChange={e => setFormData({ ...formData, is_active: e.target.checked })}
              className="h-4 w-4 rounded border-gray-300 text-primary-500 focus:ring-primary-500"
            />
            <label htmlFor="is_active" className="text-sm text-gray-700">Active</label>
          </div>
          <div className="flex justify-end gap-3 pt-4 border-t border-gray-200">
            <button type="button" onClick={onClose} className="btn-secondary" disabled={isLoading}>Cancel</button>
            <button type="submit" className="btn-primary" disabled={isLoading}>
              {isLoading ? 'Saving...' : 'Save Changes'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}