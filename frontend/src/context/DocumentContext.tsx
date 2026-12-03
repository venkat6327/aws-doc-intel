import { createContext, useContext, useEffect, useState, type ReactNode } from 'react';
import { docIntelApi } from '../services/docIntelApi';
import type { DocumentItem } from '../types';

interface DocumentContextType {
  documents: DocumentItem[];
  isLoading: boolean;
  error: string | null;
  refreshDocuments: () => Promise<void>;
  uploadDocument: (file: File) => Promise<void>;
  deleteDocument: (id: string) => Promise<void>;
}

const DocumentContext = createContext<DocumentContextType | undefined>(undefined);

export function DocumentProvider({ children }: { children: ReactNode }) {
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refreshDocuments = async () => {
    try {
      setIsLoading(true);
      setError(null);
      const data = await docIntelApi.listDocuments();
      setDocuments(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load documents.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    refreshDocuments();
  }, []);

  const uploadDocument = async (file: File) => {
    const { document, uploadUrl } = await docIntelApi.requestUploadUrl(file);
    await docIntelApi.uploadPdfToS3(uploadUrl, file);
    setDocuments((prev) => [document, ...prev]);
  };

  const deleteDocument = async (id: string) => {
    await docIntelApi.deleteDocument(id);
    setDocuments((prev) => prev.filter((doc) => doc.id !== id));
  };

  return (
    <DocumentContext.Provider
      value={{
        documents,
        isLoading,
        error,
        refreshDocuments,
        uploadDocument,
        deleteDocument,
      }}
    >
      {children}
    </DocumentContext.Provider>
  );
}

export function useDocuments() {
  const ctx = useContext(DocumentContext);
  if (!ctx) throw new Error('useDocuments must be used inside DocumentProvider');
  return ctx;
}