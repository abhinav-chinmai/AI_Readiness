from uuid import uuid5, NAMESPACE_URL

from docling_core.types.doc import DoclingDocument

from .chunker import DocumentChunker
from .models import DocumentChunk


class TextChunker:

    def __init__(self, document_chunker: DocumentChunker):
        self.document_chunker = document_chunker

    def chunk(
        self,
        text: str,
        document_id: str,
        source_file: str,
        artifact_file: str,
        mime_type: str,
        extraction_method: str,
        element_id: str | None = None,
        slide_numbers: list[int] | None = None,
        page_numbers: list[int] | None = None,
        content_type: str = "text",
    ) -> list[DocumentChunk]:

        if not text.strip():
            return []

        document = DoclingDocument(name=source_file)
        document.add_text(
            label="text",
            text=text,
        )

        chunks = self.document_chunker.chunk(
            document=document,
            document_id=document_id,
        )

        for index, chunk in enumerate(chunks):

            chunk.chunk_id = str(
                uuid5(
                    NAMESPACE_URL,
                    f"{document_id}:{artifact_file}:"
                    f"{element_id}:{index}",
                )
            )

            chunk.source_file = source_file
            chunk.artifact_file = artifact_file
            chunk.mime_type = mime_type
            chunk.element_id = element_id
            chunk.slide_numbers = slide_numbers or []
            chunk.page_numbers = page_numbers or []
            chunk.extraction_method = extraction_method
            chunk.content_types = [content_type]

        return chunks