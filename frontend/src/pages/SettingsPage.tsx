import { useState } from 'react';
import { User, Cpu, Check } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export function SettingsPage() {
  const { user } = useAuth();
  const [selectedModel, setSelectedModel] = useState<'haiku' | 'sonnet'>('haiku');
  const [saved, setSaved] = useState(false);

  const handleSave = () => {
    setSaved(true);
    setTimeout(() => setSaved(false), 2000);
  };

  return (
    <div className="p-8 max-w-3xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-100">Settings</h1>
        <p className="text-sm text-slate-400 mt-1">
          Manage your profile and Amazon Bedrock AI preferences.
        </p>
      </div>

      {/* Profile Card */}
      <section className="bg-slate-900 border border-slate-800 rounded-xl p-6">
        <div className="flex items-center gap-2.5 mb-4">
          <User className="w-5 h-5 text-indigo-400" />
          <h2 className="text-base font-semibold text-slate-100">Account Profile</h2>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs text-slate-400 mb-1">Full Name</label>
            <input
              type="text"
              value={user?.name ?? ''}
              disabled
              className="w-full px-3.5 py-2 bg-slate-950 border border-slate-800 rounded-lg text-sm text-slate-300 opacity-80"
            />
          </div>
          <div>
            <label className="block text-xs text-slate-400 mb-1">Email Address</label>
            <input
              type="email"
              value={user?.email ?? ''}
              disabled
              className="w-full px-3.5 py-2 bg-slate-950 border border-slate-800 rounded-lg text-sm text-slate-300 opacity-80"
            />
          </div>
        </div>
        <p className="text-xs text-slate-500 mt-3">
          Account identity will be managed by Amazon Cognito in Phase 8.
        </p>
      </section>

      {/* AI Model Preferences */}
      <section className="bg-slate-900 border border-slate-800 rounded-xl p-6">
        <div className="flex items-center gap-2.5 mb-4">
          <Cpu className="w-5 h-5 text-indigo-400" />
          <h2 className="text-base font-semibold text-slate-100">Default Bedrock Model</h2>
        </div>

        <div className="space-y-3">
          <label className="flex items-start gap-3 p-3.5 rounded-lg border border-slate-800 bg-slate-950/60 cursor-pointer hover:border-slate-700">
            <input
              type="radio"
              name="bedrockModel"
              checked={selectedModel === 'haiku'}
              onChange={() => setSelectedModel('haiku')}
              className="mt-1 accent-indigo-500"
            />
            <div>
              <p className="text-sm font-medium text-slate-100">
                Claude Haiku <span className="text-xs text-emerald-400 ml-1">(Recommended for Dev)</span>
              </p>
              <p className="text-xs text-slate-400 mt-0.5">
                Fastest response times and lowest token cost for everyday document Q&amp;A.
              </p>
            </div>
          </label>

          <label className="flex items-start gap-3 p-3.5 rounded-lg border border-slate-800 bg-slate-950/60 cursor-pointer hover:border-slate-700">
            <input
              type="radio"
              name="bedrockModel"
              checked={selectedModel === 'sonnet'}
              onChange={() => setSelectedModel('sonnet')}
              className="mt-1 accent-indigo-500"
            />
            <div>
              <p className="text-sm font-medium text-slate-100">Claude Sonnet</p>
              <p className="text-xs text-slate-400 mt-0.5">
                Higher reasoning accuracy for complex technical, legal, or financial PDFs.
              </p>
            </div>
          </label>
        </div>

        <div className="mt-5 flex items-center justify-end">
          <button
            onClick={handleSave}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium bg-indigo-600 hover:bg-indigo-500 text-white transition-colors cursor-pointer"
          >
            {saved ? (
              <>
                <Check className="w-4 h-4" />
                Saved
              </>
            ) : (
              'Save Preferences'
            )}
          </button>
        </div>
      </section>
    </div>
  );
}