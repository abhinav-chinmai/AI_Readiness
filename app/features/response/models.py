from pydantic import BaseModel, Field
 

class DocumentChunk(BaseModel):
    chunk_id: str
    document_id: str
    content: str
    contextualized_content: str

    source_file: str
    mime_type: str

    page_numbers: list[int] = Field(default_factory=list)
    headings: list[str] = Field(default_factory=list)
    content_types: list[str] = Field(default_factory=list)

    token_count: int


class RetrievalResult(BaseModel):
    chunk: DocumentChunk
    score: float


class SourceReference(BaseModel):

    id: str
    source_id: int
    slide_numbers: list[int] = Field(default_factory=list)
    excerpt: str
    chunk_id: str
    document_id: str
    source_file: str
    page_numbers: list[int] = Field(default_factory=list)
    score: float


class RetrievedContext(BaseModel):

    text: str
    sources: list[SourceReference] = Field(
        default_factory=list
    )


class RAGResponse(BaseModel):

    query: str
    answer: str
    sources: list[SourceReference] = Field(
        default_factory=list
    )
