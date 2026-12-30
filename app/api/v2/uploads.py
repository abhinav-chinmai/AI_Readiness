import re
import shutil
from contextlib import asynccontextmanager
from dataclasses import asdict
from .dependencies import close_index, get_index, index_lock
from io import StringIO
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.core.constants import env
from app.core.logging_config import close_upload_logger, create_upload_logger
from app.features.uploads.catalog import upload_catalog
from app.features.uploads.rag_workflow import RAGWorkflow

# Local Qdrant allows one client per storage directory. Reuse it across uploads.
_workflow: RAGWorkflow | None = None



def get_workflow() -> RAGWorkflow:
    global _workflow
    if _workflow is None:
        from app.bootstrap import build_ingestion_service

        _workflow = RAGWorkflow(build_ingestion_service(), get_index())
    return _workflow


@asynccontextmanager
async def lifespan(app):
    global _workflow
    try:
        yield
    finally:
        _workflow = None
        close_index()


router = APIRouter(lifespan=lifespan)


@router.post("/documents/upload/document")
def upload_document(file: UploadFile = File(...)):
    filename = Path(file.filename or "").name
    extension = Path(filename).suffix.lower()
    document_id = str(uuid4())
    transcript = StringIO()
    logger = create_upload_logger(document_id, transcript)

    try:
        with upload_catalog(env.DATABASE_PATH) as db:
            with db:
                db.execute("INSERT INTO logs(id, filename) VALUES (?, ?)",
                           (document_id, filename))
            try:
                logger.info("Upload session started")
                logger.info("Document ID: %s", document_id)
                logger.info("Filename: %r", filename)
                logger.info("Extension: %r", extension)
                with db:
                    db.execute("""
                        UPDATE logs SET status='running', started_at=CURRENT_TIMESTAMP,
                            logs=? WHERE id=?
                    """, (transcript.getvalue(), document_id))

                if extension not in env.ALLOWED_EXTENSIONS:
                    raise HTTPException(400, "Unsupported file format")

                file_id = str(uuid4())
                safe_name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", filename)
                file_path = env.UPLOAD_DIR / f"{file_id}_{safe_name}"
                logger.info("Saving uploaded document")
                with file_path.open("wb") as buffer:
                    shutil.copyfileobj(file.file, buffer)

                size = file_path.stat().st_size
                logger.info("Document saved: %s", file_path)
                logger.info("Document size: %s bytes", size)
                logger.info("Starting document processing")
                with db:
                    db.execute("UPDATE logs SET size_bytes=?, logs=? WHERE id=?",
                               (size, transcript.getvalue(), document_id))

                with index_lock:
                    result = get_workflow().process(
                        document_id=document_id,
                        source_path=file_path,
                        output_dir=env.EXTRACTED_DIR / document_id,
                        logger=logger,
                        db=db,
                    )
                with db:
                    logger.info("Document processing completed")
                    logger.info("Upload session ended")
                    db.execute("""
                        UPDATE logs SET status='success', finished_at=CURRENT_TIMESTAMP,
                            logs=? WHERE id=?
                    """, (transcript.getvalue(), document_id))

            except Exception as error:
                if isinstance(error, HTTPException):
                    logger.warning("%s", error.detail)
                else:
                    logger.exception("Document processing failed")
                logger.info("Upload session ended")
                with db:
                    db.execute("""
                        UPDATE logs SET status='fail', finished_at=CURRENT_TIMESTAMP,
                            error_type=?, logs=? WHERE id=?
                    """, (type(error).__name__, transcript.getvalue(), document_id))
                raise

        return {
            "document_id": document_id,
            "upload_id": document_id,
            "file_id": file_id,
            "filename": filename,
            "status": "success",
            "message": "Document indexed successfully",
            "indexing": asdict(result),
        }
    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(500, "Document processing failed") from error
    finally:
        close_upload_logger(logger)
        file.file.close()
