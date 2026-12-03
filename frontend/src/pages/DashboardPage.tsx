import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Upload,
  Search,
  FileText,
  MessageSquare,
  Trash2,
  CheckCircle2,
  Clock,
  Loader2,
  AlertTriangle,
} from 'lucide-react';
import { useDocuments } from '../context/DocumentContext';
import { UploadModal } from '../components/UploadModal';
import { formatFileSize } from '../services/mockData';
import type { DocumentStatus } from '../types';

function StatusBadge({ status }: { status: DocumentStatus }) {
  const styles: Record<DocumentStatus, { bg: string; icon: React.ReactNode; label: string }> = {
    READY: {
      bg: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20',
      icon: <CheckCircle2 className="w-3.5 h-3.5" />,
      label: 'Ready',
    },
    PROCESSING: {
      bg: 'bg-amber-500/10 text-amber-400 border-amber-500/20',
      icon: <Loader2 className="w-3.5 h-3.5 animate-spin" />,
      label: 'Processing',
    },
    PENDING: {
      bg: 'bg-slate-500/10 text-slate-300 border-slate-500/20',
      icon: <Clock className="w-3.5 h-3.5" />,
      label: 'Queued',
    },
    FAILED: {
      bg: 'bg-red-500/10 text-red-400 border-red-500/20',
      icon: <AlertTriangle className="w-3.5 h-3.5" />,
      label: 'Failed',
    },
  };

  const current = styles[status];
  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium border ${current.bg}`}
    >
      {current.icon}
      {current.label}
    </span>
  );
}

export function DashboardPage() {
  const { documents, uploadDocument, deleteDocument } = useDocuments();
  const [searchQuery, setSearchQuery] = useState('');
  const [isUploadOpen, setIsUploadOpen] = useState(false);
  const navigate = useNavigate();

  const filteredDocs = documents.filter((doc) =>
    doc.fileName.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const readyCount = documents.filter((d) => d.status === 'READY').length;
  const processingCount = documents.filter(
    (d) => d.status === 'PROCESSING' || d.status === 'PENDING'
  ).length;

  return (
    <div className="p-8 max-w-6xl mx-auto">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-8">
        <div>
          <h1 className="text-2xl font-bold text-slate-100">Your Documents</h1>
          <p className="text-sm text-slate-400 mt-1">
            Upload PDFs and ask questions grounded in your documents.
          </p>
        </div>
        <button
          onClick={() => setIsUploadOpen(true)}
          className="inline-flex items-center gap-2 px-4 py-2.5 bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-medium rounded-lg transition-colors cursor-pointer"
        >
          <Upload className="w-4 h-4" />
          Upload PDF
        </button>
      </div>

      {/* Stats Row */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-6">
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
          <p className="text-xs text-slate-400 uppercase tracking-wider">Total Documents</p>
          <p className="text-2xl font-bold text-slate-100 mt-1">{documents.length}</p>
        </div>
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
          <p className="text-xs text-slate-400 uppercase tracking-wider">Ready for Chat</p>
          <p className="text-2xl font-bold text-emerald-400 mt-1">{readyCount}</p>
        </div>
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
          <p className="text-xs text-slate-400 uppercase tracking-wider">In Pipeline</p>
          <p className="text-2xl font-bold text-amber-400 mt-1">{processingCount}</p>
        </div>
      </div>

      {/* Search Bar */}
      <div className="relative mb-6">
        <Search className="w-4 h-4 text-slate-500 absolute left-3.5 top-1/2 -translate-y-1/2" />
        <input
          type="text"
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          placeholder="Search documents by filename..."
          className="w-full pl-10 pr-4 py-2.5 bg-slate-900 border border-slate-800 rounded-xl text-sm text-slate-100 focus:outline-none focus:border-indigo-500"
        />
      </div>

      {/* Documents Table */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl overflow-hidden">
        {filteredDocs.length === 0 ? (
          <div className="p-12 text-center">
            <FileText className="w-10 h-10 text-slate-600 mx-auto mb-3" />
            <p className="text-slate-300 font-medium">No documents found</p>
            <p className="text-sm text-slate-500 mt-1">
              Upload a PDF to start extracting insights with AI.
            </p>
          </div>
        ) : (
          <div className="divide-y divide-slate-800">
            {filteredDocs.map((doc) => (
              <div
                key={doc.id}
                className="p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-4 hover:bg-slate-800/40 transition-colors"
              >
                <div className="flex items-center gap-3.5 min-w-0">
                  <div className="w-10 h-10 rounded-lg bg-indigo-500/10 text-indigo-400 flex items-center justify-center shrink-0">
                    <FileText className="w-5 h-5" />
                  </div>
                  <div className="min-w-0">
                    <p className="text-sm font-medium text-slate-100 truncate">{doc.fileName}</p>
                    <p className="text-xs text-slate-400 mt-0.5">
                      {formatFileSize(doc.fileSizeBytes)} • Uploaded{' '}
                      {new Date(doc.uploadedAt).toLocaleDateString()}
                    </p>
                  </div>
                </div>

                <div className="flex items-center gap-3 shrink-0">
                  <StatusBadge status={doc.status} />
                  <button
                    onClick={() => navigate(`/chat/${doc.id}`)}
                    disabled={doc.status !== 'READY'}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-indigo-600 hover:bg-indigo-500 disabled:opacity-40 disabled:cursor-not-allowed text-white transition-colors cursor-pointer"
                  >
                    <MessageSquare className="w-3.5 h-3.5" />
                    Chat
                  </button>
                  <button
                    onClick={() => deleteDocument(doc.id)}
                    title="Delete document"
                    className="p-1.5 rounded-lg text-slate-400 hover:text-red-400 hover:bg-red-500/10 transition-colors cursor-pointer"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      <UploadModal
        isOpen={isUploadOpen}
        onClose={() => setIsUploadOpen(false)}
        onUpload={uploadDocument}
      />
    </div>
  );
}