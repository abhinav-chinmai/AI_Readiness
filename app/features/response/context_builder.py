from app.features.indexing.models import RetrievalResult

from .models import RetrievedContext, SourceReference


class ContextBuilder:

    def build(
        self,
        results: list[RetrievalResult],
    ) -> RetrievedContext:

        context_blocks = []
        sources = []

        for source_id, result in enumerate(
            results, start=1
        ):

            chunk = result.chunk

            pages = (
                ", ".join(map(str, chunk.page_numbers))
                if chunk.page_numbers
                else "Not available"
            )

            block = (
                f"[Source {source_id}]\n"
                f"Document: {chunk.source_file}\n"
                f"Pages: {pages}\n"
                f"Content:\n"
                f"{chunk.contextualized_content}\n"
                f"[/Source {source_id}]"
            )

            context_blocks.append(block)

            sources.append(
                SourceReference(
                    id=chunk.chunk_id,
                    source_id=source_id,
                    slide_numbers=chunk.slide_numbers,
                    excerpt=chunk.content[:500],
                    chunk_id=chunk.chunk_id,
                    document_id=chunk.document_id,
                    source_file=chunk.source_file,
                    page_numbers=chunk.page_numbers,
                    score=result.score,
                )
            )

        return RetrievedContext(
            text="\n\n".join(context_blocks),
            sources=sources,
        )