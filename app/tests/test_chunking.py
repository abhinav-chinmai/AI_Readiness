import json
import mimetypes
from pathlib import Path

from docling_core.types.doc import DoclingDocument
from docling_core.transforms.chunker.hybrid_chunker import HybridChunker
from docling_core.transforms.chunker.tokenizer.huggingface import (
    HuggingFaceTokenizer,
)
from transformers import AutoTokenizer
from core.constants import env
from src.chat.indexing.models import DocumentChunk
from src.chat.indexing.chunker import DocumentChunker
from src.chat.indexing.text_chunker import TextChunker
from src.chat.indexing.enrichment_chunker import EnrichmentChunker


MODEL_ID = env.EMBEDDING_MODEL
MAX_TOKENS = env.MAX_TOKENS
DATA_DIR = Path(env.DATA_DIR)


tokenizer = HuggingFaceTokenizer(
    tokenizer=AutoTokenizer.from_pretrained(MODEL_ID),
    max_tokens=MAX_TOKENS,
)

hybrid_chunker = HybridChunker(
    tokenizer=tokenizer,
    merge_peers=True,
)

chunker = DocumentChunker(chunker=hybrid_chunker)

text_chunker = TextChunker(
    document_chunker=chunker,
)

enrichment_chunker = EnrichmentChunker(
    text_chunker=text_chunker,
)


def chunk_document(file_path: Path) -> list[DocumentChunk]:

    suffix = file_path.suffix.lower()

    # Markdown and plain text files
    if suffix in {".md", ".txt"}:

        return text_chunker.chunk(
            text=file_path.read_text(encoding="utf-8"),
            document_id=file_path.stem,
            source_file=file_path.name,
            artifact_file=file_path.name,
            mime_type=(
                mimetypes.guess_type(file_path.name)[0]
                or "text/plain"
            ),
            extraction_method="text_extraction",
            content_type="text",
        )

    if suffix == ".json":

        # Visual enrichment JSON
        if file_path.stem.endswith("_visual_summaries"):
            return enrichment_chunker.chunk_visuals(
                file_path
            )

        # Structured table JSON
        if file_path.stem.endswith("_tables"):
            return enrichment_chunker.chunk_tables(
                file_path
            )

        data = json.loads(
            file_path.read_text(encoding="utf-8")
        )

        # Native Docling JSON
        if (
            isinstance(data, dict)
            and data.get("schema_name") == "DoclingDocument"
        ):

            document = DoclingDocument.load_from_json(
                file_path
            )

            chunks = chunker.chunk(
                document=document,
                document_id=file_path.stem,
            )

            for chunk in chunks:
                chunk.artifact_file = file_path.name
                chunk.extraction_method = "docling"

            return chunks

        # Generic JSON fallback
        return text_chunker.chunk(
            text=json.dumps(
                data,
                ensure_ascii=False,
                indent=2,
            ),
            document_id=file_path.stem,
            source_file=file_path.name,
            artifact_file=file_path.name,
            mime_type="application/json",
            extraction_method="generic_json",
            content_type="json",
        )

    raise ValueError(
        f"Unsupported file format: {suffix}"
    )


def chunk_directory(
    data_dir: Path,
) -> list[DocumentChunk]:

    if not data_dir.is_dir():
        raise FileNotFoundError(
            f"Directory not found: {data_dir.resolve()}"
        )

    all_chunks = []
    failed_files = []
    empty_files = []
    skipped_files = []
    processed_files = []

    supported_extensions = {".json", ".md", ".txt"}

    for file_path in sorted(data_dir.rglob("*")):

        if not file_path.is_file():
            continue

        if file_path.suffix.lower() not in supported_extensions:
            skipped_files.append(file_path)
            continue

        print(f"\n{'=' * 80}")
        print(f"DOCUMENT: {file_path.relative_to(data_dir)}")
        print(f"{'=' * 80}")

        try:

            chunks = chunk_document(file_path)

            token_counts = [
                chunk.token_count for chunk in chunks
            ]

            oversized_chunks = [
                chunk for chunk in chunks
                if chunk.token_count > MAX_TOKENS
            ]

            print(f"Total chunks: {len(chunks)}")
            print(f"Total tokens: {sum(token_counts)}")
            print(f"Min tokens: {min(token_counts, default=0)}")
            print(f"Max tokens: {max(token_counts, default=0)}")
            print(
                f"Avg tokens: "
                f"{sum(token_counts) / len(chunks) if chunks else 0:.2f}"
            )
            print(f"Oversized chunks: {len(oversized_chunks)}")

            if oversized_chunks:
                raise ValueError(
                    f"{len(oversized_chunks)} chunks exceed "
                    f"the {MAX_TOKENS}-token limit"
                )

            if not chunks:
                empty_files.append(file_path)
                continue

            for chunk in chunks:
                print(chunk.model_dump_json(indent=2))

            all_chunks.extend(chunks)
            processed_files.append(file_path)

        except Exception as exc:

            failed_files.append((file_path, str(exc)))
            print(f"ERROR: {exc}")

    print(f"\n{'=' * 80}")
    print("DIRECTORY CHUNKING SUMMARY")
    print(f"{'=' * 80}")

    print(f"Directory: {data_dir.resolve()}")
    print(f"Processed files: {len(processed_files)}")
    print(f"Failed files: {len(failed_files)}")
    print(f"Empty files: {len(empty_files)}")
    print(f"Skipped files: {len(skipped_files)}")
    print(f"Total chunks: {len(all_chunks)}")
    print(
        f"Total tokens: "
        f"{sum(chunk.token_count for chunk in all_chunks)}"
    )

    if failed_files:
        print("\nFAILED FILES:")

        for file_path, error in failed_files:
            print(f"  {file_path}: {error}")

    if empty_files:
        print("\nFILES WITH NO CHUNKS:")

        for file_path in empty_files:
            print(f"  {file_path}")

    if skipped_files:
        print("\nSKIPPED FILES:")

        for file_path in skipped_files:
            print(f"  {file_path}")

    return all_chunks


if __name__ == "__main__":
    chunks = chunk_directory(DATA_DIR)