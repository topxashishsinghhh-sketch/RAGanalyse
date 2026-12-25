/** Notice detail page */
import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { noticesApi, bookmarksApi, foldersApi, tagsApi, searchApi } from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import { cn, formatDate, formatDateTime, getNoticeStatusLabel, getNoticeTypeLabel, truncate } from '../../utils/helpers';
import { Notice, NoticeType, NoticeStatus } from '../../types';
import { Bookmark, Tag, FolderOpen, Download, Share2, MoreVertical, Edit, Trash2, Clock, Calendar, AlertCircle, CheckCircle, XCircle, ArrowLeft, Copy, ExternalLink } from 'lucide-react';
import toast from 'react-hot-toast';

export function NoticeDetailPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { user, hasRole } = useAuth();
  const queryClient = useQueryClient();
  const [showBookmarkNote, setShowBookmarkNote] = useState('');
  const [activeFolderId, setActiveFolderId] = useState<string | null>(null);
  const [activeTagId, setActiveTagId] = useState<string | null>(null);

  const { data: notice, isLoading, error, refetch } = useQuery({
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

  const isBookmarked = bookmarks?.items.some((b: any) => b.notice_id === id);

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

  const handleCopyLink = () => {
    navigator.clipboard.writeText(window.location.href);
    toast.success('Link copied');
  };

  const handleDownload = () => {
    if (notice.source_file_path) {
      window.open(notice.source_file_path, '_blank');
    } else {
      // Create PDF from content
      const blob = new Blob([notice.content], { type: 'text/plain' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${notice.title}.txt`;
      a.click();
      URL.revokeObjectURL(url);
    }
  };

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex items-start justify-between gap-4">
        <button onClick={() => navigate(-1)} className="btn-ghost p-2">
          <ArrowLeft className="h-5 w-5" />
        </button>
        <div className="flex-1">
          <div className="flex items-center gap-2 flex-wrap mb-2">
            <span className={cn('badge', typeInfo.class)}>{typeInfo.label}</span>
            <span className={cn('badge', statusInfo.class)}>{statusInfo.label}</span>
            {notice.is_for_all_students && <span className="badge badge-gray">For All Students</span>}
          </div>
          <h1 className="text-2xl font-bold text-gray-900">{notice.title}</h1>
        </div>
        <div className="flex items-center gap-2">
          <button onClick={handleCopyLink} className="btn-ghost p-2" title="Copy link"><Copy className="h-5 w-5" /></button>
          <button onClick={handleDownload} className="btn-ghost p-2" title="Download"><Download className="h-5 w-5" /></button>
          {(hasRole(['admin']) || notice.created_by === user?.id) && (
            <button className="btn-ghost p-2" title="Edit"><Edit className="h-5 w-5" /></button>
          )}
        </div>
      </div>

      {/* Meta Info */}
      <div className="card p-4 bg-gray-50">
        <dl className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 text-sm">
          <div>
            <dt className="text-gray-500">Posted</dt>
            <dd className="font-medium">{formatDateTime(notice.posted_at)}</dd>
          </div>
          <div>
            <dt className="text-gray-500">Valid From</dt>
            <dd className="font-medium">{formatDate(notice.valid_from)}</dd>
          </div>
          <div>
            <dt className="text-gray-500">Valid Until</dt>
            <dd className="font-medium">{notice.valid_until ? formatDate(notice.valid_until) : 'Until replaced'}</dd>
          </div>
          <div>
            <dt className="text-gray-500">Action Deadline</dt>
            <dd className="font-medium">{notice.action_deadline ? formatDateTime(notice.action_deadline) : 'None'}</dd>
          </div>
        </dl>
      </div>

      {/* Audience */}
      {notice.audiences && notice.audiences.length > 0 && (
        <div className="card p-4">
          <h3 className="font-medium text-gray-900 mb-3">Target Audience</h3>
          <div className="flex flex-wrap gap-2">
            {notice.audiences.map((audience: any) => (
              <span key={audience.id} className="badge badge-primary">
                {audience.academic_group?.name || audience.academic_group_id}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Content */}
      <div className="card p-6 prose prose-gray max-w-none">
        <div className="whitespace-pre-wrap">{notice.content}</div>
      </div>

      {/* Source File */}
      {notice.source_file_name && (
        <div className="card p-4 border border-blue-200 bg-blue-50">
          <div className="flex items-center gap-3">
            <ExternalLink className="h-6 w-6 text-blue-600" />
            <div>
              <p className="font-medium text-blue-900">Source Document</p>
              <p className="text-sm text-blue-700">{notice.source_file_name} {notice.page_count ? `(${notice.page_count} pages)` : ''}</p>
            </div>
            <button onClick={handleDownload} className="btn-secondary ml-auto text-sm"><Download className="h-4 w-4 mr-1" /> Download</button>
          </div>
        </div>
      )}

      {/* Actions */}
      <div className="card p-4 border-t border-gray-200 flex flex-wrap items-center gap-4">
        <div className="flex items-center gap-2">
          {isBookmarked ? (
            <button onClick={() => deleteBookmarkMutation.mutate(id!)} className="btn-secondary flex items-center gap-1">
              <Bookmark className="h-4 w-4 fill-current" /> Bookmarked
            </button>
          ) : (
            <button onClick={() => { bookmarkMutation.mutate({ notice_id: id!, note: showBookmarkNote }); setShowBookmarkNote(''); }} className="btn-primary flex items-center gap-1">
              <Bookmark className="h-4 w-4" /> Bookmark
            </button>
          )}
        </div>

        {folders?.length && (
          <div className="relative">
            <button onClick={() => setActiveFolderId(activeFolderId === null ? folders[0]?.id : null)} className="btn-secondary flex items-center gap-1">
              <FolderOpen className="h-4 w-4" /> Add to Folder
            </button>
            {activeFolderId && (
              <div className="absolute bottom-full left-0 mb-2 bg-white border border-gray-200 rounded-lg shadow-lg p-2 min-w-[200px] max-h-60 overflow-y-auto z-10">
                {folders.map((folder: any) => (
                  <button key={folder.id} onClick={() => { folderMutation.mutate({ folderId: folder.id, noticeId: id! }); setActiveFolderId(null); }} className="w-full text-left px-3 py-2 text-sm hover:bg-gray-100 rounded">{folder.name}</button>
                ))}
              </div>
            )}
          </div>
        )}

        {tags?.length && (
          <div className="relative">
            <button onClick={() => setActiveTagId(activeTagId === null ? tags[0]?.id : null)} className="btn-secondary flex items-center gap-1">
              <Tag className="h-4 w-4" /> Add Tag
            </button>
            {activeTagId && (
              <div className="absolute bottom-full left-0 mb-2 bg-white border border-gray-200 rounded-lg shadow-lg p-2 min-w-[200px] max-h-60 overflow-y-auto z-10">
                {tags.map((tag: any) => (
                  <button key={tag.id} onClick={() => { tagMutation.mutate({ tagId: tag.id, noticeId: id! }); setActiveTagId(null); }} className="w-full text-left px-3 py-2 text-sm hover:bg-gray-100 rounded flex items-center gap-2"><span className="w-2 h-2 rounded-full" style={{ backgroundColor: tag.color }}></span>{tag.name}</button>
                ))}
              </div>
            )}
          </div>
        )}

        <div className="ml-auto flex items-center gap-2">
          <button onClick={handleCopyLink} className="btn-ghost text-sm"><Copy className="h-4 w-4 mr-1" /> Share</button>
        </div>
      </div>

      {/* History - placeholder */}
      <div className="card">
        <div className="p-4 border-b border-gray-200">
          <h3 className="font-semibold">Change History</h3>
        </div>
        <div className="p-4 text-center text-gray-500">History tracking coming soon</div>
      </div>
    </div>
  );
}