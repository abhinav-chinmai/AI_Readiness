import json
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

from app.features.indexing.chunker import DocumentChunker
from app.features.indexing.enrichment_chunker import EnrichmentChunker
from app.features.indexing.text_chunker import TextChunker


def test_enrichment_preserves_upload_identity(tmp_path):
    # Stand in for the tokenizer and splitting algorithm without downloading a model.
    hybrid = Mock()
    hybrid.chunk.return_value = [SimpleNamespace(
        text="example", meta=SimpleNamespace(doc_items=[], origin=None, headings=[])
    )]
    hybrid.contextualize.return_value = "example"
    hybrid.tokenizer.count_tokens.return_value = 1
    chunker = EnrichmentChunker(TextChunker(DocumentChunker(hybrid)))

    tables = tmp_path / "report_tables.json"
    tables.write_text(json.dumps([{
        "rows": [["Revenue"], ["500"]], "slide_number": 1, "table_id": "t1"
    }]))
    visuals = tmp_path / "report_visual_summaries.json"
    visuals.write_text(json.dumps([{
        "processing_status": "success", "summary": "Sales chart",
        "source_document": "report.pptx", "element_id": "chart1"
    }]))

    def chunks(upload_id):
        return (chunker.chunk_tables(tables, document_id=upload_id)
                + chunker.chunk_visuals(visuals, document_id=upload_id))

    first_id, second_id = str(uuid4()), str(uuid4())
    first = chunks(first_id)
    second = chunks(second_id)
    assert len(first) == len(second) == 2
    assert all(c.document_id == first_id for c in first)
    assert all(c.document_id == second_id for c in second)
    assert all(c.source_file == "report.pptx" for c in first + second)
    assert len({c.chunk_id for c in first + second}) == 4
    assert first == chunks(first_id)
