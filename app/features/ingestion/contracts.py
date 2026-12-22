from typing import Protocol
from pathlib import Path
from logging import Logger

from .models import ExtractionResult


class Extractor(Protocol):

    def extract(
        self,
        document_id: str,
        source_path: Path,
        output_dir: Path,
        logger: Logger,
    ) -> ExtractionResult:
        ...