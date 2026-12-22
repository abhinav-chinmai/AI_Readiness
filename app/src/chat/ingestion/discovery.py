import os
from pathlib import Path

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
from app.features.ingestion.enrichment.pptx_table_processor import extract_pptx_tables
from app.features.ingestion.enrichment.image_processor import process_document_images
from app.features.ingestion.enrichment.slide_processor import process_pptx_slides
from .exporter import export_document
from core.constants import env

OUTPUT_DIR = Path(env.DATA_DIR).resolve()
GEMINI_MODEL = env.GEMINI_MODEL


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

gemini_client = genai.Client(
    http_options=types.HttpOptions(
        timeout=120_000
    )
)




def process_file(file_path: Path) -> None:
    file_path = file_path.resolve()
    print(f"Processing file: {file_path.name}")

    visual_path = OUTPUT_DIR / f"{file_path.stem}_visual_summaries.json"

    # PPTX: bypass Docling completely.
    if file_path.suffix.lower() == ".pptx":
        print("Processing PowerPoint...")

        table_path = OUTPUT_DIR / f"{file_path.stem}_tables.json"
        visual_path = OUTPUT_DIR / f"{file_path.stem}_visual_summaries.json"

        # Extract native tables without sending images to Gemini.
        tables = extract_pptx_tables(
            pptx_path=file_path,
            output_json_path=table_path,
        )

        # Render complete slides and send them to Gemini.
        image_summaries = process_pptx_slides(
            pptx_path=file_path,
            client=gemini_client,
            output_json_path=visual_path,
            model=GEMINI_MODEL,
        )

        print(f"Tables extracted: {len(tables)}")
        print(f"Slides analyzed: {len(image_summaries)}")
        return

    # Other formats: use Docling for document extraction.
    result = converter.convert(file_path)
    document = result.document

    print("\n========== Processing Summary ==========")
    print(f"File:       {file_path.name}")
    print(f"Status:     {result.status}")
    print(f"Pages:      {len(document.pages)}")
    print(f"Text items: {len(document.texts)}")
    print(f"Tables:     {len(document.tables)}")
    print(f"Pictures:   {len(document.pictures)}")
    print(f"Groups:     {len(document.groups)}")

    if result.errors:
        print("\nDocling errors:")
        for error in result.errors:
            print(f"  - {error}")

    document_context = document.export_to_markdown()

    image_summaries = process_document_images(
        document=document,
        source_document=file_path,
        client=gemini_client,
        model=GEMINI_MODEL,
        output_json_path=visual_path,
        document_context=document_context,
    )

    print(f"Visual elements processed: {len(image_summaries)}")

    export_document(
        document=document,
        output_dir=OUTPUT_DIR,
    )

    print("========================================\n")


def discover_dir(
    directory: Path = Path("../Data"),
) -> None:

    directory = directory.resolve()

    if not directory.is_dir():
        raise NotADirectoryError(
            f"Input directory does not exist: {directory}"
        )

    for path in sorted(directory.iterdir()):

        if path.is_file():

            try:
                process_file(path)

            except Exception as error:
                print(
                    f"Failed to process {path.name}: {error}"
                )

        elif path.is_dir():

            print(f"Entering directory: {path.name}")
            discover_dir(path)


if __name__ == "__main__":
    data_dir = Path(os.path.abspath("../Data"))

    print("-" * 100)
    print(f"Starting discovery in directory: {data_dir}")
    print("-" * 100)

    discover_dir(data_dir)
