import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { ArrowLeft, Send, FileText, BookOpen, Loader2 } from 'lucide-react';
import { useDocuments } from '../context/DocumentContext';
import { docIntelApi } from '../services/docIntelApi';
import type { Message } from '../types';

export function ChatPage() {
  const { documentId } = useParams<{ documentId: string }>();
  const navigate = useNavigate();
  const { documents } = useDocuments();

  const doc = documents.find((d) => d.id === documentId);

  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [activePage, setActivePage] = useState<number>(1);
  const [isSending, setIsSending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!documentId) return;
    let isMounted = true;
    docIntelApi
      .getMessages(documentId)
      .then((data) => {
        if (isMounted) setMessages(data);
      })
      .catch((err) => {
        if (isMounted) setError(err instanceof Error ? err.message : 'Failed to load messages.');
      });
    return () => {
      isMounted = false;
    };
  }, [documentId]);

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || !documentId || isSending) return;

    const question = input.trim();
    setInput('');
    setIsSending(true);
    setError(null);

    try {
      const { userMessage, assistantMessage } = await docIntelApi.askQuestion(documentId, question);
      setMessages((prev) => [...prev, userMessage, assistantMessage]);
      if (assistantMessage.citations && assistantMessage.citations.length > 0) {
        setActivePage(assistantMessage.citations[0].pageNumber);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to send message.');
    } finally {
      setIsSending(false);
    }
  };

  return (
    <div className="h-screen flex flex-col bg-slate-950">
      {/* Top Bar */}
      <header className="h-14 px-6 border-b border-slate-800 bg-slate-900 flex items-center justify-between shrink-0">
        <div className="flex items-center gap-3 min-w-0">
          <button
            onClick={() => navigate('/dashboard')}
            className="p-1.5 rounded-lg text-slate-400 hover:text-slate-100 hover:bg-slate-800 cursor-pointer"
          >
            <ArrowLeft className="w-4 h-4" />
          </button>
          <FileText className="w-4 h-4 text-indigo-400 shrink-0" />
          <span className="text-sm font-semibold text-slate-100 truncate">
            {doc?.fileName ?? documentId}
          </span>
        </div>
        <span className="text-xs text-slate-400">Viewing Page {activePage}</span>
      </header>

      {/* Split Workspace */}
      <div className="flex-1 grid grid-cols-1 lg:grid-cols-2 min-h-0">
        {/* Left: Chat Panel */}
        <div className="flex flex-col border-r border-slate-800 min-h-0">
          <div className="flex-1 overflow-y-auto p-6 space-y-4">
            {messages.length === 0 ? (
              <div className="text-center py-16 text-slate-500 text-sm">
                Ask any question about this PDF to get cited answers.
              </div>
            ) : (
              messages.map((msg) => (
                <div
                  key={msg.id}
                  className={`flex flex-col ${msg.role === 'user' ? 'items-end' : 'items-start'}`}
                >
                  <div
                    className={`max-w-[85%] rounded-xl px-4 py-3 text-sm leading-relaxed ${
                      msg.role === 'user'
                        ? 'bg-indigo-600 text-white'
                        : 'bg-slate-900 border border-slate-800 text-slate-200'
                    }`}
                  >
                    <p>{msg.content}</p>
                    {msg.citations && msg.citations.length > 0 && (
                      <div className="mt-3 pt-2.5 border-t border-slate-800 flex flex-wrap gap-2">
                        {msg.citations.map((cit, idx) => (
                          <button
                            key={idx}
                            onClick={() => setActivePage(cit.pageNumber)}
                            className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-indigo-500/15 text-indigo-300 hover:bg-indigo-500/25 text-xs font-medium cursor-pointer"
                            title={cit.snippet}
                          >
                            <BookOpen className="w-3 h-3" />
                            Page {cit.pageNumber}
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              ))
            )}
            {error && (
              <div className="p-3 rounded-lg bg-red-500/10 border border-red-500/30 text-xs text-red-400">
                {error}
              </div>
            )}
          </div>

          <form onSubmit={handleSend} className="p-4 border-t border-slate-800 bg-slate-900/50">
            <div className="flex gap-2">
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Ask a question about this document..."
                disabled={isSending}
                className="flex-1 px-4 py-2.5 bg-slate-950 border border-slate-800 rounded-xl text-sm text-slate-100 focus:outline-none focus:border-indigo-500 disabled:opacity-60"
              />
              <button
                type="submit"
                disabled={isSending || !input.trim()}
                className="px-4 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white text-sm font-medium inline-flex items-center gap-2 cursor-pointer"
              >
                {isSending ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
                Send
              </button>
            </div>
          </form>
        </div>

        {/* Right: PDF Preview Panel */}
        <div className="hidden lg:flex flex-col bg-slate-900/40 p-6 items-center justify-center text-center">
          <div className="max-w-sm bg-slate-900 border border-slate-800 rounded-xl p-8">
            <FileText className="w-10 h-10 text-indigo-400 mx-auto mb-3" />
            <p className="text-sm font-semibold text-slate-100">{doc?.fileName ?? 'PDF Document'}</p>
            <p className="text-xs text-indigo-400 mt-1 font-medium">Active Citation: Page {activePage}</p>
            <p className="text-xs text-slate-500 mt-3">
              Click any citation badge in the chat to jump directly to its referenced page.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}