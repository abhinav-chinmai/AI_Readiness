from __future__ import annotations

from logging import Logger
from pathlib import Path
from sqlite3 import Connection
from typing import TYPE_CHECKING

from .catalog import save_outputs

if TYPE_CHECKING:
    from app.features.indexing.models import IndexingResult
    from app.features.indexing.service import IndexingService
    from app.features.ingestion.service import IngestionService


class RAGWorkflow:
    def __init__(self, ingestion: IngestionService, indexing: IndexingService):
        self.ingestion = ingestion
        self.indexing = indexing

    def process(
        self,
        document_id: str,
        source_path: Path,
        output_dir: Path,
        logger: Logger,
        db: Connection,
    ) -> IndexingResult:
        extraction = self.ingestion.process(
            document_id, source_path, output_dir, logger
        )
        # Keep extracted artifacts for retries without holding a write lock during inference.
        with db:
            save_outputs(db, document_id, extraction.artifacts)

        logger.info("Starting indexing for %s", document_id)
        return self.indexing.process(extraction, logger)

    def close(self) -> None:
        self.indexing.vector_store.close()
