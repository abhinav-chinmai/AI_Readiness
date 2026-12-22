from pathlib import Path
from uuid import uuid4
import logging
import shutil

from app.bootstrap import build_ingestion_service
from app.core.constants import env
from app.features.uploads.discovery import discover_files


def main():

    logging.basicConfig(level=logging.INFO)

    logger = logging.getLogger("ingestion")

    # Initialize once
    ingestion_service = build_ingestion_service()

    # Test document or directory
    input_path = env.ROOT_DIR / "Docs"

    upload_id = str(uuid4())

    for file_path in discover_files(input_path):

        document_id = str(uuid4())
        version_id = str(uuid4())

        upload_dir = (
            env.UPLOAD_DIR
            / upload_id
            / document_id
        )

        output_dir = (
            env.EXTRACTED_DIR
            / upload_id
            / document_id
            / version_id
        )

        try:
            upload_dir.mkdir(
                parents=True,
                exist_ok=True
            )

            source_path = upload_dir / file_path.name

            shutil.copy2(file_path, source_path)

            result = ingestion_service.process(
                document_id=document_id,
                source_path=source_path,
                output_dir=output_dir,
                logger=logger,
            )

            logger.info(
                "Successfully processed %s",
                file_path.name
            )

            for name, path in result.artifacts.items():
                logger.info("%s: %s", name, path)

        except Exception:
            logger.exception(
                "Failed to process %s",
                file_path.name
            )


if __name__ == "__main__":
    main()