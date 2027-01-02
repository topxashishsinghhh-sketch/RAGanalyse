import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { noticesApi, bookmarksApi, foldersApi, tagsApi } from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import { cn, formatDate, formatDateTime, getNoticeStatusLabel, getNoticeTypeLabel } from '../../utils/helpers';
import { Notice, NoticeAudience } from '../../types';
import { Bookmark, Tag, FolderOpen, Download, AlertCircle, ArrowLeft, Copy, Calendar, Clock, FileText, XCircle, RefreshCw, Users } from 'lucide-react';
import toast from 'react-hot-toast';

function toDatetimeLocal(iso?: string | null): string {
  if (!iso) return '';
  // Convert ISO string (e.g., "2026-12-31T10:00:00.000Z") to datetime-local format ("2026-12-31T10:00")
  return iso.slice(0, 16);
}

export function NoticeDetailPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const [showBookmarkNote, setShowBookmarkNote] = useState('');
  const [activeFolderId, setActiveFolderId] = useState<string | null>(null);
  const [activeTagId, setActiveTagId] = useState<string | null>(null);
  const [showPublishDialog, setShowPublishDialog] = useState(false);
  const [showCancelDialog, setShowCancelDialog] = useState(false);
  const [showExtendDialog, setShowExtendDialog] = useState(false);
  const [showReplaceDialog, setShowReplaceDialog] = useState(false);

  const { data: notice, isLoading, error } = useQuery<Notice>({
    queryKey: ['notice', id],
    queryFn: () => noticesApi.get(id!),
    enabled: !!id,
  });

  const { data: bookmarks } = useQuery({ queryKey: ['bookmarks'], queryFn: () => bookmarksApi.list() });
  const { data: folders } = useQuery({ queryKey: ['folders'], queryFn: () => foldersApi.tree() });
  const { data: tags } = useQuery({ queryKey: ['tags'], queryFn: () => tagsApi.list() });

  const bookmarkMutation = useMutation({
    mutationFn: (data: { notice_id: string; note?: string }) => bookmarksApi.create(data),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['bookmarks'] }); toast.success('Bookmarked'); },
    onError: () => toast.error('Failed to bookmark'),
  });

  const deleteBookmarkMutation = useMutation({
    mutationFn: (noticeId: string) => bookmarksApi.delete(noticeId),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['bookmarks'] }); toast.success('Bookmark removed'); },
  });

  const folderMutation = useMutation({
    mutationFn: ({ folderId, noticeId }: { folderId: string; noticeId: string }) => foldersApi.addNotice(folderId, { notice_id: noticeId }),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['folders'] }); toast.success('Added to folder'); },
  });

  const tagMutation = useMutation({
    mutationFn: ({ tagId, noticeId }: { tagId: string; noticeId: string }) => tagsApi.addNotice(tagId, { notice_id: noticeId }),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['tags'] }); toast.success('Tagged'); },
  });

  const publishMutation = useMutation({
    mutationFn: (data: { confirmed_type: string; confirmed_audience: string[]; confirmed_valid_from: string; confirmed_valid_until?: string; confirmed_action_deadline?: string; confirmed_is_until_replaced: boolean }) =>
      noticesApi.publish(id!, data),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['notice', id] }); toast.success('Notice published'); setShowPublishDialog(false); },
    onError: (err: any) => toast.error(err.response?.data?.detail || 'Failed to publish'),
  });

  const cancelMutation = useMutation({
    mutationFn: (data: { reason: string }) => noticesApi.cancel(id!, data),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['notice', id] }); toast.success('Notice cancelled'); setShowCancelDialog(false); },
    onError: (err: any) => toast.error(err.response?.data?.detail || 'Failed to cancel'),
  });

  const extendMutation = useMutation({
    mutationFn: (data: { new_valid_until: string; reason: string }) => noticesApi.extend(id!, data),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['notice', id] }); toast.success('Notice extended'); setShowExtendDialog(false); },
    onError: (err: any) => toast.error(err.response?.data?.detail || 'Failed to extend'),
  });

  const replaceMutation = useMutation({
    mutationFn: (data: { original_notice_id: string; new_notice: { title: string; type: string; content: string; summary?: string; is_for_all_students: boolean; valid_from: string; valid_until?: string; action_deadline?: string; is_until_replaced?: boolean; academic_group_ids?: string[]; replaces_notice_id?: string }; replacement_reason: string }) =>
      noticesApi.replace(data),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['notice', id] }); toast.success('Notice replaced'); setShowReplaceDialog(false); },
    onError: (err: any) => toast.error(err.response?.data?.detail || 'Failed to replace'),
  });

  // Track notice open
  const trackOpenMutation = useMutation({
    mutationFn: () => noticesApi.trackOpen(id!),
    onError: () => toast.error('Failed to track open'),
  });

  // Acknowledge notice
  const acknowledgeMutation = useMutation({
    mutationFn: () => noticesApi.acknowledge(id!),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['notice', id] }); toast.success('Notice acknowledged'); },
    onError: (err: any) => toast.error(err.response?.data?.detail || 'Failed to acknowledge'),
  });

  // Track when notice is opened (viewed)
  useEffect(() => {
    if (notice && !isLoading) {
      trackOpenMutation.mutate();
    }
  }, [notice, isLoading]);

  const isBookmarked = bookmarks?.items.some((b: any) => b.notice_id === id);

  // Compute publish form from notice data (read-only values)
  const publishForm = notice ? {
    confirmed_type: notice.type,
    confirmed_audience: notice.audiences?.map((a: NoticeAudience) => a.academic_group_id) || [],
    confirmed_valid_from: notice.valid_from,
    confirmed_valid_until: notice.valid_until || undefined,
    confirmed_action_deadline: notice.action_deadline || undefined,
    confirmed_is_until_replaced: notice.is_until_replaced,
    is_for_all_students: notice.is_for_all_students,
  } : null;

  const [cancelReason, setCancelReason] = useState('');

  const [extendForm, setExtendForm] = useState({
    new_valid_until: '',
    reason: '',
  });

  const [replaceForm, setReplaceForm] = useState<{
    title: string;
    type: string;
    content: string;
    summary: string;
    is_for_all_students: boolean;
    valid_from: string;
    valid_until: string;
    action_deadline: string;
    is_until_replaced: boolean;
    academic_group_ids: string[];
    replaces_notice_id: string;
    replacement_reason: string;
  }>({
    title: '',
    type: 'circular',
    content: '',
    summary: '',
    is_for_all_students: false,
    valid_from: '',
    valid_until: '',
    action_deadline: '',
    is_until_replaced: false,
    academic_group_ids: [],
    replaces_notice_id: '',
    replacement_reason: '',
  });

  // Initialize replace form when notice loads
  useEffect(() => {
    if (notice) {
      setReplaceForm({
        title: notice.title,
        type: notice.type,
        content: notice.content,
        summary: notice.summary || '',
        is_for_all_students: notice.is_for_all_students,
        valid_from: toDatetimeLocal(notice.valid_from),
        valid_until: toDatetimeLocal(notice.valid_until),
        action_deadline: toDatetimeLocal(notice.action_deadline),
        is_until_replaced: notice.is_until_replaced,
        academic_group_ids: notice.audiences?.map((a: NoticeAudience) => a.academic_group_id) || [],
        replaces_notice_id: notice.id,
        replacement_reason: '',
      });
    }
  }, [notice]);

  const handlePublish = () => {
    if (!publishForm) return;
    const payload: {
      confirmed_type: string;
      confirmed_audience: string[];
      confirmed_valid_from: string;
      confirmed_valid_until?: string;
      confirmed_action_deadline?: string;
      confirmed_is_until_replaced: boolean;
    } = {
      confirmed_type: publishForm.confirmed_type,
      confirmed_audience: publishForm.confirmed_audience,
      confirmed_valid_from: publishForm.confirmed_valid_from,
      confirmed_is_until_replaced: publishForm.confirmed_is_until_replaced,
    };
    // Only include optional dates if they have values
    if (publishForm.confirmed_valid_until) {
      payload.confirmed_valid_until = publishForm.confirmed_valid_until;
    }
    if (publishForm.confirmed_action_deadline) {
      payload.confirmed_action_deadline = publishForm.confirmed_action_deadline;
    }
    publishMutation.mutate(payload);
  };

  const handleCancel = () => {
    cancelMutation.mutate({ reason: cancelReason });
  };

  const handleExtend = () => {
    extendMutation.mutate(extendForm);
  };

  const handleReplace = () => {
    const payload = {
      original_notice_id: notice!.id,
      new_notice: {
        title: replaceForm.title,
        type: replaceForm.type,
        content: replaceForm.content,
        summary: replaceForm.summary || undefined,
        is_for_all_students: replaceForm.is_for_all_students,
        valid_from: replaceForm.valid_from || notice!.valid_from,
        valid_until: replaceForm.valid_until || undefined,
        action_deadline: replaceForm.action_deadline || undefined,
        is_until_replaced: replaceForm.is_until_replaced,
        academic_group_ids: replaceForm.is_for_all_students ? [] : replaceForm.academic_group_ids,
        replaces_notice_id: replaceForm.replaces_notice_id,
      },
      replacement_reason: replaceForm.replacement_reason,
    };
    replaceMutation.mutate(payload);
  };

  // Reset cancel reason when dialog closes
  const handleCancelDialogClose = () => {
    setShowCancelDialog(false);
    setCancelReason('');
  };

  // Reset extend form when dialog closes
  const handleExtendDialogClose = () => {
    setShowExtendDialog(false);
    setExtendForm({ new_valid_until: '', reason: '' });
  };

  // Reset replace form when dialog closes
  const handleReplaceDialogClose = () => {
    setShowReplaceDialog(false);
  };

  if (isLoading) {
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

  const canPublish = user && (user.role === 'admin' || user.role === 'teacher');
  const canCancel = user && (notice.created_by === user.id || user?.role === 'admin');
  const canExtend = user && (notice.created_by === user.id || user?.role === 'admin');
  const canReplace = user && (notice.created_by === user.id || user?.role === 'admin');

  const handleCopyLink = () => {
    navigator.clipboard.writeText(window.location.href);
    toast.success('Link copied');
  };

  const handleDownload = () => {
    if (notice.source_file_path) {
      window.open(notice.source_file_path, '_blank');
    } else {
      toast.error('No source file available');
    }
  };

  const handleBookmark = () => {
    if (isBookmarked) {
      const bm = bookmarks?.items.find((b: any) => b.notice_id === id);
      if (bm) deleteBookmarkMutation.mutate(bm.id);
    } else {
      bookmarkMutation.mutate({ notice_id: id!, note: showBookmarkNote });
      setShowBookmarkNote('');
    }
  };

  const handleFolderAdd = (folderId: string) => {
    folderMutation.mutate({ folderId, noticeId: id! });
    setActiveFolderId(null);
  };

  const handleTagAdd = (tagId: string) => {
    tagMutation.mutate({ tagId, noticeId: id! });
    setActiveTagId(null);
  };

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">{notice.title}</h1>
          <div className="flex items-center gap-2 mt-1">
            <span className={cn('badge', typeInfo.class)}>{typeInfo.label}</span>
            <span className={cn('badge', statusInfo.class)}>{statusInfo.label}</span>
            {notice.is_for_all_students && <span className="badge badge-gray">For All</span>}
          </div>
        </div>
        <div className="flex items-center gap-2">
          <button onClick={handleCopyLink} className="btn-ghost p-2" title="Copy Link"><Copy className="h-4 w-4" /></button>
          <button onClick={handleDownload} className="btn-ghost p-2" title="Download PDF"><Download className="h-4 w-4" /></button>
          <button onClick={handleBookmark} className={cn('btn-ghost p-2', isBookmarked && 'text-yellow-500')} title={isBookmarked ? 'Remove Bookmark' : 'Bookmark'}>
            <Bookmark className="h-4 w-4" />
          </button>
          {canPublish && !notice.published_at && notice.status !== 'cancelled' && (
            <button onClick={() => setShowPublishDialog(true)} className="btn-primary text-sm">
              <FileText className="h-4 w-4 mr-1" /> Publish
            </button>
          )}
          {canCancel && notice.status === 'active' && (
            <button onClick={() => setShowCancelDialog(true)} className="btn-danger text-sm">
              <XCircle className="h-4 w-4 mr-1" /> Cancel
            </button>
          )}
          {canExtend && notice.status === 'active' && notice.valid_until && (
            <button onClick={() => setShowExtendDialog(true)} className="btn-secondary text-sm">
              <Calendar className="h-4 w-4 mr-1" /> Extend
            </button>
          )}
          {canReplace && (notice.status === 'active' || notice.status === 'scheduled') && (
            <button onClick={() => setShowReplaceDialog(true)} className="btn-secondary text-sm">
              <RefreshCw className="h-4 w-4 mr-1" /> Replace
            </button>
          )}
          {/* Acknowledge button for students with tasks */}
          {(user?.role === 'admin' || user?.role === 'teacher') && notice.published_at && (
            <a href={`/admin/notices/${notice.id}/delivery`} className="btn-secondary">Delivery report</a>
          )}
          {user?.role === 'student' && notice.published_at && notice.status === 'active' && (
            <button
              onClick={() => acknowledgeMutation.mutate()}
              disabled={acknowledgeMutation.isPending}
              className="btn-primary text-sm"
            >
              <Users className="h-4 w-4 mr-1" /> Acknowledge
            </button>
          )}
          <button onClick={() => navigate(-1)} className="btn-ghost p-2"><ArrowLeft className="h-4 w-4" /></button>
        </div>
      </div>

      <div className="card">
        <div className="p-4 border-b border-gray-200 flex flex-wrap items-center gap-4">
          <div className="flex items-center gap-4 text-sm text-gray-500">
            <span className="flex items-center gap-1"><Calendar className="h-3.5 w-3.5" /> Valid: {formatDate(notice.valid_from)} {notice.valid_until ? `→ ${formatDate(notice.valid_until)}` : 'until replaced'}</span>
            {notice.action_deadline && <span className="flex items-center gap-1 text-orange-600"><Clock className="h-3.5 w-3.5" /> Deadline: {formatDateTime(notice.action_deadline)}</span>}
            <span className="flex items-center gap-1"><Clock className="h-3.5 w-3.5" /> Posted: {formatDateTime(notice.posted_at)}</span>
            {notice.page_count && <span className="flex items-center gap-1"><FileText className="h-3.5 w-3.5" /> {notice.page_count} pages</span>}
          </div>
          <div className="ml-auto flex items-center gap-2">
            <div className="relative">
              <button onClick={() => setActiveTagId(activeTagId ? null : 'new')} className="btn-secondary text-sm flex items-center gap-1">
                <Tag className="h-4 w-4" /> Tag
              </button>
              {activeTagId === 'new' && (
                <div className="absolute bottom-full left-0 mb-2 p-2 bg-white border border-gray-200 rounded-lg shadow-lg w-64 z-10">
                  <p className="text-sm font-medium mb-2">Add Tag</p>
                  {tags?.map((tag: any) => (
                    <button key={tag.id} onClick={() => { handleTagAdd(tag.id); }} className="block w-full text-left px-3 py-2 text-sm hover:bg-gray-100 flex items-center gap-2">
                      <span className="w-3 h-3 rounded" style={{ backgroundColor: tag.color }}></span>
                      {tag.name} ({tag.notice_count})
                    </button>
                  ))}
                </div>
              )}
            </div>
            <div className="relative">
              <button onClick={() => setActiveFolderId(activeFolderId ? null : 'new')} className="btn-secondary text-sm flex items-center gap-1">
                <FolderOpen className="h-4 w-4" /> Folder
              </button>
              {activeFolderId === 'new' && (
                <div className="absolute bottom-full left-0 mb-2 p-2 bg-white border border-gray-200 rounded-lg shadow-lg w-64 z-10">
                  <p className="text-sm font-medium mb-2">Add to Folder</p>
                  {folders?.map((folder: any) => (
                    <button key={folder.id} onClick={() => { handleFolderAdd(folder.id); }} className="block w-full text-left px-3 py-2 text-sm hover:bg-gray-100 flex items-center gap-2">
                      <span className="w-3 h-3 rounded-full" style={{ backgroundColor: folder.color }}></span>
                      {folder.name} ({folder.notice_count})
                    </button>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>

        <div className="p-6 prose prose-gray max-w-none">
          <h2 className="text-xl font-semibold mb-4">Content</h2>
          <div className="whitespace-pre-wrap">{notice.content}</div>
        </div>

        {/* History */}
        <div className="p-4 border-t border-gray-200">
          <h3 className="font-medium mb-2">History</h3>
          <button onClick={() => navigate(`/notices/${id}/history`)} className="text-primary-600 hover:underline text-sm">View full history</button>
        </div>
      </div>

      {/* Publish Dialog */}
      {publishForm && showPublishDialog && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="bg-white rounded-xl shadow-xl max-w-2xl w-full max-h-[90vh] overflow-y-auto">
            <div className="p-6 border-b border-gray-200 flex items-center justify-between">
              <h2 className="text-xl font-bold">Publish Notice</h2>
              <button onClick={() => setShowPublishDialog(false)} disabled={publishMutation.isPending} className="text-gray-500 hover:text-gray-700">✕</button>
            </div>
            <form onSubmit={(e) => { e.preventDefault(); handlePublish(); }} className="p-6 space-y-4">
              <div>
                <label className="label">Type</label>
                <div className="input bg-gray-50 text-gray-700 font-medium cursor-not-allowed">{getNoticeTypeLabel(publishForm.confirmed_type).label}</div>
              </div>
              <div>
                <label className="label">Valid From</label>
                <div className="input bg-gray-50 text-gray-700 font-medium cursor-not-allowed">{formatDateTime(publishForm.confirmed_valid_from)}</div>
              </div>
              <div>
                <label className="label">Valid Until</label>
                <div className="input bg-gray-50 text-gray-700 font-medium cursor-not-allowed">
                  {publishForm.confirmed_valid_until ? formatDate(publishForm.confirmed_valid_until) : publishForm.confirmed_is_until_replaced ? 'Until replaced' : 'Not set'}
                </div>
              </div>
              <div>
                <label className="label">Action Deadline</label>
                <div className="input bg-gray-50 text-gray-700 font-medium cursor-not-allowed">
                  {publishForm.confirmed_action_deadline ? formatDateTime(publishForm.confirmed_action_deadline) : 'Not set'}
                </div>
              </div>
              <div className="flex items-center gap-2">
                <input type="checkbox" id="is_until_replaced" checked={publishForm.confirmed_is_until_replaced} disabled className="h-4 w-4 rounded border-gray-300 text-primary-500 focus:ring-primary-500" />
                <label htmlFor="is_until_replaced" className="text-sm text-gray-700">Valid until replaced</label>
              </div>
              <div>
                <label className="label">Audience</label>
                <div className="space-y-2">
                  <div className="flex items-center gap-2">
                    <input type="checkbox" id="allStudents" checked={publishForm.is_for_all_students} disabled className="h-4 w-4 rounded border-gray-300 text-primary-500 focus:ring-primary-500" />
                    <label htmlFor="allStudents" className="text-sm text-gray-700">For All Students</label>
                  </div>
                  {!publishForm.is_for_all_students && publishForm.confirmed_audience.length > 0 && (
                    <div className="ml-6 space-y-1">
                      {publishForm.confirmed_audience.map((groupId) => {
                        const audience = notice.audiences.find((a: NoticeAudience) => a.academic_group_id === groupId);
                        const groupName = audience?.academic_group?.name || groupId;
                        return (
                          <div key={groupId} className="flex items-center gap-2 text-sm text-gray-700 bg-gray-50 px-3 py-2 rounded">
                            <Users className="h-4 w-4 text-gray-400" />
                            <span>{groupName}</span>
                          </div>
                        );
                      })}
                    </div>
                  )}
                  {!publishForm.is_for_all_students && publishForm.confirmed_audience.length === 0 && (
                    <div className="ml-6 text-sm text-red-600">No audience groups set on draft</div>
                  )}
                </div>
              </div>
              {publishMutation.error && (
                <div className="p-3 bg-red-50 border border-red-200 rounded-lg text-red-700 text-sm">
                  {publishMutation.error.message || 'Failed to publish'}
                </div>
              )}
              <div className="flex justify-end gap-3 pt-4 border-t border-gray-200">
                <button type="button" onClick={() => setShowPublishDialog(false)} className="btn-secondary" disabled={publishMutation.isPending}>Cancel</button>
                <button type="submit" className="btn-primary" disabled={publishMutation.isPending}>{publishMutation.isPending ? 'Publishing...' : 'Publish'}</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Cancel Dialog */}
      {showCancelDialog && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full">
            <div className="p-6 border-b border-gray-200 flex items-center justify-between">
              <h2 className="text-xl font-bold">Cancel Notice</h2>
              <button onClick={handleCancelDialogClose} disabled={cancelMutation.isPending} className="text-gray-500 hover:text-gray-700">✕</button>
            </div>
            <form onSubmit={(e) => { e.preventDefault(); handleCancel(); }} className="p-6 space-y-4">
              <div>
                <label className="label">Reason *</label>
                <textarea value={cancelReason} onChange={(e) => setCancelReason(e.target.value)} className="input" rows={3} required placeholder="Enter reason for cancellation..." />
              </div>
              {cancelMutation.error && (
                <div className="p-3 bg-red-50 border border-red-200 rounded-lg text-red-700 text-sm">
                  {cancelMutation.error.message || 'Failed to cancel'}
                </div>
              )}
              <div className="flex justify-end gap-3 pt-4 border-t border-gray-200">
                <button type="button" onClick={handleCancelDialogClose} className="btn-secondary" disabled={cancelMutation.isPending}>Cancel</button>
                <button type="submit" className="btn-danger" disabled={cancelMutation.isPending}>{cancelMutation.isPending ? 'Cancelling...' : 'Cancel Notice'}</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Extend Dialog */}
      {showExtendDialog && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full">
            <div className="p-6 border-b border-gray-200 flex items-center justify-between">
              <h2 className="text-xl font-bold">Extend Notice</h2>
              <button onClick={handleExtendDialogClose} disabled={extendMutation.isPending} className="text-gray-500 hover:text-gray-700">✕</button>
            </div>
            <form onSubmit={(e) => { e.preventDefault(); handleExtend(); }} className="p-6 space-y-4">
              <div>
                <label className="label">New Valid Until *</label>
                <input type="datetime-local" value={extendForm.new_valid_until} onChange={(e) => setExtendForm({...extendForm, new_valid_until: e.target.value})} className="input" required />
              </div>
              <div>
                <label className="label">Reason *</label>
                <textarea value={extendForm.reason} onChange={(e) => setExtendForm({...extendForm, reason: e.target.value})} className="input" rows={3} required placeholder="Reason for extension..." />
              </div>
              {extendMutation.error && (
                <div className="p-3 bg-red-50 border border-red-200 rounded-lg text-red-700 text-sm">
                  {extendMutation.error.message || 'Failed to extend'}
                </div>
              )}
              <div className="flex justify-end gap-3 pt-4 border-t border-gray-200">
                <button type="button" onClick={handleExtendDialogClose} className="btn-secondary" disabled={extendMutation.isPending}>Cancel</button>
                <button type="submit" className="btn-primary" disabled={extendMutation.isPending}>{extendMutation.isPending ? 'Extending...' : 'Extend'}</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Replace Dialog */}
      {showReplaceDialog && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="bg-white rounded-xl shadow-xl max-w-3xl w-full max-h-[90vh] overflow-y-auto">
            <div className="p-6 border-b border-gray-200 flex items-center justify-between">
              <h2 className="text-xl font-bold">Replace Notice</h2>
              <button onClick={handleReplaceDialogClose} disabled={replaceMutation.isPending} className="text-gray-500 hover:text-gray-700">✕</button>
            </div>
            <form onSubmit={(e) => { e.preventDefault(); handleReplace(); }} className="p-6 space-y-4">
              <div>
                <label className="label">Title *</label>
                <input value={replaceForm.title} onChange={(e) => setReplaceForm({...replaceForm, title: e.target.value})} className="input" required />
              </div>
              <div>
                <label className="label">Type *</label>
                <select value={replaceForm.type} onChange={(e) => setReplaceForm({...replaceForm, type: e.target.value as 'policy' | 'rule' | 'circular' | 'exam' | 'event' | 'update'})} className="input" required>
                  <option value="policy">Policy</option>
                  <option value="rule">Rule</option>
                  <option value="circular">Circular</option>
                  <option value="exam">Exam</option>
                  <option value="event">Event</option>
                  <option value="update">Update</option>
                </select>
              </div>
              <div>
                <label className="label">Content *</label>
                <textarea value={replaceForm.content} onChange={(e) => setReplaceForm({...replaceForm, content: e.target.value})} className="input min-h-[200px] font-mono text-sm" required />
              </div>
              <div>
                <label className="label">Summary</label>
                <textarea value={replaceForm.summary || ''} onChange={(e) => setReplaceForm({...replaceForm, summary: e.target.value})} className="input" rows={3} />
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="label">Valid From *</label>
                  <input type="datetime-local" value={replaceForm.valid_from} onChange={(e) => setReplaceForm({...replaceForm, valid_from: e.target.value})} className="input" required />
                </div>
                <div>
                  <label className="label">Valid Until</label>
                  <input type="datetime-local" value={replaceForm.valid_until} onChange={(e) => setReplaceForm({...replaceForm, valid_until: e.target.value})} className="input" />
                </div>
              </div>
              <div>
                <label className="label">Action Deadline</label>
                <input type="datetime-local" value={replaceForm.action_deadline} onChange={(e) => setReplaceForm({...replaceForm, action_deadline: e.target.value})} className="input" />
              </div>
              <div className="flex items-center gap-2">
                <input type="checkbox" id="replace_until_replaced" checked={replaceForm.is_until_replaced} onChange={(e) => setReplaceForm({...replaceForm, is_until_replaced: e.target.checked})} className="h-4 w-4 rounded border-gray-300 text-primary-500 focus:ring-primary-500" />
                <label htmlFor="replace_until_replaced" className="text-sm text-gray-700">Valid until replaced</label>
              </div>
              <div className="flex items-center gap-2">
                <input type="checkbox" id="replace_allStudents" checked={replaceForm.is_for_all_students} onChange={(e) => setReplaceForm({...replaceForm, is_for_all_students: e.target.checked, academic_group_ids: e.target.checked ? [] : replaceForm.academic_group_ids})} className="h-4 w-4 rounded border-gray-300 text-primary-500 focus:ring-primary-500" />
                <label htmlFor="replace_allStudents">For All Students</label>
              </div>
              {!replaceForm.is_for_all_students && (
                <div>
                  <label className="label">Target Groups *</label>
                  <div className="max-h-60 overflow-y-auto border border-gray-200 rounded-lg p-3 space-y-2">
                    {notice.audiences?.map((a: NoticeAudience) => (
                      <label key={a.academic_group_id} className="flex items-center gap-2 cursor-pointer">
                        <input type="checkbox" checked={replaceForm.academic_group_ids.includes(a.academic_group_id)} onChange={(e) => setReplaceForm({...replaceForm, academic_group_ids: e.target.checked ? [...replaceForm.academic_group_ids, a.academic_group_id] : replaceForm.academic_group_ids.filter((id: string) => id !== a.academic_group_id)})} className="h-4 w-4 rounded border-gray-300 text-primary-500 focus:ring-primary-500" />
                        <span className="text-sm">{a.academic_group?.name || a.academic_group_id}</span>
                      </label>
                    ))}
                  </div>
                </div>
              )}
              <div>
                <label className="label">Replacement Reason *</label>
                <textarea value={replaceForm.replacement_reason} onChange={(e) => setReplaceForm({...replaceForm, replacement_reason: e.target.value})} className="input" rows={3} required placeholder="Reason for replacing this notice..." />
              </div>
              {replaceMutation.error && (
                <div className="p-3 bg-red-50 border border-red-200 rounded-lg text-red-700 text-sm">
                  {replaceMutation.error.message || 'Failed to replace'}
                </div>
              )}
              <div className="flex justify-end gap-3 pt-4 border-t border-gray-200">
                <button type="button" onClick={handleReplaceDialogClose} className="btn-secondary" disabled={replaceMutation.isPending}>Cancel</button>
                <button type="submit" className="btn-primary" disabled={replaceMutation.isPending}>{replaceMutation.isPending ? 'Replacing...' : 'Replace'}</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}