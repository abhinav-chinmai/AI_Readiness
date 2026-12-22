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