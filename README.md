# AI Enterprise Readiness — Document RAG

A Python proof of concept for retrieval-augmented generation (RAG) over heterogeneous enterprise documents. The system extracts document content, enriches visual elements, generates searchable embeddings and answers natural-language questions using retrieved evidence.

**Status:** Working baseline RAG prototype, tested on a small sample corpus. Format-specific accuracy and large-scale performance have not yet been benchmarked.

## Features

- Document ingestion for PDF, scanned PDF, DOCX, XLSX, PPTX and PNG sample inputs.
- Docling-based structured extraction and Markdown exports.
- Gemini-based PowerPoint visual summaries and separate structured slide-table extraction.
- Recursive chunking of extracted JSON, Markdown and plain-text artifacts.
- Token-aware chunking with source metadata, headings, page and slide references.
- Local BGE embedding generation and persistent Qdrant vector storage.
- Dense cosine-similarity retrieval and Gemini answer generation with source references.
- Interactive command-line experiments for chunking, embeddings, retrieval and RAG.

## Architecture

```mermaid
flowchart TD
    A[Original documents: Docs/] --> B[Ingestion and extraction]
    B --> C[Docling JSON and Markdown]
    B --> D[Gemini visual summaries and PPT tables]
    C --> E[Extracted artifacts: app/data/]
    D --> E
    E --> F[Document / Text / Enrichment chunkers]
    F --> G[BGE embeddings]
    G --> H[(Local Qdrant)]
    Q[User question] --> I[BGE query embedding]
    I --> H
    H --> J[Top-K retrieval]
    J --> K[Context builder]
    K --> L[Gemini generation]
    L --> M[Answer and source references]
```

Ingestion and indexing are separate stages. Raw Office files and PDFs are not passed directly to the artifact chunker.

## Technology stack

| Component | Technology |
|---|---|
| Language / dependency management | Python, uv |
| Document extraction | Docling, Docling Core |
| Visual enrichment | Gemini |
| Chunking | Docling HybridChunker, Hugging Face tokenizer |
| Data validation | Pydantic |
| Embeddings | Sentence Transformers, BAAI/bge-small-en-v1.5 |
| Vector storage | Qdrant Python client, persistent local mode |
| Retrieval | Dense cosine similarity |
| Generation | Google Gen AI SDK, Gemini |

## Project structure

The tree below reflects the latest repository screenshots. Collapsed package contents and generated cache files are omitted.

```text
AI_Readiness/
├── app/
│   ├── core/
│   ├── data/                     # Extracted artifacts
│   ├── enrichment/
│   │   ├── __init__.py
│   │   ├── document_enricher.py
│   │   ├── image_processor.py
│   │   ├── pptx_table_processor.py
│   │   ├── slide_processor.py
│   │   ├── table_processor.py
│   │   └── visual_enrichment.py
│   ├── src/
│   │   ├── __init__.py
│   │   └── chat/
│   │       ├── __init__.py
│   │       ├── generation/
│   │       ├── indexing/
│   │       ├── ingestion/
│   │       │   ├── __init__.py
│   │       │   ├── discovery.py
│   │       │   └── exporter.py
│   │       ├── retrieval/
│   │       └── rag_pipeline.py
│   ├── storage/qdrant/           # Generated local vector database
│   ├── tests/
│   │   ├── test_chunking.py
│   │   ├── test_embeddings.py
│   │   ├── test_retrieval.py
│   │   └── test_rag.py
│   ├── __init__.py
│   ├── .env                      # Local secrets; do not commit
│   ├── .gitignore
│   ├── data.zip
│   ├── file_structure.md
│   ├── ingestion_pipeline.py
│   ├── pyproject.toml
│   ├── uv.lock
│   └── README.md
├── corpus/
├── Docs/                         # Original source documents
├── Plan/
├── Data.zip
├── Next_Steps.md
└── README.md
```

See [application directory](app/) and [next steps](Next_Steps.md).

## Document ingestion and artifact routing

| Input | Processing / representation | Current caveat |
|---|---|---|
| Selectable-text PDF | Docling JSON and Markdown | Sample extraction tested |
| Scanned PDF | OCR-derived Docling artifacts | OCR quality varies |
| DOCX | Structured text, headings and tables | Table context needs validation |
| XLSX | Docling table representation and Markdown | Multiple tables and sheet relationships need improvement |
| PPTX | Markdown, Gemini slide summaries, structured table JSON | Custom enrichment schema, not native Docling PPT JSON |
| PNG | Docling extraction and attempted visual enrichment | Standalone sample visual enrichment failed; full image understanding not validated |

