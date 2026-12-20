from uuid import uuid5, NAMESPACE_URL

from docling_core.types.doc import DoclingDocument
from docling.chunking import HybridChunker

from .models import DocumentChunk


class DocumentChunker:

    def __init__(self, chunker: HybridChunker):
        self.chunker = chunker

    def chunk(
        self,
        document: DoclingDocument,
        document_id: str,
    ) -> list[DocumentChunk]:

        chunks = []

        for index, chunk in enumerate(
            self.chunker.chunk(dl_doc=document)
        ):
            contextualized_content = (
                self.chunker.contextualize(chunk=chunk)
            )

            metadata = chunk.meta

            page_numbers = sorted({
                prov.page_no
                for item in metadata.doc_items
                for prov in item.prov
            })

            content_types = sorted({
                item.label.value
                for item in metadata.doc_items
            })

            normalized_chunk = DocumentChunk(
                chunk_id=str(
                    uuid5(
                        NAMESPACE_URL,
                        f"{document_id}:{index}"
                    )
                ),
                document_id=document_id,
                content=chunk.text,
                contextualized_content=contextualized_content,
                source_file= metadata.origin.filename if metadata.origin else document.name,
                mime_type= metadata.origin.mimetype if metadata.origin else "text/plain",
                page_numbers=page_numbers,
                headings=metadata.headings or [],
                content_types=content_types,
                token_count=self.chunker.tokenizer.count_tokens(
                    contextualized_content
                ),
            )

            chunks.append(normalized_chunk)

        return chunks