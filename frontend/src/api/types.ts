export type RetrievalMode = 'rag' | 'sql' | 'database';
export interface SourceReference {
  id: string;
  source_id: number;
  document_id: string;
  chunk_id: string;
  source_file: string;
  page_numbers?: number[];
  slide_numbers?: number[];
  excerpt?: string;
  score?: number;
}
export interface ChatRequest { question: string; mode: RetrievalMode; conversation_id?: string; }
export interface Conversation { id: string; title: string; }
export interface SavedTurn {
  id: number;
  question: string;
  mode: RetrievalMode;
  response: ChatResponse | null;
  error: string | null;
}
export type ChatResponse =
  | {answer: string; sources: SourceReference[]}
  | {mode: 'sql'; sql: string; executed: false}
  | DatabaseAnswer;
export interface DatabaseAnswer {
  mode: 'database';
  answer: string;
  sql: string;
  columns: string[];
  rows: (number | string | null)[][];
  truncated: boolean;
  summarized_rows: number;
}
export interface IndexedDocument { id: string; source_file: string; mime_type?: string; chunk_count?: number; }

export interface UploadInput {
  bytes: Blob | Uint8Array;
  filename: string;
}

export interface IndexingResult {
  document_id: string;
  total_chunks: number;
  text_chunks: number;
  table_chunks: number;
  visual_chunks: number;
  embedding_model: string;
  embedding_dimension: number;
  vectors_stored: number;
  collection_name: string;
  warnings: string[];
}

export interface UploadResponse {
  indexing: IndexingResult;
  document_id: string;
  upload_id: string;
  file_id: string;
  filename: string;
  status: 'success';
  message: string;
}
