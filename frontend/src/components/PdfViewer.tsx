import { useState } from 'react';
import { Document, Page, pdfjs } from 'react-pdf';
import { ChevronLeft, ChevronRight, ZoomIn, ZoomOut, FileText } from 'lucide-react';
import 'react-pdf/dist/Page/AnnotationLayer.css';
import 'react-pdf/dist/Page/TextLayer.css';

// Configure PDF.js worker for Vite
pdfjs.GlobalWorkerOptions.workerSrc = new URL(
  'pdfjs-dist/build/pdf.worker.min.mjs',
  import.meta.url
).toString();

interface PdfViewerProps {
  fileUrl?: string;
  fileName: string;
  currentPage: number;
  fallbackPageCount: number;
  onPageChange: (page: number) => void;
}

export function PdfViewer({
  fileUrl,
  fileName,
  currentPage,
  fallbackPageCount,
  onPageChange,
}: PdfViewerProps) {
  const [numPages, setNumPages] = useState<number>(fallbackPageCount);
  const [scale, setScale] = useState<number>(1.0);

  const handleLoadSuccess = ({ numPages: loadedPages }: { numPages: number }) => {
    setNumPages(loadedPages);
  };

  const goPrev = () => onPageChange(Math.max(1, currentPage - 1));
  const goNext = () => onPageChange(Math.min(numPages, currentPage + 1));

  return (
    <div className="h-full flex flex-col bg-slate-900 border-r border-slate-800">
      {/* PDF Toolbar */}
      <div className="h-14 px-4 border-b border-slate-800 flex items-center justify-between gap-2 shrink-0 bg-slate-900/90">
        <div className="flex items-center gap-2 min-w-0">
          <FileText className="w-4 h-4 text-indigo-400 shrink-0" />
          <span className="text-sm font-medium text-slate-200 truncate">{fileName}</span>
        </div>

        <div className="flex items-center gap-2 shrink-0">
          {/* Page Controls */}
          <div className="flex items-center gap-1 bg-slate-950 border border-slate-800 rounded-lg px-2 py-1">
            <button
              onClick={goPrev}
              disabled={currentPage <= 1}
              className="p-1 text-slate-400 hover:text-slate-100 disabled:opacity-30 cursor-pointer"
              title="Previous page"
            >
              <ChevronLeft className="w-4 h-4" />
            </button>
            <span className="text-xs text-slate-300 px-1.5 tabular-nums">
              {currentPage} / {numPages}
            </span>
            <button
              onClick={goNext}
              disabled={currentPage >= numPages}
              className="p-1 text-slate-400 hover:text-slate-100 disabled:opacity-30 cursor-pointer"
              title="Next page"
            >
              <ChevronRight className="w-4 h-4" />
            </button>
          </div>

          {/* Zoom Controls */}
          <div className="flex items-center gap-1 bg-slate-950 border border-slate-800 rounded-lg px-2 py-1">
            <button
              onClick={() => setScale((s) => Math.max(0.6, +(s - 0.15).toFixed(2)))}
              className="p-1 text-slate-400 hover:text-slate-100 cursor-pointer"
              title="Zoom out"
            >
              <ZoomOut className="w-4 h-4" />
            </button>
            <span className="text-xs text-slate-300 w-10 text-center tabular-nums">
              {Math.round(scale * 100)}%
            </span>
            <button
              onClick={() => setScale((s) => Math.min(2.0, +(s + 0.15).toFixed(2)))}
              className="p-1 text-slate-400 hover:text-slate-100 cursor-pointer"
              title="Zoom in"
            >
              <ZoomIn className="w-4 h-4" />
            </button>
          </div>
        </div>
      </div>

      {/* PDF Canvas Area */}
      <div className="flex-1 overflow-auto p-6 flex justify-center bg-slate-950/70">
        {fileUrl ? (
          <Document
            file={fileUrl}
            onLoadSuccess={handleLoadSuccess}
            loading={
              <div className="text-sm text-slate-400 py-12">Loading PDF document...</div>
            }
            error={
              <div className="text-sm text-red-400 py-12">
                Could not render PDF. Please re-upload the file.
              </div>
            }
          >
            <Page
              pageNumber={Math.min(currentPage, numPages)}
              scale={scale}
              className="shadow-2xl rounded overflow-hidden"
            />
          </Document>
        ) : (
          /* Clean preview card for preloaded mock documents without a local binary */
          <div className="w-full max-w-lg my-auto bg-slate-900 border border-slate-800 rounded-xl p-8 text-center shadow-lg">
            <div className="mx-auto w-12 h-12 rounded-xl bg-indigo-500/15 text-indigo-400 flex items-center justify-center mb-4">
              <FileText className="w-6 h-6" />
            </div>
            <p className="text-xs uppercase tracking-wider text-indigo-400 font-semibold">
              Mock Document Preview — Page {currentPage} of {numPages}
            </p>
            <h3 className="text-base font-semibold text-slate-100 mt-2">{fileName}</h3>
            <p className="text-sm text-slate-400 mt-3 leading-relaxed">
              This is a sample document from mock data. Upload any real PDF from the Dashboard to
              view its actual rendered pages here with zoom and citation navigation.
            </p>
          </div>
        )}
      </div>
    </div>
  );
}