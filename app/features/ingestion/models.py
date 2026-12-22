from pathlib import Path
from dataclasses import dataclass, field


@dataclass
class ExtractionResult:

    document_id: str

    source_path: Path

    output_dir: Path

    artifacts: dict[str, Path] = field(
        default_factory=dict
    )

    warnings: list[str] = field(
        default_factory=list
    )