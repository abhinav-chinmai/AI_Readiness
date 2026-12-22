from logging import Logger
from pathlib import Path

from ..enrichment.pptx_table_processor import (
    extract_pptx_tables
)
from ..enrichment.slide_processor import (
    process_pptx_slides
)
from ..models import ExtractionResult


class PowerPointExtractor:

    def __init__(
        self,
        gemini_client,
        model: str,
    ):
        self.gemini_client = gemini_client
        self.model = model

    def extract(
        self,
        document_id: str,
        source_path: Path,
        output_dir: Path,
        logger: Logger,
    ) -> ExtractionResult:

        table_path = (
            output_dir
            / f"{source_path.stem}_tables.json"
        )

        visual_path = (
            output_dir
            / f"{source_path.stem}_visual_summaries.json"
        )

        tables = extract_pptx_tables(
            pptx_path=source_path,
            output_json_path=table_path,
        )

        slides = process_pptx_slides(
            pptx_path=source_path,
            client=self.gemini_client,
            output_json_path=visual_path,
            model=self.model,
        )

        logger.info("Tables extracted: %s", len(tables))
        logger.info("Slides analyzed: %s", len(slides))

        artifacts = {}
        warnings = []

        successes = sum(
            slide.get("processing_status") == "success"
            for slide in slides
        )

        if tables:
            artifacts["tables"] = table_path

        if successes:
            artifacts["visual_summaries"] = visual_path

        if not artifacts:
            raise RuntimeError(
                "No slide summaries or tables extracted"
            )

        if successes < len(slides) or not slides:
            warnings.append(
                f"Only {successes} of {len(slides)} "
                "slide summaries available"
            )

        return ExtractionResult(
            document_id=document_id,
            source_path=source_path,
            output_dir=output_dir,
            artifacts=artifacts,
            warnings=warnings,
        )