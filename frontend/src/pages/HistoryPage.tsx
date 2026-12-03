import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { History, MessageSquare, FileText, Search, ArrowRight, Loader2 } from 'lucide-react';
import { docIntelApi } from '../services/docIntelApi';
import type { Conversation } from '../types';

export function HistoryPage() {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [query, setQuery] = useState('');
  const navigate = useNavigate();

  useEffect(() => {
    let isMounted = true;
    docIntelApi
      .listConversations()
      .then((data) => {
        if (isMounted) setConversations(data);
      })
      .catch((err) => {
        if (isMounted) setError(err instanceof Error ? err.message : 'Failed to load history.');
      })
      .finally(() => {
        if (isMounted) setIsLoading(false);
      });
    return () => {
      isMounted = false;
    };
  }, []);

  const filtered = conversations.filter(
    (conv) =>
      conv.title.toLowerCase().includes(query.toLowerCase()) ||
      conv.documentName.toLowerCase().includes(query.toLowerCase())
  );

  return (
    <div className="p-8 max-w-5xl mx-auto">
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-slate-100">Chat History</h1>
        <p className="text-sm text-slate-400 mt-1">
          Resume previous AI conversations across your uploaded PDFs.
        </p>
      </div>

      <div className="relative mb-6">
        <Search className="w-4 h-4 text-slate-500 absolute left-3.5 top-1/2 -translate-y-1/2" />
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search conversations or document names..."
          className="w-full pl-10 pr-4 py-2.5 bg-slate-900 border border-slate-800 rounded-xl text-sm text-slate-100 focus:outline-none focus:border-indigo-500"
        />
      </div>

      {error && (
        <div className="mb-4 p-3 rounded-lg bg-red-500/10 border border-red-500/30 text-sm text-red-400">
          {error}
        </div>
      )}

      {isLoading ? (
        <div className="flex items-center justify-center py-16 text-slate-400 gap-2">
          <Loader2 className="w-5 h-5 animate-spin" />
          <span className="text-sm">Loading conversations...</span>
        </div>
      ) : (
        <div className="space-y-3">
          {filtered.length === 0 ? (
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-12 text-center">
              <History className="w-10 h-10 text-slate-600 mx-auto mb-3" />
              <p className="text-slate-300 font-medium">No conversations found</p>
              <p className="text-sm text-slate-500 mt-1">
                Upload a document on the Dashboard and ask a question to start a chat.
              </p>
            </div>
          ) : (
            filtered.map((conv) => (
              <button
                key={conv.id}
                onClick={() => navigate(`/chat/${conv.documentId}`)}
                className="w-full text-left bg-slate-900 hover:bg-slate-800/70 border border-slate-800 rounded-xl p-4 flex items-center justify-between gap-4 transition-colors cursor-pointer group"
              >
                <div className="flex items-start gap-3.5 min-w-0">
                  <div className="w-10 h-10 rounded-lg bg-indigo-500/10 text-indigo-400 flex items-center justify-center shrink-0 mt-0.5">
                    <MessageSquare className="w-5 h-5" />
                  </div>
                  <div className="min-w-0">
                    <p className="text-sm font-semibold text-slate-100 truncate">{conv.title}</p>
                    <div className="flex items-center gap-2 text-xs text-slate-400 mt-1">
                      <FileText className="w-3.5 h-3.5 text-slate-500" />
                      <span className="truncate">{conv.documentName}</span>
                      <span>•</span>
                      <span>Updated {new Date(conv.updatedAt).toLocaleDateString()}</span>
                    </div>
                  </div>
                </div>
                <ArrowRight className="w-4 h-4 text-slate-500 group-hover:text-indigo-400 shrink-0 transition-colors" />
              </button>
            ))
          )}
        </div>
      )}
    </div>
  );
}