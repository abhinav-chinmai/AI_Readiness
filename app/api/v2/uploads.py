from fastapi import UploadFile, File, HTTPException, APIRouter
from pathlib import Path
from uuid import uuid4
import shutil
from core.constants import ALLOWED_EXTENSIONS, UPLOAD_DIR
from app.features.ingestion.service import IngestionService
from core.logging_config import (
    create_upload_logger,
    close_upload_logger
)

router = APIRouter()

@router.post("/documents/upload/document")
def upload_document(file: UploadFile = File(...)):
    filename = Path(file.filename or "").name
    extension = Path(filename).suffix.lower()

    document_id = str(uuid4())
    logger = create_upload_logger(document_id)

    try:
        logger.info("Upload session started")
        logger.info("Document ID: %s", document_id)
        logger.info("Filename: %r", filename)
        logger.info("Extension: %r", extension)

        if extension not in ALLOWED_EXTENSIONS:
            logger.warning("Unsupported file format")

            raise HTTPException(
                status_code=400,
                detail="Unsupported file format"
            )

        file_path = UPLOAD_DIR / f"{document_id}{extension}"

        logger.info("Saving uploaded document")

        with file_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        logger.info("Document saved: %s", file_path)
        logger.info("Document size: %s bytes", file_path.stat().st_size)

        logger.info("Starting document processing")

        ingestion_service = IngestionService()
        ingestion_service.process(file_path, logger=logger)

        logger.info("Document processing completed")

        return {
            "document_id": document_id,
            "filename": filename,
            "status": "processed",
            "message": "Document processed successfully"
        }

    except HTTPException:
        raise

    except Exception as e:
        logger.exception("Document processing failed")

        raise HTTPException(
            status_code=500,
            detail="Document processing failed"
        ) from e

    finally:
        logger.info("Upload session ended")
        close_upload_logger(logger)
        file.file.close()