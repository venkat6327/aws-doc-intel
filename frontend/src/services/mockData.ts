import type { DocumentItem, Conversation, Message } from '../types';

export const INITIAL_MOCK_DOCUMENTS: DocumentItem[] = [
  {
    id: 'doc-101',
    userId: 'user-1',
    fileName: 'AWS_Well_Architected_Framework.pdf',
    fileSizeBytes: 2_450_000,
    pageCount: 42,
    status: 'READY',
    uploadedAt: '2026-11-28T10:15:00Z',
  },
  {
    id: 'doc-102',
    userId: 'user-1',
    fileName: 'Q4_Financial_Summary_2026.pdf',
    fileSizeBytes: 1_120_000,
    pageCount: 18,
    status: 'READY',
    uploadedAt: '2026-11-30T14:30:00Z',
  },
  {
    id: 'doc-103',
    userId: 'user-1',
    fileName: 'System_Design_Notes.pdf',
    fileSizeBytes: 890_000,
    pageCount: 12,
    status: 'PROCESSING',
    uploadedAt: '2026-12-02T09:00:00Z',
  },
];

export const INITIAL_MOCK_CONVERSATIONS: Conversation[] = [
  {
    id: 'conv-1',
    documentId: 'doc-101',
    documentName: 'AWS_Well_Architected_Framework.pdf',
    title: 'Six Pillars of AWS Architecture',
    updatedAt: '2026-12-01T16:20:00Z',
  },
  {
    id: 'conv-2',
    documentId: 'doc-102',
    documentName: 'Q4_Financial_Summary_2026.pdf',
    title: 'Cloud Infrastructure Cost Breakdown',
    updatedAt: '2026-12-02T08:45:00Z',
  },
];

export const INITIAL_MOCK_MESSAGES: Record<string, Message[]> = {
  'doc-101': [
    {
      id: 'msg-1',
      conversationId: 'conv-1',
      role: 'user',
      content: 'What are the core pillars of the AWS Well-Architected Framework?',
      createdAt: '2026-12-01T16:19:00Z',
    },
    {
      id: 'msg-2',
      conversationId: 'conv-1',
      role: 'assistant',
      content:
        'The AWS Well-Architected Framework is built around six pillars: Operational Excellence, Security, Reliability, Performance Efficiency, Cost Optimization, and Sustainability. Each pillar provides design principles and best practices for cloud workloads.',
      citations: [
        {
          pageNumber: 3,
          snippet: 'The six pillars provide a consistent approach for customers and partners to evaluate architectures...',
        },
        {
          pageNumber: 7,
          snippet: 'Sustainability focuses on minimizing the environmental impacts of running cloud workloads.',
        },
      ],
      createdAt: '2026-12-01T16:19:05Z',
    },
  ],
  'doc-102': [
    {
      id: 'msg-3',
      conversationId: 'conv-2',
      role: 'user',
      content: 'What was the main driver of cloud cost reduction in Q4?',
      createdAt: '2026-12-02T08:44:00Z',
    },
    {
      id: 'msg-4',
      conversationId: 'conv-2',
      role: 'assistant',
      content:
        'Migrating batch PDF ingestion workloads from always-on EC2 instances to AWS Lambda and SQS reduced compute spend by 68% in Q4.',
      citations: [
        {
          pageNumber: 5,
          snippet: 'Serverless migration eliminated idle compute costs during off-peak hours, saving 68%...',
        },
      ],
      createdAt: '2026-12-02T08:44:04Z',
    },
  ],
};

/** Helper to format raw bytes into human-readable file sizes */
export function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}