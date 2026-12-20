import json
from pathlib import Path

from .models import DocumentChunk
from .text_chunker import TextChunker


class EnrichmentChunker:

    def __init__(self, text_chunker: TextChunker):
        self.text_chunker = text_chunker

    def chunk_tables(
        self,
        file_path: Path,
    ) -> list[DocumentChunk]:

        records = json.loads(
            file_path.read_text(encoding="utf-8")
        )

        document_id = file_path.stem.removesuffix("_tables")
        source_file = f"{document_id}.pptx"

        chunks = []

        for record in records:

            rows = record.get("rows", [])

            if len(rows) < 2:
                continue

            headers = rows[0]
            slide = record["slide_number"]
            table_id = record["table_id"]

            for row_index, row in enumerate(rows[1:], start=1):

                fields = [
                    f"{header}: {value}"
                    for header, value in zip(headers, row)
                    if str(value).strip()
                ]

                text = (
                    f"Document: {source_file}\n"
                    f"Slide: {slide}\n"
                    f"Table: {table_id}\n"
                    + "\n".join(fields)
                )

                chunks.extend(
                    self.text_chunker.chunk(
                        text=text,
                        document_id=document_id,
                        source_file=source_file,
                        artifact_file=file_path.name,
                        mime_type="application/json",
                        extraction_method="pptx_table_extraction",
                        element_id=f"{table_id}_row_{row_index}",
                        slide_numbers=[slide],
                        content_type="table",
                    )
                )

        return chunks

    def chunk_visuals(
        self,
        file_path: Path,
    ) -> list[DocumentChunk]:

        records = json.loads(
            file_path.read_text(encoding="utf-8")
        )

        chunks = []

        for record in records:

            if record.get("processing_status") != "success":
                print(
                    f"Skipping failed visual: "
                    f"{record.get('element_id')} | "
                    f"{record.get('error', 'Unknown error')}"
                )
                continue

            summary = record.get("summary", "").strip()

            if not summary:
                continue

            source_file = record["source_document"]
            document_id = Path(source_file).stem

            location = record.get("location", {})
            slide = location.get("slide_number")
            page = location.get("page_number")

            context = f"Document: {source_file}\n"

            if slide is not None:
                context += f"Slide: {slide}\n"

            if page is not None:
                context += f"Page: {page}\n"

            context += f"Visual description:\n{summary}"

            chunks.extend(
                self.text_chunker.chunk(
                    text=context,
                    document_id=document_id,
                    source_file=source_file,
                    artifact_file=file_path.name,
                    mime_type="application/json",
                    extraction_method="gemini_visual_summary",
                    element_id=record["element_id"],
                    slide_numbers=[slide] if slide else [],
                    page_numbers=[page] if page else [],
                    content_type="visual_summary",
                )
            )

        return chunks