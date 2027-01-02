/** Search and Ask page with RAG */
import { useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import { searchApi, noticesApi } from '../services/api';
import { cn, formatDate, formatDateTime, getNoticeStatusLabel, getNoticeTypeLabel, truncate } from '../utils/helpers';
import { NoticeSearchResult, NoticeCitedAnswer, NoticeCitation } from '../types';
import { Search, Bot, Sparkles, ExternalLink, AlertCircle, Clock, Calendar, FileText, Filter } from 'lucide-react';

type Mode = 'search' | 'ask';

export function SearchPage() {
  const [mode, setMode] = useState<Mode>('ask');
  const [query, setQuery] = useState('');
  const [typeFilter, setTypeFilter] = useState<string>('all');
  const [dateFilter, setDateFilter] = useState('');
  const [includeExpired, setIncludeExpired] = useState(false);
  const [showFilters, setShowFilters] = useState(false);

  const searchMutation = useMutation({
    mutationFn: (data: { query: string; type?: string; date?: string; include_expired?: boolean; page?: number; page_size?: number }) => searchApi.search(data),
  });

  const askMutation = useMutation({
    mutationFn: (data: { query: string; type?: string; date?: string; include_expired?: boolean; page?: number; page_size?: number }) => searchApi.ask(data),
  });

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) return;
    if (mode === 'search') {
      searchMutation.mutate({ query, type: typeFilter !== 'all' ? typeFilter : undefined, date: dateFilter ? new Date(`${dateFilter}T23:59:59`).toISOString() : undefined, include_expired: includeExpired });
    } else {
      askMutation.mutate({ query, type: typeFilter !== 'all' ? typeFilter : undefined, date: dateFilter ? new Date(`${dateFilter}T23:59:59`).toISOString() : undefined, include_expired: includeExpired });
    }
  };

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Search & Ask</h1>
        <p className="text-gray-500">Find notices or ask questions about policies</p>
      </div>

      {/* Mode Toggle */}
      <div className="card p-1 bg-gray-100 rounded-lg flex" role="tablist">
        <button
          role="tab"
          aria-selected={mode === 'search'}
          onClick={() => setMode('search')}
          className={cn('flex-1 py-2 px-4 rounded-md text-sm font-medium transition-colors', mode === 'search' ? 'bg-white text-gray-900 shadow' : 'text-gray-600 hover:text-gray-900')}
        >
          <Search className="h-4 w-4 inline mr-2" /> Search
        </button>
        <button
          role="tab"
          aria-selected={mode === 'ask'}
          onClick={() => setMode('ask')}
          className={cn('flex-1 py-2 px-4 rounded-md text-sm font-medium transition-colors', mode === 'ask' ? 'bg-white text-gray-900 shadow' : 'text-gray-600 hover:text-gray-900')}
        >
          <Bot className="h-4 w-4 inline mr-2" /> Ask AI
          <Sparkles className="h-4 w-4 inline ml-1" />
        </button>
      </div>

      {/* Search Form */}
      <form onSubmit={handleSearch} className="card p-6 space-y-4">
        <div>
          <label htmlFor="query" className="label">Your Question</label>
          <textarea
            id="query"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            rows={3}
            className="input"
            placeholder={mode === 'search' ? 'Enter keywords to search notices...' : 'Ask a question about policies, rules, exams, events...'}
            required
          />
        </div>

        <button type="button" onClick={() => setShowFilters(!showFilters)} className="btn-secondary text-sm">
          <Filter className="h-4 w-4 mr-1" /> {showFilters ? 'Hide' : 'Show'} Filters
        </button>

        {showFilters && (
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-4 border-t border-gray-200">
            <div>
              <label className="label">Notice Type</label>
              <select value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)} className="input">
                <option value="all">All Types</option>
                <option value="policy">Policy</option>
                <option value="rule">Rule</option>
                <option value="circular">Circular</option>
                <option value="exam">Exam</option>
                <option value="event">Event</option>
                <option value="update">Update</option>
              </select>
            </div>
            <div>
              <label className="label">Date (defaults to now)</label>
              <input type="date" value={dateFilter} onChange={(e) => setDateFilter(e.target.value)} className="input" />
            </div>
            <div className="flex items-end">
              <label className="flex items-center gap-2 cursor-pointer">
                <input type="checkbox" checked={includeExpired} onChange={(e) => setIncludeExpired(e.target.checked)} className="rounded border-gray-300" />
                <span className="text-sm">Include expired notices</span>
              </label>
            </div>
          </div>
        )}

        <div className="flex gap-3 pt-2">
          <button type="submit" disabled={searchMutation.isPending || askMutation.isPending || !query.trim()} className="btn-primary flex-1">
            {mode === 'search' ? 'Search' : 'Ask AI'}
            {(searchMutation.isPending || askMutation.isPending) && <span className="ml-2">...</span>}
          </button>
          <button type="button" onClick={() => { setQuery(''); }} className="btn-secondary">Clear</button>
        </div>
      </form>

      {/* Results */}
      {mode === 'search' && searchMutation.data && (
        <SearchResults data={searchMutation.data} query={query} />
      )}

      {mode === 'ask' && askMutation.data && (
        <AskResults data={askMutation.data} />
      )}

      {mode === 'search' && searchMutation.error && (
        <div className="card p-8 text-center">
          <AlertCircle className="h-12 w-12 text-red-500 mx-auto mb-4" />
          <p className="text-gray-500">Search failed: {String(searchMutation.error)}</p>
        </div>
      )}

      {mode === 'ask' && askMutation.error && (
        <div className="card p-8 text-center">
          <AlertCircle className="h-12 w-12 text-red-500 mx-auto mb-4" />
          <p className="text-gray-500">Question failed: {String(askMutation.error)}</p>
        </div>
      )}
    </div>
  );
}

