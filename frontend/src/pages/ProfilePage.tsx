/** User profile page */
import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useAuth } from '../context/AuthContext';
import { studentProfilesApi, academicGroupsApi, bookmarksApi, foldersApi, tagsApi } from '../services/api';
import { cn, formatDate, getProfileStatusLabel } from '../utils/helpers';
import type { StudentProfile } from '../types';
import { User, Bookmark, FolderOpen, Tag as TagIcon, Edit, Plus } from 'lucide-react';
import toast from 'react-hot-toast';

export function ProfilePage() {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const [editingProfile, setEditingProfile] = useState(false);
  const [newFolderName, setNewFolderName] = useState('');
  const [newTagName, setNewTagName] = useState('');

  const { data: profile } = useQuery({
    queryKey: ['my-profile'],
    queryFn: () => studentProfilesApi.getMe(),
    enabled: user?.role === 'student',
    retry: false,
  });

  const { data: bookmarks } = useQuery({ queryKey: ['bookmarks'], queryFn: () => bookmarksApi.list() });
  const { data: folders } = useQuery({ queryKey: ['folders'], queryFn: () => foldersApi.tree() });
  const { data: tags } = useQuery({ queryKey: ['tags'], queryFn: () => tagsApi.list() });

  const updateProfileMutation = useMutation({
    mutationFn: (data: { academic_group_id: string; roll_number: string; registration_number: string }) =>
      profile ? studentProfilesApi.update(profile.id, data) : studentProfilesApi.create(data),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['my-profile'] }); toast.success('Profile saved'); setEditingProfile(false); },
    onError: () => toast.error('Failed to save profile'),
  });

  const createFolderMutation = useMutation({
    mutationFn: (data: { name: string }) => foldersApi.create(data),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['folders'] }); setNewFolderName(''); toast.success('Folder created'); },
  });

  const createTagMutation = useMutation({
    mutationFn: (data: { name: string }) => tagsApi.create(data),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['tags'] }); setNewTagName(''); toast.success('Tag created'); },
  });

  if (user?.role !== 'student') {
    return (
      <div className="max-w-2xl mx-auto">
        <div className="card p-8 text-center">
          <User className="h-16 w-16 text-gray-300 mx-auto mb-4" />
          <h2 className="text-xl font-bold text-gray-900 mb-2">Profile Management</h2>
          <p className="text-gray-500">Profile management is only available for students.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">My Profile</h1>
        <p className="text-gray-500">Manage your academic profile and personal organization</p>
      </div>

      {/* Academic Profile */}
      <div className="card">
        <div className="p-4 border-b border-gray-200 flex items-center justify-between">
          <h2 className="text-lg font-semibold">Academic Profile</h2>
          {!editingProfile && profile?.status === 'pending' && (
            <button onClick={() => setEditingProfile(true)} className="btn-secondary text-sm"><Edit className="h-4 w-4 mr-1" /> Edit</button>
          )}
        </div>

        {editingProfile ? (
          <div className="p-4">
            <ProfileEditForm profile={profile} onSave={updateProfileMutation.mutate} isLoading={updateProfileMutation.isPending} onCancel={() => setEditingProfile(false)} />
          </div>
        ) : profile ? (
          <div className="p-4">
            <ProfileView profile={profile} />
          </div>
        ) : (
          <div className="p-8 text-center">
            <User className="h-12 w-12 text-gray-300 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-gray-900 mb-2">No profile found</h3>
            <p className="text-gray-500 mb-4">Create your academic profile to see relevant notices</p>
            <button className="btn-primary" onClick={() => setEditingProfile(true)}><Plus className="h-4 w-4 mr-1" /> Create Profile</button>
          </div>
        )}
      </div>

      {/* Bookmarks */}
      <div className="card">
        <div className="p-4 border-b border-gray-200 flex items-center justify-between">
          <h2 className="text-lg font-semibold flex items-center gap-2"><Bookmark className="h-5 w-5" /> Bookmarks</h2>
          <span className="badge badge-gray">{bookmarks?.items.length || 0}</span>
        </div>
        <div className="divide-y divide-gray-100 max-h-96 overflow-y-auto">
          {bookmarks?.items.length ? (
            bookmarks.items.map((bm: any) => (
              <div key={bm.id} className="p-4 flex items-start justify-between gap-4">
                <div className="flex-1 min-w-0">
                  <a href={`/notices/${bm.notice?.id}`} className="font-medium text-gray-900 hover:text-primary-600">{bm.notice?.title}</a>
                  <p className="text-sm text-gray-500 mt-1">{bm.note || 'No note'}</p>
                  <p className="text-xs text-gray-400 mt-1">Bookmarked {formatDate(bm.created_at)}</p>
                </div>
              </div>
            ))
          ) : (
            <div className="p-8 text-center text-gray-500">No bookmarks yet</div>
          )}
        </div>
      </div>

      {/* Folders */}
      <div className="card">
        <div className="p-4 border-b border-gray-200 flex items-center justify-between">
          <h2 className="text-lg font-semibold flex items-center gap-2"><FolderOpen className="h-5 w-5" /> Folders</h2>
          <div className="flex items-center gap-2">
            <input value={newFolderName} onChange={e => setNewFolderName(e.target.value)} placeholder="New folder name" className="input w-48" />
            <button onClick={() => newFolderName && createFolderMutation.mutate({ name: newFolderName })} disabled={createFolderMutation.isPending || !newFolderName} className="btn-primary text-sm"><Plus className="h-4 w-4" /></button>
          </div>
        </div>
        <div className="p-4">
          {folders?.length ? (
            <ul className="space-y-2">
              {folders.map((folder: any) => (
                <li key={folder.id} className="flex items-center justify-between p-2 hover:bg-gray-50 rounded">
                  <span className="flex items-center gap-2">
                    <span className="w-3 h-3 rounded-full" style={{ backgroundColor: folder.color }}></span>
                    <span>{folder.name}</span>
                    <span className="badge badge-gray">{folder.notice_count}</span>
                  </span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-center text-gray-500 py-8">No folders yet</p>
          )}
        </div>
      </div>

      {/* Tags */}
      <div className="card">
        <div className="p-4 border-b border-gray-200 flex items-center justify-between">
          <h2 className="text-lg font-semibold flex items-center gap-2"><TagIcon className="h-5 w-5" /> Tags</h2>
          <div className="flex items-center gap-2">
            <input value={newTagName} onChange={e => setNewTagName(e.target.value)} placeholder="New tag name" className="input w-48" />
            <button onClick={() => newTagName && createTagMutation.mutate({ name: newTagName })} disabled={createTagMutation.isPending || !newTagName} className="btn-primary text-sm"><Plus className="h-4 w-4" /></button>
          </div>
        </div>
        <div className="p-4 flex flex-wrap gap-2">
          {tags?.length ? (
            tags.map((tag: any) => (
              <span key={tag.id} className="badge" style={{ backgroundColor: tag.color + '20', color: tag.color }}>
                {tag.name} <span className="ml-1 opacity-50">({tag.notice_count})</span>
              </span>
            ))
          ) : (
            <p className="text-gray-500">No tags yet</p>
          )}
        </div>
      </div>
    </div>
  );
}

function ProfileView({ profile }: { profile: StudentProfile }) {
  const statusInfo = getProfileStatusLabel(profile.status);

  return (
    <dl className="grid grid-cols-1 sm:grid-cols-2 gap-6">
      <div className="sm:col-span-2">
        <dt className="text-gray-500 text-sm">Status</dt>
        <dd className="mt-1 flex items-center gap-2">
          <span className={cn('badge', statusInfo.class)}>{statusInfo.label}</span>
          {profile.status === 'pending' && <span className="text-sm text-gray-500">Awaiting admin approval</span>}
          {profile.status === 'rejected' && profile.rejection_reason && (
            <span className="text-sm text-red-600">Reason: {profile.rejection_reason}</span>
          )}
        </dd>
      </div>
      <div>
        <dt className="text-gray-500 text-sm">Academic Group</dt>
        <dd className="mt-1 font-medium">{profile.academic_group?.name}</dd>
      </div>
      <div>
        <dt className="text-gray-500 text-sm">Roll Number</dt>
        <dd className="mt-1 font-medium">{profile.roll_number || 'Not set'}</dd>
      </div>
      <div>
        <dt className="text-gray-500 text-sm">Registration Number</dt>
        <dd className="mt-1 font-medium">{profile.registration_number || 'Not set'}</dd>
      </div>
      {profile.approved_at && (
        <div>
          <dt className="text-gray-500 text-sm">Approved On</dt>
          <dd className="mt-1 font-medium">{formatDate(profile.approved_at)}</dd>
        </div>
      )}
      {profile.approved_by && (
        <div>
          <dt className="text-gray-500 text-sm">Approved By</dt>
          <dd className="mt-1 font-medium">{profile.approved_by}</dd>
        </div>
      )}
    </dl>
  );
}

function ProfileEditForm({ profile, onSave, isLoading, onCancel }: { profile?: StudentProfile; onSave: (data: { academic_group_id: string; roll_number: string; registration_number: string }) => void; isLoading: boolean; onCancel: () => void }) {
  const [formData, setFormData] = useState({
    academic_group_id: profile?.academic_group_id || '',
    roll_number: profile?.roll_number || '',
    registration_number: profile?.registration_number || '',
  });
  const { data: groups } = useQuery({
    queryKey: ['active-academic-groups'],
    queryFn: () => academicGroupsApi.list({ page_size: 100, is_active: true }),
  });
  const options = (groups as { items: { id: string; name: string }[] } | undefined)?.items || [];

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSave(formData);
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <div>
        <label className="label">Academic Group</label>
        <select value={formData.academic_group_id} onChange={e => setFormData({...formData, academic_group_id: e.target.value})} className="input" required>
          <option value="">Select your group...</option>
          {options.map(g => <option key={g.id} value={g.id}>{g.name}</option>)}
        </select>
      </div>
      <div>
        <label className="label">Roll Number</label>
        <input value={formData.roll_number} onChange={e => setFormData({...formData, roll_number: e.target.value})} className="input" />
      </div>
      <div>
        <label className="label">Registration Number</label>
        <input value={formData.registration_number} onChange={e => setFormData({...formData, registration_number: e.target.value})} className="input" />
      </div>
      <div className="flex justify-end gap-3 pt-4 border-t border-gray-200">
        <button type="button" onClick={onCancel} className="btn-secondary" disabled={isLoading}>Cancel</button>
        <button type="submit" className="btn-primary" disabled={isLoading}>{isLoading ? 'Saving...' : 'Save Changes'}</button>
      </div>
    </form>
  );
}