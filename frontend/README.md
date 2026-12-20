# AI Readiness — frontend starter

A separate React + TypeScript + Vite application. Copy the directory into the existing AI_Readiness repository as `frontend/`, alongside `app/`. No Python files are changed.

## Run locally

Requires Node.js 22 or a compatible version supported by the selected Vite release.

```bash
npm install
npm run dev
```

Open http://localhost:5173. Demo mode is enabled by default. It shows the chat layout and never sends questions or invents retrieved evidence. Run `npm run build` to type-check and build once dependencies are installed.

## Connect the existing RAG pipeline

1. Inspect `app/src/chat/rag_pipeline.py` and `app/src/chat/generation/models.py`. The project README describes a CLI implementation, not a deployed HTTP API.
2. Add a thin Python HTTP adapter (e.g. FastAPI) that reuses the existing RAGPipeline and initializes the local Qdrant store once. Avoid starting competing processes against the same local store.
3. Proposed frontend contract, not an existing API:

   - POST /api/chat: JSON request `{"question":"...","mode":"rag"}`; response `{"answer":"...","sources":[{"id":"1","source_file":"sample.pdf","page_numbers":[1],"excerpt":"..."}]}`.
   - GET /api/documents: JSON array of `{"id":"...","source_file":"...","mime_type":"application/pdf","chunk_count":3}`.
   - Map actual Pydantic response fields in the backend or in `src/api/client.ts`; don't change the RAG pipeline merely to fit placeholder contracts.
4. Run the Python server on localhost:8000, copy .env.example to .env (or create it on Windows) and set VITE_DEMO_MODE=false. Vite proxies /api during development. For production, configure same-origin hosting or appropriate CORS independently.
5. Keep Gemini keys and database credentials on the Python server; VITE_ environment variables are public browser configuration.

## Scope

- Overview and responsive sidebar.
- RAG chat, evidence panel, session-local messages, pending/error states.
- Document metadata list and filter.
- Planned data-source section for MCP; MCP/hybrid mode disabled.
- Future harnesses (Deep Agents or FreeHand) remain behind the backend.
- e-means remains a future optional clustering step within RAG.

RAG and MCP are parallel request paths; the UI does not directly access either database. A future backend routing layer may choose RAG, MCP or both.

We use Tailwind and small local UI primitives for now. shadcn/ui can be initialized when reusable component requirements emerge; charts and graph libraries are intentionally deferred. No upload, authentication, real history persistence, MCP implementation, or live backend endpoints ship in this starter.
