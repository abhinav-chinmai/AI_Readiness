from logging import Logger
from pathlib import Path

from .contracts import Extractor
from .models import ExtractionResult


class IngestionService:

    def __init__(
        self,
        extractors: dict[str, Extractor],
    ):
        self.extractors = extractors

    def process(
        self,
        document_id: str,
        source_path: Path,
        output_dir: Path,
        logger: Logger,
    ) -> ExtractionResult:

        source_path = source_path.resolve(strict=True)

        if not source_path.is_file():
            raise ValueError("Expected a single file")

        extension = source_path.suffix.lower()

        extractor = self.extractors.get(extension)

        if extractor is None:
            raise ValueError(
                f"Unsupported file type: {extension}"
            )

        output_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        logger.info(
            "Processing %s using %s",
            document_id,
            type(extractor).__name__
        )

        result = extractor.extract(
            document_id=document_id,
            source_path=source_path,
            output_dir=output_dir,
            logger=logger,
        )

        if not result.artifacts or any(
            not path.is_file()
            for path in result.artifacts.values()
        ):
            raise RuntimeError(
                f"Missing extraction output for {document_id}"
            )

        for warning in result.warnings:
            logger.warning("%s | %s", document_id, warning)

        return result