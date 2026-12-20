export type RetrievalMode = 'rag' | 'mcp' | 'hybrid';
export interface SourceReference {
  id: string;
  source_file: string;
  page_numbers?: number[];
  slide_numbers?: number[];
  excerpt?: string;
  score?: number;
}
export interface ChatRequest { question: string; mode: RetrievalMode; }
export interface ChatResponse { answer: string; sources: SourceReference[]; }
export interface IndexedDocument { id: string; source_file: string; mime_type?: string; chunk_count?: number; }
