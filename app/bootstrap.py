from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import (
    PdfPipelineOptions,
    RapidOcrOptions,
)
from docling.document_converter import (
    DocumentConverter,
    PdfFormatOption,
)

from google import genai
from google.genai import types

from app.core.constants import env

from app.features.ingestion.extractors.docling import (
    DoclingExtractor
)

from app.features.ingestion.extractors.powerpoint import (
    PowerPointExtractor
)

from app.features.indexing.service import IndexingService
from app.features.ingestion.service import IngestionService


def build_ingestion_service() -> IngestionService:

    env.init_directories()

    # Initialize Docling

    pdf_pipeline_options = PdfPipelineOptions(
        do_ocr=True,
        ocr_options=RapidOcrOptions(
            replace_broken_text_layer=True
        ),
    )

    converter = DocumentConverter(
        format_options={
            InputFormat.PDF: PdfFormatOption(
                pipeline_options=pdf_pipeline_options
            )
        }
    )

    # Initialize Gemini

    gemini_client = genai.Client(
        api_key=env.GEMINI_API_KEY,
        http_options=types.HttpOptions(
            timeout=120_000
        )
    )

    # Initialize extractors

    docling_extractor = DoclingExtractor(
        converter=converter,
        gemini_client=gemini_client,
        model=env.GEMINI_MODEL,
    )

    powerpoint_extractor = PowerPointExtractor(
        gemini_client=gemini_client,
        model=env.GEMINI_MODEL,
    )

    # Register supported formats

    extractors = {
        ".pdf": docling_extractor,
        ".docx": docling_extractor,
        ".xlsx": docling_extractor,
        ".png": docling_extractor,
        ".jpg": docling_extractor,
        ".jpeg": docling_extractor,
        ".pptx": powerpoint_extractor,
        ".txt": docling_extractor,
    }

    return IngestionService(
        extractors={
            extension: extractor
            for extension, extractor in extractors.items()
            if extension in env.ALLOWED_EXTENSIONS
        }
    )


def build_indexing_service() -> IndexingService:
    """Build once per application and close service.vector_store at shutdown."""
    from docling.chunking import HybridChunker
    from docling_core.transforms.chunker.tokenizer.huggingface import HuggingFaceTokenizer

    from app.features.indexing.chunker import DocumentChunker
    from app.features.indexing.enrichment_chunker import EnrichmentChunker
    from app.features.indexing.text_chunker import TextChunker
    from app.providers.qdrant import VectorStore
    from app.providers.sentence_transformers import EmbeddingGenerator

    embedding_generator = EmbeddingGenerator(
        model_id=env.EMBEDDING_MODEL,
        batch_size=env.EMBEDDING_BATCH_SIZE,
    )

    # Count tokens with the same vocabulary used to embed the chunks.
    tokenizer = HuggingFaceTokenizer(
        tokenizer=embedding_generator.model.tokenizer,
        max_tokens=env.MAX_TOKENS,
    )
    document_chunker = DocumentChunker(HybridChunker(tokenizer=tokenizer))
    text_chunker = TextChunker(document_chunker)
    enrichment_chunker = EnrichmentChunker(text_chunker)

    vector_store = VectorStore(
        path=env.QDRANT_DIR,
        collection_name=env.QDRANT_COLLECTION,
        dimension=embedding_generator.dimension,
    )

    return IndexingService(
        document_chunker=document_chunker,
        text_chunker=text_chunker,
        enrichment_chunker=enrichment_chunker,
        embedding_generator=embedding_generator,
        vector_store=vector_store,
    )
