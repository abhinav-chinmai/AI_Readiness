from dataclasses import dataclass, field

from pydantic import BaseModel, Field


class DocumentChunk(BaseModel):
    chunk_id: str
    document_id: str

    content: str
    contextualized_content: str

    source_file: str
    mime_type: str

    artifact_file: str | None = None
    element_id: str | None = None
    extraction_method: str | None = None

    page_numbers: list[int] = Field(default_factory=list)
    slide_numbers: list[int] = Field(default_factory=list)
    headings: list[str] = Field(default_factory=list)
    content_types: list[str] = Field(default_factory=list)

    token_count: int


class RetrievalResult(BaseModel):
    chunk: DocumentChunk
    score: float


@dataclass
class IndexingResult:
    """Summary of a successful indexing run, including updates to existing points."""

    document_id: str
    total_chunks: int
    text_chunks: int
    table_chunks: int
    visual_chunks: int
    embedding_model: str
    embedding_dimension: int
    vectors_stored: int
    collection_name: str
    warnings: list[str] = field(default_factory=list)
