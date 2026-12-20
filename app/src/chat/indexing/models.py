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