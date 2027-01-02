import json
import logging
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import numpy as np
import pytest
from docling_core.types.doc import DoclingDocument

from app.features.indexing.chunker import DocumentChunker
from app.features.indexing.enrichment_chunker import EnrichmentChunker
from app.features.indexing.service import IndexingService
from app.features.indexing.text_chunker import TextChunker
from app.features.ingestion.exporter import export_document
from app.features.ingestion.models import ExtractionResult
from app.providers.vector_db.qdrant import VectorStore

logger = logging.getLogger(__name__)


@pytest.fixture
def pipeline(tmp_path):
    hybrid = Mock()
    hybrid.chunk.side_effect = lambda dl_doc: [SimpleNamespace(
        text=dl_doc.texts[0].text,
        meta=SimpleNamespace(doc_items=[], origin=None, headings=[]),
    )]
    hybrid.contextualize.side_effect = lambda chunk: chunk.text
    hybrid.tokenizer.count_tokens.return_value = 1
    document = DocumentChunker(hybrid)
    text = TextChunker(document)
    encoder = Mock(model_id="test", dimension=2)
    encoder.embed_documents.side_effect = lambda chunks: np.ones((len(chunks), 2))
    store = VectorStore(tmp_path / "vectors", dimension=2)
    source = ExtractionResult(str(uuid4()), tmp_path / "sample.pdf", tmp_path)
    try:
        yield IndexingService(document, text, EnrichmentChunker(text), encoder, store), source
    finally:
        store.close()


def test_mixed_artifacts_and_repeat_upload(pipeline):
    service, source = pipeline
    document = DoclingDocument(name="sample.pdf")
    document.add_text(label="text", text="Main content")
    source.artifacts = export_document(document, source.output_dir, "sample")
    for key, record in [
        ("tables", {"rows": [["Sales"], ["123"]], "slide_number": 1, "table_id": "a"}),
        ("visual_summaries", {"summary": "Chart", "processing_status": "success",
                              "element_id": "b", "source_document": "sample.pdf"}),
    ]:
        path = source.output_dir / f"sample_{key}.json"
        path.write_text(json.dumps([record]))
        source.artifacts[key] = path

    result = service.process(source, logger)
    assert (result.text_chunks, result.table_chunks, result.visual_chunks) == (1, 1, 1)
    assert result.total_chunks == result.vectors_stored == 3
    assert result.embedding_dimension == 2
    assert service.process(source, logger) == result
    assert service.vector_store.count() == 3
    hits = service.vector_store.search(np.ones(2))
    assert {hit.chunk.document_id for hit in hits} == {source.document_id}
    assert any(hit.chunk.content == "Main content" for hit in hits)


def test_markdown_fallback_and_warnings(pipeline):
    service, source = pipeline
    md = source.output_dir / "sample.md"
    md.write_text("Only Markdown")
    visuals = source.output_dir / "visuals.json"
    visuals.write_text("[]")
    source.artifacts = {"markdown": md, "visual_summaries": visuals}
    source.warnings.append("Extraction warning")
    result = service.process(source, logger)
    assert result.text_chunks == result.vectors_stored == 1
    assert result.warnings == ["Extraction warning", "No chunks produced from visual_summaries"]
    assert source.warnings == ["Extraction warning"]


def test_empty_input_is_not_success(pipeline):
    service, source = pipeline
    with pytest.raises(ValueError, match="No indexable"):
        service.process(source, logger)
    service.embedding_generator.embed_documents.assert_not_called()
    assert service.vector_store.count() == 0


def test_dimension_mismatch_before_embedding(pipeline):
    service, source = pipeline
    path = source.output_dir / "text.md"
    path.write_text("Example")
    source.artifacts["markdown"] = path
    service.embedding_generator.dimension = 3
    with pytest.raises(ValueError, match="dimensions"):
        service.process(source, logger)
    service.embedding_generator.embed_documents.assert_not_called()
