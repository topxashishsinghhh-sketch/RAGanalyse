import { useEffect, useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import { searchApi } from '../../services/api';

interface Case { question: string; title: string; page: string }
interface Report {
  vector_only: { hit_rate: number; top1_rate: number; mrr: number };
  total: number; k: number; hit_rate: number; top1_rate: number; mrr: number;
  results: { question: string; rank: number | null; top_title: string | null; top_page: number | null }[];
}
const KEY = 'eval-cases';
const blank: Case = { question: '', title: '', page: '' };

function loadCases(): Case[] {
  try {
    const saved = JSON.parse(localStorage.getItem(KEY) || '[]');
    return Array.isArray(saved) && saved.length ? saved : [blank];
  } catch {
    return [blank];
  }
}

export function EvaluationPage() {
  const [cases, setCases] = useState<Case[]>(loadCases);
  useEffect(() => localStorage.setItem(KEY, JSON.stringify(cases)), [cases]);

  const run = useMutation({
    mutationFn: async () => (await searchApi.evaluate(cases.map(c => ({
      question: c.question, expected_title: c.title, expected_page: c.page ? Number(c.page) : undefined,
    })))) as Report,
  });
  const edit = (i: number, key: keyof Case, value: string) => setCases(cases.map((c, j) => j === i ? { ...c, [key]: value } : c));
  const percent = (x: number) => `${Math.round(x * 100)}%`;

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">RAG Evaluation</h1>
        <p className="text-gray-500">Write questions and say where the answer is. This tests retrieval only, not the AI's wording.</p>
      </div>

      <form className="card p-4 space-y-3" onSubmit={e => { e.preventDefault(); run.mutate(); }}>
        {cases.map((c, i) => (
          <div key={i} className="flex flex-col sm:flex-row gap-2">
            <input className="input flex-1" required minLength={3} placeholder="Question" value={c.question} onChange={e => edit(i, 'question', e.target.value)} />
            <input className="input sm:w-48" required={!c.page} placeholder="Expected notice title" value={c.title} onChange={e => edit(i, 'title', e.target.value)} />
            <input className="input sm:w-24" type="number" min={1} placeholder="Page" value={c.page} onChange={e => edit(i, 'page', e.target.value)} />
            <button type="button" className="btn-secondary text-sm" disabled={cases.length === 1} onClick={() => setCases(cases.filter((_, j) => j !== i))}>Remove</button>
          </div>
        ))}
        <div className="flex justify-between">
          <button type="button" className="btn-secondary" disabled={cases.length >= 20} onClick={() => setCases([...cases, blank])}>Add question</button>
          <button type="submit" className="btn-primary" disabled={run.isPending}>{run.isPending ? 'Running...' : 'Run evaluation'}</button>
        </div>
        {run.isError && <p className="text-sm text-red-600">Evaluation failed. Check the backend window.</p>}
      </form>

      {run.data && (
        <div className="card p-4 space-y-4">
          <div className="grid grid-cols-3 gap-3 text-center">
            <div><p className="text-2xl font-bold">{percent(run.data.hit_rate)}</p><p className="text-sm text-gray-500">Found in top {run.data.k}</p></div>
            <div><p className="text-2xl font-bold">{percent(run.data.top1_rate)}</p><p className="text-sm text-gray-500">Found first</p></div>
            <div><p className="text-2xl font-bold">{run.data.mrr.toFixed(2)}</p><p className="text-sm text-gray-500">MRR (1.0 is best)</p></div>
          </div>
          <p className="text-sm text-gray-600">
            Above: hybrid search (meaning + keywords). Vector search alone: {percent(run.data.vector_only.hit_rate)} in top {run.data.k}, {percent(run.data.vector_only.top1_rate)} first, MRR {run.data.vector_only.mrr.toFixed(2)}.
          </p>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead><tr className="text-left text-gray-500"><th className="py-2">Question</th><th>Result</th><th>Top passage</th></tr></thead>
              <tbody>
                {run.data.results.map((r, i) => (
                  <tr key={i} className="border-t border-gray-100">
                    <td className="py-2 pr-2">{r.question}</td>
                    <td className="pr-2">{r.rank ? `Found at #${r.rank}` : 'Missed'}</td>
                    <td>{r.top_title ? `${r.top_title}${r.top_page ? `, page ${r.top_page}` : ''}` : 'Nothing retrieved'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
