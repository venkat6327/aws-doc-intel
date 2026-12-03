import axios from 'axios';
import { apiClient } from './apiClient';
import type { Citation, Conversation, DocumentItem, Message } from '../types';

// --- Backend snake_case response shapes ---
interface RawDocument {
  id: string;
  user_id: string;
  file_name: string;
  file_size_bytes: number;
  page_count: number;
  status: DocumentItem['status'];
  uploaded_at: string;
}

interface RawUploadUrlResponse {
  document: RawDocument;
  upload_url: string;
  expires_in_seconds: number;
}

interface RawCitation {
  page_number: number;
  snippet: string;
}

interface RawMessage {
  id: string;
  conversation_id: string;
  role: 'user' | 'assistant';
  content: string;
  citations: RawCitation[];
  created_at: string;
}

interface RawConversation {
  id: string;
  document_id: string;
  document_name: string;
  title: string;
  updated_at: string;
}

// --- Mappers ---
const mapDocument = (raw: RawDocument): DocumentItem => ({
  id: raw.id,
  userId: raw.user_id,
  fileName: raw.file_name,
  fileSizeBytes: raw.file_size_bytes,
  pageCount: raw.page_count,
  status: raw.status,
  uploadedAt: raw.uploaded_at,
});

const mapCitation = (raw: RawCitation): Citation => ({
  pageNumber: raw.page_number,
  snippet: raw.snippet,
});

const mapMessage = (raw: RawMessage): Message => ({
  id: raw.id,
  conversationId: raw.conversation_id,
  role: raw.role,
  content: raw.content,
  citations: (raw.citations || []).map(mapCitation),
  createdAt: raw.created_at,
});

const mapConversation = (raw: RawConversation): Conversation => ({
  id: raw.id,
  documentId: raw.document_id,
  documentName: raw.document_name,
  title: raw.title,
  updatedAt: raw.updated_at,
});

// --- API Functions ---
export const docIntelApi = {
  async listDocuments(): Promise<DocumentItem[]> {
    const { data } = await apiClient.get<RawDocument[]>('/api/v1/documents');
    return data.map(mapDocument);
  },

  async requestUploadUrl(file: File): Promise<{ document: DocumentItem; uploadUrl: string }> {
    const { data } = await apiClient.post<RawUploadUrlResponse>('/api/v1/documents/upload-url', {
      file_name: file.name,
      file_size_bytes: file.size,
      content_type: file.type || 'application/pdf',
    });
    return {
      document: mapDocument(data.document),
      uploadUrl: data.upload_url,
    };
  },

  async uploadPdfToS3(uploadUrl: string, file: File): Promise<void> {
    // Skip real HTTP PUT when running against local mock presigned URLs
    if (uploadUrl.includes('signature=local-mock')) {
      return;
    }
    await axios.put(uploadUrl, file, {
      headers: { 'Content-Type': 'application/pdf' },
    });
  },

  async deleteDocument(documentId: string): Promise<void> {
    await apiClient.delete(`/api/v1/documents/${documentId}`);
  },

  async listConversations(): Promise<Conversation[]> {
    const { data } = await apiClient.get<RawConversation[]>('/api/v1/conversations');
    return data.map(mapConversation);
  },

  async getMessages(documentId: string): Promise<Message[]> {
    const { data } = await apiClient.get<RawMessage[]>(
      `/api/v1/conversations/${documentId}/messages`
    );
    return data.map(mapMessage);
  },

  async askQuestion(
    documentId: string,
    question: string
  ): Promise<{ userMessage: Message; assistantMessage: Message }> {
    const { data } = await apiClient.post<{
      user_message: RawMessage;
      assistant_message: RawMessage;
    }>(`/api/v1/conversations/${documentId}/messages`, { question });

    return {
      userMessage: mapMessage(data.user_message),
      assistantMessage: mapMessage(data.assistant_message),
    };
  },
};