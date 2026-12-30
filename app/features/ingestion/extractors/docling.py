from logging import Logger
from pathlib import Path

from docling.datamodel.base_models import ConversionStatus

from ..enrichment.image_processor import process_document_images
from ..exporter import export_document
from ..models import ExtractionResult


class DoclingExtractor:

    def __init__(
        self,
        converter,
        gemini_client,
        model: str,
    ):
        self.converter = converter
        self.gemini_client = gemini_client
        self.model = model

    def extract(
        self,
        document_id: str,
        source_path: Path,
        output_dir: Path,
        logger: Logger,
    ) -> ExtractionResult:

        conversion = self.converter.convert(source_path)

        if conversion.status != ConversionStatus.SUCCESS:
            raise RuntimeError(
                f"Docling conversion incomplete: {conversion.status}"
            )

        document = conversion.document

        logger.info("Pages: %s", len(document.pages))
        logger.info("Tables: %s", len(document.tables))
        logger.info("Pictures: %s", len(document.pictures))

        artifacts = export_document(
            document=document,
            output_dir=output_dir,
            stem=source_path.stem,
        )

        warnings = [
            str(error) for error in conversion.errors
        ]

        if document.pictures:

            visual_path = (
                output_dir
                / f"{source_path.stem}_visual_summaries.json"
            )

            records = process_document_images(
                document=document,
                source_document=source_path,
                client=self.gemini_client,
                model=self.model,
                output_json_path=visual_path,
                document_context=document.export_to_markdown(),
            )

            if records:
                artifacts["visual_summaries"] = visual_path

            failures = sum(
                r.get("processing_status") == "failed"
                for r in records
            )

            if failures:
                warnings.append(
                    f"{failures} visual summaries failed"
                )

        return ExtractionResult(
            document_id=document_id,
            source_path=source_path,
            output_dir=output_dir,
            artifacts=artifacts,
            warnings=warnings,
        )
