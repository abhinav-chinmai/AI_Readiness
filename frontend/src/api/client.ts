import type {ChatRequest, ChatResponse, IndexedDocument} from './types';

export const demoMode = import.meta.env.VITE_DEMO_MODE !== 'false';
const base = (import.meta.env.VITE_API_BASE || '/api').replace(/\/$/, '');
async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(base + path, { ...options, headers: {'Content-Type':'application/json', ...options?.headers} });
  if (!response.ok) throw new Error('Request failed (' + response.status + '). Check the Python API and its response contract.');
  return response.json() as Promise<T>;
}
export async function askQuestion(input: ChatRequest): Promise<ChatResponse> {
  if (input.mode !== 'rag') throw new Error('MCP and hybrid retrieval are not implemented yet.');
  if (demoMode) return {answer:'Demo mode: no RAG request was sent. Connect the existing Python pipeline to POST /api/chat and set VITE_DEMO_MODE=false to retrieve an actual answer.',sources:[]};
  return request<ChatResponse>('/chat', {method:'POST',body:JSON.stringify(input)});
}
export async function getDocuments(): Promise<IndexedDocument[]> {
  if (demoMode) return [];
  return request<IndexedDocument[]>('/documents');
}