The indexing experiment recursively reads `app/data/` and routes artifacts as follows:

| Artifact | Handler |
|---|---|
| Native JSON with `schema_name: DoclingDocument` | `DocumentChunker` |
| Markdown / TXT | `TextChunker` |
| `*_visual_summaries.json` | `EnrichmentChunker.chunk_visuals()`; successful summaries only |
| `*_tables.json` | `EnrichmentChunker.chunk_tables()`; row-level chunks with headers |
| Other JSON | Text-based JSON fallback |

Unsupported files are skipped and reported. Failed or empty artifacts are reported separately.

## Chunking and embeddings

`HybridChunker` uses the embedding model tokenizer with `max_tokens=384` and `merge_peers=True`. Both raw chunk text and contextualized text are retained; contextualized text is used for embedding generation. The experiment checks token counts before indexing.

The `DocumentChunk` model stores chunk and document IDs, content, contextualized content, source file, MIME type, artifact file, element ID, extraction method, page numbers, slide numbers, headings, content types and token count.

Embedding configuration:

| Setting | Value |
|---|---|
| Model | `BAAI/bge-small-en-v1.5` |
| Vector dimension | 384 |
| Chunk token budget | 384 |
| Default batch size | 32 |
| Normalization | L2 normalized |
| Data type | float32 |
| Query prefix | `Represent this sentence for searching relevant passages: ` |

Token budget and vector dimension are independent settings. Document and query embeddings must use the same model.

## Indexing, retrieval and generation

`VectorStore` initializes a cosine-distance Qdrant collection and upserts each chunk using its UUID, embedding and serialized metadata payload. The local database persists between runs.

`Retriever` embeds the question and requests the top-K matching chunks, optionally applying a score threshold. `ContextBuilder` assigns source IDs and constructs context blocks containing the retrieved text and available location metadata. `GeminiClient` generates an answer using that context. `RAGPipeline` returns the question, answer and retrieved source references.

The generation prompt instructs the model to use retrieved evidence, cite source IDs, ignore irrelevant content and acknowledge insufficient evidence. These instructions are not a guarantee of groundedness or prompt-injection resistance. Returned sources represent retrieved candidates, not independently validated citations.

## Getting started

### Prerequisites