function SearchResults({ data, query }: { data: { items: NoticeSearchResult[]; total: number }; query: string }) {
  const { items, total } = data;

  if (items.length === 0) {
    return (
      <div className="card p-12 text-center">
        <FileText className="h-12 w-12 text-gray-300 mx-auto mb-4" />
        <h3 className="text-lg font-medium text-gray-900 mb-1">No results found</h3>
        <p className="text-gray-500">Try different keywords or adjust filters</p>
      </div>
    );
  }

  return (
    <div className="card">
      <div className="p-4 border-b border-gray-200">
        <p className="text-sm text-gray-500">Found <span className="font-medium">{total}</span> result{total !== 1 ? 's' : ''} for "<span className="font-medium">{query}</span>"</p>
      </div>
      <div className="divide-y divide-gray-100">
        {items.map((result: NoticeSearchResult) => (
          <SearchResultItem key={result.notice.id} result={result} />
        ))}
      </div>
    </div>
  );
}

function SearchResultItem({ result }: { result: NoticeSearchResult }) {
  const { notice, relevance_score, matched_chunks } = result;
  const statusInfo = getNoticeStatusLabel(notice.status);
  const typeInfo = getNoticeTypeLabel(notice.type);

  return (
    <div className="p-4 hover:bg-gray-50">
      <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4">
        <div className="flex-1 min-w-0">
          <div className="flex items-start gap-3">
            <h3 className="font-medium text-gray-900 truncate">{notice.title}</h3>
            <div className="flex items-center gap-1.5 flex-wrap">
              <span className={cn('badge', typeInfo.class)}>{typeInfo.label}</span>
              <span className={cn('badge', statusInfo.class)}>{statusInfo.label}</span>
              <span className="badge badge-gray">{Math.round(relevance_score * 100)}% match</span>
            </div>
          </div>
          {matched_chunks.length > 0 && (
            <div className="mt-2 p-3 bg-gray-50 rounded-lg text-sm text-gray-600 border border-gray-200">
              <p className="font-medium text-gray-900 mb-1">Matched content:</p>
              <p>{truncate(matched_chunks[0], 300)}</p>
            </div>
          )}
          <div className="mt-2 flex flex-wrap items-center gap-4 text-xs text-gray-500">
            <span className="flex items-center gap-1"><Calendar className="h-3.5 w-3.5" /> Valid: {formatDate(notice.valid_from)} {notice.valid_until ? `→ ${formatDate(notice.valid_until)}` : 'until replaced'}</span>
            {notice.action_deadline && <span className="flex items-center gap-1 text-orange-600"><Clock className="h-3.5 w-3.5" /> Deadline: {formatDateTime(notice.action_deadline)}</span>}
          </div>
        </div>
        <a href={`/notices/${notice.id}`} className="btn-secondary text-sm sm:ml-4"><FileText className="h-4 w-4 mr-1" /> View</a>
      </div>
    </div>
  );
}

