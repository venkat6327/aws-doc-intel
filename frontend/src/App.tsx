import { FileText } from 'lucide-react';

function App() {
  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex items-center justify-center p-6">
      <div className="max-w-md w-full bg-slate-900 border border-slate-800 rounded-xl p-8 text-center shadow-lg">
        <div className="mx-auto w-12 h-12 rounded-lg bg-indigo-500/10 text-indigo-400 flex items-center justify-center mb-4">
          <FileText className="w-6 h-6" />
        </div>
        <h1 className="text-2xl font-bold tracking-tight">
          DocIntel AI Platform
        </h1>
        <p className="mt-2 text-sm text-slate-400">
          React + TypeScript + Vite + Tailwind CSS is ready.
        </p>
      </div>
    </div>
  );
}

export default App;