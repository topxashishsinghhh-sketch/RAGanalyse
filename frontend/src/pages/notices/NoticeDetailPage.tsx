/** Notice detail page */
import { useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { noticesApi, bookmarksApi, foldersApi, tagsApi } from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import { cn, formatDate, formatDateTime, getNoticeStatusLabel, getNoticeTypeLabel } from '../../utils/helpers';
import { Notice } from '../../types';
import { Bookmark, Tag, FolderOpen, Download, AlertCircle, ArrowLeft, Copy, Calendar, Clock, FileText } from 'lucide-react';
import toast from 'react-hot-toast';

export function NoticeDetailPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { user: _user } = useAuth();
  const queryClient = useQueryClient();
  const [showBookmarkNote, setShowBookmarkNote] = useState('');
  const [activeFolderId, setActiveFolderId] = useState<string | null>(null);
  const [activeTagId, setActiveTagId] = useState<string | null>(null);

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
    </div>
  );
}