function AskResults({ data }: { data: NoticeCitedAnswer }) {
  const { answer, citations, not_found, pipeline } = data;

  if (not_found) {
    return (
      <div className="card p-8">
        <div className="flex items-start gap-4">
          <AlertCircle className="h-8 w-8 text-yellow-500 flex-shrink-0 mt-1" />
          <div>
            <h3 className="font-medium text-gray-900 mb-1">Not Found</h3>
            <p className="text-gray-500">{answer}</p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="card p-6 space-y-6">
      <div className="flex items-center gap-3">
        <Bot className="h-8 w-8 text-primary-600" />
        <div>
          <h3 className="font-medium text-gray-900">AI Answer</h3>
          <p className="text-sm text-gray-500">{pipeline.model ? `Written by ${pipeline.model}` : `No AI answer (${pipeline.error})`}</p>
        </div>
      </div>

      <div className="prose prose-gray max-w-none whitespace-pre-wrap bg-gray-50 p-4 rounded-lg">
        {answer}
      </div>

      <div className="border border-primary-200 rounded-lg p-4 text-sm text-gray-700">
        <h4 className="font-medium text-gray-900 mb-2">How this answer was found (RAG)</h4>
        <ol className="list-decimal pl-5 space-y-1">
          <li>Filtered by your group and date: {pipeline.searchable_notices} notice(s) allowed</li>
          <li>Hybrid search in PostgreSQL (pgvector meaning + keywords): {pipeline.chunks_retrieved} passage(s)</li>
          <li>Reranked with a cross-encoder: best {pipeline.passages_used} kept</li>
          <li>The AI model answered from those passages only</li>
        </ol>
      </div>

      {citations.length > 0 && (
        <div className="border-t border-gray-200 pt-6">
          <h4 className="font-medium text-gray-900 mb-3 flex items-center gap-2">
            <FileText className="h-5 w-5" /> {pipeline.model && !pipeline.answered ? 'Closest passages (none of them answers your question)' : 'Sources & Citations'}
          </h4>
          <div className="space-y-3">
            {citations.map((citation: NoticeCitation, index: number) => (
              <CitationItem key={`${citation.notice_id}-${citation.chunk_index}`} citation={citation} index={index + 1} />
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

async function openPdf(noticeId: string, page: number | null) {
  const tab = window.open('', '_blank');
  try {
    const url = URL.createObjectURL(await noticesApi.file(noticeId));
    if (tab) tab.location.href = `${url}#page=${page ?? 1}`;
  } catch {
    tab?.close();
    window.alert('The PDF is not available.');
  }
}

function CitationItem({ citation, index }: { citation: NoticeCitation; index: number }) {
  const typeInfo = getNoticeTypeLabel(citation.notice_type);

  return (
    <div className="p-4 bg-gray-50 rounded-lg border border-gray-200">
      <div className="flex items-start gap-3">
        <span className="flex-shrink-0 w-6 h-6 rounded-full bg-primary-100 text-primary-700 text-xs font-medium flex items-center justify-center">{index}</span>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap mb-1">
            <span className="font-medium text-gray-900 truncate">{citation.notice_title}</span>
            <span className={cn('badge', typeInfo.class)}>{typeInfo.label}</span>
            <span className="badge badge-gray">{Math.round(citation.relevance_score * 100)}% relevance</span>
          </div>
          <p className="text-xs text-gray-500 mb-1">
            {citation.file_name ? `${citation.file_name}, page ${citation.page_number}` : 'Typed notice'} · passage {citation.chunk_index + 1} · vector similarity {citation.similarity.toFixed(2)}
          </p>
          <p className="text-sm text-gray-600 mb-2 whitespace-pre-wrap">{citation.clause}</p>
          {citation.file_name && (
            <button type="button" className="btn-secondary text-xs mb-2" onClick={() => openPdf(citation.notice_id, citation.page_number)}>
              Open PDF at page {citation.page_number}
            </button>
          )}
          <div className="flex flex-wrap items-center gap-4 text-xs text-gray-500">
            <span className="flex items-center gap-1"><Calendar className="h-3.5 w-3.5" /> Valid: {formatDate(citation.valid_from)} {citation.valid_until ? `→ ${formatDate(citation.valid_until)}` : 'until replaced'}</span>
          </div>
        </div>
        <a href={`/notices/${citation.notice_id}`} className="btn-ghost text-sm flex-shrink-0"><ExternalLink className="h-4 w-4" /></a>
      </div>
    </div>
  );
}