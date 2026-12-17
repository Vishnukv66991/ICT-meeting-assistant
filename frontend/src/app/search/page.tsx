'use client';

import React, { useState, useEffect, Suspense } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import AppLayout from '@/components/layout/AppLayout';
import { searchApi } from '@/lib/api';
import { Search, Calendar, FileText, CheckCircle2, MessageSquare, ArrowRight } from 'lucide-react';

function SearchContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const initialQuery = searchParams.get('q') || '';

  const [query, setQuery] = useState(initialQuery);
  const [results, setResults] = useState<any[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [filterType, setFilterType] = useState('all');

  const executeSearch = async (searchTerm: string) => {
    if (!searchTerm.trim()) return;
    setLoading(true);
    try {
      const res = await searchApi.search(searchTerm.trim());
      setResults(res.data.results);
      setTotal(res.data.total_results);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (initialQuery) {
      executeSearch(initialQuery);
    }
  }, [initialQuery]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    executeSearch(query);
  };

  const filteredResults = filterType === 'all' ? results : results.filter((r) => r.type === filterType);

  const getIconForType = (type: string) => {
    switch (type) {
      case 'meeting':
        return Calendar;
      case 'summary':
        return FileText;
      case 'action_item':
        return CheckCircle2;
      case 'transcript':
        return MessageSquare;
      default:
        return FileText;
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-extrabold tracking-tight text-slate-900">Global Search</h1>
        <p className="mt-1 text-xs text-slate-500">
          Search across company meetings, transcript segments, AI summaries, and action items
        </p>
      </div>

      {/* Search Bar */}
      <form onSubmit={handleSubmit} className="flex gap-2">
        <div className="relative flex-1">
          <input
            type="text"
            required
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search by meeting title, participant, keyword, or transcript dialogue..."
            className="w-full rounded-xl border border-slate-300 bg-white px-4 py-2.5 pl-10 text-xs text-slate-900 placeholder-slate-400 shadow-2xs focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
          />
          <Search className="absolute left-3.5 top-3 h-4 w-4 text-slate-400" />
        </div>
        <button
          type="submit"
          className="rounded-xl bg-indigo-600 px-5 py-2.5 text-xs font-semibold text-white shadow-sm hover:bg-indigo-700"
        >
          Search
        </button>
      </form>

      {/* Category Filter Pills */}
      <div className="flex flex-wrap gap-2 text-xs">
        {['all', 'meeting', 'summary', 'action_item', 'transcript'].map((cat) => (
          <button
            key={cat}
            onClick={() => setFilterType(cat)}
            className={`rounded-lg px-3 py-1.5 font-semibold capitalize transition ${
              filterType === cat
                ? 'bg-indigo-600 text-white shadow-xs'
                : 'bg-white border border-slate-200 text-slate-600 hover:bg-slate-50'
            }`}
          >
            {cat.replace('_', ' ')}
          </button>
        ))}
      </div>

      {/* Results Feed */}
      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-2xs">
        <div className="border-b border-slate-100 pb-3 text-xs font-bold text-slate-900">
          Search Results ({filteredResults.length} matches found)
        </div>

        <div className="mt-4 divide-y divide-slate-100">
          {loading ? (
            <div className="py-12 text-center text-xs text-slate-400">Searching workspace...</div>
          ) : filteredResults.length === 0 ? (
            <div className="py-12 text-center text-xs text-slate-400">
              {query ? 'No matching results found.' : 'Enter a query above to search.'}
            </div>
          ) : (
            filteredResults.map((r, idx) => {
              const Icon = getIconForType(r.type);
              return (
                <div
                  key={idx}
                  onClick={() => router.push(`/meetings/${r.meeting_id}`)}
                  className="group flex cursor-pointer items-start justify-between py-3.5 transition hover:bg-slate-50/80 px-2 rounded-lg"
                >
                  <div className="flex items-start gap-3">
                    <div className="mt-0.5 rounded-lg bg-indigo-50 p-2 text-indigo-600">
                      <Icon className="h-4 w-4" />
                    </div>
                    <div>
                      <div className="text-xs font-bold text-slate-900 group-hover:text-indigo-600">
                        {r.title}
                      </div>
                      <div className="mt-1 line-clamp-2 text-xs text-slate-600">{r.snippet}</div>
                      {r.date && (
                        <div className="mt-1 text-[10px] text-slate-400">Date: {r.date}</div>
                      )}
                    </div>
                  </div>
                  <ArrowRight className="h-4 w-4 text-slate-300 group-hover:text-indigo-600 group-hover:translate-x-0.5 transition" />
                </div>
              );
            })
          )}
        </div>
      </div>
    </div>
  );
}

export default function GlobalSearchPage() {
  return (
    <AppLayout>
      <Suspense fallback={<div className="py-12 text-center text-xs text-slate-400">Loading search...</div>}>
        <SearchContent />
      </Suspense>
    </AppLayout>
  );
}