- Python compatible with the repository's `pyproject.toml`.
- [uv](https://docs.astral.sh/uv/).
- Internet access for initial model downloads and Gemini API calls.
- A Gemini API key with access to the configured model.

From the repository root:

```bash
cd app
uv sync
```

If required dependencies are not already declared, add them using uv:

```bash
uv add docling 'docling-core[chunking]' transformers sentence-transformers numpy pydantic qdrant-client google-genai python-dotenv
```

Prefer the existing lockfile over upgrading dependencies unnecessarily. Additional ingestion dependencies should be retained from the existing project configuration.

### Environment configuration

Create `app/.env`:

```dotenv
GEMINI_API_KEY=your_api_key
GEMINI_MODEL=gemini-2.5-flash
```

The generation model shown is the default used in the discussed implementation; configure a model available to your account. Visual enrichment may have its own model configuration. Never commit API keys.

### Prepare documents

Place original files in `AI_Readiness/Docs/` and use the existing ingestion workflow to generate artifacts in `app/data/`. The current ingestion entry point is `app/ingestion_pipeline.py`. Its invocation and arguments have not been verified against the source code.

If artifacts are already available, proceed directly to chunking. In the experiment scripts, resolve the artifact directory relative to the application:

```python
APP_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = APP_DIR / "data"
```

### Run experiments

Run commands from `app/`:

```bash
# Inspect chunk contents, token counts and processing failures
uv run python -m tests.test_chunking

# Validate embedding shape and normalization
uv run python -m tests.test_embeddings

# Index extracted chunks and test retrieval
uv run python -m tests.test_retrieval

# Interactive end-to-end RAG
uv run python -m tests.test_rag
```

The updated RAG experiment can also index artifacts directly when `REINDEX=True`; in that case the separate retrieval experiment is optional. Set `REINDEX=False` after successful indexing to reuse stored vectors. Ensure all scripts use the same collection name and storage path.

Example questions:

```text
Describe the AI Gateway architecture.
What are the tasks associated with the F2 deliverables?
What is included in the customer onboarding checklist?
```

Enter `exit` or `quit` to stop the interactive session.

## Configuration reference

| Setting | Discussed default |
|---|---|
| Artifact directory | `app/data/` |
| Local vector database | `./storage/qdrant` (from app/) |
| Collection | `document_chunks` |
| Top-K | 5 in the updated RAG experiment; originally 3 |
| Score threshold | Optional; no calibrated production threshold |
| Reindex | `True` for initial indexing; `False` to reuse vectors |
| Generation temperature | 0.2 |

## Validation completed

- Original native-Docling experiment: 5 documents, 11 chunks, 2,772 tokens, no final chunks above the configured 384-token budget.
- Embedding smoke test: shape `(1, 384)`, float32, approximately unit norm; query shape `(384,)`.
- Qdrant smoke test: 11 chunks stored and retrieved; architecture-related queries returned relevant sample documents, with some irrelevant lower-ranked results.
- PowerPoint sample enrichment: three successful slide summaries and one extracted table artifact.
- Baseline end-to-end RAG: reported working by the project developer.

These are development smoke tests, not formal accuracy or performance benchmarks. The 11-chunk count predates expanded artifact routing; the final expanded index count is not recorded here.

## Troubleshooting

| Symptom | Action |
|---|---|
| `No chunks generated from the directory` | Point indexing at `app/data/`, not raw `Docs/`; inspect skipped and failed files. |
| `ImportError: cannot import name RetrievedContext` | Ensure `generation/models.py` defines `SourceReference`, `RetrievedContext` and `RAGResponse`; do not replace it with indexing models. |
| `ModuleNotFoundError: enrichment` | Run modules from `app/` using `uv run python -m ...`. |
| Hugging Face unauthenticated warning | Public model downloads can work without a token; authentication may improve rate limits. |
| Local Qdrant storage lock | Close other processes using the same local database. |
| Irrelevant or stale retrieval results | Inspect retrieved chunks and collection configuration; upsert does not delete obsolete chunks. |

## Limitations and next steps

- Small test corpus; no automated per-format accuracy, retrieval or generation evaluation yet.
- Standalone image enrichment failure and scanned-document OCR quality require investigation.
- Native JSON and Markdown may duplicate information. Deduplication and relative-path-based IDs are pending; same-named files can collide.
- Reindexing currently upserts rather than reconciling deleted or changed files.
- Excel aggregation, sheet relationships and multi-table extraction need stronger structured retrieval support.
- Citation correctness, cross-document reasoning and access controls are not formally validated.
- Local Qdrant is suitable for prototyping; server-mode performance and concurrency remain untested.
- No implemented sparse retrieval, reranking, e-means clustering or hierarchical RAG yet.

Planned evaluation: use native Office benchmarks, PDF QA, document images and chart/diagram datasets to measure ingestion success, evidence Recall@K, MRR, nDCG, answer correctness, groundedness, citation accuracy and latency. Keep benchmark collections separate from project data. Compare baseline dense retrieval against conventional k-means and e-means only after establishing reproducible evaluation results.

## Data security

Embeddings and vector storage run locally, but Gemini enrichment and generation can transmit document content to an external API. Use approved data and credentials, review provider policies, and avoid committing `.env`, sensitive source documents, extracted artifacts or generated vector storage. Enterprise authorization, tenant isolation and retention controls are outside the current prototype.

## References

- [Docling chunking documentation](https://docling-project.github.io/docling/concepts/chunking/)
- [Docling hybrid chunking example](https://docling-project.github.io/docling/_generated/examples/hybrid_chunking/)
- [Qdrant documentation — local mode](https://qdrant.tech/documentation/frameworks/langchain/#local-mode)
- [BGE embedding model](https://huggingface.co/BAAI/bge-small-en-v1.5)
- [Google Gen AI SDK](https://github.com/googleapis/python-genai)
- [e-means paper — future research](https://arxiv.org/html/2611.09501v1)

---

Documentation scope: based on implementation discussions, sample artifact inspection and reported experiment results. The directory structure was updated from the latest screenshots; source code and exact dependency versions were not independently inspected; verify module names and configuration against the checked-out code before treating this README as a release specification.
