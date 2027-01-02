import type {Conversation, SavedTurn, ChatRequest, ChatResponse, IndexedDocument, UploadInput, UploadResponse} from './types';

export const demoMode = import.meta.env.VITE_DEMO_MODE === 'true';
const base = (import.meta.env.VITE_API_BASE || '/api').replace(/\/$/, '');
const api = base.endsWith('/v2') ? base : base + '/v2';
async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(path, { ...options, headers: {'Content-Type':'application/json', ...options?.headers} });
  if (!response.ok) {
    const error = await response.json().catch(() => null);
    throw new Error([422, 503].includes(response.status) && typeof error?.detail === 'string'
      ? error.detail : 'Request failed (HTTP ' + response.status + ').');
  }
  return response.json() as Promise<T>;
}
export function listChats() {
  return request<Conversation[]>(api + '/conversations', {cache: 'no-store'});
}

export function loadChat(id: string) {
  return request<SavedTurn[]>(api + '/conversations/' + encodeURIComponent(id), {cache: 'no-store'});
}

export async function askQuestion(input: ChatRequest): Promise<ChatResponse> {
  if (demoMode) return {answer:'Demo mode: no RAG request was sent. Disable demo mode to use Chat.',sources:[]};
  return request<ChatResponse>(api + '/chat', {method:'POST',body:JSON.stringify(input)});
}
export async function getDocuments(): Promise<IndexedDocument[]> {
  if (demoMode) return [];
  return request<IndexedDocument[]>(base + '/documents');
}

export const uploadExtensions = ['.pdf', '.docx', '.pptx', '.xlsx', '.txt', '.png', '.jpg', '.jpeg'];

export async function uploadDocument({bytes, filename}: UploadInput): Promise<UploadResponse> {
  if (!uploadExtensions.some(ext => filename.toLowerCase().endsWith(ext))) {
    throw new Error('Unsupported file format. Choose one of the listed formats.');
  }
  const content = bytes instanceof Blob ? bytes : new Blob([bytes]);
  if (!content.size) throw new Error('This document is empty. Choose another file.');
  if (demoMode) throw new Error('Uploads are disabled in demo mode.');

  // The browser supplies the multipart boundary. The JSON request helper cannot do this.
  const body = new FormData();
  body.append('file', content, filename);
  let response: Response;
  try {
    response = await fetch(api + '/documents/upload/document', {method: 'POST', body});
  } catch {
    throw new Error('Could not reach the upload service. Check your connection and try again.');
  }

  const result = await response.json().catch(() => null);
  if (!response.ok) {
    if (typeof result?.detail === 'string') throw new Error(result.detail);
    if (response.status === 422) throw new Error('The server could not read the file field.');
    throw new Error('Upload failed (HTTP ' + response.status + '). Please try again.');
  }
  if (result?.status !== 'success' ||
      !['filename', 'document_id', 'upload_id', 'file_id', 'message'].every(key => typeof result[key] === 'string')) {
    throw new Error('The server did not confirm extraction. Check the upload before retrying.');
  }
  const stats = result.indexing;
  const counts = ['total_chunks', 'text_chunks', 'table_chunks', 'visual_chunks',
    'embedding_dimension', 'vectors_stored'];
  if (stats?.document_id !== result.document_id ||
      !counts.every(key => Number.isSafeInteger(stats[key]) && stats[key] >= 0) ||
      typeof stats.embedding_model !== 'string' || typeof stats.collection_name !== 'string' ||
      !Array.isArray(stats.warnings) || !stats.warnings.every((w: unknown) => typeof w === 'string')) {
    throw new Error('Upload received, but indexing statistics could not be verified. Check the server logs before retrying.');
  }
  return result;
}
