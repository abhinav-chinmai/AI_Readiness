from __future__ import annotations

from logging import Logger
from typing import TYPE_CHECKING

from docling_core.types.doc import DoclingDocument

from app.features.ingestion.models import ExtractionResult
from .models import IndexingResult

if TYPE_CHECKING:
    from app.providers.vector_db.qdrant import VectorStore
    from app.providers.ai.sentence_transformers import EmbeddingGenerator
    from .chunker import DocumentChunker
    from .enrichment_chunker import EnrichmentChunker
    from .text_chunker import TextChunker


class IndexingService:
    def __init__(
        self,
        document_chunker: DocumentChunker,
        text_chunker: TextChunker,
        enrichment_chunker: EnrichmentChunker,
        embedding_generator: EmbeddingGenerator,
        vector_store: VectorStore,
    ):
        self.document_chunker = document_chunker
        self.text_chunker = text_chunker
        self.enrichment_chunker = enrichment_chunker
        self.embedding_generator = embedding_generator
        self.vector_store = vector_store

    def process(
        self, extraction_result: ExtractionResult, logger: Logger
    ) -> IndexingResult:
        document_id = extraction_result.document_id
        artifacts = extraction_result.artifacts
        warnings = list(extraction_result.warnings)
        text, tables, visuals = [], [], []
        logger.info("Chunking document %s", document_id)

        # Docling JSON and Markdown represent the same primary content.
        if "json" in artifacts:
            document = DoclingDocument.load_from_json(artifacts["json"])
            text = self.document_chunker.chunk(document, document_id=document_id)
        elif "markdown" in artifacts:
            path = artifacts["markdown"]
            text = self.text_chunker.chunk(
                text=path.read_text(encoding="utf-8"),
                document_id=document_id,
                source_file=extraction_result.source_path.name,
                artifact_file=path.name,
                mime_type="text/markdown",
                extraction_method="markdown",
            )

        if "tables" in artifacts:
            tables = self.enrichment_chunker.chunk_tables(
                artifacts["tables"], document_id=document_id
            )
        if "visual_summaries" in artifacts:
            visuals = self.enrichment_chunker.chunk_visuals(
                artifacts["visual_summaries"], document_id=document_id
            )

        chunks = text + tables + visuals
        if not chunks:
            raise ValueError(f"No indexable chunks for document {document_id}")
        if any(chunk.document_id != document_id for chunk in chunks):
            raise ValueError("Chunk belongs to another document")
        if len({chunk.chunk_id for chunk in chunks}) != len(chunks):
            raise ValueError("Duplicate chunk IDs would overwrite Qdrant points")

        for key, group in (("tables", tables), ("visual_summaries", visuals)):
            if key in artifacts and not group:
                warning = f"No chunks produced from {key}"
                logger.warning(warning)
                warnings.append(warning)

        dimension = self.embedding_generator.dimension
        if dimension != self.vector_store.dimension:
            raise ValueError("Embedding and vector store dimensions differ")
        logger.info("Embedding %d chunks for %s", len(chunks), document_id)
        embeddings = self.embedding_generator.embed_documents(chunks)
        self.vector_store.upsert(chunks, embeddings)
        logger.info("Stored %d vectors for %s", len(chunks), document_id)

        return IndexingResult(
            document_id=document_id,
            total_chunks=len(chunks),
            text_chunks=len(text),
            table_chunks=len(tables),
            visual_chunks=len(visuals),
            embedding_model=self.embedding_generator.model_id,
            embedding_dimension=dimension,
            vectors_stored=len(chunks),
            collection_name=self.vector_store.collection_name,
            warnings=warnings,
        )
