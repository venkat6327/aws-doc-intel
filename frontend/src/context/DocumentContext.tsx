import { createContext, useContext, useState, type ReactNode } from 'react';
import type { DocumentItem } from '../types';
import { INITIAL_MOCK_DOCUMENTS } from '../services/mockData';

interface DocumentContextType {
  documents: DocumentItem[];
  uploadDocument: (file: File) => void;
  deleteDocument: (id: string) => void;
  getDocumentById: (id: string) => DocumentItem | undefined;
}

const DocumentContext = createContext<DocumentContextType | undefined>(undefined);

export function DocumentProvider({ children }: { children: ReactNode }) {
  const [documents, setDocuments] = useState<DocumentItem[]>(INITIAL_MOCK_DOCUMENTS);

  const uploadDocument = (file: File) => {
    const newDocId = `doc-${Date.now()}`;
    const localUrl = URL.createObjectURL(file);

    const newDoc: DocumentItem = {
      id: newDocId,
      userId: 'user-1',
      fileName: file.name,
      fileSizeBytes: file.size,
      pageCount: 1, // Updated once rendered or parsed by backend
      status: 'PENDING',
      uploadedAt: new Date().toISOString(),
      fileUrl: localUrl,
    };

    setDocuments((prev) => [newDoc, ...prev]);

    // Simulate async S3 -> SQS -> Lambda -> Bedrock pipeline
    setTimeout(() => {
      setDocuments((prev) =>
        prev.map((doc) => (doc.id === newDocId ? { ...doc, status: 'PROCESSING' } : doc))
      );
    }, 800);

    setTimeout(() => {
      setDocuments((prev) =>
        prev.map((doc) => (doc.id === newDocId ? { ...doc, status: 'READY' } : doc))
      );
    }, 2600);
  };

  const deleteDocument = (id: string) => {
    setDocuments((prev) => {
      const target = prev.find((doc) => doc.id === id);
      if (target?.fileUrl) {
        URL.revokeObjectURL(target.fileUrl);
      }
      return prev.filter((doc) => doc.id !== id);
    });
  };

  const getDocumentById = (id: string) => documents.find((doc) => doc.id === id);

  return (
    <DocumentContext.Provider
      value={{ documents, uploadDocument, deleteDocument, getDocumentById }}
    >
      {children}
    </DocumentContext.Provider>
  );
}

export function useDocuments(): DocumentContextType {
  const context = useContext(DocumentContext);
  if (!context) {
    throw new Error('useDocuments must be used inside a DocumentProvider');
  }
  return context;
}