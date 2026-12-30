export type RetrievalMode = 'rag' | 'mcp' | 'hybrid';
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
export interface ChatRequest { question: string; mode: RetrievalMode; }
export interface ChatResponse { answer: string; sources: SourceReference[]; }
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
