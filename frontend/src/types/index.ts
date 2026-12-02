export interface User {
  id: string;
  name: string;
  email: string;
  createdAt: string;
}

export type DocumentStatus = 'PENDING' | 'PROCESSING' | 'READY' | 'FAILED';

export interface DocumentItem {
  id: string;
  userId: string;
  fileName: string;
  fileSizeBytes: number;
  pageCount: number;
  status: DocumentStatus;
  uploadedAt: string;
  /** Temporary URL for local preview; replaced by S3 presigned GET URL in Phase 9 */
  fileUrl?: string;
}

export interface Citation {
  pageNumber: number;
  snippet: string;
}

export interface Message {
  id: string;
  conversationId: string;
  role: 'user' | 'assistant';
  content: string;
  citations?: Citation[];
  createdAt: string;
}

export interface Conversation {
  id: string;
  documentId: string;
  documentName: string;
  title: string;
  updatedAt: string;
}